<p align="center">
  <img src="icon.png" alt="Grandma icon" width="160">
</p>

<h1 align="center">Erinnerungen</h1>

<p align="center"><em>A one-button voice recorder, so grandma can tell her stories.</em></p>

---

## Why

I made this small project for my grandma. On my last visit she said she would
like to write down her memories, but the pen feels too heavy in her tired hands.

So maybe she doesn't have to write them. Maybe she can just tell them.

This is a very simple voice recorder for her iPad. She can tell a story whenever
she wants. Her eyesight is very poor, so the whole design is about being simple:
one huge button, big letters, strong colors and nothing else.

## Give one to someone you love

Our grandparents carry stories that are written down nowhere: how they met,
the war years, the village they grew up in, the recipe nobody else knows. Once
they are gone, the stories are gone too.

Many older people would like to share them, but writing is hard, apps are
confusing and small screens are hard to read. A tool that asks for only one tap
takes all of that away.

If you have a grandparent, a parent or an older neighbour, think about giving
them something like this. It does not have to be this app. An old phone with a
voice recorder on the home screen works as well. Set it up for them, show them
the one button, and let them talk. You will be very glad to have their voices
later.

## How it works

- **The whole screen is one button.** Red screen with 👵 and
  „Zum Aufnehmen hier tippen". Tap anywhere to start, tap again to stop.
- **While recording** the screen turns green, pulses gently and shows a timer.
- **Spoken feedback:** „Aufnahme gestartet" / „Aufnahme gespeichert".
- **Listening back:** a big blue „Anhören" button opens her recordings, newest
  first, with a written date („21. Dezember 2025"). Tap a row to play.
- **Nothing to break:** no menus, no delete button. The screen stays on, and
  Guided Access keeps the iPad locked into the app.

## Under the hood

- Plain web app (HTML + service worker) added to the iPad Home Screen via
  Safari → Share → „Zum Home-Bildschirm". No App Store, no developer account,
  no 7-day signing expiry, and updates arrive remotely.
- Built to run unattended for months on an iPad that is always on Wi-Fi and charging.
- Recordings: AAC `.m4a`, mono, about 30 MB per hour, named `YYYY-MM-DD_HH-MM.m4a`.
  A new file starts every 60 minutes without a gap. Recording stops by itself
  after about 10 minutes of silence (hard cap 3 h) and is saved when interrupted.
- Storage: saved on the iPad first (IndexedDB, kept as a backup), then uploaded
  to a small private server (`server/`), retrying until it succeeds.
- Admin page (password-protected) for the family: listen, download, give a
  recording a name, or delete it. Names show up in her Anhören list; deleted
  recordings move to the server's trash and leave the iPad on the next sync.
- The upload key lives only on the server (`config.js`, not in this repo).

**Known limitation:** Home Screen web apps ask for microphone permission again
after each relaunch (WebKit bug 327237). Guided Access keeps the app running,
and if the microphone is blocked the app shows a huge hint „Bitte auf Erlauben tippen".

**Fallback:** Apple Voice Memos + iCloud, in case the web app fails.

## Credits

App icon: „Old woman" from [Microsoft Fluent Emoji](https://github.com/microsoft/fluentui-emoji),
MIT License (see `LICENSE-fluent-emoji.txt`).
