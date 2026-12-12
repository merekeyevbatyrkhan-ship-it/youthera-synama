/* Service worker: оболочка приложения работает без интернета,
 * последние ответы API (пробы, статус заявки) доступны офлайн.
 * При изменении файлов фронтенда увеличьте VERSION. */
var VERSION = "synama-v4";
var SHELL = ["./", "index.html", "app.js", "styles.css", "manifest.json", "icon.svg", "icon-192.png", "icon-512.png"];

self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(VERSION).then(function (c) { return c.addAll(SHELL); }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== VERSION; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener("fetch", function (e) {
  var req = e.request;
  var url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  // Страницы взрослых, анкета партнёра и админка — только из сети (не кэшируем приватные данные).
  var p = url.pathname;
  if (p.indexOf("/a/") === 0 || p.indexOf("/admin") === 0 || p.indexOf("/api/admin") === 0 || p.indexOf("/partner") === 0 ||
      p.indexOf("/v/") === 0 || p.indexOf("/poster") === 0 || p.indexOf("/docs") === 0) return;

  if (url.pathname.indexOf("/api/") === 0) {
    // Сначала сеть (свежий статус), при обрыве — последняя сохранённая версия.
    e.respondWith(fetch(req).then(function (res) {
      if (res.ok) { var copy = res.clone(); caches.open(VERSION).then(function (c) { c.put(req, copy); }); }
      return res;
    }).catch(function () {
      return caches.match(req).then(function (hit) {
        if (!hit) return new Response(JSON.stringify({ error: "network" }), { status: 503, headers: { "Content-Type": "application/json" } });
        // Помечаем, что ответ из кэша, — приложение покажет «нет интернета».
        var headers = new Headers(hit.headers);
        headers.set("X-Synama-Offline", "1");
        return hit.blob().then(function (body) { return new Response(body, { status: hit.status, headers: headers }); });
      });
    }));
    return;
  }

  // Оболочка: из кэша мгновенно, в фоне обновляем.
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(function (hit) {
    var net = fetch(req).then(function (res) {
      if (res.ok) { var copy = res.clone(); caches.open(VERSION).then(function (c) { c.put(req, copy); }); }
      return res;
    }).catch(function () { return hit || caches.match("index.html"); });
    return hit || net;
  }));
});
