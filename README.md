<div align="center">

<img src="https://img.shields.io/badge/OmniCast-v1.2.0-7c3aed?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZmlsbD0id2hpdGUiIGQ9Ik0yMSAzSDNjLTEuMSAwLTIgLjktMiAydjE0YzAgMS4xLjkgMiAyIDJoNmwtMiAzdjFoNnYtMWwtMi0zaDZjMS4xIDAgMi0uOSAyLTJWNWMwLTEuMS0uOS0yLTItMnoiLz48L3N2Zz4=" />

# 📺 OmniCast — Wi-Fi Screen Mirror

**Stream your Windows screen to any TV, Android Box, or browser — wirelessly, in near-realtime.**

[![Windows](https://img.shields.io/badge/Windows-10%2F11-0078d4?style=flat-square&logo=windows)](https://github.com/OmatazMedia/OmniCast-by-OmatazMedia/releases/latest)
[![Android TV](https://img.shields.io/badge/Android%20TV-5.0%2B-3ddc84?style=flat-square&logo=android)](https://github.com/OmatazMedia/OmniCast-by-OmatazMedia/releases/latest)
[![License](https://img.shields.io/badge/License-Free-10b981?style=flat-square)](LICENSE)
[![Made by](https://img.shields.io/badge/Made%20by-Omataz%20Media-7c3aed?style=flat-square)](https://www.omatazmedia.com.ng)

<br/>

[⬇ Download for Windows (.exe)](https://github.com/OmatazMedia/OmniCast-by-OmatazMedia/releases/latest) &nbsp;•&nbsp;
[⬇ Download for Android TV (.apk)](https://github.com/OmatazMedia/OmniCast-by-OmatazMedia/releases/latest) &nbsp;•&nbsp;
[☕ Buy us a Coffee](https://selar.com/showlove/omatazmedia)

</div>

---

## What is OmniCast?

OmniCast lets you mirror or extend your Windows laptop screen to any TV or Android Box on the same Wi-Fi network — no cables, no Chromecast, no subscription. Just open the app, share the URL or connect the Android TV app, and your screen appears on the TV instantly.

**Mirror Mode** — stream your laptop screen live to the TV.  
**Extend Mode** — use the TV as a wireless second monitor (requires Virtual Display Driver).

---

## Screenshots

> _Clean glassmorphism UI — dark and light theme supported._

---

## Features

- 📡 **Wi-Fi streaming** — no cables, no internet required
- 🪞 **Mirror Mode** — stream any monitor to TV/browser
- 🖥 **Extend Mode** — wireless second monitor via Virtual Display Driver
- 🖱 **Mouse cursor** visible on stream (toggle on/off)
- 📺 **Android TV app** — native app, no browser needed
- 🔍 **Auto-discovery** — TV finds your PC automatically on the network (mDNS)
- ⚡ **Near-realtime** — optimised JPEG streaming, frame-drop logic, GPU-accelerated decode
- 🎨 **Dark & Light theme** — switch with one click
- ⚙ **Settings panel** — FPS, resolution, quality, resize algorithm
- 📊 **Live stats HUD** — FPS, latency, Mbps on the TV
- 💬 **Feedback form** — send feedback via Email or WhatsApp directly from the app
- 🆓 **100% free** — no ads, no subscription, no account

---

## Download

Go to the [**Releases page**](https://github.com/OmatazMedia/OmniCast-by-OmatazMedia/releases/latest) and download:

| File | Platform | Description |
|------|----------|-------------|
| `OmniCast_v1.2.0.exe` | Windows 10/11 | Standalone — no install, no Python needed |
| `OmniCast_v1.2.1.apk` | Android TV / Box | Sideload once, connect forever |

---

## How to Use

### Windows (Sender)
1. Download and run `OmniCast_v1.2.0.exe` — no installation needed
2. The app shows your local IP address and cast URL
3. Choose **Mirror Mode** or **Extend Mode**
4. Select your monitor
5. Click **▶ Start Casting**

### Android TV / Box (Receiver)
1. Install `OmniCast_v1.2.1.apk` via USB or ADB
2. Open the app — it will auto-discover your PC on the network
3. Tap your PC name in **Nearby Devices**, or enter the IP manually
4. The stream starts automatically once you click Start Casting on the laptop

### Browser (Alternative Receiver)
Open the URL shown in the Windows app in any browser on your TV — no app install needed.

---

## Extend Mode (Wireless 2nd Monitor)

To use your TV as a wireless extended display:

1. In OmniCast Settings, click **Download Virtual Display Driver**
2. Install the driver (one-time setup, requires restart)
3. Press `Win + P` → select **Extend**
4. In OmniCast, select the virtual monitor from the dropdown
5. Switch to **Extend Mode** and start casting

> Virtual Display Driver by [MikeTheTech & Jocke](https://github.com/VirtualDisplay/Virtual-Display-Driver) — open source, free.

---

## Building from Source

### Windows App
```bash
# Clone the repo
git clone https://github.com/OmatazMedia/OmniCast-by-OmatazMedia.git
cd "OmniCast-by-OmatazMedia"

# Create venv and install dependencies
python -m venv venv
venv\Scripts\pip install -r requirements.txt

# Run directly
venv\Scripts\python app.py

# Build EXE
build.bat
```

### Android TV App
1. Open `omnicast-android-tv/` in Android Studio
2. Let Gradle sync
3. **Build → Build APK(s)**
4. APK at `app/build/outputs/apk/debug/`

---

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for the full version history.

**Latest — v1.2.0**
- Flicker-free settings panel (no more dark flash on gear click)
- Light/Dark theme toggle
- About dialog with 3 tabs: About, Changelog, Feedback
- Feedback form — send via Email or WhatsApp directly from the app
- mDNS auto-discovery — Android TV finds your PC automatically
- Virtual Display Driver download link updated with attribution
- Coffee link fixed

---

## About the Developer

**Johnson Toluwani** — Lead Developer, Omataz Media

Johnson is an intuitive tech enthusiast passionate about building tools that make everyday life simpler. OmniCast is one of many projects born from that vision — technology in service of people.

| | |
|---|---|
| 🌐 Website | [www.omatazmedia.com.ng](https://www.omatazmedia.com.ng) |
| ✉ Email | [hello@omatazmedia.com.ng](mailto:hello@omatazmedia.com.ng) |
| 💬 WhatsApp | [+234 902 4599 289](https://wa.me/2349024599289) |
| ☕ Support | [selar.com/showlove/omatazmedia](https://selar.com/showlove/omatazmedia) |

---

## Support the Project

OmniCast is completely free. If it saves you money on a Chromecast or helps your workflow, consider buying us a coffee — it keeps the project alive and growing.

<div align="center">

[![Buy Me a Coffee](https://img.shields.io/badge/☕%20Buy%20us%20a%20Coffee-Support%20Omataz%20Media-7c3aed?style=for-the-badge)](https://selar.com/showlove/omatazmedia)

</div>

---

## Credits

- **Virtual Display Driver** — [MikeTheTech & Jocke](https://github.com/VirtualDisplay/Virtual-Display-Driver) (open source)
- Built with Python, CustomTkinter, Pillow, websockets, zeroconf, mss
- Android TV app built with Kotlin, OkHttp, Android NsdManager

---

<div align="center">
<sub>© 2026 Omataz Media — Free to use and distribute</sub>
</div>
