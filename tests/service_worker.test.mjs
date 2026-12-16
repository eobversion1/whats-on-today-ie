import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import vm from "node:vm";
import {acceptableSnapshot} from "../site/logic.js";

const script=await readFile(new URL("../site/sw.js",import.meta.url),"utf8");
const worker=script.replace(/^import .*?;\n/,"");
const sample={schemaVersion:1,market:"IE",timezone:"Europe/Dublin",attemptedAt:"2025-01-02T10:00:00Z",
  range:["2025-01-02","2025-01-02"],sources:[{id:"synthetic",status:"ok"}],
  listings:[{id:"a",source:"synthetic",title:"Example",date:"2025-01-02",start:"2025-01-02T12:00:00Z",
    verifiedAt:"2025-01-02T10:00:00Z",category:"TV",status:"confirmed"}]};

test("service worker caches exact release assets, revalidates schedules and navigation",async()=>{
  const source=await readFile(new URL("../site/sw.js",import.meta.url),"utf8");
  const release=source.match(/const CACHE = "wot-ie-public-v(\d+)"/)[1];
  const base="https://example.test/guide/";
  const listeners={}, requests=[], entries=new Map();
  const response={ok:true,redirected:false,clone(){return this;},async json(){
    return sample;
  }};
  const cache={match:async request=>entries.get(typeof request==="string"?new URL(request,base).href:request.url),
    put:async(request,value)=>entries.set(request.url,value)};
  let offline=false;
  const self={location:{origin:"https://example.test"},registration:{scope:base},addEventListener:(name,fn)=>listeners[name]=fn};
  vm.runInNewContext(worker,{acceptableSnapshot,self,URL,caches:{open:async()=>cache,keys:async()=>[]},fetch:async(req)=>{requests.push(req.url);if(offline)throw Error("offline");return response;}});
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
    assert.equal(sw.split(value).length-1,name==="logic.js"?3:2);
  }
  assert.ok(!sw.match(/\.\/data\/schedule\.json\?v=/));
});

test("schedule cache survives invalid, older and failed responses and storage quota errors",async()=>{
  const base="https://example.test/guide/", listeners={}, request={method:"GET",url:base+"data/schedule.json"};
  const self={location:{origin:"https://example.test"},registration:{scope:base},addEventListener:(name,fn)=>listeners[name]=fn};
  let saved, next, full=false;
  const cache={match:async()=>saved,put:async(_,v)=>{if(full) throw Error("quota");saved=v;}};
  vm.runInNewContext(worker,
    {acceptableSnapshot,self,URL,caches:{open:async()=>cache,keys:async()=>[]},fetch:async()=>next});
  const load=value=>{
    next=value;
    let result;listeners.fetch({request,respondWith:p=>result=p});return result;
  };
  const doc=sample;
  const response=changes=>new Response(JSON.stringify({...doc,...changes}));
  await load(response({}));
  for(const candidate of [new Response("bad json"),new Response("",{status:503}),response({market:"GB"}),
    response({listings:[]}),response({listings:[{}],attemptedAt:"2025-01-02T10:30:00Z"}),response({attemptedAt:"2025-01-02T09:00:00Z"}),response({quality:{status:"rejected"}})]) {
    assert.deepEqual(await (await load(candidate)).clone().json(),doc);
  }
  full=true;
  const newer=response({attemptedAt:"2025-01-02T11:00:00Z"});
  assert.equal(await load(newer),newer);
  assert.deepEqual(await saved.json(),doc);
});

test("stale worker migration retains newer data and preserves the old cache on quota failure",async()=>{
  for(const full of [false,true]) {
    const listeners={},scope="https://example.test/guide/",old="wot-ie-public-v70",other="another-app";
    const self={registration:{scope},clients:{claim:async()=>{}},addEventListener:(k,fn)=>listeners[k]=fn};
    const deleted=[];
    let saved;
    const cache={match:async()=>saved,put:async(_,v)=>{if(full)throw Error("quota");saved=v;}};
    const caches={open:async k=>k===old?{match:async()=>Response.json(sample)}:cache,
      keys:async()=>[old,other],delete:async k=>deleted.push(k)};
    vm.runInNewContext(worker,{acceptableSnapshot,self,caches,URL,Response});
    let done;
    listeners.activate({waitUntil:p=>done=p});
    await done;
    assert.deepEqual(deleted,full?[]:[old]);
    if(!full)assert.deepEqual(await saved.json(),sample);
  }
});

