# Erinnerungen

A very simple voice recorder for Grandma's iPad, so she can tell her memories.
German UI, built for very poor eyesight.

## Target
- iPad Pro 12.9" (5th gen), iPadOS 27.2.1, always on Wi-Fi and charging
- Runs unattended for months (visits maybe every 6 months)
- Free: no Apple Developer Program, no App Store

## Approach
Web app on the Home Screen (Safari → Share → „Zum Home-Bildschirm"), served from
`my server`. No 7-day signing expiry, updates arrive remotely.

## UX
- The whole screen is one button: tap anywhere to start or stop.
- Not recording (also while starting): red screen, 👵, „Zum Aufnehmen hier tippen"
- Recording: whole screen green, gently pulsing, „Aufnahme läuft", timer, „Tippen zum Beenden"
- Saved: „Gespeichert ✓" for 3 seconds
- Spoken: „Aufnahme gestartet" (before recording starts) / „Aufnahme gespeichert"
- Blue „Anhören" button under the red area opens a list of her recordings
  (newest first, „21. Dezember 2025", time, length). Tap a row to play/stop;
  red „👵 Aufnehmen" bar goes back. Same page, so no new microphone prompt.
- No menus or delete button
- Screen stays on (Wake Lock), locked into the app with Guided Access

## Recording behaviour
- AAC `.m4a`, mono, about 30 MB/h, file name `YYYY-MM-DD_HH-MM.m4a`
- Splits into a new file every 60 min without a gap
- Saves and stops after about 10 min of silence (hard cap 3 h)
- Saves when interrupted (call, app closed)

## Storage
1. Saved on the iPad first (IndexedDB, kept as a backup)
2. Uploaded to the server automatically, retried until it succeeds
3. Server: a small upload receiver plus a password-protected download page

## Known limitation
Home Screen web apps ask for microphone permission again after each relaunch
(WebKit bug 327237). Mitigation: Guided Access keeps the app running; the app
shows a huge hint „Bitte auf Erlauben tippen" if the microphone is blocked.

## Fallback
Apple Voice Memos + iCloud, in case the web app fails.
