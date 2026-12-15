import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text(encoding="utf-8"))
def write(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
def filename(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_.@+-]+", name) or name in (".", ".."):
        raise ValueError(f"Invalid asset name: {name}")
    return name
def run(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True)
def download(url, target, expected=None, size=None):
    u = urlparse(url)
    if u.scheme != "https" or u.hostname != "github.com":
        raise ValueError("Unexpected release URL: " + url)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "BMW-Apps-Builder"}), timeout=120) as r, target.open("wb") as f:
        shutil.copyfileobj(r, f)
    if expected and sha(target) != expected:
        raise ValueError("SHA256 mismatch: " + target.name)
    if size is not None and target.stat().st_size != size:
        raise ValueError("Size mismatch: " + target.name)
def artifact(p, base):
    return {"name": p.name, "size": p.stat().st_size, "sha256": sha(p), "url": base + "/" + p.name}
def fetch_cockpit(pin, out, base):
    origin = "https://github.com/" + pin["repo"] + "/releases/download/" + pin["tag"]
    catalog = out / "source-cockpit-catalog.json"
    download(origin + "/catalog.json", catalog)
    data = read(catalog)
    if data.get("schema") != 2 or not isinstance(data.get("components"), list):
        raise ValueError("Invalid Cockpit catalog schema")
    entries = data["components"]
    app = [x for x in entries if x["id"] == "id7_cockpit_plus"]
    if len(app) != 1 or app[0]["version"] != pin["version"]:
        raise ValueError("Unexpected Cockpit version")
    for e in entries:
        a = e["artifact"]
        name = filename(a["name"])
        if a["url"] != origin + "/" + name or not re.fullmatch(r"[a-f0-9]{64}", a["sha256"]):
            raise ValueError("Unpinned Cockpit artifact: " + name)
        p = out / name
        download(a["url"], p, a["sha256"], a["size"])
        e["artifact"] = artifact(p, base)
        if e.get("icon"):
            icon = filename(e["icon"])
            if not re.fullmatch(r"[a-f0-9]{64}", e.get("iconSha256", "")):
                raise ValueError("Missing icon hash: " + icon)
            download(origin + "/" + icon, out / icon, e["iconSha256"])
    catalog.unlink()
    return entries
def build_app(pin, work, out, base):
    folder = work / pin["id"]
    run("git", "clone", "--quiet", "https://github.com/" + pin["repo"] + ".git", str(folder))
    run("git", "checkout", "--quiet", pin["commit"], cwd=folder)
    app = folder / "apps" / pin["id"]
    spec = read(app / "app.json")
    if spec["id"] != pin["id"] or spec["version"] != pin["version"]:
        raise ValueError("Unexpected app id/version")
    script = folder / "kit/tools/build.py"
    source = script.read_text(encoding="utf-8")
    # Use each fork's own kit and remove only its donor-SDK packaging operations.
    sdk_lines = [
        "    os.makedirs(os.path.join(src, 'node_modules', 'oap-sdk'))",
        "    shutil.copy(os.path.join(SDK, 'index.js'), os.path.join(src, 'node_modules', 'oap-sdk', 'index.js'))",
        "    shutil.copy(os.path.join(SDK, 'package.json'), os.path.join(src, 'node_modules', 'oap-sdk', 'package.json'))",
    ]
    for line in sdk_lines:
        if source.count(line + "\n") != 1:
            raise ValueError("SDK layout changed; inspect " + pin["repo"])
        source = source.replace(line + "\n", "")
    script.write_text(source, encoding="utf-8")
    run("python3", str(script), "--language", "en", pin["id"], cwd=folder)
    name = f'{pin["id"]}@{pin["version"]}.tgz'
    package = folder / "dist" / name
    with tarfile.open(package, "r:gz") as t:
        members = {m.name.removeprefix("./"): m for m in t.getmembers()}
        for name2 in ("package/package.json", "package/manifest.json", "package/javascript/app.js"):
            if name2 not in members:
                raise ValueError("Missing " + name2)
        if any("oap-sdk" in n.split("/") for n in members):
            raise ValueError("Donor SDK must not be distributed")
        pkg = json.load(t.extractfile(members["package/package.json"]))
        if pkg["name"] != pin["id"] or pkg["version"] != pin["version"]:
            raise ValueError("NPM package identity mismatch")
        if pin["id"] == "speed_limit":
            for clip in ("speed_camera", "possible_control", "average_speed", "red_light", "police"):
                if "package/javascript/voice_" + clip + ".pcmgz" not in members:
                    raise ValueError("Missing voice: " + clip)
    shutil.copyfile(package, out / name)
    entry = {"id": pin["id"], "kind": "app", "title": pin["title"], "description": pin["description"],
             "texts": {"pl": {"title": pin["title"], "description": pin["description"]}},
             "version": pin["version"], "author": spec.get("vendor", "custom"), "artifact": artifact(out / name, base),
             "uninstallable": True, "mguHmi": spec.get("mguHmi", ["ID7"]), "requires": spec.get("requires", {})}
    if (app / "icon.png").is_file():
        icon = pin["id"] + ".png"
        shutil.copyfile(app / "icon.png", out / icon)
        entry.update(icon=icon, iconSha256=sha(out / icon))
    return entry
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo) or not re.fullmatch(r"[\w.-]+", args.tag):
        raise ValueError("Invalid release destination")
    pins = read(ROOT / "pins.json")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    base = f"https://github.com/{args.repo}/releases/download/{args.tag}"
    with tempfile.TemporaryDirectory() as d:
        entries = fetch_cockpit(pins["cockpit"], out, base)
        for pin in pins["apps"]:
            entries.append(build_app(pin, Path(d), out, base))
    ids = [e["id"] for e in entries]
    if len(ids) != len(set(ids)) or not {"id7_cockpit_plus", "speed_limit", "cluster_info"} <= set(ids):
        raise ValueError("Catalog missing apps or has duplicate IDs")
    missing = {e["id"]: sorted(set(e.get("requires", {})) - set(ids)) for e in entries}
    missing = {k: v for k, v in missing.items() if v}
    if missing:
        print("External dependencies (must be installed/verified before publication):", json.dumps(missing))
    entries.sort(key=lambda e: (e["kind"] != "tool", e["id"]))
    write(out / "catalog.json", {"schema": 2, "components": entries})
    write(out / "mgu-store.json", {"apps": {e["id"]: {k: e[k] for k in ("title", "description", "author", "icon", "iconSha256") if k in e} for e in entries if e["kind"] == "app"}})
    write(out / "release-report.json", {"pins": pins, "external_dependencies": missing})
    print("Unified catalog:", ", ".join(e["id"] + " " + e["version"] for e in entries))
if __name__ == "__main__":
    main()
