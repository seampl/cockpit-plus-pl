from pathlib import Path
import sys

root = Path(sys.argv[1]) / "native/waze-on-cluster/patch"
def replace(path, old, new, count=1):
    p = root / path
    s = p.read_text()
    if s.count(old) != count:
        raise ValueError(f"{path}: expected {count} matches of {old[:80]}")
    p.write_text(s.replace(old, new))

replace("recovery.js",
    "if (mErr) { finish(new Error('remount rw: ' + mErr.message)); return; }",
    """if (mErr) {
                remountRo(RO_TRIES, function (roErr) {
                    finish(new Error('remount rw: ' + mErr.message + (roErr ? '; ' + roErr.message : '')));
                });
                return;
            }""", 2)
replace("recovery.js",
    "remount(false, function () { writing = false; lock.release(); cb(); });",
    """remount(false, function (err) {
        if (!rootIsReadOnly()) log('boot recovery: / is still read-write after the final remount' + (err ? ': ' + err.message : ''));
        writing = false;
        lock.release();
        cb();
    });""")

replace("test/capture_host_test.js",
    """ok('hosted: started again, it restores the capture it left', await until(function () { return state().state === 'closed' && !tcpOpen(); }) &&
        modes[modes.length - 1] === 2 && alive(h) && !!(await command('status')), JSON.stringify(state()) + ' ' + h.out.slice(-300));""",
    """ok('hosted: started again, it restores the capture it left', await until(async function () {
        return state().state === 'closed' && !tcpOpen() && modes[modes.length - 1] === 2 && alive(h) && !!(await command('status'));
    }), JSON.stringify(state()) + ' modes=' + modes.join() + ' alive=' + alive(h) + ' ' + h.out.slice(-300));""")

replace("test/recovery_test.js",
    """    assert(/\\bro\\b/.test(fs.readFileSync(mounts, 'utf8')), '/ read-only again');
    assert(!fs.existsSync(lockFile), 'the remount lock released');""",
    """    assert(/\\bro\\b/.test(fs.readFileSync(mounts, 'utf8')), '/ read-only again: ' + fs.readFileSync(mounts, 'utf8') + ' after ' + (Date.now() - t0) + 'ms; ' + r.stdout + r.stderr);
    assert(!fs.existsSync(lockFile), 'the remount lock released: ' + r.stdout + r.stderr);""")
anchor = "test('a remount that leaves / writable is reported', async () => {"
replace("test/recovery_test.js", anchor,
    """test('a failed rw remount that changed the mount still restores read-only and releases the lock', async () => {
    const mount = path.join(ROOT, 'mount'), body = fs.readFileSync(mount, 'utf8');
    fs.writeFileSync(mount, '#!/bin/sh\\ncase "$*" in *remount,rw*) echo "/dev/root / ext4 rw 0 0" > "' + MOUNTS + '"; exit 1;; *remount,ro*) echo "/dev/root / ext4 ro 0 0" > "' + MOUNTS + '";; esac\\n');
    try {
        for (const repair of [false, true]) {
            const w = makeWorld();
            w.install('carplay', repair ? 'file-original' : 'file-unproven');
            if (repair) fs.chmodSync(w.T.carplay.target, 0o700);
            let err = null;
            await new Promise((res) => {
                const done = (e) => { err = e; res(); };
                if (repair) recovery.repairModes(w.T.carplay, 0, done);
                else recovery.restoreTarget(w.T.carplay, true, 1, done);
            });
            assert(err && /remount rw/.test(err.message), String(err));
            assert(ro(), 'root must be read-only even when remount rw returns an error');
            assert(!fs.existsSync(path.join(ROOT, 'remount.lock')), 'lock released after cleanup');
        }
    } finally { fs.writeFileSync(mount, body); fs.writeFileSync(MOUNTS, '/dev/root / ext4 ro 0 0\\n'); }
});

""" + anchor)
