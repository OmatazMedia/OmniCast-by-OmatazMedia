/**
 * OmniCast Android TV — Receiver App
 * Developed by Omataz Media — www.omatazmedia.com.ng
 *
 * Connects to the OmniCast Windows desktop app via WebSocket and renders
 * the screen stream in near-realtime using a hardware-accelerated SurfaceView.
 *
 * Protocol: binary WebSocket frames = 8-byte big-endian double (Unix timestamp) + JPEG bytes
 */
package ng.omatazmedia.omnicast

import android.content.Context
import android.content.Intent
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.net.Uri
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.net.wifi.WifiManager
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.util.Log
import android.view.KeyEvent
import android.view.SurfaceHolder
import android.view.View
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.LinearLayout
import androidx.fragment.app.FragmentActivity
import ng.omatazmedia.omnicast.databinding.ActivityMainBinding
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import okio.ByteString
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong

class MainActivity : FragmentActivity() {

    private lateinit var binding: ActivityMainBinding
    private val mainHandler = Handler(Looper.getMainLooper())

    // WebSocket
    private var webSocket: WebSocket? = null
    private val client = OkHttpClient.Builder()
        .connectTimeout(5, TimeUnit.SECONDS)
        .readTimeout(0, TimeUnit.SECONDS)   // no read timeout — stream is continuous
        .pingInterval(0, TimeUnit.SECONDS)  // we handle pings manually
        .build()

    // State
    private val isConnected   = AtomicBoolean(false)
    private val isReconnecting = AtomicBoolean(false)
    private var reconnectJob: Runnable? = null
    private var hudHideJob: Runnable? = null

    // Connection params
    private var hostIp   = ""
    private var wsPort   = 8001  // default; auto-detected from HTTP port + 1

    // Stats
    private val frameCount    = AtomicLong(0)
    private val bytesReceived = AtomicLong(0)
    private var pingTime      = 0L
    private var latencyMs     = 0

    // Network Discovery
    private var nsdManager: NsdManager? = null
    private var discoveryListener: NsdManager.DiscoveryListener? = null
    private val discoveredDevices = mutableMapOf<String, String>() // Name -> IP

    // Ping interval
    private val pingHandler  = Handler(Looper.getMainLooper())
    private val pingRunnable = object : Runnable {
        override fun run() {
            sendPing()
            pingHandler.postDelayed(this, 2000)
        }
    }

    // Stats update interval
    private val statsHandler  = Handler(Looper.getMainLooper())
    private val statsRunnable = object : Runnable {
        override fun run() {
            updateStats()
            statsHandler.postDelayed(this, 1000)
        }
    }

    // Surface rendering
    private var surfaceHolder: SurfaceHolder? = null
    private val surfaceReady = AtomicBoolean(false)

