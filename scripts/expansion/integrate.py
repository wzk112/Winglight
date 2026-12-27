#!/usr/bin/env python3
"""Check the 41 new aircraft/livery pairs and merge generated data atomically per file.

Default mode only inspects the staging directories. --install requires a complete
expansion, --preview updates an isolated command-line SwiftPM test build.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".build/expansion"
RES = ROOT / "Sources/Winglight/Resources"
CORE = ROOT / "Sources/WinglightCore/Resources/Aircraft.json"
PAINT = RES / "Liveries"
MODELS = RES / "Models"
CAT = PAINT / "catalog.json"
DEST = ROOT / "outputs/Expansion"
PLAN = {
    "a339": "DAL CHH CEB", "a35k": "CPA JAL BAW", "a359": "KAL",
    "b38m": "CSN CXA UAL", "b77w": "ANA JAL KAL CSN CES CCA ANZ",
    "b78x": "KAL", "b744": "CCA DLH", "b748": "CCA DLH KAL",
    "b789": "AAL AMX CSH CSN QFA ANZ WJA", "a21n": "CSN ANA APJ CCA JST",
    "a20n": "ANA APJ", "a321": "CCA CSN", "e190": "JTA", "a332": "ALK",
}
DEFAULTS = "a339-rr a35k-xwb b38m-leap b744-cf6 b748-genx a21n-leap a20n-pw a321-cfm e190-cf34".split()
PAIRS = [(k, c) for k, codes in PLAN.items() for c in codes.split()]
GEOMETRY = "id length span bodyWidth tailSpan engineXY bodyCenterY finHeight lights".split()
EXTRA = ["engineCenters", "engineZ"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(p):
    return json.loads(p.read_text())


def dump(p, data):
    text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    if not p.exists() or p.read_text() != text:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + ".partial")
        tmp.write_text(text)
        tmp.replace(p)


def pair(r):
    return r["aircraft"], r["code"]


def gather():
    staged = {}
    for file in sorted(WORK.glob("*/rows.json")):
        for row in load(file):
            key = pair(row)
            require(key in PAIRS, f"Unexpected row in {file}: {key}")
            if key in staged and row != staged[key]:
                raise ValueError(f"Conflicting staged rows for {key} in {file}")
            staged[key] = row
    return staged


def check_assembly(model):
    meta = load(MODELS / (model + ".json"))
    require(meta["id"] == model, model)
    mesh = MODELS / (model + ".mesh")
    require(mesh.stat().st_size == meta["triangles"] * 192, str(mesh))
    with mesh.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == meta["sha256"], str(mesh))
    with (MODELS / (model+".bvh")).open("rb") as f:
        magic, n, triangles, version = struct.unpack("<4s3I", f.read(16))
        require(magic == b"WBVH" and n and triangles == meta["triangles"] and version == 1, model+" BVH")
    require(set("nav strobe upper lower landing logo tail logoTarget".split()) <= set(meta["lights"]), model+" lights")
    if model.startswith(("b744-", "b748-", "a388-")):
        require(all(len(meta[k]) == 4 for k in EXTRA), model+" rotors")
    return meta


def check_row(r, meta):
    title = r["id"]
    require(r["aircraft"] == meta["aircraft"] and r["model"] == meta["id"], title)
    require(r["region"] in ("中国","欧洲","美洲","非洲","亚洲与中东","大洋洲"), title+" region")
    require(all(r[k] for k in ("code","title","english","note","textures","texture")), title)
    require(r["texture"] in r["textures"] and len(r["textures"]) == len(meta["textureSlots"]) <= 16, title+" atlas")
    require(bool(r.get("fictional")) == (pair(r) == ("e190", "JTA")), title+" concept status")
    sources = {s['file']: s for s in r['sources']}
    require(r.get("credit"), title+" attribution")
    for name in r["textures"]:
        item = sources.get(name)
        require(item and (item.get("url") or item.get("recipe")), name+" source")
        require(Path(name).name == name, name)
        with (PAINT/name).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == item["sha256"], name+" digest")
            f.seek(0)
            header = f.read(24)
        require(header[:8] == bytes.fromhex("89504e470d0a1a0a"), name)
        w,h = struct.unpack(">II", header[16:24])
        if name == r["texture"]:
            require([w,h] == r["textureSize"] and w == r["resolution"], title+" resolution")


def csv_data(rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator=chr(10))
    writer.writerow("aircraft id title english special texture_width texture_height model note".split())
    for r in rows:
        writer.writerow([r["aircraft"], r["id"], r["title"], r["english"], bool(r.get("special")),
                         *r["textureSize"], r.get("model",r["aircraft"]), r["note"]])
    return buffer.getvalue()


def preview(new, models, all_rows, profiles):
    prefix = WORK / "mac/release"
    scratch = prefix / "Winglight_Winglight.bundle/Contents/Resources"
    require((prefix/"Winglight").is_file(), "Build the preview executable first")
    for name in {name for row in new for name in row["textures"]}:
        sync(PAINT/name, scratch/"Liveries"/name)
    for model in models:
        for item in MODELS.glob(model+".*"):
            sync(item, scratch/"Models"/item.name)
    for p in MODELS.glob("*-windows.png"):
        sync(p, scratch/"Models"/p.name)
    dump(scratch/"Liveries/catalog.json", all_rows)
    dump(prefix/"Winglight_WinglightCore.bundle/Contents/Resources/Aircraft.json", profiles)
    dump(WORK/"ready.json", new)


def sync(src, dst):
    if not dst.exists() or dst.stat().st_mtime_ns != src.stat().st_mtime_ns or dst.stat().st_size != src.stat().st_size:
        shutil.copy2(src,dst)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--install", action="store_true")
    mode.add_argument("--preview", action="store_true")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--from-runtime", action="store_true",help="Read the current Winglight catalog")
    source.add_argument("--catalog",type=Path,help="Read an already consolidated expansion.json")
    args = p.parse_args()
    base = [r for r in load(CAT) if pair(r) not in PAIRS]
    original_count = sum(r.get("provenance") not in ("ThirdParty/Expansion/japan/NOTES.md", "ThirdParty/Expansion/oceania/NOTES.md") for r in base)
    require(original_count == 309, "Unexpected base livery count, refusing to overwrite")
    original = {r.get("model",r["aircraft"]) for r in base}
    core = [r for r in load(CORE) if r["id"] in original]
    require(len(core) == len(original), "Existing assemblies incomplete")
    if args.from_runtime or args.catalog:
        rows = [r for r in load(CAT) if pair(r) in PAIRS] if args.from_runtime else load(args.catalog)
        staged = {pair(r): r for r in rows}
        require(len(staged)==len(rows) and staged.keys() <= set(PAIRS), "Duplicate or unknown pair")
    else:
        staged = gather()
    models = {}
    new = []
    for key in PAIRS:
        if key not in staged:
            continue
        r = staged[key]
        model = r["model"]
        if not (MODELS/(model+".json")).is_file() and not args.install:
            print("Awaiting geometry:",model)
            continue
        if model not in models:
            models[model] = check_assembly(model)
        check_row(r,models[model])
        new.append(r)
    ready = {pair(r) for r in new}
    print(f"Ready {len(new)}/41 · {len(models)} model assemblies · {len(staged)} staged")
    if ready != set(PAIRS):
        print("Pending:", " ".join("/".join(key) for key in PAIRS if key not in ready))
    all_rows = base + new
    require(len({r["id"].casefold() for r in all_rows}) == len(all_rows), "Duplicate livery ID")
    for model in sorted(models.keys() - original):
        meta = models[model]
        core.append({k:meta[k] for k in GEOMETRY + [x for x in EXTRA if x in meta]})
    if args.preview:
        preview(new,models,all_rows,core)
    if args.install:
        require(ready == set(PAIRS) and len(ready)==41 and set(DEFAULTS) <= models.keys(),"Incomplete fleet")
        require({r["id"] for r in core} == {r.get("model",r["aircraft"]) for r in all_rows}, "Profile mismatch")
        dump(CORE,core)
        dump(CAT,all_rows)
        dump(ROOT/"LIVERY_CATALOG.csv",csv_data(all_rows))
        dump(DEST/"expansion.json",new)
        print(len(core),"assemblies,",len(all_rows),"liveries installed.")


if __name__ == "__main__":
    main()
