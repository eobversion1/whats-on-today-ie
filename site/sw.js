const CACHE = "wot-ie-public-v80";
const SHELL = ["./", "./index.html", "./style.css?v=80", "./app.js?v=80", "./logic.js?v=80", "./icon.svg", "./manifest.webmanifest",
  "./data/channels.json", "./data/public-defaults.json", "./data/editorial.json"];
self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL.map(url=>new Request(url,{cache:"reload"})))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys
    .filter(key => key.startsWith("wot-ie-") && key !== CACHE).map(key => caches.delete(key))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET" || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    // Only the exact versioned code assets are immutable within this release.
    // Always revalidate schedule JSON, navigation and unversioned resources.
    const url=new URL(request.url);
    const immutable=["./app.js?v=80","./logic.js?v=80","./style.css?v=80"]
      .some(path=>new URL(path,self.registration.scope).href===url.href);
    if(immutable){
      const hit=await cache.match(request);
      if(hit) return hit;
    }
    try {
      const response = await fetch(request,{cache:"no-cache"});
      if (response.ok && !response.redirected) await cache.put(request, response.clone());
      return response;
    } catch (error) {
      const offline = await cache.match(request) || request.mode === "navigate" && await cache.match("./index.html");
      if (offline) return offline;
      throw error;
    }
  })());
});
