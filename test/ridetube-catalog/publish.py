import argparse
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(path, expected):
    if path.stat().st_size != expected["size"] or digest(path) != expected["sha256"]:
        raise ValueError(f"Incorrect pinned size or SHA256: {path.name}")


def fetch(base, name, target, expected):
    url = base + "/" + quote(name, safe="")
    with urllib.request.urlopen(url, timeout=120) as response, target.open("wb") as out:
        shutil.copyfileobj(response, out)
    verify(target, expected)


def combine(current, upstream, pins):
    for data in (current, upstream):
        if data.get("schema") != 2 or not isinstance(data.get("components"), list):
            raise ValueError("Invalid catalog schema")
    existing = current["components"]
    incoming = upstream["components"]
    by_id = {e["id"]: e for e in incoming}
    ids = {e["id"] for e in existing}
    if len(ids) != len(existing) or len(by_id) != len(incoming):
        raise ValueError("Duplicate component IDs")
    if set(pins["components"]) & ids:
        raise ValueError("Test component already exists; refusing to replace it")
    new = []
    for id_, version in pins["components"].items():
        e = dict(by_id[id_])
        if e["version"] != version:
            raise ValueError(f"Unexpected version: {id_}")
        a = dict(e["artifact"])
        name = a["name"]
        expected = pins["assets"][name]
        if a["size"] != expected["size"] or a["sha256"] != expected["sha256"]:
            raise ValueError(f"Incorrect pinned metadata: {name}")
        base = pins["upstream"]
        if a["url"] not in (base + "/" + name, base + "/" + quote(name, safe="")):
            raise ValueError(f"Unexpected upstream URL: {name}")
        e["artifact"] = a
        if id_ == "jap_ridetube":
            e["title"] = "RideTube (test na postoju)"
            e["description"] = "Nieoficjalny odtwarzacz YouTube. Test z domyślnym trybem postoju."
        e["optional"] = True
        if e.get("icon"):
            if e["icon"] != "jap_ridetube.png" or e.get("iconSha256") != pins["assets"]["jap_ridetube.png"]["sha256"]:
                raise ValueError("Unexpected RideTube icon metadata")
        new.append(e)
    result = dict(current)
    result["components"] = existing + new
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    pins = read(ROOT / "pins.json")
    if digest(args.current) != pins["current_catalog_sha256"]:
        raise ValueError("Cockpit catalog changed; inspect it before publishing")
    args.out.mkdir(parents=True, exist_ok=False)
    upstream = args.out / "upstream.json"
    fetch(pins["upstream"], "catalog.json", upstream, pins["assets"]["catalog.json"])
    combined = combine(read(args.current), read(upstream), pins)
    fetch(pins["upstream"], "jap_ridetube.png", args.out / "jap_ridetube.png", pins["assets"]["jap_ridetube.png"])
    (args.out / "catalog.json").write_text(json.dumps(combined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Existing Cockpit components unchanged; added:", ", ".join(pins["components"]))


if __name__ == "__main__":
    main()
