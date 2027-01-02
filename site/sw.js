/*
 * Eesti veebiarhiveerija – teenustöötaja (PWA / offline vaade).
 *
 * Strateegia:
 *   - leht ise (navigatsioon) ja andmed (data/…) → network-first: kui nett on,
 *     saab kasutaja alati värskeima seisu; kui netti pole, tuleb viimane
 *     vahemällu jäänud koopia;
 *   - ikoonid jm staatiline → cache-first.
 * Väliseid domeene (raw.githubusercontent.com, web.archive.org) see ei puutu.
 */
var CACHE = "veebiarhiiv-v2";   // v2: ainult edukad vastused vahemällu (vt allpool)
var SHELL = ["./", "./index.html", "./icon.svg", "./manifest.webmanifest"];

self.addEventListener("install", function (e) {
  e.waitUntil(
    caches.open(CACHE).then(function (c) { return c.addAll(SHELL); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener("activate", function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) { return k !== CACHE; })
        .map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("fetch", function (event) {
  var req = event.request;
  if (req.method !== "GET") return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  var isData = url.pathname.indexOf("/data/") !== -1;
  if (isData || req.mode === "navigate") {
    event.respondWith(
      fetch(req).then(function (res) {
        // NB! Ainult edukad vastused vahemällu: varem pandi ka 404/500 kirja
        // andmefaili võtme alla ja järgmine offline-kasutus sai katkise JSON-i.
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); });
        }
        return res;
      }).catch(function () {
        return caches.match(req).then(function (hit) {
          if (hit) return hit;
          // Andmefaili jaoks EI tohi tagastada index.html-i (HTML-i parsib
          // JSON.parse katki) – anna aus 503, et leht näitaks viga.
          if (isData) return new Response("{}", { status: 503, headers: { "Content-Type": "application/json" } });
          return caches.match("./index.html");
        });
      })
    );
    return;
  }

  event.respondWith(
    caches.match(req).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); });
        return res;
      });
    })
  );
});
