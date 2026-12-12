const CACHE = "wot-ie-public-v85";
const SHELL = ["./", "./index.html", "./style.css?v=85", "./app.js?v=85", "./logic.js?v=85", "./icon.svg", "./manifest.webmanifest",
  "./data/channels.json", "./data/public-defaults.json", "./data/editorial.json"];
self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL.map(url=>new Request(url,{cache:"reload"})))).then(() => self.skipWaiting()));
});
const scheduleURL=new URL("./data/schedule.json",self.registration.scope).href;
async function snapshotStamp(response) {
  if(!response?.ok || response.redirected) return 0;
  try {
    const data=await response.clone().json(), stamp=Date.parse(data.attemptedAt);
    return data.schemaVersion===1 && data.market==="IE" && data.timezone==="Europe/Dublin" &&
      Array.isArray(data.listings) && data.listings.length && Array.isArray(data.sources) &&
      data.quality?.status!=="rejected" && stamp<=Date.now()+300000 ? stamp : 0;
  } catch { return 0; }
}
// Serialize writes across tabs so a delayed refresh cannot roll back the cache.
let pending=Promise.resolve();
function storeSchedule(cache,request,response) {
  const operation=pending.then(async()=>{
    const old=await cache.match(request);
    const stamp=await snapshotStamp(response), previous=await snapshotStamp(old);
    if(previous && stamp<=previous) return old;
    if(stamp) await cache.put(request,response.clone()).catch(()=>{});
    return response;
  });
  pending=operation.catch(()=>{});
  return operation;
}
self.addEventListener("activate", event => {
  event.waitUntil((async()=>{
    const cache=await caches.open(CACHE);
    for(const key of await caches.keys()) {
      if(!key.startsWith("wot-ie-") || key===CACHE) continue;
      const previous=await (await caches.open(key)).match(scheduleURL);
      if(previous) await storeSchedule(cache,scheduleURL,previous);
      await caches.delete(key);
    }
    await self.clients.claim();
  })());
});
self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET" || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE).catch(()=>null);
    if(!cache) return fetch(request,{cache:"no-cache"});
    // Only the exact versioned code assets are immutable within this release.
    // Always revalidate schedule JSON, navigation and unversioned resources.
    const url=new URL(request.url);
    const immutable=["./app.js?v=85","./logic.js?v=85","./style.css?v=85"]
      .some(path=>new URL(path,self.registration.scope).href===url.href);
    if(immutable){
      const hit=await cache.match(request);
      if(hit) return hit;
    }
    try {
      const response = await fetch(request,{cache:"no-cache"});
      if(url.href===scheduleURL) return await storeSchedule(cache,request,response);
      if (response.ok && !response.redirected) await cache.put(request, response.clone()).catch(()=>{});
      return response;
    } catch (error) {
      const offline = await cache.match(request) || request.mode === "navigate" && await cache.match("./index.html");
      if (offline) return offline;
      throw error;
    }
  })());
});
