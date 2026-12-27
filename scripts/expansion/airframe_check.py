"""Audit the final Winglight aircraft mesh independently of the conversion code.

    .venv/bin/python scripts/expansion/airframe_check.py [a20n b748-genx ...]
    .venv/bin/python scripts/expansion/airframe_check.py --complete

By default check available expansion assemblies. --complete also requires the
default assemblies and checks that the runtime profiles and liveries match.
The 5 mm checks compare a digital envelope against metadata. Surface clearance,
wing sections, hull sampling and detached-part tests are visual QA heuristics,
not manufacturing tolerances or proof of physical accuracy.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "Sources/Winglight/Resources"
MODELS = ASSETS / "Models"
REPORT = ROOT / ".build/expansion/geometry-check.json"
DEFAULTS = "a339-rr a35k-xwb b38m-leap b744-cf6 b748-genx a20n-pw a21n-leap a321-cfm e190-cf34 a388-trent900 at76-pw127 dh8c-pw123 dh8d-pw150 sf34-ct7 a223-pw1500g b763f-cf6".split()
FAMILIES = {k.split("-")[0] for k in DEFAULTS}
REQUIRED = {"nav", "strobe", "landing", "logo", "tail", "upper", "lower", "logoTarget"}
SHADER_PARTS = {1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13}


def read(path):
    return json.loads(path.read_text())


def nearest(point, triangles):
    """Exact point/triangle distance. Consider all three edges, including for slivers."""
    a, b, c = triangles.astype(float).transpose(1, 0, 2)
    def dot(x, y):
        return np.einsum("ij,ij->i", x, y)

    normal = np.cross(b - a, c - a)
    length2 = dot(normal, normal)
    inside = length2 > 1e-28
    distances = []
    for start, end in ((a, b), (b, c), (c, a)):
        edge = end - start
        delta = point - start
        t = np.clip(dot(delta, edge) / np.maximum(dot(edge, edge), 1e-30), 0, 1)
        residual = delta - edge * t[:, None]
        distances.append(dot(residual, residual).min())
        inside &= dot(np.cross(edge, delta), normal) >= 0
    if inside.any():
        distances.append((dot(point - a, normal)[inside] ** 2 / length2[inside]).min())
    return float(np.sqrt(min(distances)))


def forward_hit(point, direction, triangles):
    """Match Winglight's two-sided Möller–Trumbore test for a local 30 cm ray."""
    a, b, c = triangles.astype(float).transpose(1, 0, 2)
    d = direction / np.linalg.norm(direction)
    h = np.cross(d, c - a)
    det = np.einsum("ij,ij->i", b - a, h)
    use = abs(det) >= 1e-8
    s = point - a[use]
    q = np.cross(s, (b - a)[use])
    u = np.einsum("ij,ij->i", s, h[use]) / det[use]
    v = q @ d / det[use]
    t = np.einsum("ij,ij->i", (c - a)[use], q) / det[use]
    valid = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.000001) & (t > .0005) & (t < .3)
    return float(t[valid].min()) if valid.any() else None


