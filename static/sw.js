// Minimal service worker: makes the app installable and shows an offline message.
const CACHE = "smart-library-v1";
const OFFLINE_HTML =
  "<!doctype html><meta name='viewport' content='width=device-width,initial-scale=1'>" +
  "<body style='font-family:sans-serif;text-align:center;padding:3rem'>" +
  "<h2>You are offline</h2><p>Please connect to the internet and try again.</p></body>";

self.addEventListener("install", (event) => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// Network first (data always fresh); fall back to a simple offline page for navigation.
self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  event.respondWith(
    fetch(event.request).catch(() => {
      if (event.request.mode === "navigate") {
        return new Response(OFFLINE_HTML, { headers: { "Content-Type": "text/html" } });
      }
      return caches.match(event.request);
    })
  );
});