test("two tabs finishing refresh in reverse order preserve the newest valid cache",async()=>{
  const listeners={},scope="https://example.test/guide/",request={url:scope+"data/schedule.json",method:"GET"};
  const self={location:{origin:"https://example.test"},registration:{scope},addEventListener:(k,fn)=>listeners[k]=fn};
  let saved;
  const cache={match:async()=>saved,put:async(_,v)=>{saved=v;}};
  const replies=[];
  vm.runInNewContext(worker,{acceptableSnapshot,self,URL,caches:{open:async()=>cache,keys:async()=>[]},
    fetch:()=>new Promise(resolve=>replies.push(resolve))});
  const load=()=>new Promise(resolve=>listeners.fetch({request,respondWith:resolve}));
  const older=load(), newer=load();
  await new Promise(resolve=>setImmediate(resolve));
  const latest={...sample,attemptedAt:"2025-01-02T10:05:00Z"};
  replies[1](Response.json(latest));
  await newer;
  replies[0](Response.json(sample));
  assert.deepEqual(await (await older).clone().json(),latest);
  assert.deepEqual(await saved.json(),latest);
});

test("failed shell install never activates and transient errors serve the prior shell",async()=>{
  const listeners={},scope="https://example.test/guide/";
  let skipped=false;
  const self={location:{origin:"https://example.test"},registration:{scope},addEventListener:(k,fn)=>listeners[k]=fn,
    skipWaiting(){skipped=true;}};
  const cache={addAll:async()=>{throw Error("interrupted");},match:async k=>k==="./index.html"?"prior shell":undefined};
  vm.runInNewContext(worker,{acceptableSnapshot,self,URL,Request:class {},caches:{open:async()=>cache,keys:async()=>[]},
    fetch:async()=>new Response("unavailable",{status:503})});
  let install;
  listeners.install({waitUntil:p=>install=p});
  await assert.rejects(install,/interrupted/);
  assert.equal(skipped,false);
  const request={url:scope+"?view=films",method:"GET",mode:"navigate"};
  assert.equal(await new Promise(resolve=>listeners.fetch({request,respondWith:resolve})),"prior shell");
});

test("offline and stale network recover newest retained compatible schedule after quota-limited migration",async()=>{
  const scope="https://example.test/guide/", listeners={}, request={method:"GET",url:scope+"data/schedule.json"};
  const self={registration:{scope},location:{origin:"https://example.test"},addEventListener:(k,fn)=>listeners[k]=fn};
  const latest={...sample,attemptedAt:"2025-01-02T11:00:00Z"};
  let saved=Response.json(sample), full=true, offline=true;
  const cache={match:async()=>saved,put:async(_,v)=>{if(full)throw Error("quota");saved=v;}};
  const caches={keys:async()=>["wot-ie-public-v100","wot-ie-public-v98","wot-ie-public-v99","other"],
    open:async k=>k==="wot-ie-public-v100"?{match:async()=>Response.json(latest)}:
      k==="wot-ie-public-v98"?{match:async()=>Response.json(sample)}:
      k==="wot-ie-public-v99"?{match:async()=>Response.json({...latest,listings:[]})}:cache};
  vm.runInNewContext(worker,{acceptableSnapshot,self,caches,URL,Response,fetch:async()=>{
    if(offline)throw Error("offline");return Response.json(sample);
  }});
  const load=()=>new Promise(resolve=>listeners.fetch({request,respondWith:resolve}));
  assert.deepEqual(await (await load()).json(),latest);
  saved=Response.json({...sample,listings:[]});
  assert.deepEqual(await (await load()).json(),latest);
  offline=false;
  assert.deepEqual(await (await load()).json(),latest);
  full=false;
  assert.deepEqual(await (await load()).json(),latest);
  assert.deepEqual(await saved.json(),latest);
});