def check_lamps(meta, triangles, out):
    lamps = {k: np.array(v, float) for k, v in meta["lights"].items()}
    missing = REQUIRED - lamps.keys()
    if missing or any(p.shape != (3,) or not np.isfinite(p).all() for p in lamps.values()):
        out["errors"].append(f"invalid lamp coordinates or missing {sorted(missing)}")
        return
    low = triangles.min(axis=1)
    high = triangles.max(axis=1)
    readings = {}
    for name, original in lamps.items():
        if name in ("nav", "strobe", "wingRear"):
            fraction = abs(original[0]) / (meta["span"] / 2)
            if not .89 <= fraction <= 1.005:
                out["warnings"].append(f"{name} at {fraction:.1%} half-span")
        mirrored = name in ("landing", "landingOuter", "nav", "strobe", "logo", "wingRear", "tail", "tailNav")
        for sign in ((-1, 1) if mirrored else (0,)):
            p = original.copy()
            key = name + {-1: "-L", 1: "-R", 0: ""}[sign]
            if mirrored:
                # Lighting.lamps uses a centreline strobe and nav lamp at ±5 cm
                # on non-787 tails rather than the x in the source metadata.
                p[0] = sign * (.05 if name == "tail" and meta["family"] != "b787" else abs(p[0]))
            directions = {"upper": [0, 1, 0], "lower": [0, -1, 0],
                          "landing": [0, -.07, -1], "landingOuter": [0, -.07, -1],
                          "nav": [sign, 0, 0], "strobe": [sign, 0, 0], "logo": lamps["logoTarget"] - p}
            # An enclosing cube covers both the full ray and all triangles that
            # could beat a candidate distance <= radius. Expand until certified.
            radius = .32
            while True:
                keep = np.ones(len(low), bool)
                for j in range(3):
                    keep &= (low[:, j] <= p[j] + radius) & (high[:, j] >= p[j] - radius)
                if keep.any():
                    selected = triangles[keep]
                    distance = nearest(p, selected)
                    if distance < radius or keep.all():
                        break
                radius *= 4
            readings[key] = dict(position=p.tolist(), surfaceM=round(distance, 6))
            if name == "logoTarget":  # Aim point, not a lens or housing.
                continue
            direction = np.array(directions.get(name, [0, 0, 1]), float)
            if np.linalg.norm(direction) < 1e-6:
                out["errors"].append(f"{key} has no aim direction")
                continue
            hit = forward_hit(p, direction, selected)
            readings[key]["outwardHitWithin30cmM"] = hit
            if distance > .15:
                out["warnings" if distance <= .5 else "errors"].append(f"{key} {distance:.3f} m from airframe")
            if hit is not None:
                out["warnings"].append(f"{key} outward ray hits skin at {hit:.3f} m")
    out["lights"] = readings


def check_bvh(path, triangles):
    """Compare the entire reordered triangle multiset and each bounding volume."""
    with path.open("rb") as src:
        magic, nc, tc, version = struct.unpack("<4sIII", src.read(16))
    if (magic != b"WBVH" or version != 1 or tc != len(triangles)
            or not nc or path.stat().st_size != 16 + nc * 40 + tc * 36):
        return "invalid BVH header or size"
    nodes = np.memmap(path, mode="r", dtype="<f4", offset=16, shape=(nc, 10))
    faces = np.memmap(path, mode="r", dtype="<f4", offset=16 + nc * 40, shape=(tc, 3, 3))
    left, right, count = nodes[:, 6:9].view("<u4").T.astype(np.int64)
    leaf = count > 0
    children = np.column_stack((left[~leaf], right[~leaf]))
    if (not np.array_equal(np.sort(children.ravel()), np.arange(1, nc))
            or np.any(children <= np.flatnonzero(~leaf)[:, None])):
        return "BVH children are disconnected or cyclic"
    if not np.array_equal(left[leaf], np.cumsum(count[leaf]) - count[leaf]) or count.sum() != tc:
        return "BVH leaf ranges do not cover triangles exactly once"
    for reduce, col in [(np.minimum, 0), (np.maximum, 3)]:
        bounds = nodes[:, col:col + 3]
        if not np.array_equal(bounds[~leaf], reduce.reduce(bounds[children], axis=1)):
            return "BVH parent extent does not enclose children exactly"
        measured = reduce.reduceat(reduce.reduce(faces, axis=1), left[leaf], axis=0)
        if not np.array_equal(bounds[leaf], measured):
            return "BVH leaf extent mismatch"
    # Raw 36-byte records include winding and every float, without hashing.
    def ordered(t):
        return np.sort(np.ascontiguousarray(t).reshape(-1, 9).view("V36").ravel())
    if not np.array_equal(ordered(faces), ordered(triangles)):
        return "BVH and rendered triangle multisets differ"
    return None


