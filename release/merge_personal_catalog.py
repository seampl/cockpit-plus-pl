import json
import sys
import hashlib
from pathlib import Path

OLD = {'id7_cockpit_plus': '0.9.39', 'waze-on-cluster': '2.9.11', 'robertn_waze_cluster': '0.7.3'}
NEW = {'id7_cockpit_plus': '0.9.40', 'waze-on-cluster': '2.9.12', 'robertn_waze_cluster': '0.7.4'}

def indexed(catalog):
    if catalog.get('schema') != 2:
        raise ValueError('Unexpected catalog schema')
    entries = catalog['components']
    ids = {e['id']: e for e in entries}
    if len(ids) != len(entries):
        raise ValueError('Duplicate component')
    return ids

def merge(old, candidate):
    old_ids, new_ids = indexed(old), indexed(candidate)
    for key in OLD:
        if old_ids[key]['version'] != OLD[key] or new_ids[key]['version'] != NEW[key]:
            raise ValueError('Unexpected version for ' + key)
        for dep, version in new_ids[key].get('requires', {}).items():
            if dep in old_ids:
                actual = new_ids[dep]['version'] if dep in NEW else old_ids[dep]['version']
                if actual != version:
                    raise ValueError('Mismatched dependency ' + dep)
    return dict(old, components=[new_ids[e['id']] if e['id'] in NEW else e for e in old['components']])

if __name__ == '__main__':
    old, folder, out = map(Path, sys.argv[1:])
    candidate = json.loads((folder/'catalog.json').read_text())
    ids = indexed(candidate)
    for key in NEW:
        a = ids[key]['artifact']
        p = folder / a['name']
        if p.parent != folder or p.stat().st_size != a['size'] or hashlib.sha256(p.read_bytes()).hexdigest() != a['sha256']:
            raise ValueError('Bad asset ' + key)
    out.write_text(json.dumps(merge(json.loads(old.read_text()),candidate),indent=2,ensure_ascii=False)+'\n')
