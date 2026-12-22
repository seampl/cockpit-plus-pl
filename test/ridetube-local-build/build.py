import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import tarfile
import urllib.request
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
PINS = json.loads((ROOT / "pins.json").read_text())


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def stamp(source, work):
    shutil.copytree(source, work)
    app = work / "apps/jap_ridetube/app.json"
    app_data = read(app)
    assert app_data["version"] == "0.7.4"
    app_data["version"] = PINS["app_version"]
    write(app, app_data)
    svc = work / "native/jap-ridetube-d/component.json"
    svc_data = read(svc)
    assert svc_data["version"] == "0.5.15"
    svc_data["version"] = PINS["service_version"]
    write(svc, svc_data)
    daemon = work / "native/jap-ridetube-d/ytd.js"
    source_text = daemon.read_text(encoding="utf-8")
    old = "const VERSION = '0.5.15';"
    assert source_text.count(old) == 1
    daemon.write_text(source_text.replace(old, f"const VERSION = '{PINS['service_version']}';"), encoding="utf-8")
    sdk = work / "oap-sdk"
    sdk.mkdir()
    (sdk / "index.js").write_text("module.exports = {};\n")
    write(sdk / "package.json", {"name": "oap-sdk", "version": "0.0.0", "main": "index.js", "private": True})


def package_name(id_, version):
    return f"{id_}@{version}.tgz"


def artifact(path, base):
    return {"name": path.name, "size": path.stat().st_size, "sha256": sha(path),
            "url": base + "/" + quote(path.name, safe="")}


def merge_catalog(current, artifacts):
    expected = {"jap_ridetube": "0.7.4", "jap-ridetube-d": "0.5.15", "jap-node22": "22.23.4"}
    versions = {"jap_ridetube": PINS["app_version"], "jap-ridetube-d": PINS["service_version"],
                "jap-node22": PINS["node_version"]}
    result = dict(current)
    if current.get("schema") != 2:
        raise ValueError("Invalid catalog schema")
    seen = set()
    new = []
    for old in current["components"]:
        id_ = old["id"]
        if id_ in seen:
            raise ValueError("Duplicate component")
        seen.add(id_)
        if id_ not in versions:
            new.append(old)
            continue
        if old["version"] != expected[id_]:
            raise ValueError("Unexpected RideTube version")
        e = dict(old, version=versions[id_], artifact=artifacts[id_])
        if "highest" in e:
            e["highest"] = versions[id_]
        if id_ == "jap_ridetube":
            e["title"] = "RideTube PL (test na postoju)"
            e["description"] = "Niezależna paczka testowa, zbudowana z kopii źródeł RideTube 0.7.4. Domyślne zachowanie bez zmian."
            e["requires"] = dict(e.get("requires", {}), **{"jap-ridetube-d": PINS["service_version"]})
        new.append(e)
    if not set(expected) <= seen:
        raise ValueError("Missing test entries")
    result["components"] = new
    return result


def finalize(work, current, out, repo):
    if sha(current) != PINS["current_catalog_sha256"]:
        raise ValueError("Catalog changed since review")
    out.mkdir(parents=True, exist_ok=False)
    base = f"https://github.com/{repo}/releases/download/{PINS['release_tag']}"
    a_name = package_name("jap_ridetube", PINS["app_version"])
    s_name = package_name("jap-ridetube-d", PINS["service_version"])
    n_name = package_name("jap-node22", PINS["node_version"])
    spec = importlib.util.spec_from_file_location("upstream_release", work / "tools/release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.strip_sdk(str(work / "dist" / a_name), str(out / a_name), 0)
    shutil.copyfile(work / "native/jap-ridetube-d/dist" / s_name, out / s_name)
    with urllib.request.urlopen(PINS["node"]["url"], timeout=120) as r, (out / n_name).open("wb") as target:
        shutil.copyfileobj(r, target)
    if sha(out / n_name) != PINS["node"]["sha256"] or (out / n_name).stat().st_size != PINS["node"]["size"]:
        raise ValueError("Node runtime integrity mismatch")
    with tarfile.open(out / a_name, "r:gz") as t:
        members = {m.name.removeprefix("./"): m for m in t.getmembers()}
        if any("oap-sdk" in name.split("/") for name in members):
            raise ValueError("SDK must not ship")
        package = json.load(t.extractfile(members["package/package.json"]))
        if package["name"] != "jap_ridetube" or package["version"] != PINS["app_version"]:
            raise ValueError("App package identity mismatch")
    for p in (out / s_name, out / n_name):
        with tarfile.open(p, "r:gz") as t:
            if not t.getmembers():
                raise ValueError(f"Empty tool archive: {p.name}")
    artifacts = dict(zip(("jap_ridetube", "jap-ridetube-d", "jap-node22"),
                         [artifact(out / name, base) for name in (a_name, s_name, n_name)]))
    write(out / "catalog.json", merge_catalog(read(current), artifacts))
    write(out / "ridetube-build-report.json", {"source_tree": PINS["upstream_tree"],
           "packer_commit": PINS["packer_commit"], "artifacts": artifacts, "node_runtime": "pinned upstream binary, hosted here"})


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p = sub.add_parser("finalize")
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--current", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--repo", required=True)
    args = parser.parse_args()
    if args.action == "prepare":
        stamp(args.source, args.work)
    else:
        finalize(args.work, args.current, args.out, args.repo)


if __name__ == "__main__":
    main()
