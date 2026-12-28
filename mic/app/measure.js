'use strict';
const names = { '26': '2 MIC / 6 REF', '21': '2 MIC / 1 REF', '16': '1 MIC / 6 REF', '11': '1 MIC / 1 REF', VN: 'Voice Notes • mono' };

function ptt(v) {
    if (v && typeof v === 'object') v = v[Object.keys(v)[0]];
    const s = String(v).toUpperCase();
    if (/NICHT|RELEASE|LOSGELASSEN|IDLE|INACTIVE|NOT_PRESSED/.test(s) || s === '0' || v === false) return false;
    if (/BERUEHRT|INVALID|UNGUELTIG|UNBEFUELLT/.test(s)) return null;
    return s === '1' || v === true || /GEDRUECKT|BETAETIGT|PRESSED/.test(s) ? true : null;
}

function wave(data, channels) {
    if (![1,2].includes(channels) || data.length !== 144000 * channels) throw Error('length');
    const head = Buffer.alloc(44);
    head.write('RIFF', 0);
    head.writeUInt32LE(36 + data.length, 4);
    head.write('WAVEfmt ', 8);
    head.writeUInt32LE(16, 16);
    head.writeUInt16LE(1, 20);
    head.writeUInt16LE(channels, 22);
    head.writeUInt32LE(24000, 24);
    head.writeUInt32LE(48000 * channels, 28);
    head.writeUInt16LE(2 * channels, 32);
    head.writeUInt16LE(16, 34);
    head.write('data', 36);
    head.writeUInt32LE(data.length, 40);
    return Buffer.concat([head, data]);
}

function report(profiles, key, peaks, presses, code) {
    return ['ME01',profiles.join('') || '-',key || '-',peaks.join('/') || '-', 'PTT'+Math.min(999,presses),
        String(code).replace(/[^a-zA-Z0-9_-]/g,'').slice(0,18)].join(' ');
}
module.exports = {names, ptt, wave, report};
