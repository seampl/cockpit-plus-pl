'use strict';

const fs = require('fs');

const MAX = 10;

module.exports = function searchPage(o) {
    const { settings, model, t } = o;
    const clean = (a) => (Array.isArray(a) ? a.filter((s) => typeof s === 'string' && s.trim()).slice(0, MAX) : null);
    // first run with this version: the list 0.4 kept in recent.json (data dir), once
    let list = clean(settings.get('recent'));
    if (!list) {
        try { list = clean(JSON.parse(fs.readFileSync(o.legacy, 'utf8'))); } catch (e) { list = null; }
        list = list || [];
        if (list.length) settings.set('recent', list);
        try { fs.unlinkSync(o.legacy); } catch (e) { /* none */ }   // (no old searches left behind a Clear)
    }
    const save = () => settings.set('recent', list.slice());
    function add(q) {
        list = [q].concat(list.filter((s) => s.toLowerCase() !== q.toLowerCase())).slice(0, MAX);
        save();
    }
    function clear() { list = []; save(); }

    // a magnifier, big enough for a tile's picture
    const LENS = (cv, cx, cy, c) => { cv.arc(cx - 10, cy - 10, 26, 34, 0, 360, c); cv.line(cx + 12, cy + 12, cx + 36, cy + 36, 9, c); };
    const label = (pl, en) => o.lang && o.lang() === 'pl' ? pl : en;
    const favKey = 'searchFavorites';
    let fav = clean(settings.get(favKey)) || [];
    const same = (a, b) => a.toLowerCase() === b.toLowerCase();
    const mic = (cv, x, y, c) => {
        cv.roundRect(x - 12, y - 38, 24, 48, 12, c);
        cv.polyline([[x - 24, y - 10], [x - 24, y + 4], [x - 16, y + 16], [x, y + 21], [x + 16, y + 16], [x + 24, y + 4], [x + 24, y - 10]], 5, c);
        cv.line(x, y + 21, x, y + 36, 5, c);
        cv.line(x - 14, y + 36, x + 14, y + 36, 5, c);
    };
    const phone = (cv, x, y, c) => {
        cv.strokeRoundRect(x - 23, y - 39, 46, 78, 9, 5, c);
        cv.line(x - 8, y + 29, x + 8, y + 29, 4, c);
    };
    const star = (cv, x, y, c) => {
        const points = [];
        for (let i = 0; i <= 10; i++) {
            const a = i * Math.PI / 5, r = i % 2 ? 18 : 40;
            points.push([x + Math.sin(a) * r, y - Math.cos(a) * r]);
        }
        cv.polyline(points, 5, c);
    };
    function sections(shown) {
        const moving = o.moving(), g = o.glyphs();
        const type = { id: '::type', title: t('Type a search'), sub: moving ? t('Typing works only while parked') : t('Opens the keyboard'), glyph: g.KEYS,
            act: o.type };                                    // (type: parked only, else the note why)
        const recents = list.map((q, i) => ({ id: '::recent' + i, title: q, glyph: LENS, act: () => o.run(q) }));
        const clr = list.length ? [{ id: '::clear', title: t('Clear recent searches'), glyph: g.X, act: () => { clear(); o.changed(); } }] : [];
        const menu = { id: '::menu', title: t('Menu'), sub: t('Account, settings, logs'), glyph: g.ALL, act: o.menu };
        const actions = [type];
        if (model.can && model.can('remote') && o.remote) {
            actions.push({ id: '::voice', title: label('Szukaj głosowo', 'Voice search'), sub: label('Siri lub dyktowanie w telefonie', 'Siri or phone dictation'), glyph: mic, act: () => o.remote(true) });
            actions.push({ id: '::phone', title: label('Pilot pasażera', 'Passenger remote'), sub: label('Połącz przez QR', 'Pair via QR'), glyph: phone, act: () => o.remote(false) });
        }
        actions.push(menu);
        const out = [{ title: t('Search'), items: actions, chan: true }];
        const items = fav.map((q, i) => ({ id: '::fav' + i, title: q, glyph: star, act: () => o.run(q) }));
        const current = model.q || list[0];
        if (current) {
            const saved = fav.some((q) => same(q, current));
            items.unshift({ id: '::pin', title: saved ? label('Usuń z ulubionych', 'Remove favorite') : label('Dodaj do ulubionych', 'Add favorite'),
                sub: current, glyph: saved ? g.X : star, act: () => {
                    if (fav.some((q) => same(q, current))) fav = fav.filter((q) => !same(q, current));
                    else if (fav.length >= MAX) return o.flash(label('Najpierw usuń jedną z 10 fraz', 'Remove one of 10 favorites first'));
                    else fav.unshift(current);
                    settings.set(favKey, fav.slice());
                    o.changed();
                } });
        }
        if (items.length) out.push({ title: label('Ulubione frazy', 'Favorite searches'), items, chan: true });
        if (recents.length) out.push({ title: label('Ostatnie wyszukiwania', 'Recent searches'), items: recents.concat(clr), chan: true });
        // the last search: its results, or a line saying what became of it (no row of tiles under it)
        const q = model.q;
        if (model.searching) out.push({ title: o.message('Searching "{query}"...', { query: q }), items: [] });
        else if (model.searchError) out.push({ title: t('Search: ') + o.whole(model.searchError), sub: t('Try again from Search'), items: [] });
        else if (q && !model.results.length) out.push({ title: o.message('Nothing found for "{query}"', { query: q }), sub: t('Try other words'), items: [] });
        else if (q) out.push({ title: o.message('Results for “{query}”', { query: q }), items: shown(model.results), grid: true });
        if (q) out.splice(1, 0, out.pop());
        return out;
    }
    return { add, clear, sections, list: () => list, MAX };
};
