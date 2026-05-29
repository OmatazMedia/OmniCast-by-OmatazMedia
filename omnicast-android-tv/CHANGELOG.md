# OmniCast Android TV — Changelog

All notable changes to the Android TV receiver app are documented here.
Format: [Version] — versionCode — Date — Summary

---

## [1.2.0] — versionCode 2 — 2026-05-29

### Added
- Splash screen with animated progress bar and fade transition
- About overlay with developer bio, coffee link, publisher info
- mDNS auto-discovery — finds OmniCast Windows app automatically on the network
- "Nearby Devices" panel lists discovered PCs — tap to connect, no IP typing needed
- TV IP address shown on welcome screen
- Instructions panel on welcome screen
- D-pad: Back closes About overlay; OK shows HUD during streaming

### Changed
- Layout redesigned: two-column welcome screen (manual entry + discovery left, instructions right)
- Version bumped to 1.2.0 to match Windows app

---

## [1.0.0] — versionCode 1 — 2026-05-29 — Initial Release

### Added
- Native Android TV receiver app (Kotlin)
- Connects to OmniCast Windows desktop app via WebSocket
- Hardware-accelerated SurfaceView rendering for smooth playback
- IP address entry screen with D-pad/remote friendly UI
- Auto-reconnect with 5-second countdown on connection loss
- HUD overlay with FPS, Latency (ms), and Bitrate (Mbps) stats
- HUD auto-hides after 4 seconds of inactivity
- D-pad / remote control support:
  - OK / Enter → show HUD overlay
  - Back → disconnect and return to home screen
- Keep screen on while streaming
- Full immersive fullscreen mode
- Omataz Media branding with coffee support link
- Targets Android 5.0+ (API 21) — works on all Android TV boxes

### How to bump version for next release
1. In `app/build.gradle.kts`, increment `versionCode` by 1 and update `versionName`
2. Update `<string name="app_version">` in `res/values/strings.xml`
3. Update the version label in `res/layout/activity_main.xml`
4. Add a new entry to this CHANGELOG
5. Build APK in Android Studio: Build → Build APK(s)

---

## [Unreleased] — Planned

- Auto-discovery (mDNS) — find PC automatically without typing IP
- Remember last used IP address
- QR code scanner to connect
- Picture-in-picture mode
- Volume control passthrough
