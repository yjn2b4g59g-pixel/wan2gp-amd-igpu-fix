/* Offline-Cache: nach dem ersten Laden funktioniert die App auch ohne Internet. */
const V = 'fb-v1';
const FILES = ['./', 'index.html', 'style.css', 'app.js', 'forms-data.js', 'vendor/pdf-lib.min.js', 'manifest.json', 'icon.svg', 'icon-180.png', 'icon-192.png', 'icon-512.png',
  'pdfs/lec5.pdf', 'pdfs/pcl5.pdf', 'pdfs/ctq.pdf', 'pdfs/bdi2.pdf', 'pdfs/angst.pdf', 'pdfs/bai.pdf', 'pdfs/pssi.pdf', 'pdfs/health49.pdf'];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(V).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).then((r) => { const c = r.clone(); caches.open(V).then((ca) => ca.put(e.request, c)); return r; }).catch(() => caches.match(e.request)));
});
