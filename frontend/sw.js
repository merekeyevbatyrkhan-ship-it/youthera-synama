/* Оболочка обновляется целиком. Ответы с личными ссылками никогда не попадают в Cache Storage. */
var VERSION = "synama-v7-90a1b426e6";
var SHELL = ["./", "index.html", "app.js", "tokens.css", "styles.css", "manifest.json",
             "icon.svg", "icon-192.png", "icon-512.png", "oral.svg", "hands.svg", "tech.svg", "people.svg"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(cache => cache.addAll(
    SHELL.map(file => new Request(file, {cache:"reload"}))
  )).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys
    .filter(key => key.startsWith("synama-") && key !== VERSION)
    .map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
async function catalog(request) {
  const cache = await caches.open(VERSION);
  try {
    const res = await fetch(request);
    if (res.status === 404 || res.status === 410) await cache.delete(request);
    if (res.ok) {
      try { await cache.put(request,res.clone()); } catch (_) {}
    }
    return res;
  } catch (_) {
    const saved = await cache.match(request);
    const text = saved ? await saved.text() : '{"error":"network"}';
    return new Response(text, {status:saved ? 200 : 503,
      headers:{"Content-Type":"application/json", "X-Synama-Offline":"1"}});
  }
}
self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url), path = url.pathname;
  if (req.method !== "GET" || url.origin !== self.location.origin || path.startsWith("/api/contacts/")) return;
  if (path === "/api/meta" || path === "/api/probes" || path.startsWith("/api/probes/")) {
    e.respondWith(catalog(req));
  } else if (path === "/" || SHELL.includes(path.slice(1))) {
    e.respondWith(caches.open(VERSION).then(cache => cache.match(req,{ignoreSearch:true})).then(hit => hit || fetch(req)));
  }
});