    // Frame decode guard — drop frames if previous one is still rendering
    private val frameRendering = AtomicBoolean(false)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Keep screen on while streaming
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)

        // Full-screen immersive
        window.decorView.systemUiVisibility = (
            View.SYSTEM_UI_FLAG_FULLSCREEN
            or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            or View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
        )

        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        setupSurface()
        setupUI()
        updateTvIp()
        startDiscovery()

        // Handle Splash Screen
        mainHandler.postDelayed({
            binding.splashScreen.animate()
                .alpha(0f)
                .setDuration(800)
                .withEndAction {
                    binding.splashScreen.visibility = View.GONE
                    binding.welcomeScreen.visibility = View.VISIBLE
                    binding.welcomeScreen.alpha = 0f
                    binding.welcomeScreen.animate().alpha(1f).setDuration(500).start()
                }.start()
        }, 3000)
    }

    // ── Surface setup ─────────────────────────────────────────────────────────
    private fun setupSurface() {
        surfaceHolder = binding.surfaceView.holder
        surfaceHolder?.addCallback(object : SurfaceHolder.Callback {
            override fun surfaceCreated(holder: SurfaceHolder) {
                surfaceReady.set(true)
            }
            override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) {}
            override fun surfaceDestroyed(holder: SurfaceHolder) {
                surfaceReady.set(false)
            }
        })
    }

    // ── UI setup ──────────────────────────────────────────────────────────────
    private fun setupUI() {
        // Connect button
        binding.btnConnect.setOnClickListener { attemptConnect() }

        // Allow pressing Enter/Done on keyboard to connect
        binding.etIpAddress.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_DONE) {
                attemptConnect(); true
            } else false
        }

        // Disconnect button in HUD
        binding.btnDisconnect.setOnClickListener { disconnect() }

        // Tap anywhere on mirror to show HUD
        binding.surfaceView.setOnClickListener { showHud() }
        binding.mirrorContainer.setOnClickListener { showHud() }

        // About & Developer
        binding.btnAbout.setOnClickListener {
            binding.aboutOverlay.visibility = View.VISIBLE
            binding.btnCloseAbout.requestFocus()
        }
        binding.btnCloseAbout.setOnClickListener {
            binding.aboutOverlay.visibility = View.GONE
            binding.btnAbout.requestFocus()
        }
        binding.btnCoffee.setOnClickListener {
            try {
                val intent = Intent(Intent.ACTION_VIEW, Uri.parse("https://selar.com/showlove/omatazmedia"))
                startActivity(intent)
            } catch (e: Exception) {
                Log.e("OmniCast", "Could not open coffee link", e)
            }
        }
    }

    private fun updateTvIp() {
        try {
            val wifiManager = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
            val ipAddress = wifiManager.connectionInfo.ipAddress
            val ipStr = String.format(
                "%d.%d.%d.%d",
                ipAddress and 0xff,
                ipAddress shr 8 and 0xff,
                ipAddress shr 16 and 0xff,
                ipAddress shr 24 and 0xff
            )
            binding.tvTvIp.text = "TV IP: $ipStr (ensure laptop is on same network)"
        } catch (e: Exception) {
            binding.tvTvIp.text = "Connect to Wi-Fi to start"
        }
    }

    private fun attemptConnect() {
        val ip = binding.etIpAddress.text.toString().trim()
        if (ip.isEmpty()) {
            setStatus("Please enter the laptop's IP address.")
            return
        }
        connectToIp(ip)
    }

    private fun connectToIp(ip: String) {
        hostIp = ip
        wsPort = 8001
        setStatus("Connecting to $hostIp:$wsPort...")
        connect()
    }

    // ── Network Discovery (mDNS) ──────────────────────────────────────────────
    private fun startDiscovery() {
        nsdManager = getSystemService(Context.NSD_SERVICE) as NsdManager
        discoveryListener = object : NsdManager.DiscoveryListener {
            override fun onDiscoveryStarted(regType: String) {
                Log.d("OmniCast", "Discovery started")
            }

            override fun onServiceFound(service: NsdServiceInfo) {
                // Look for OmniCast service or any service that might be the sender
                if (service.serviceType.contains("_omnicast") || service.serviceName.contains("OmniCast")) {
                    nsdManager?.resolveService(service, object : NsdManager.ResolveListener {
                        override fun onResolveFailed(serviceInfo: NsdServiceInfo, errorCode: Int) {}
                        override fun onServiceResolved(serviceInfo: NsdServiceInfo) {
                            val host = serviceInfo.host.hostAddress ?: return
                            mainHandler.post { addDiscoveredDevice(serviceInfo.serviceName, host) }
                        }
                    })
                }
            }

            override fun onServiceLost(service: NsdServiceInfo) {
                mainHandler.post { removeDiscoveredDevice(service.serviceName) }
            }

            override fun onDiscoveryStopped(regType: String) {}
            override fun onStartDiscoveryFailed(serviceType: String, errorCode: Int) {
                nsdManager?.stopServiceDiscovery(this)
            }
            override fun onStopDiscoveryFailed(serviceType: String, errorCode: Int) {
                nsdManager?.stopServiceDiscovery(this)
            }
        }

        try {
            nsdManager?.discoverServices("_omnicast._tcp.", NsdManager.PROTOCOL_DNS_SD, discoveryListener)
        } catch (e: Exception) {
            Log.e("OmniCast", "Failed to start discovery", e)
        }
    }

    private fun addDiscoveredDevice(name: String, ip: String) {
        if (discoveredDevices.containsKey(name)) return
        discoveredDevices[name] = ip
        binding.tvDiscoveryStatus.visibility = View.GONE

        val btn = Button(this).apply {
            text = "Connect to $name ($ip)"
            textSize = 14f
            isAllCaps = false
            setBackgroundResource(R.drawable.btn_primary)
            setTextColor(Color.WHITE)
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                resources.getDimensionPixelSize(R.dimen.discovery_btn_height)
            ).apply {
                setMargins(0, 0, 0, resources.getDimensionPixelSize(R.dimen.discovery_btn_margin))
            }
            setOnClickListener { connectToIp(ip) }
            focusable = View.FOCUSABLE
        }
        btn.id = View.generateViewId()
        binding.llDeviceList.addView(btn)
    }

    private fun removeDiscoveredDevice(name: String) {
        discoveredDevices.remove(name)
        if (discoveredDevices.isEmpty()) {
            binding.tvDiscoveryStatus.visibility = View.VISIBLE
        }
        binding.llDeviceList.removeAllViews()
        discoveredDevices.forEach { (n, i) -> addDiscoveredDevice(n, i) }
    }

    // ── WebSocket connection ──────────────────────────────────────────────────
    private fun connect() {
        isReconnecting.set(false)
        val url = "ws://$hostIp:$wsPort"
        val request = Request.Builder().url(url).build()
        webSocket = client.newWebSocket(request, wsListener)
    }

    private fun disconnect() {
        isReconnecting.set(false)
        reconnectJob?.let { mainHandler.removeCallbacks(it) }
        webSocket?.close(1000, "User disconnected")
        webSocket = null
        isConnected.set(false)
        onDisconnectedUI()
    }

    private val wsListener = object : WebSocketListener() {

        override fun onOpen(ws: WebSocket, response: Response) {
            isConnected.set(true)
            mainHandler.post { onConnectedUI() }
            pingHandler.post(pingRunnable)
            statsHandler.post(statsRunnable)
        }

        override fun onMessage(ws: WebSocket, bytes: ByteString) {
            val data = bytes.toByteArray()
            bytesReceived.addAndGet(data.size.toLong())
            renderFrame(data)
        }

        override fun onMessage(ws: WebSocket, text: String) {
            try {
                val json = JSONObject(text)
                if (json.optString("type") == "pong") {
                    latencyMs = ((System.nanoTime() - pingTime) / 2_000_000).toInt()
                }
            } catch (e: Exception) { /* ignore */ }
        }

        override fun onClosing(ws: WebSocket, code: Int, reason: String) {
            ws.close(1000, null)
        }

        override fun onClosed(ws: WebSocket, code: Int, reason: String) {
            isConnected.set(false)
            if (code != 1000) {
                mainHandler.post { scheduleReconnect() }
            } else {
                mainHandler.post { onDisconnectedUI() }
            }
        }

        override fun onFailure(ws: WebSocket, t: Throwable, response: Response?) {
            isConnected.set(false)
            mainHandler.post { scheduleReconnect() }
        }
    }

    // ── Frame rendering ───────────────────────────────────────────────────────
    private fun renderFrame(data: ByteArray) {
        if (!surfaceReady.get()) return
        if (frameRendering.getAndSet(true)) return

        Thread {
            try {
                val bb = ByteBuffer.wrap(data, 0, 8).order(ByteOrder.BIG_ENDIAN)
                val captureTs = bb.double
                val jpegData  = data.copyOfRange(8, data.size)

                val bitmap = BitmapFactory.decodeByteArray(jpegData, 0, jpegData.size)
                    ?: return@Thread

                val holder = surfaceHolder ?: return@Thread
                var canvas: Canvas? = null
                try {
                    canvas = holder.lockCanvas()
                    if (canvas != null) {
                        val sw = canvas.width.toFloat()
                        val sh = canvas.height.toFloat()
                        val bw = bitmap.width.toFloat()
                        val bh = bitmap.height.toFloat()
                        val scale = minOf(sw / bw, sh / bh)
                        val dx = (sw - bw * scale) / 2f
                        val dy = (sh - bh * scale) / 2f

                        canvas.drawColor(Color.BLACK)
                        val paint = Paint(Paint.FILTER_BITMAP_FLAG)
                        canvas.save()
                        canvas.translate(dx, dy)
                        canvas.scale(scale, scale)
                        canvas.drawBitmap(bitmap, 0f, 0f, paint)
                        canvas.restore()
                    }
                } finally {
                    canvas?.let { holder.unlockCanvasAndPost(it) }
                    bitmap.recycle()
                }

                frameCount.incrementAndGet()

                val nowSec = System.currentTimeMillis() / 1000.0
                val capLat = ((nowSec - captureTs) * 1000).toInt()
                if (capLat in 1..2000) latencyMs = capLat

            } catch (e: Exception) {
                // Ignore
            } finally {
                frameRendering.set(false)
            }
        }.start()
    }

    // ── Ping ──────────────────────────────────────────────────────────────────
    private fun sendPing() {
        if (isConnected.get()) {
            pingTime = System.nanoTime()
            webSocket?.send("""{"type":"ping"}""")
        }
    }

    // ── Stats ─────────────────────────────────────────────────────────────────
    private fun updateStats() {
        if (!isConnected.get()) return
        val fps  = frameCount.getAndSet(0)
        val bits = bytesReceived.getAndSet(0) * 8
        val mbps = bits / 1_000_000.0

        binding.statFps.text     = fps.toString()
        binding.statLatency.text = "$latencyMs ms"
        binding.statBitrate.text = "%.1f".format(mbps)
    }

    // ── Reconnect ─────────────────────────────────────────────────────────────
    private fun scheduleReconnect() {
        if (isReconnecting.getAndSet(true)) return
        pingHandler.removeCallbacks(pingRunnable)
        statsHandler.removeCallbacks(statsRunnable)

        binding.reconnectScreen.visibility = View.VISIBLE
        binding.surfaceView.visibility     = View.GONE
        binding.hudOverlay.visibility      = View.GONE

        var countdown = 5
        val countdownRunnable = object : Runnable {
            override fun run() {
                if (countdown > 0) {
                    binding.tvReconnect.text = "Reconnecting in $countdown s..."
                    countdown--
                    mainHandler.postDelayed(this, 1000)
                } else {
                    binding.tvReconnect.text = "Reconnecting..."
                    connect()
                }
            }
        }
        reconnectJob = countdownRunnable
        mainHandler.post(countdownRunnable)
    }

    // ── UI state transitions ──────────────────────────────────────────────────
    private fun onConnectedUI() {
        binding.welcomeScreen.visibility  = View.GONE
        binding.reconnectScreen.visibility = View.GONE
        binding.surfaceView.visibility    = View.VISIBLE
        showHud()
    }

    private fun onDisconnectedUI() {
        pingHandler.removeCallbacks(pingRunnable)
        statsHandler.removeCallbacks(statsRunnable)
        binding.surfaceView.visibility    = View.GONE
        binding.hudOverlay.visibility     = View.GONE
        binding.reconnectScreen.visibility = View.GONE
        binding.welcomeScreen.visibility  = View.VISIBLE
        setStatus("Disconnected. Enter IP to reconnect.")
    }

    private fun setStatus(msg: String) {
        mainHandler.post { binding.tvStatus.text = msg }
    }

    // ── HUD visibility ────────────────────────────────────────────────────────
    private fun showHud() {
        if (!isConnected.get()) return
        binding.hudOverlay.visibility = View.VISIBLE
        hudHideJob?.let { mainHandler.removeCallbacks(it) }
        hudHideJob = Runnable {
            binding.hudOverlay.visibility = View.GONE
        }
        mainHandler.postDelayed(hudHideJob!!, 4000)
    }

    // ── D-pad / remote control support ───────────────────────────────────────
    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        // Handle Back button to close About overlay if open
        if (keyCode == KeyEvent.KEYCODE_BACK && binding.aboutOverlay.visibility == View.VISIBLE) {
            binding.aboutOverlay.visibility = View.GONE
            binding.btnAbout.requestFocus()
            return true
        }

        return when (keyCode) {
            KeyEvent.KEYCODE_DPAD_CENTER,
            KeyEvent.KEYCODE_ENTER -> {
                if (isConnected.get()) { showHud(); true }
                else super.onKeyDown(keyCode, event)
            }
            KeyEvent.KEYCODE_BACK -> {
                if (isConnected.get()) { disconnect(); true }
                else super.onKeyDown(keyCode, event)
            }
            else -> super.onKeyDown(keyCode, event)
        }
    }

    // ── Lifecycle ─────────────────────────────────────────────────────────────
    override fun onDestroy() {
        super.onDestroy()
        disconnect()
        client.dispatcher.executorService.shutdown()
        pingHandler.removeCallbacksAndMessages(null)
        statsHandler.removeCallbacksAndMessages(null)
        mainHandler.removeCallbacksAndMessages(null)
        try {
            discoveryListener?.let { nsdManager?.stopServiceDiscovery(it) }
        } catch (e: Exception) {}
    }
}
