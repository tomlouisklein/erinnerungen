<p align="center">
  <img src="icon.png" alt="Erinnerungen icon" width="160">
</p>

<h1 align="center">Erinnerungen</h1>

This is a small project I made for my grandma. During my last visit, she mentioned she would like to note down her memories, but the pen feels too heavy in her weary hands. What if we could find a way to record it? The idea is to equip her with a one-button voice recording tool, so she can record her stories whenever she wants. I made this simple web app that she can use via her iPad. It is optimized for simplicity, since she has very bad eyesight.

## Screenshots

<p align="center">
  <img src="screenshots/start.png" alt="Start screen" width="200">
  <img src="screenshots/aufnahme.png" alt="Recording screen" width="200">
  <img src="screenshots/anhoeren.png" alt="Playback list" width="200">
  <img src="screenshots/gespeichert.png" alt="Saved screen" width="200">
</p>

## What it does

- Single-file web app (`index.html`) with offline caching (`sw.js`), installed on the iPad via Safari's "Add to Home Screen".
- Full-screen tap to start and stop recording, with high-contrast colors (red when idle, green while recording) and large text.
- Spoken prompts use self-recorded voice clips (`sounds/`) instead of text-to-speech.
- Audio chunks are written to IndexedDB every 5 seconds so recordings aren't lost if the app closes. Long sessions split into a new file every hour and stop automatically after 10 minutes of silence (or 3 hours max).
- Playback screen (`Anhören`) where she can listen to her recordings.
- Hidden menu (tap the top-left corner 5 times on the start screen) with all local files, a share button for exporting, sync status, and a debug log.
- Optional server sync (`server/`): uploads finished recordings to a small Python server behind nginx, with a password-protected admin page to listen, download, rename (titles sync back to the iPad), or delete recordings (moved to a `trash/` folder on the server).

## Setup

You are welcome to use this for your loved ones. This is how I set it up.

1. Host the static files (`index.html`, `manifest.json`, `sw.js`, `icon.png`, `version.txt`, `sounds/`) on a web server over HTTPS in an `erinnerungen/` folder.
2. Open the page in Safari on the iPad and tap **Share → Add to Home Screen**.
3. Open it from the home screen and allow microphone access. (iPadOS may ask again after a reboot or page reload.)
4. Optionally turn on **Guided Access** in iPadOS settings to keep the iPad locked to this app.

The UI and audio prompts are in German. To adapt it:

- Replace the voice clips in `sounds/` with your own recordings.
- Edit the screen texts in `SCREENS` (and the remaining German labels) in `index.html`.
- Change colors in the `<style>` block at the top of `index.html`.

### Optional: server sync

By default, recordings stay only on the iPad. If you want automatic uploads and a web admin page, `server/` includes a small Python 3 service (standard library only) for Linux with nginx and systemd:

1. Place the web app files in `/var/www/<your-site>/erinnerungen/`.
2. From `server/`, run:
   ```sh
   sudo sh install.sh /etc/nginx/sites-available/<your-site>
   ```
   This installs the systemd service, generates an upload key (stored in `/etc/erinnerungen/env` and written to `config.js` on the server), adds the nginx proxy rules, and prints a one-time admin password for basic auth (username `tom` — change it in `server/install.sh` or `/etc/erinnerungen/htpasswd` to whatever you like).
3. Open `https://<your-site>/erinnerungen/admin/` to listen to, download, rename, or delete recordings.
