import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import vm from "node:vm";

test("service worker caches exact release assets, revalidates schedules and navigation",async()=>{
  const source=await readFile(new URL("../site/sw.js",import.meta.url),"utf8");
  const release=source.match(/const CACHE = "wot-ie-public-v(\d+)"/)[1];
  const base="https://example.test/guide/";
  const listeners={}, requests=[], entries=new Map();
  const response={ok:true,redirected:false,clone(){return this;}};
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
