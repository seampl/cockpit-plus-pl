'use strict';
const net = require('net');
const mgu = require('./kit/mgu');
const G = require('./kit/gauges');
const QR = require('./kit/qr');
const {AudioTest} = require('./audio');
const {names, ptt, wave, report} = require('./measure');

mgu.run({
    async start(ctx) {
        const {ui, log} = ctx;
        const park = require('./kit/parked').watch(ctx, log, {strict:true});
        const visible = () => ui.isVisible('VIEW') && (!ui.hasFocus || ui.hasFocus('VIEW'));
        const allowed = () => visible() && !park.moving() && park.speed() === 0;
        const audio = new AudioTest(ctx.signals, allowed, null, {log, tmp:'/dev/shm'});
        let profiles = [], key = null, sock = null, sample = null, expiry = null;
        let db = [], peaks = [], count = 0, down = null, state = 'Wybierz Wykryj, aby sprawdzić dostępne profile.', code = 'init';
        let capturing = false, chunks = [], size = 0, lastPress = 0;
        const set = (k, msg) => { code = k; state = msg; };
        function forget() {
            clearTimeout(expiry);
            if (sample) sample.fill(0);
            sample = null;
            chunks.forEach(b => b.fill(0));
            chunks = []; size = 0;
        }
        function close() {
            if (sock) sock.destroy();
            sock = null;
            capturing = false;
        }
        function cancel() {
            close(); forget(); audio.stop();
            set('stop', 'Przerwano. Próbka usunięta.');
        }
        function request(rec) {
            if (audio.busy || sock || !visible()) return;
            if (rec && !allowed()) return set('park','Wymagany postój i odczyt prędkości.');
            if (rec && !key) return set('select','Najpierw wybierz Wykryj.');
            forget(); peaks = []; db = [];
            if (!rec) { profiles = []; key = null; }
            capturing = rec;
            set(rec ? 'rec' : 'scan', rec ? 'Nagrywanie • mów przez 3 sekundy' : 'Sprawdzam SmartX…');
            let pending = '';
            const s = sock = net.createConnection('/run/seampl-mic/control');
            function fail(err) {
                if (sock !== s) return;
                close(); forget();
                set(err, 'Błąd usługi: ' + String(err).slice(0,35) + ' • sprawdź profil i instalację');
            }
            s.on('connect', () => {
                if (s !== sock) return;
                if (!visible() || (rec && !allowed())) return cancel();
                s.write((rec ? key : 'scan') + '\n');
            });
            s.setTimeout(6500, () => fail('timeout'));
            s.on('error', e => fail(e.code || 'socket'));
            s.on('close', () => fail('closed'));
            s.on('data', data => {
                if (sock !== s) return;
                if (!visible() || (rec && !allowed())) return cancel();
                try {
                    pending += data.toString('ascii');
                    let pos;
                    while (sock === s && (pos = pending.indexOf('\n')) >= 0) {
                        const m = JSON.parse(pending.slice(0,pos));
                        pending = pending.slice(pos+1);
                        if (m.error) return fail(m.error);
                        if (!rec) {
                            profiles = m.profiles.filter(k => k === '16');
                            key = profiles[0] || null;
                            close();
                            return set(key ? 'found' : 'none', key ? 'Profil 16. Wybierz Nagraj.' : 'Brak profilu 16.');
                        }
                        const channels = key[0] === '2' ? 2 : 1;
                        if (m.done) {
                            const pcm = Buffer.concat(chunks);
                            try { let peak = 0;
                                for (let i=0;i<pcm.length;i+=2) peak=Math.max(peak,Math.abs(pcm.readInt16LE(i)));
                                const gain = peak > 0 ? Math.max(1,Math.min(2,30000/peak)) : 1;
                                for (let i=0;i<pcm.length;i+=2) pcm.writeInt16LE(Math.round(pcm.readInt16LE(i)*gain),i);
                                sample = wave(pcm,channels); } finally { pcm.fill(0); }
                            chunks.forEach(b => b.fill(0)); chunks = [];
                            close();
                            const quiet = Math.max.apply(null,peaks) < -65;
                            set(quiet ? 'quiet' : 'ok',quiet ? 'Bardzo słaby sygnał. Sprawdź inny profil.' : 'Gotowe • odsłuch dostępny przez 60 s');
                            expiry = setTimeout(() => { forget(); set('expired','Próbka usunięta. Wyniki w kodzie QR.'); },60000);
                            return;
                        }
                        if (!Array.isArray(m.db) || m.db.length !== channels || !m.db.every(Number.isFinite)) return fail('levels');
                        const b = Buffer.from(m.pcm,'base64');
                        size += b.length;
                        if (size > channels*144000 || !b.length || b.length % (2*channels)) return fail('length');
                        chunks.push(b);
                        db = m.db;
                        peaks = db.map((v,i) => Math.max(peaks[i] === undefined ? -96 : peaks[i],v));
                    }
                    if (pending.length > 30000) fail('packet');
                } catch (e) { fail('packet'); }
            });
        }
        ui.onClick('BTN_SCAN', () => request(false));
        ui.onClick('BTN_NEXT', () => {
            if (sock || audio.busy || !profiles.length) return;
            forget(); db = []; peaks = [];
            key = profiles[(profiles.indexOf(key)+1)%profiles.length];
            set('selected', 'Profil wybrany. Nagraj 3 sekundy na postoju.');
        });
        ui.onClick('BTN_REC', () => { if (capturing) cancel(); else request(true); });
        ui.onClick('BTN_CLEAR', () => {
            cancel(); count = 0; peaks = []; db = []; lastPress = 0;
            set('clear','Próbka i wyniki usunięte.');
        });
        ui.onClick('BTN_PLAY', async () => {
            if (audio.busy || sock) return;
            if (!allowed()) return set('park','Odsłuch tylko na postoju.');
            if (audio.locked) { await audio.recover(); return set('route',audio.status); }
            if (!sample) return set('empty','Brak próbki. Wybierz Nagraj.');
            set('play','Odtwarzanie przez BMW Overlay…');
            try {
                await audio.run('Overlay','wav','Mic Explorer',{buffer:sample, label:'Mic 3 s',durationMs:3000});
                if (code === 'play') {
                    const err = audio.last && audio.last.error;
                    set(err || audio.locked ? 'audioErr' : 'played',err ? String(err).slice(0,58) : audio.locked ? 'Wybierz Odsłuch, aby zwolnić kanał.' : 'Odsłuch zakończony.');
                }
            } catch (e) { set('audioErr','Odsłuch niedostępny'); }
        });
        function hide(name,on) { if (name === 'VIEW' && !on && (sample || sock || audio.busy)) cancel(); }
        ui.onVisible(hide);
        if (ui.onFocus) ui.onFocus(hide);
        const guard = setInterval(() => { if ((capturing || sample || audio.busy) && !allowed()) cancel(); },150);
        if (ctx.app && ctx.app.on) ctx.app.on('shutdown', () => { clearInterval(guard); cancel(); });
        Promise.resolve().then(() => ctx.signals.watch('de.bmw.infotainment.controlelements.SteeringWheelPushButton','1',{
            statusPTTButton1: v => {
                const b = ptt(v);
                if (b === null) return;
                if (b && !down && visible()) { count++; lastPress = Date.now(); }
                down = b;
            }
        },log)).catch(e => log.warn('PTT '+e));
        ctx.loop('VIEW', 8, () => {
            const cv = ctx.canvas(1600,520).clear('#101721');
            const cyan = '#5de1d6', dim = '#a6b8cf', white = '#f2f7ff';
            const txt = (s,x,y,sz,c) => cv.text(String(s),x,y,sz,c || white,{literal:true,font:'bold'});
            txt('MIC EXPLORER   /   0.1.1',110,91,26,cyan);
            txt(allowed() ? 'POSTÓJ' : 'TEST ZABLOKOWANY',754,91,22,allowed()?cyan:'#ffba65');
            txt(key ? key+'    '+names[key]+'     •     24 kHz' : 'SmartX   /   mikrofony podsufitki',110,157,36);
            const peak = capturing ? db : peaks;
            ['A','B'].forEach((label,i) => {
                const y = 201+60*i, v = peak[i];
                txt(label,110,y+21,26,dim);
                cv.roundRect(165,y,620,20,10,'#29394c');
                if (v !== undefined) {
                    const w = Math.round(620*Math.max(0,Math.min(1,(v+72)/72)));
                    if (w>1) cv.roundRect(165,y,w,20,Math.min(10,w/2),v>-4?'#ffad6e':cyan);
                }
                txt(v === undefined ? '—' : v+' dBFS',810,y+21,25);
            });
            txt('PTT    '+(down===null?'brak danych':down?'wciśnięty':'zwolniony')+'     /     naciśnięcia: '+count,110,350,25,Date.now()-lastPress<1300?cyan:dim);
            txt(state,110,408,24,capturing?'#ff886f':white);
            txt('Profile: '+(profiles.join('   ') || '—')+'    •    '+(capturing?'RMS na żywo':'maks. RMS')+'    •    '+(sample?'próbka w pamięci':'bez próbki'),110,461,20,dim);
            QR.draw(cv,report(profiles,key,peaks,count,code),1160,83,8);
            txt('Raport bez nagrania',1160,449,23,dim);
            G.frame(cv,ctx.theme(),[],-1);
            return ui.image('VIEW_GFX',cv);
        });
    }
});
