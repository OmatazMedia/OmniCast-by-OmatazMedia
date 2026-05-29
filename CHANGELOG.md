# OmniCast Windows — Changelog

All notable changes to the Windows desktop app are documented here.
Format: [Version] — Date — Summary

---

## [1.0.0] — 2026-05-29 — Initial Public Release

### Added
- Wi-Fi screen mirroring from Windows PC to any browser (TV, phone, tablet)
- WebSocket-based binary streaming (8-byte timestamp + JPEG payload)
- Built-in HTTP server to serve the web receiver — no external server needed
- Monitor selector — choose any connected display or all screens combined
- FPS limit slider (5–60 FPS)
- Resolution scale slider (30–100%)
- JPEG quality slider (20–100%)
- Resize algorithm selector: Nearest (fastest), Bilinear (balanced), Bicubic (sharpest)
- Mouse cursor overlay on stream — toggle on/off
- Real-time connected screens list
- Copy URL button for quick sharing
- Auto-reconnect on the receiver side
- FPS / Latency / Mbps HUD overlay on the web receiver
- Fullscreen toggle on the web receiver
- Omataz Media branding with coffee support link
- PyInstaller single-file EXE — runs on any Windows PC without Python

### How to bump version for next release
1. Update `APP_VERSION = "x.x.x"` at the top of `app.py`
2. Update `name='OmniCast'` in `app.spec` if needed
3. Add a new entry to this CHANGELOG
4. Run `build.bat` to produce the new EXE

---

## [1.2.0] — 2026-05-29 — Virtual Display & UI Polish

### Changed
- Virtual Display install button now opens a direct Google Drive download folder
  hosted by Omataz Media — no broken GitHub links, works for all users
- Install flow replaced: instead of winget/pnputil, the button opens the browser
  to the download page and shows step-by-step instructions inside the app
- Button label changed from "Install" to "Download Virtual Display Driver"
- Added full attribution card in the Settings panel for the Virtual Display Driver:
    - Developed by MikeTheTech & Jocke
    - Link to github.com/VirtualDisplay/Virtual-Display-Driver

### Fixed
- Crash on launch: tkinter does not support 8-digit hex colours (#ffffffXX alpha)
  — all glass colours replaced with proper 6-digit RGB equivalents
- Coffee link corrected: removed stray "i" from selar.com/showlove/omatazmedia

### How to bump version for next release
1. Update `APP_VERSION = "x.x.x"` at the top of `app.py`
2. Update the `# Version:` comment on line 5
3. Add a new entry to this CHANGELOG
4. Run `build.bat` to produce the new EXE

---

## [1.1.0] — 2026-05-29 — Full UI Redesign & Virtual Display

### Added
- Splash screen on launch with animated progress bar
- Complete glassmorphism UI redesign — dark navy + purple glass panels
- Mirror Mode / Extend Mode selector cards on main screen
- Settings panel slides in from gear button (⚙), replaces main content
- Virtual Display section in Settings with install button and status indicator
- About Developer dialog with Johnson Toluwani bio, contact details
  (WhatsApp, email, website), and Buy us a Coffee button
- Mouse cursor overlay on stream with on/off toggle switch
- "Buy us a Coffee" button prominently on the main screen front page
- Omataz Media footer with clickable website link

---

- Audio streaming support
- QR code display for easy TV connection
- Password protection option
- Auto-discovery (mDNS) so TV finds PC without typing IP
- Hardware-accelerated JPEG encoding (libjpeg-turbo)
