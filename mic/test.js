'use strict';
const assert=require('assert'), fs=require('fs'), EventEmitter=require('events');
const {wave,ptt,report}=require('./app/measure');
const QR=require(process.env.QR || '../vendor/ridetube/kit/runtime/qr');
assert(QR.encode(report(['26','21','16','11','VN'],'26',[-96,-96],999,'a'.repeat(30))).length<=33);
assert.strictEqual(ptt({ptt:'PTT_MINUS_TASTER_BERUEHRT'}),null);
assert.strictEqual(ptt({ptt:'PTT_MINUS_TASTER_GEDRUECKT'}),true);
assert.strictEqual(ptt('NICHT_GEDRUECKT'),false);
for (const n of [1,2]) {
    const wav=wave(Buffer.alloc(144000*n),n);
    assert.equal(wav.readUInt32LE(24),24000);
    assert.equal(wav.readUInt16LE(22),n);
    assert.equal(wav.readUInt32LE(40),144000*n);
}
assert.throws(()=>wave(Buffer.alloc(0),1));
const events={}, app=new EventEmitter();
let run, draw, sock, play, signal, moving=true, hidden;
const cv={clear(){return this;},text(){},roundRect(){},fillRect(){}};
const deps={'./kit/mgu':{run:o=>{run=o.start;}},'./kit/gauges':{frame(){}},'./kit/qr':QR,'./measure':require('./app/measure'),
    './audio':{AudioTest:class {stop(){} async run(a,b,c,s){play=s.buffer;}}},
    './kit/parked':{watch:()=>({moving:()=>moving,speed:()=>moving?30:0})},
    net:{createConnection(){sock=new EventEmitter();sock.setTimeout=()=>{};sock.write=x=>{sock.sent=x;};sock.destroy=()=>{sock.closed=true;};return sock;}}};
new Function('require',fs.readFileSync('app/main.js','utf8'))(k=>deps[k]);
const msg=m=>sock.emit('data',Buffer.from(JSON.stringify(m)+'\n'));
(async()=>{
    await run({app,ui:{onClick:(k,f)=>{events[k]=f;},onVisible:f=>{hidden=f;},image(){},isVisible:()=>true},
        signals:{watch:(a,b,c)=>{signal=c.statusPTTButton1;}},loop:(a,b,f)=>{draw=f;},canvas:()=>cv,theme:()=>({})});
    try{
        events.BTN_SCAN();sock.emit('connect');assert.equal(sock.sent,'scan\n');msg({profiles:['26','16','11']});
        const prev=sock;events.BTN_REC();assert.equal(sock,prev);
        moving=false;events.BTN_NEXT();events.BTN_REC();sock.emit('connect');assert.equal(sock.sent,'16\n');
        signal(1);signal(0);draw();
        for(let i=0;i<30;i++)msg({db:[-36],pcm:Buffer.alloc(4800,1).toString('base64')});
        msg({done:true});await events.BTN_PLAY();assert.equal(play.length,144044);assert.equal(play.readInt16LE(44),514);
        hidden('VIEW',false);assert(play.every(v=>v===0));
        events.BTN_REC();events.BTN_REC();assert(sock.closed);events.BTN_CLEAR();draw();
        console.log('UI, PTT, QR, WAV, stop and privacy checks passed');
    }finally{app.emit('shutdown');}
})().catch(e=>{console.error(e);process.exit(1);});
