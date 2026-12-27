const key = 'seampl.ridetube.session';
async function run(input) {
    const text = String(input || '').trim();
    if (text === 'reset-session') {
        if (Keychain.contains(key)) Keychain.remove(key);
        return 'Usunięto sesję pilota.';
    }
    const pair = /^http:\/\/(192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}):8471\/#([a-f0-9]{32})$/.exec(text);
    if (pair && pair[1].split('.').some(x => Number(x) > 255)) return 'Nieprawidłowy adres.';
    if (!pair && (!text || text.length > 200 || /https?:|youtu\.be|youtube\.com|AIza|:\/\//i.test(text))) return 'Podaj krótką frazę bez linku.';
    if (!pair && !Keychain.contains(key)) return 'Na postoju zeskanuj kod pilota.';
    const session = pair ? {host:pair[1], token:pair[2]} : JSON.parse(Keychain.get(key));
    const req = new Request('http://' + session.host + ':8471/api/' + (pair ? 'status' : 'send'));
    req.timeoutInterval = 5;
    req.onRedirect = () => null;
    req.headers = {Authorization: 'Bearer ' + session.token, 'Content-Type': 'application/json'};
    if (!pair) {
        req.method = 'POST';
        req.body = JSON.stringify({text});
    }
    const data = await req.loadJSON();
    if (req.response.statusCode === 401 || req.response.statusCode === 403) {
        if (!pair) Keychain.remove(key);
        return 'Na postoju ponownie sparuj pilot.';
    }
    if (req.response.statusCode !== 200 || !data) return 'Pilot nie odpowiedział poprawnie.';
    if (pair) {
        Keychain.set(key, JSON.stringify(session));
        return 'Połączono z RideTube.';
    }
    return data.ok && data.did === 'search' ? 'Wysłano wyszukiwanie do RideTube.' : 'Nie udało się wyszukać.';
}
try { Script.setShortcutOutput(await run(args.shortcutParameter)); }
catch (_) { Script.setShortcutOutput('Sprawdź połączenie z hotspotem BMW i sesję pilota.'); }
Script.complete();
