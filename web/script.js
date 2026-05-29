// OmniCast — WebSocket Screen Cast Receiver
// Developed by Omataz Media — www.omatazmedia.com.ng

const welcomeScreen   = document.getElementById('welcome-screen');
const mirrorContainer = document.getElementById('mirror-container');
const reconnectScreen = document.getElementById('reconnect-screen');
const canvas          = document.getElementById('mirror-canvas');
const ctx             = canvas.getContext('2d');
const overlay         = document.getElementById('overlay');
const statusText      = document.getElementById('status-text');
const btnFullscreen   = document.getElementById('btn-fullscreen');
const btnStats        = document.getElementById('btn-stats');
const statFps         = document.getElementById('stat-fps');
const statLatency     = document.getElementById('stat-latency');
const statBitrate     = document.getElementById('stat-bitrate');

let ws             = null;
let reconnectTimer = null;
let frameCount     = 0;
let bytesReceived  = 0;
let showStats      = true;
let hudTimeout     = null;

// Dynamic port: WebSocket = HTTP port + 1
const host     = window.location.hostname || 'localhost';
const httpPort = window.location.port ? parseInt(window.location.port) : 80;
const wsPort   = (httpPort === 80 || httpPort === 443) ? 8001 : httpPort + 1;
const wsUrl    = `ws://${host}:${wsPort}`;

// ── Latency ping-pong ─────────────────────────────────────────────────────────
let pingInterval   = null;
let pingTime       = 0;
let networkLatency = 0;

function startPingInterval() {
    if (pingInterval) clearInterval(pingInterval);
    pingInterval = setInterval(() => {
        if (ws && ws.readyState === WebSocket.OPEN) {
            pingTime = performance.now();
            ws.send(JSON.stringify({ type: 'ping' }));
        }
    }, 2000);
}

function stopPingInterval() {
    if (pingInterval) { clearInterval(pingInterval); pingInterval = null; }
}

// ── Frame rendering — uses createImageBitmap for GPU-accelerated decode ───────
// This avoids creating a DOM <img> element per frame, reducing GC pressure
// and giving near-realtime rendering on modern browsers.

let pendingFrame = false; // prevent frame pile-up

function drawFrame(arrayBuffer) {
    if (pendingFrame) return; // drop frame if previous one is still decoding
    pendingFrame = true;

    bytesReceived += arrayBuffer.byteLength;

    // First 8 bytes = big-endian double timestamp
    const view             = new DataView(arrayBuffer);
    const captureTimestamp = view.getFloat64(0);
    const jpegData         = arrayBuffer.slice(8);

    const blob = new Blob([jpegData], { type: 'image/jpeg' });

    // createImageBitmap decodes off the main thread (much faster than new Image())
    createImageBitmap(blob).then(bitmap => {
        if (canvas.width !== bitmap.width || canvas.height !== bitmap.height) {
            canvas.width  = bitmap.width;
            canvas.height = bitmap.height;
        }
        ctx.drawImage(bitmap, 0, 0);
        bitmap.close(); // free GPU memory immediately

        frameCount++;
        pendingFrame = false;

        // Latency: prefer capture-to-render if clocks are close enough
        const renderMs = Date.now() / 1000;
        const capLat   = Math.round((renderMs - captureTimestamp) * 1000);
        const display  = (capLat > 0 && capLat < 2000) ? capLat : networkLatency;
        if (showStats) statLatency.innerText = `${display} ms`;

    }).catch(() => { pendingFrame = false; });
}

// ── WebSocket connection ──────────────────────────────────────────────────────
function connectWebSocket() {
    statusText.innerText = 'Connecting to laptop...';
    if (ws) { try { ws.close(); } catch(e) {} }

    ws = new WebSocket(wsUrl);
    ws.binaryType = 'arraybuffer';

    ws.onopen = () => {
        statusText.innerText = 'Connected! Starting stream...';
        welcomeScreen.classList.add('hidden');
        mirrorContainer.classList.remove('hidden');
        reconnectScreen.classList.add('hidden');
        startPingInterval();
        showHUD();
    };

    ws.onmessage = (event) => {
        if (event.data instanceof ArrayBuffer) {
            drawFrame(event.data);
        } else if (typeof event.data === 'string') {
            try {
                const msg = JSON.parse(event.data);
                if (msg.type === 'pong') {
                    networkLatency = Math.round((performance.now() - pingTime) / 2);
                }
            } catch(e) {}
        }
    };

    ws.onclose = () => handleDisconnect();
    ws.onerror = (e) => console.error('WS error:', e);
}

function handleDisconnect() {
    stopPingInterval();
    mirrorContainer.classList.add('hidden');
    reconnectScreen.classList.remove('hidden');
    if (reconnectTimer) clearTimeout(reconnectTimer);
    reconnectTimer = setTimeout(connectWebSocket, 3000);
}

// ── Stats update (every second) ───────────────────────────────────────────────
setInterval(() => {
    if (ws && ws.readyState === WebSocket.OPEN) {
        statFps.innerText     = frameCount;
        statBitrate.innerText = ((bytesReceived * 8) / 1_000_000).toFixed(2);
    }
    frameCount    = 0;
    bytesReceived = 0;
}, 1000);

// ── HUD visibility ────────────────────────────────────────────────────────────
function showHUD() {
    overlay.classList.remove('hidden', 'hidden-hud');
    if (hudTimeout) clearTimeout(hudTimeout);
    hudTimeout = setTimeout(() => overlay.classList.add('hidden-hud'), 4000);
}

// ── Event handlers ────────────────────────────────────────────────────────────
function setupEventHandlers() {
    document.addEventListener('mousemove', showHUD);
    document.addEventListener('click',     showHUD);
    document.addEventListener('keydown',   showHUD);

    btnFullscreen.addEventListener('click', (e) => {
        e.stopPropagation();
        if (!document.fullscreenElement) {
            document.documentElement.requestFullscreen().catch(console.error);
        } else {
            document.exitFullscreen();
        }
    });

    btnStats.addEventListener('click', (e) => {
        e.stopPropagation();
        showStats = !showStats;
        const grid = document.querySelector('.stats-grid');
        grid.classList.toggle('hidden', !showStats);
        btnStats.innerText = showStats ? '📊 Hide Stats' : '📊 Show Stats';
        showHUD();
    });
}

window.onload = () => {
    connectWebSocket();
    setupEventHandlers();
    showHUD();
};
