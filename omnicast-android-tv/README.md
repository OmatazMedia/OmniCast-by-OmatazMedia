# OmniCast Android TV — Receiver App

**Developed by Omataz Media — [www.omatazmedia.com.ng](https://www.omatazmedia.com.ng)**

Native Android TV app that receives the OmniCast screen stream from the Windows desktop app over Wi-Fi — no browser needed.

---

## How to Build the APK

### Requirements
- Android Studio Hedgehog (2023.1) or newer
- JDK 17 (bundled with Android Studio)
- Android SDK 34

### Steps

1. Open Android Studio
2. Click **File → Open** and select this folder (`omnicast-android-tv`)
3. Wait for Gradle sync to complete
4. Click **Build → Build Bundle(s) / APK(s) → Build APK(s)**
5. The APK will be at:
   ```
   app/build/outputs/apk/debug/app-debug.apk
   ```
6. For a release APK: **Build → Generate Signed Bundle / APK**

### Install on Android TV / Box

**Option A — ADB (recommended):**
```bash
adb connect <tv-ip-address>
adb install app-debug.apk
```

**Option B — USB drive:**
Copy the APK to a USB drive, plug into the TV, use a file manager app to install it.

**Option C — Send over network:**
Use apps like "Send Files to TV" to sideload the APK wirelessly.

---

## How to Use

1. Make sure your laptop and TV are on the **same Wi-Fi network**
2. Open the **OmniCast** desktop app on your Windows laptop
3. Note the IP address shown (e.g. `192.168.1.100`)
4. Open the **OmniCast TV** app on your Android TV
5. Enter the laptop's IP address and press **Connect**
6. Click **Start Casting** on the laptop
7. Your screen will appear on the TV instantly

---

## Protocol

The app connects to the Windows sender via WebSocket on port **8001** (HTTP port + 1).

Each frame is a binary WebSocket message:
```
[ 8 bytes: big-endian double Unix timestamp ] [ JPEG bytes ]
```

Text messages are JSON ping/pong for latency measurement:
```json
{ "type": "ping" }
{ "type": "pong" }
```

---

## Support the Project

OmniCast is free to use and open source.  
If you find it useful, please consider supporting Omataz Media:

☕ **[Buy us a coffee](https://www.omatazmedia.com.ng)**  
🌐 **[www.omatazmedia.com.ng](https://www.omatazmedia.com.ng)**

---

*© Omataz Media. Free to use and distribute.*
