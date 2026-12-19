// Offline support: always try the network first (so updates arrive), fall back to the cache.
const CACHE = 'erinnerungen';
const FILES = ['./', './manifest.json', './icon.png',
  './sounds/aufnahme_gestartet.m4a', './sounds/aufnahme_gespeichert.m4a',
  './sounds/zum_anhoeren_auf_eine_aufnahme_tippen.m4a'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)));
  self.skipWaiting();
});
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || e.request.headers.has('range') || url.origin !== location.origin || url.pathname.endsWith('version.txt')) return;
  e.respondWith((async () => {
    try {
      const timeout = new Promise((_, fail) => setTimeout(fail, 5000));
      const res = await Promise.race([fetch(url.href, { cache: 'no-cache' }), timeout]);
      if (res.ok) (await caches.open(CACHE)).put(url.pathname, res.clone());
      return res;
    } catch (err) {
      return (await caches.match(url.pathname)) || Response.error();
    }
  })());
});
