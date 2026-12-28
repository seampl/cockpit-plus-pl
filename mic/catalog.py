import hashlib,json,tarfile,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'vendor/ridetube'
sys.path.insert(0,str(src))
from tools.release import strip_sdk
out=root/'build/mgu-repo/mic-explorer'
out.mkdir(parents=True,exist_ok=True)
components=[]
for kind,spec in [('tool','tool/component.json'),('app','app/app.json')]:
    conf=json.loads((root/'mic'/spec).read_text())
    name=conf['id']+'@'+conf['version']+'.tgz'
    target=out/name
    if kind=='app':
        strip_sdk(str(src/'dist'/name),str(target),0)
        conf['requires']={'seampl-mic':'0.1.0','mgu-render':'0.6.11','mgu-inputgate':'1.0.0'}
    else:
        target.write_bytes((root/'mic/tool/dist'/name).read_bytes())
    with tarfile.open(target) as t:
        files=[x.name.removeprefix('./') for x in t.getmembers()]
        assert not any('oap-sdk' in f for f in files)
        if kind=='app':
            assert all('package/javascript/'+f in files for f in ['app.js','measure.js','audio.js','kit/qr.js','kit/parked.js'])
        else:
            assert any(f.endswith('mic.py') for f in files)
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    print(name,digest)
    entry={k:conf[k] for k in ['id','title','description','version','requires']}
    entry.update(kind=kind,uninstallable=True,mguHmi=['ID7'],artifact=dict(name=name,url=name,size=target.stat().st_size,sha256=digest))
    components.append(entry)
(out/'catalog.json').write_text(json.dumps(dict(schema=2,components=components),indent=2,ensure_ascii=False)+'\n')