def check_sections(meta, tri, out):
    low, high = tri.min(axis=1)[:, 0], tri.max(axis=1)[:, 0]
    measurements = {}
    for fraction in (.65, .75, .85, .925, .975):
        cuts = []
        for side in (-1, 1):
            x = meta["span"] / 2 * fraction * side
            selected = tri[(low < x) & (high >= x)].astype(float)
            a = selected.reshape(-1, 3)
            b = np.roll(selected, 1, axis=1).reshape(-1, 3)
            use = (a[:, 0] < x) != (b[:, 0] < x)
            a, b = a[use], b[use]
            if not len(a):
                out["errors"].append(f"missing wing section x={x:.3f} m")
                break
            t = (x - a[:, 0]) / (b[:, 0] - a[:, 0])
            yz = a[:, 1:] + (b[:, 1:] - a[:, 1:]) * t[:, None]
            cuts.append(np.array([yz.min(0), yz.max(0)]))
        if len(cuts) == 2:
            delta = float(np.max(abs(cuts[0] - cuts[1])))
            measurements[str(fraction)] = round(delta, 6)
            if delta > .05:
                out["warnings"].append(f"wing section asymmetry {delta:.3f} m at {fraction:.1%} semi-span")
    out["wingSectionMaxDeltaM"] = measurements


def check_objects(meta, xyz, out):
    """Look for groups spatially separated from the hull even by their AABBs."""
    objects = meta.get("objects", [])
    if not objects or sum(o["triangles"] * 3 for o in objects) != len(xyz):
        out["errors"].append("object triangle ranges do not cover mesh")
        return
    starts = np.cumsum([0] + [o["triangles"] * 3 for o in objects[:-1]])
    if np.any(np.diff(starts) == 0) or starts[-1] >= len(xyz):
        out["warnings"].append("empty object in metadata")
        return
    lo = np.minimum.reduceat(xyz, starts, axis=0)
    hi = np.maximum.reduceat(xyz, starts, axis=0)
    # Flood from the largest object. AABB overlap can hide gaps but cannot
    # report a detached island when two parts touch within the threshold.
    connected = np.zeros(len(objects), bool)
    frontier = [int(np.argmax(np.linalg.norm(hi - lo, axis=1)))]
    connected[frontier] = True
    while frontier and not connected.all():
        i = frontier.pop()
        gap = np.maximum(np.maximum(lo - hi[i], lo[i] - hi), 0)
        touching = np.flatnonzero(~connected & (np.linalg.norm(gap, axis=1) <= .075))
        connected[touching] = True
        frontier.extend(touching.tolist())
    islands = [o["name"] for o, linked in zip(objects, connected) if not linked]
    out["detachedBounds"] = islands
    if islands:
        out["warnings"].append(f"{len(islands)} objects beyond 75 mm AABB connectivity: {islands[:8]}")