test("V357 startup requests overlap reader loading and are single use",async()=>{
  const html=await readFile(new URL("../site/index.html",import.meta.url),"utf8");
  const app=await readFile(new URL("../site/app.js",import.meta.url),"utf8");
  const block=html.match(/<script id="guide-bootstrap">([\s\S]*?)<\/script>/)[1];
  const functionText=app.match(/async function fetchJSON\(name\) \{[\s\S]*?\n\}/)[0];
  const calls=[];
  const context=vm.createContext({portableData:null,fetch:async(url,options)=>{
    calls.push([url,options.cache]);return {ok:true,redirected:false,json:async()=>url};
  }});
  vm.runInContext(block,context);
  assert.equal(calls.length,4);
  vm.runInContext(functionText,context);
  for(const name of ["profile","schedule","channels","editorial"])
    assert.equal(await context.fetchJSON(name),`./data/${name==="profile"?"public-defaults":name}.json`);
  assert.equal(calls.length,4);
  assert.equal(context.__guideInitialRequests,undefined);
  await context.fetchJSON("schedule");assert.equal(calls.length,5);
  assert.ok(calls.every(([,cache])=>cache==="no-cache"));
  const builder=await readFile(new URL("../scripts/github_edition.mjs",import.meta.url),"utf8");
  assert.ok(builder.includes("guide-bootstrap"));
});


test("digest memo only skips validation for identical previously accepted bytes, with clock guard",async()=>{
  const {webcrypto}=await import("node:crypto");
  const listeners={},scope="https://example.test/guide/";
  let validations=0,clock=Date.parse("2025-01-02T12:00:00Z");
  class TestDate extends Date {
    constructor(...args){super(...(args.length?args:[clock]));}
    static now(){return clock;}
  }
  const sandbox=vm.createContext({
    acceptableSnapshot:(...args)=>{validations++;return acceptableSnapshot(...args);},
    self:{registration:{scope},addEventListener:()=>{}},
    URL,Response,crypto:webcrypto,TextDecoder,Date:TestDate
  });
  vm.runInContext(worker,sandbox);
  const stamp=async data=>{
    sandbox.input=Response.json(data);
    return vm.runInContext("snapshotStamp(input)",sandbox);
  };
  assert.equal(await stamp(sample),Date.parse(sample.attemptedAt));
  assert.equal(await stamp(sample),Date.parse(sample.attemptedAt));
  assert.equal(validations,1);
  assert.equal(await stamp({...sample,listings:[]}),0);
  assert.equal(validations,2);
  clock=Date.parse("2025-01-02T09:00:00Z");
  assert.equal(await stamp(sample),0);
  assert.equal(validations,3);
  clock=Date.parse("2025-01-02T12:00:00Z");
  assert.equal(await stamp(sample),Date.parse(sample.attemptedAt));
  assert.equal(validations,3);
});


test("first-visit seed preserves exact network bytes and rejects invalid seed data",async()=>{
  const {webcrypto}=await import("node:crypto");
  const scope="https://example.test/guide/", listeners={};
  let saved;
  const cache={match:async()=>saved,put:async(_,v)=>{saved=v;}};
  vm.runInNewContext(worker,{
    acceptableSnapshot,self:{registration:{scope},addEventListener:(k,fn)=>listeners[k]=fn},
    URL,Response,ArrayBuffer,crypto:webcrypto,TextDecoder,
    caches:{open:async()=>cache,keys:async()=>[]}
  });
  const seed=async value=>{
    let done;
    const bytes=await new Response(value).arrayBuffer();
    listeners.message({data:{type:"initial-schedule",bytes},source:{url:scope},waitUntil:p=>done=p});
    await done;
  };
  const raw=JSON.stringify(sample,null,2);
  await seed(raw);
  assert.equal(await saved.clone().text(),raw);
  await seed(JSON.stringify({...sample,attemptedAt:"2025-01-02T11:00:00Z",listings:[]}));
  assert.equal(await saved.clone().text(),raw);
});
