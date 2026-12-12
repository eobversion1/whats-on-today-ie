import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import vm from "node:vm";

test("service worker caches exact release assets, revalidates schedules and navigation",async()=>{
  const source=await readFile(new URL("../site/sw.js",import.meta.url),"utf8");
  const release=source.match(/const CACHE = "wot-ie-public-v(\d+)"/)[1];
  const base="https://example.test/guide/";
  const listeners={}, requests=[], entries=new Map();
  const response={ok:true,redirected:false,clone(){return this;},async json(){
    return {schemaVersion:1,market:"IE",timezone:"Europe/Dublin",attemptedAt:"2026-01-01T10:00:00Z",listings:[{}],sources:[]};
  }};
  const cache={match:async request=>entries.get(typeof request==="string"?new URL(request,base).href:request.url),
    put:async(request,value)=>entries.set(request.url,value)};
  let offline=false;
  const self={location:{origin:"https://example.test"},registration:{scope:base},addEventListener:(name,fn)=>listeners[name]=fn};
  vm.runInNewContext(source,{self,URL,caches:{open:async()=>cache},fetch:async(req)=>{requests.push(req.url);if(offline)throw Error("offline");return response;}});
  function load(path,mode="cors"){
    const request={url:new URL(path,base).href,method:"GET",mode};
    let result;listeners.fetch({request,respondWith:p=>result=p});return result;
  }
  for(const path of ["app.js","logic.js","style.css"]){
    const url=path+"?v="+release;
    await load(url);const n=requests.length;await load(url);assert.equal(requests.length,n);
  }
  for(const path of ["data/schedule.json","?v="+release,"style.css?v=old","data/editorial.json"]){
    const n=requests.length;await load(path);await load(path);assert.equal(requests.length,n+2);
  }
  offline=true;assert.equal(await load("data/schedule.json"),response);
});

// Prevent mixed frontend release versions from surviving a cache-busted deploy.
test("HTML, JS imports, precache and immutable routes use one release version",async()=>{
  const read=name=>readFile(new URL("../site/"+name,import.meta.url),"utf8");
  const [html,app,sw]=await Promise.all(["index.html","app.js","sw.js"].map(read));
  const version=sw.match(/const CACHE = "wot-ie-public-v(\d+)"/)?.[1];
  assert.ok(version);
  for(const name of ["app.js","style.css"])assert.ok(html.includes("./"+name+"?v="+version));
  assert.ok(app.includes('from "./logic.js?v='+version+'"'));
  for(const name of ["app.js","logic.js","style.css"]){
    const value="./"+name+"?v="+version;
    assert.equal(sw.split(value).length-1,2);
  }
  assert.ok(!sw.match(/\.\/data\/schedule\.json\?v=/));
});

test("schedule cache survives invalid, older and failed responses and storage quota errors",async()=>{
  const base="https://example.test/guide/", listeners={}, request={method:"GET",url:base+"data/schedule.json"};
  const self={location:{origin:"https://example.test"},registration:{scope:base},addEventListener:(name,fn)=>listeners[name]=fn};
  let saved, next, full=false;
  const cache={match:async()=>saved,put:async(_,v)=>{if(full) throw Error("quota");saved=v;}};
  vm.runInNewContext(await readFile(new URL("../site/sw.js",import.meta.url),"utf8"),
    {self,URL,caches:{open:async()=>cache},fetch:async()=>next});
  const load=value=>{
    next=value;
    let result;listeners.fetch({request,respondWith:p=>result=p});return result;
  };
  const doc={schemaVersion:1,market:"IE",timezone:"Europe/Dublin",listings:[{id:"a"}],sources:[],attemptedAt:"2025-01-02T10:00:00Z"};
  const response=changes=>new Response(JSON.stringify({...doc,...changes}));
  await load(response({}));
  for(const candidate of [new Response("bad json"),new Response("",{status:503}),response({market:"GB"}),
    response({listings:[]}),response({attemptedAt:"2025-01-02T09:00:00Z"}),response({quality:{status:"rejected"}})]) {
    assert.deepEqual(await (await load(candidate)).clone().json(),doc);
  }
  full=true;
  const newer=response({attemptedAt:"2025-01-02T11:00:00Z"});
  assert.equal(await load(newer),newer);
  assert.deepEqual(await saved.json(),doc);
});
