'use strict';
const assert = require('assert');
const fs = require('fs');
const search = require('./apps/jap_ridetube/search');
const values = {recent:[]}, actions = [];
const opts = {settings:{get:k=>values[k],set:(k,v)=>{values[k]=v;}}, model:{can:()=>true,results:[]},
    glyphs:()=>({}),moving:()=>true,lang:()=> 'pl',t:k=>k,message:k=>k,changed:()=>{},flash:t=>actions.push(t),
    remote:v=>actions.push(v),run:q=>actions.push(q)};
let p = search(opts);
const rows = ()=>p.sections(x=>x);
const hit = id=>rows().reduce((a,r)=>a.concat(r.items),[]).find(x=>x.id==='::'+id).act();
hit('voice'); hit('phone');
assert.deepStrictEqual(actions,[true,false]);
p.add('Łódź');p.add('łódź');assert.equal(p.list().length,1);
hit('pin');hit('clear');p=search(opts);hit('fav0');
assert.equal(actions.pop(),'łódź');assert.equal(p.list().length,0);
opts.model.q='Łódź';hit('pin');assert.equal(values.searchFavorites.length,0);
for(let i=0;i<11;i++){opts.model.q='rock '+i;hit('pin');}
assert.equal(values.searchFavorites.length,10);
assert.equal(values.searchFavorites[0],'rock 9');
opts.model.can=()=>false;
assert.equal(rows()[0].items.length,2);
opts.model.results=[{id:'abcdefghijk'}];
assert(rows().pop().grid);
const code=fs.readFileSync('RideTube.js','utf8');
const execute=new (Object.getPrototypeOf(async function(){}).constructor)('args','Script','Keychain','Request',code);
let output, status=200, last, saved;
const call=async input=>{
 await execute({shortcutParameter:input},{setShortcutOutput:x=>{output=x;},complete(){}},
 {contains:()=>!!saved,set:(k,v)=>{saved=v;},get:()=>saved,remove:()=>{saved=null;}},
 class {constructor(url){last=this;this.url=url;this.response={statusCode:status};}async loadJSON(){return {ok:true,did:'search'};}});
};
(async()=>{
 const token='a'.repeat(32);
 await call('http://8.8.8.8:8471/#'+token);assert(!last);
 await call('http://192.168.1.1:8471/#'+token);assert(saved);assert(last.url.endsWith('/status'));
 await call('Łódź');assert.equal(last.method,'POST');assert.equal(last.headers.Authorization,'Bearer '+token);
 assert.deepStrictEqual(JSON.parse(last.body),{text:'Łódź'});assert(output.includes('Wysłano'));
 status=401;await call('metal');assert(!saved);
 console.log('Search and voice checks passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