def check_engines(meta, mesh, out):
    x, y = meta["engineXY"]
    quad = meta["aircraft"] in ("b744", "b748", "a388")
    axes = np.asarray(meta["engineCenters"] if quad else [[-x, y], [x, y]], float)
    if (axes.shape != (4 if quad else 2, 2) or not np.isfinite(axes).all()
            or x <= 0 or len(np.unique(axes[:, 0])) != len(axes)):
        out["errors"].append("invalid engine centres")
        return
    order = np.argsort(axes[:, 0])
    axes = axes[order]
    if (np.max(abs(axes - axes[::-1] * [-1, 1])) > .002
            or np.linalg.norm(axes[len(axes) // 2] - [x, y]) > .002):
        out["errors"].append("engine axes asymmetric or inboard centre mismatch")
    fan = mesh[mesh[:, 15] == 6]
    if not len(fan) or (fan[:, 11] != np.sign(fan[:, 0])).any():
        out["errors"].append("missing fans or wrong rotation side")
    if quad:
        stations = np.asarray(meta["engineZ"], float)
        if stations.shape != (4,) or not np.isfinite(stations).all():
            out["errors"].append("invalid four-engine stations")
            return
        stations = stations[order]
        if np.max(abs(stations - stations[::-1])) > .05 or stations[2] >= stations[3]:
            out["errors"].append("four-engine stations asymmetric or reversed")
        moving = mesh[np.isin(mesh[:, 15], [6, 8])]
        closest = np.argmin(abs(moving[:, 0, None] - axes[:, 0]), axis=1)
        if np.any(abs(moving[:, 8:10] - axes[closest]) > 1e-4):
            out["errors"].append("four-engine fan/lip centres do not match signed shader axes")
    hits = np.argmin(abs(fan[:, 0, None] - axes[:, 0]), axis=1)
    results = []
    for i, axis in enumerate(axes):
        pts = fan[hits == i, :3]
        if not len(pts):
            out["errors"].append(f"fan missing at axis {axis.tolist()}")
            continue
        radius = float(np.linalg.norm(pts[:, :2] - axis, axis=1).max())
        error = float(np.linalg.norm(.5 * (pts[:, :2].min(0) + pts[:, :2].max(0)) - axis))
        results.append(dict(axis=axis.tolist(), radiusM=radius, centerErrorM=error,
                            noseStationM=float(pts[:, 2].min() + meta["length"] / 2)))
        if error >= .002:
            out["errors"].append(f"rotor off-axis by {error:.5f} m at x={axis[0]:.2f}")
        if quad and not pts[:, 2].min() - .005 <= stations[i] <= pts[:, 2].max() + .005:
            out["errors"].append(f"four-engine fan outside engineZ station at x={axis[0]:.2f}")
        if radius < .3 or radius > 2.1:
            out["warnings"].append(f"unexpected fan radius {radius:.2f} m at x={axis[0]:.2f}")
    out["rotors"] = results


def check_materials(meta, mesh, out):
    tri = mesh.reshape(-1, 3, 16)
    slots = len(meta["textureSlots"])
    ids = tri[:, 0, 14:16]
    if not 1 <= slots <= 16 or (ids != ids.round()).any() or (tri[:, 1:, 14:] != ids[:, None]).any():
        out["errors"].append("invalid slot count or non-flat texture/part ID")
    parts = set(map(int, np.unique(ids[:, 1])))
    used = set(map(int, np.unique(ids[:, 0]))) - {0}
    if not used or not used.issubset(range(10, 10 + slots)):
        out["errors"].append(f"invalid atlas IDs {sorted(used)} for {slots} texture slots")
    if not {1, 6}.issubset(parts) or not parts.issubset(SHADER_PARTS):
        out["errors"].append(f"unexpected shader parts {sorted(parts)}")
    if not np.any((ids[:, 1] == 1) & (ids[:, 0] >= 10)):
        out["errors"].append("no textured fuselage")
    active = (ids[:, 0] >= 10) & ~np.isin(ids[:, 1], [5, 7, 8, 9, 12, 13])
    uv = tri[active, :, 12:14]
    if len(uv):
        a, b, c = uv.transpose(1, 0, 2)
        u, v = (b - a).T
        s, t = (c - a).T
        # Compare area too. Numerous tiny bevels and deliberately flat-colour UV
        # islands on internal hardware can otherwise dominate the triangle count.
        collapsed = abs(u * t - s * v) < 1e-12
        p, q, r = tri[active, :, :3].transpose(1, 0, 2)
        area = np.linalg.norm(np.cross(q - p, r - p), axis=1).astype(float) / 2
        if area.sum() <= 0:
            out["errors"].append("zero-area texture domain")
            return
        flat_area = np.where(collapsed, area, 0)
        ratio = float(flat_area.sum() / area.sum())
        off_tile = float(np.mean(np.any((uv < -.002) | (uv > 1.002), axis=2)))
        out["atlas"] = dict(used=sorted(used), parts=sorted(parts), collapsedFraction=float(collapsed.mean()),
                            collapsedAreaFraction=ratio, collapsedAreaM2=float(flat_area.sum()),
                            outsideTileFraction=off_tile, min=uv.min((0, 1)).tolist(), max=uv.max((0, 1)).tolist())
        if ratio > .02:
            out["warnings"].append(f"{ratio:.2%} textured area with collapsed UVs, check constant-colour islands")
            obj = meta.get("objects", [])
            if obj and sum(o["triangles"] for o in obj) == len(active):
                ends = np.cumsum([o["triangles"] for o in obj])
                totals = np.zeros(len(active))
                totals[active] = flat_area
                area_by_obj = np.diff(np.r_[0., np.cumsum(totals)[ends - 1]])
                out["atlas"]["largestCollapsedObjects"] = [
                    dict(name=obj[i]["name"], areaM2=round(float(area_by_obj[i]), 5))
                    for i in np.argsort(-area_by_obj)[:8] if area_by_obj[i] > 0]
        if off_tile > .01:
            out["warnings"].append(f"{off_tile:.2%} UV vertices outside main tile, check intentional repeats")


def check_faces(mesh, out):
    """Check the actual float32 positions after conversion, before UE indexing."""
    tri = mesh.reshape(-1, 3, 16)
    a, b, c = tri[:, :, :3].astype(float).transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    twice_area = np.linalg.norm(cross, axis=1)
    mean = tri[:, :, 4:7].mean(axis=1)
    opposite = np.einsum("ij,ij->i", cross, mean) < -1e-6 * twice_area
    zero = int(np.count_nonzero(twice_area == 0))
    out["zeroAreaTriangles"] = zero
    out["opposedNormals"] = int(opposite.sum())
    if zero:
        out["warnings"].append(f"{zero} zero-area triangles after float32 quantization")
    if opposite.any():
        out["warnings"].append(f"{opposite.sum()} faces with reversed winding vs shader normals")


def audit(name, out, profiles=None, liveries=None):
    meta = read(MODELS / (name + ".json"))
    path = MODELS / (name + ".mesh")
    if meta["id"] != name or meta["aircraft"] != name.split("-")[0]:
        out["errors"].append("metadata ID mismatch")
    mesh = np.memmap(path, mode="r", dtype="<f4").reshape(-1, 16)
    if path.stat().st_size != len(mesh) * 64 or len(mesh) != meta["vertices"] or len(mesh) != meta["triangles"] * 3:
        out["errors"].append("mesh length or metadata counts inconsistent")
        return
    if not np.isfinite(mesh).all() or not len(mesh):
        out["errors"].append("non-finite or empty mesh")
        return
    if hashlib.sha256(mesh).hexdigest() != meta["sha256"]:
        out["errors"].append("mesh hash mismatch")
    if (mesh[:, 3] != 1).any() or abs(np.linalg.norm(mesh[:, 4:7], axis=1) - 1).max() > .02:
        out["errors"].append("invalid homogeneous position or non-unit normal")
    xyz = mesh[:, :3]
    tri = xyz.reshape(-1, 3, 3)
    out["triangles"] = len(tri)
    lo, hi = xyz.min(0), xyz.max(0)
    dimensions = {"length": float(hi[2] - lo[2]), "span": float(hi[0] - lo[0]), "finHeight": float(hi[1])}
    for key, measured in dimensions.items():
        if not np.isfinite(meta[key]) or abs(meta[key] - measured) >= .005:
            out["errors"].append(f"{key} metadata {meta[key]} m, mesh {measured:.4f} m")
    if abs(lo[0] + hi[0]) > .02 or abs(lo[2] + hi[2]) > .02:
        out["warnings"].append("lateral or longitudinal bounds off-centre by over 1 cm")
    station = (xyz[:, 2] - lo[2]) / dimensions["length"]
    for key, select, tolerance in (
            ("bodyWidth", (station > .16) & (station < .30) & (mesh[:, 15] == 1), .055),
            ("tailSpan", station > .78, .10)):
        if not select.any():
            out["warnings"].append(f"no samples for {key}")
            continue
        dimensions[key] = float(np.ptp(xyz[select, 0]))
        if abs(dimensions[key] - meta[key]) > tolerance:
            out["warnings"].append(f"sampled {key} {dimensions[key]:.3f} m vs metadata {meta[key]:.3f} m")
    out["measuredM"] = dimensions
    check_sections(meta, tri, out)
    check_objects(meta, xyz, out)
    check_faces(mesh, out)
    check_materials(meta, mesh, out)
    check_engines(meta, mesh, out)
    check_lamps(meta, tri, out)
    bvh_error = check_bvh(path.with_suffix(".bvh"), tri)
    out["bvhMatched"] = not bvh_error
    if bvh_error:
        out["errors"].append(bvh_error)
    if profiles is not None:
        profile = profiles.get(name)
        if profile is None:
            out["errors"].append("runtime profile absent")
        else:
            for key in ("length", "span", "bodyWidth", "tailSpan", "engineXY", "engineCenters",
                        "engineZ", "bodyCenterY", "finHeight", "lights"):
                if profile.get(key) != meta.get(key):
                    out["errors"].append(f"runtime profile mismatch in {key}")
        rows = [r for r in liveries if r.get("model") == name]
        out["liveryCount"] = len(rows)
        if not rows:
            out["errors"].append("no runtime livery assigned")
        for row in rows:
            files = row.get("textures") or []
            if (row["aircraft"] != meta["aircraft"] or len(files) != len(meta["textureSlots"])
                    or any(not (ASSETS / "Liveries" / f).is_file() for f in files)):
                out["errors"].append(f"{row['id']} wrong aircraft, atlas count or missing texture")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*", help="optional aircraft codes or full assembly IDs")
    parser.add_argument("--complete", action="store_true", help="require default assemblies and runtime consistency")
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    available = {p.stem for p in MODELS.glob("*-*.*") if p.suffix in (".mesh", ".bvh")}
    profiles = liveries = None
    if args.complete:
        profiles = {p["id"]: p for p in read(ROOT / "Sources/WinglightCore/Resources/Aircraft.json")}
        liveries = read(ASSETS / "Liveries/catalog.json")
        available.update(profiles)
        available.update(DEFAULTS)
        available.update(r["model"] for r in liveries if r.get("model"))
    selected = {k for k in available if k.partition("-")[0] in FAMILIES}
    if args.ids:
        selected = set()
        for key in args.ids:
            matches = {i for i in available if key == i or i.startswith(key + "-")}
            selected.update(matches or {key})
    results = []
    for name in sorted(selected):
        row = dict(id=name, errors=[], warnings=[])
        try:
            audit(name, row, profiles, liveries)
        except (OSError, ValueError, TypeError, KeyError, IndexError, struct.error) as error:
            row["errors"].append(f"{type(error).__name__}: {error}")
        results.append(row)
        print(f"{name}  {row.get('triangles', 0):,} triangles, "
              f"{len(row['errors'])} errors, {len(row['warnings'])} warnings", flush=True)
        for key in ("errors", "warnings"):
            for message in row[key]:
                print(f"  {key}: {message}", flush=True)
    errors = sum(len(r["errors"]) for r in results)
    warnings = sum(len(r["warnings"]) for r in results)
    report = dict(completeRequested=args.complete, checked=len(results), errors=errors,
                  warnings=warnings, models=results)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print(f"{len(results)} checked, {errors} errors, {warnings} warnings. {args.report}")
    return int(errors > 0 or not results)


if __name__ == "__main__":
    raise SystemExit(main())
