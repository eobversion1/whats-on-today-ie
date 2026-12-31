import {acceptableSnapshot} from "./logic.js?v=39711";

const CACHE = "wot-ie-public-v39711";
const SHELL = ["./", "./index.html", "./style.css?v=39711", "./app.js?v=39711", "./logic.js?v=39711", "./icon.svg", "./manifest.webmanifest",
  "./data/channels.json", "./data/public-defaults.json", "./data/editorial.json"];
self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL.map(url=>new Request(url,{cache:"reload"})))).then(() => self.skipWaiting()));
});
const scheduleURL=new URL("./data/schedule.json",self.registration.scope).href;
// Reuse validation only for cryptographically identical bytes, within this
// worker's lifetime. Never trust an ETag, timestamp, or cache name as proof.
const validatedDigests=new Map();
async function snapshotStamp(response) {
  if(!response?.ok || response.redirected) return 0;
  try {
    let data, digest;
    if(typeof crypto!=="undefined" && crypto.subtle && typeof TextDecoder!=="undefined" &&
        typeof response.arrayBuffer==="function") {
      const bytes=await response.clone().arrayBuffer();
      try {
        const hash=await crypto.subtle.digest("SHA-256",bytes);
        digest=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,"0")).join("");
      } catch { /* No digest support: perform full validation. */ }
      const known=validatedDigests.get(digest);
      if(known!==undefined && known<=Date.now()+300000) return known;
      data=JSON.parse(new TextDecoder().decode(bytes));
    } else data=await response.clone().json();
    if(!acceptableSnapshot(data,null,new Date())) return 0;
    const stamp=Date.parse(data.attemptedAt);
    if(digest) {
      validatedDigests.set(digest,stamp);
      if(validatedDigests.size>4) validatedDigests.delete(validatedDigests.keys().next().value);
    }
    return stamp;
  } catch { return 0; }
}
// Older compatible schedules can survive a quota-limited shell upgrade.
async function newestSchedule(cache) {
  let best=await cache.match(scheduleURL);
  const current=await snapshotStamp(best);
  let stamp=current;
  for(const key of await caches.keys()) {
    if(key===CACHE || !/^wot-ie-public-v\d+$/.test(key)) continue;
    const candidate=await (await caches.open(key)).match(scheduleURL);
    const time=await snapshotStamp(candidate);
    if(time>stamp) {best=candidate;stamp=time;}
  }
  return {response:stamp?best:undefined,stamp,current};
}
// Serialize writes across tabs so a delayed refresh cannot roll back the cache.
let pending=Promise.resolve();
function storeSchedule(cache,request,response) {
  const operation=pending.then(async()=>{
    // Read the cached snapshot and validate the incoming response concurrently,
    // while keeping the comparison and write serialized across tabs.
    const [{response:old,stamp:previous,current},stamp]=await Promise.all([
      newestSchedule(cache),snapshotStamp(response)
    ]);
    if(previous && stamp<=previous) {
      // Retry migration even when the network response is stale or invalid.
      if(current<previous)
        await cache.put(scheduleURL,old.clone()).catch(()=>{});
      return old;
    }
    if(stamp) await cache.put(request,response.clone()).catch(()=>{});
    return response;
  });
  pending=operation.catch(()=>{});
  return operation;
}
self.addEventListener("message", event=>{
  if(event.data?.type!=="initial-schedule" || !event.source?.url?.startsWith(self.registration.scope)) return;
  const body=event.data.bytes instanceof ArrayBuffer ? event.data.bytes : JSON.stringify(event.data.data);
  event.waitUntil(caches.open(CACHE).then(cache=>storeSchedule(cache,scheduleURL,
    new Response(body,{headers:{"Content-Type":"application/json"}}))).catch(()=>{}));
});
self.addEventListener("activate", event => {
  event.waitUntil((async()=>{
    const cache=await caches.open(CACHE);
    for(const key of await caches.keys()) {
      if(!/^wot-ie-public-v\d+$/.test(key) || key===CACHE) continue;
      const previous=await (await caches.open(key)).match(scheduleURL);
      if(previous) {
        await storeSchedule(cache,scheduleURL,previous);
        // Keep the older copy when quota pressure prevented migration.
        if(await snapshotStamp(previous)>await snapshotStamp(await cache.match(scheduleURL))) continue;
      }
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
    const immutable=["./app.js?v=39711","./logic.js?v=39711","./style.css?v=39711"]
      .some(path=>new URL(path,self.registration.scope).href===url.href);
    if(immutable){
      const hit=await cache.match(request);
      if(hit) return hit;
    }
    try {
      const response = await fetch(request,{cache:"no-cache"});
      if(url.href===scheduleURL) return await storeSchedule(cache,request,response);
      if(response.status>=500 || response.status===429) {
        const saved=await cache.match(request) || request.mode==="navigate" && await cache.match("./index.html");
        if(saved) return saved;
      }
      // Never replace a complete offline shell with individual files from an
      // interrupted rollout. Navigation URLs can contain local view parameters.
      if ((immutable || url.href===new URL("./tmdb-logo.png",self.registration.scope).href) &&
          response.ok && !response.redirected) await cache.put(request, response.clone()).catch(()=>{});
      return response;
    } catch (error) {
      const offline = (url.href===scheduleURL ? (await newestSchedule(cache)).response : await cache.match(request)) || request.mode === "navigate" && await cache.match("./index.html");
      if (offline) return offline;
      throw error;
    }
  })());
});
