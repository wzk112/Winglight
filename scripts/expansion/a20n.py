"""Convert the two FlightGear A320neo assemblies into Winglight buffers.

Run from the project root with .venv/bin/python scripts/expansion/a20n.py.
The assembly paths and geometric references are documented in
ThirdParty/Expansion/a20n/NOTES.md.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from convert_models import (DEST, ROOT, add_glazing_rebates, build_bvh, mesh,
                            read_ac, selected, subdivide_surface)

BASE = ROOT / "ThirdParty/A320"
SRC = ROOT / "ThirdParty/Expansion/a20n"
LENGTH, SPAN, TAIL, WIDTH = 37.57, 35.80, 12.45, 3.95
AXIS, INLET = 5.75, 11.14
BODY_Y = -0.12
SLOTS = ["paint", "engine", "Static-Elements.png"]
STABS = {"Hstabs", "ElevatorL", "ElevatorR"}
# Airbus Airport and Maintenance Planning, sections 2-2-0 and 2-12-0.
SPECS = {
    "pw": dict(file="PW1100G.ac", assembly="A320neo-PW.xml",
               name="PW1100G", width=2.67, height=2.60, length=5.09),
    "leap": dict(file="CFMLEAP1A.ac", assembly="A320neo-CFM.xml",
                 name="CFM LEAP-1A", width=2.60, height=2.52, length=5.44),
}


def validate_sources():
    for record in json.loads((SRC / "sources.json").read_text()):
        path = SRC / record["name"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"], path
    # Both engine containers and the common fuselage are raised together.
    common = ET.parse(BASE / "A320-common.xml")
    for spec in SPECS.values():
        xml = ET.parse(SRC / spec["assembly"])
        engine = next(m for m in xml.findall("model") if m.findtext("name").startswith("Engines"))
        assert common.findtext("offsets/z-m") == engine.findtext("offsets/z-m")
        child = ET.parse(SRC / Path(engine.findtext("path")).name)
        assert Path(child.findtext("path")).name == spec["file"]


def airframe():
    objects = [o for o in read_ac(BASE / "A320-216.ac")
               if (o["name"] == "Sharklet" or selected(o, "airbus"))
               and o["name"] != "WingtipFence"]
    assert not any("navglass" in o["name"] for o in objects)
    # The lens bulbs are part of the fuselage and Sharklet objects rather
    # than separate meshes. Their AC materials have trans=1. Keep the metal
    # mounts but do not turn these transparent bulbs into opaque occluders.
    source = (BASE / "A320-216.ac").read_text()
    for o in objects:
        if o["name"] not in ("Fuselage", "Sharklet"):
            continue
        block = next(b for b in source.split("OBJECT poly")
                     if 'name "' + o["name"] + '"' in b)
        mats = [int(mat) for flags, mat, count in
                re.findall(r'SURF\s+(\S+)\s+mat\s+(\d+)\s+refs\s+(\d+)', block)
                if int(flags, 0) & 15 == 0 and int(count) >= 3]
        assert len(mats) == len(o["faces"])
        o["faces"] = [f for f, mat in zip(o["faces"], mats) if mat not in (2, 4, 6, 7)]
        clean_vertices(o)
    fuselage = next(o["vertices"] for o in objects if o["name"] == "Fuselage")
    forward = fuselage[(fuselage[:, 0] > -13) & (fuselage[:, 0] < -10)]
    sharklet = next(o["vertices"] for o in objects if o["name"] == "Sharklet")
    horizontal = np.vstack([o["vertices"] for o in objects if o["name"] in STABS])
    h_center = (horizontal[:, 2].max() + horizontal[:, 2].min()) / 2
    h_scale = TAIL / np.ptp(horizontal[:, 2])
    body_center = (forward[:, 2].max() + forward[:, 2].min()) / 2
    wing_center = (sharklet[:, 2].max() + sharklet[:, 2].min()) / 2
    body_factor = WIDTH / np.ptp(forward[:, 2])
    half = np.ptp(sharklet[:, 2]) / 2
    longitudinal = LENGTH / np.ptp(fuselage[:, 0])
    # Keep the same continuous span mapping for slats, ailerons and wing skin.
    # The 16.29 m station marks the start of the upturned tip.
    wing_root = 5.630
    wing_knee = 16.295
    tip_sweep = 23.45 - LENGTH / 2 - longitudinal * sharklet[:, 0].max()
    tip_rise = 2.43 - np.ptp(sharklet[:, 1])
    for o in objects:
        n = o["name"]
        x, y, z = o["vertices"].T
        if n in STABS:
            side = (z - h_center) * h_scale
        else:
            center = np.interp(abs(z), [2.18, 4], [body_center, wing_center])
            mag = abs(z - center)
            side = np.sign(z - center) * np.interp(
                mag, [0, 2.18, wing_root, wing_knee, half],
                [0, 2.18 * body_factor, AXIS, 16.29, SPAN / 2])
        tip = np.clip((abs(side) - 16.29) / (SPAN / 2 - 16.29), 0, 1)
        o["vertices"] = np.column_stack((-side, y + tip_rise * tip,
                                         x * longitudinal + tip_sweep * tip))
        if n in {"LightWingL", "LightWingR"}:
            # Evaluate the deployed 90° pose of each fuselage.xml lamp
            # around its real hinge. A stowed housing points at the ground
            # and the forward beam intersects the wing root.
            hinge_z = -2.11118 * longitudinal
            hinge_y = -1.57986
            v = o["vertices"]
            v[:, 1], v[:, 2] = (hinge_y - (v[:, 2] - hinge_z) - .018,
                                hinge_z + (v[:, 1] - hinge_y))
        o["textureIndex"] = {"Fuse-Main.png": 10, "Static-Elements.png": 12,
                             "": 0}[o["texture"]]
        if n.startswith(("DoorHinge", "Static-Elements")):
            o["part"] = 2
        if n.startswith(("Cargo", "Avionics", "ApuFlap", "Outflow", "GPUService", "RatDoor")):
            o["part"] = 1
        if "wiper" in n.lower() or n == "Windsheild":
            o["textureIndex"] = 0
    add_glazing_rebates(objects, "airbus")
    for o in objects:
        n = o["name"]
        levels = 2 if n == "Fuselage" else 1 if n.startswith("Door") else 0
        if levels:
            subdivide_surface(o, levels)
    # Measure the roof after subdivision, since its height between control
    # stations differs from the unsmoothed hull. Keep the fin root fixed.
    shell = next(o["vertices"] for o in objects if o["name"] == "Fuselage")
    crown = shell[(shell[:, 2] > -13) & (shell[:, 2] < -10), 1].max()
    fin = max(o["vertices"][:, 1].max() for o in objects)
    for o in objects:
        if o["name"] in {"Fuselage", "Rudder"}:
            v = o["vertices"]
            mask = (v[:, 2] > 9) & (v[:, 1] > crown)
            v[mask, 1] = crown + (v[mask, 1] - crown) * 5.87 / (fin - crown)
    data, audit = mesh(objects, "generic")
    # On the top of the fin, two strips of native UVs are folded over.
    # Continue the affine V gradient fitted to the intact side skins. Limit
    # the adjustment to the paint islands, excluding the tip hardware.
    tri = data.reshape(-1, 3, 16)
    x, y, z = tri[:, :, :3].transpose(2, 0, 1)
    left = x.mean(axis=1)[:, None] < 0
    u, v = tri[:, :, 12:14].transpose(2, 0, 1) * 1200
    us = 31.9433 * z + .00755 * y + 602.2263
    vs = .01712 * z - 32.46494 * y + 816.87645
    us = np.where(left, us, 2097.489 - us)
    vs = np.where(left, vs, 1282.862 - vs)
    skin = (tri[:, :, 15] == 1) & (tri[:, :, 14] == 10) & (y > 2.6) & (z > 10)
    matched = skin & (abs(u - us) < np.where(y > 6.6, 3, 1)) & (abs(v - vs) < 32)
    tri[:, :, 13][matched] = vs[matched] / 1200
    return data, audit


def antenna_fit(data, audit, key):
    """Follow JA212A's aft-only XML option and the JA201P photo profile."""
    omit = {"Antenna1"} if key == "pw" else {"Antenna1", "Antenna2"}
    keep, parts, idx = [], [], 0
    for record in audit:
        end = idx + record["triangles"] * 3
        if record["name"] not in omit:
            keep.append(data[idx:end])
            parts.append(record)
        idx = end
    return np.vstack(keep), parts


def clean_vertices(o):
    """Trim unreferenced AC vertices before axis and envelope measurements."""
    used = np.unique([j for ids, _, _ in o["faces"] for j in ids])
    if len(used) == len(o["vertices"]):
        return
    new = {i: k for k, i in enumerate(used)}
    o["vertices"] = o["vertices"][used]
    o["faces"] = [([new[j] for j in ids], f, uv) for ids, f, uv in o["faces"]]


def engines(spec):
    objects = [o for o in read_ac(SRC / spec["file"])
               if o["texture"].startswith("engine-") and "Spinning" not in o["name"]]
    for o in objects:
        clean_vertices(o)
    for sign in (-1, 1):
        group = [o for o in objects if np.sign(o["vertices"][:, 2].mean()) == sign]
        fan = next(o["vertices"] for o in group if o["name"].startswith("Fan"))
        center = (fan.max(0) + fan.min(0)) / 2
        cowl = next(o["vertices"] for o in group if o["name"].startswith("Engine")
                    and not o["name"].endswith("Inner"))
        inlet = next(o["vertices"][:, 0].min() for o in group if o["name"].startswith("Intake"))
        end = max(o["vertices"][:, 0].max() for o in group if not o["name"].startswith("Pylon"))
        # Alter cowl thickness only outside the swept blade radius. Regardless of
        # slight asymmetries in the source mounts, the two fans remain circular.
        dx = (spec["width"] - np.ptp(cowl[:, 2])) / 2
        dy = (spec["height"] - np.ptp(cowl[:, 1])) / 2
        cy = BODY_Y - 3.38 - (cowl[:, 1].min() - center[1] - dy)
        def shift(q, axis, delta):
            bound = np.where(q > 0, cowl[:, axis].max() - center[axis],
                             center[axis] - cowl[:, axis].min())
            return q + np.sign(q) * delta * np.clip((abs(q) - 1.04) / (bound - 1.04), 0, 1)
        for o in group:
            n = o["name"]
            x, y, z = o["vertices"].T
            lateral = shift(z - center[2], 2, dx) + sign * AXIS
            up = shift(y - center[1], 1, dy) + cy
            aft = (x - inlet) * spec["length"] / (end - inlet) + INLET - LENGTH / 2
            if n.startswith("Pylon"):
                # Blend back onto the original wing attachment at the top.
                t = np.clip((y + 1.05) / .20, 0, 1) * np.clip((x + 4.30) / 1.3, 0, 1)
                up += t * (y - up)
                aft += t * (x * LENGTH / 37.6058 - aft)
            o["vertices"] = np.column_stack((-lateral, up, aft))
            o["part"] = 6 if n.startswith("Fan") else 8 if n.startswith("Intake") else 4
            o["textureIndex"] = 11
            if n.startswith(("Intake", "Engine")) and not n.endswith("Inner"):
                subdivide_surface(o, 2)
            elif n.startswith("Reverser") and not n.endswith("Inner"):
                subdivide_surface(o, 1)
    data, audit = mesh(objects, "generic")
    fan = data[data[:, 15] == 6, :2]
    return data, audit, [AXIS, float((fan[:, 1].max() + fan[:, 1].min()) / 2)]


def lamps(air):
    # Wing lights use the A320-common.xml "ALS sharklet" stations as the
    # starting point. Clear the actual leading edge by a small lens offset.
    def surface(p, axis, side):
        pts = air[:, :3].reshape(-1, 3, 3)
        a, b, c = pts.transpose(1, 0, 2)
        i, j = (axis + 1) % 3, (axis + 2) % 3
        ab, ac, ad = b - a, c - a, p - a
        det = ab[:, i] * ac[:, j] - ab[:, j] * ac[:, i]
        m = abs(det) > 1e-9
        u = (ad[m, i] * ac[m, j] - ad[m, j] * ac[m, i]) / det[m]
        v = (ab[m, i] * ad[m, j] - ab[m, j] * ad[m, i]) / det[m]
        mask = (u >= 0) & (v >= 0) & (u + v <= 1)
        heights = (a[m, axis] + u * ab[m, axis] + v * ac[m, axis])[mask]
        if len(heights):
            p[axis] = float(side * max(side * p[axis], float((side * heights).max()) + .035))
        return p
    return {
        "nav": surface([16.38, .317, 1.53], 2, -1),
        "strobe": surface([17.14, .72, 2.33], 2, -1),
        "upper": surface([0, 2.01, -3.58], 1, 1),
        "lower": surface([0, -2.58, -3.97], 1, -1),
        "landing": [2.224, -1.74, -2.167],
        "tail": [0, .67, LENGTH / 2 + .055],
        "logo": surface([2.3, 0.25, 14.5], 1, 1),
        "logoTarget": [0, 5.3, 16.0],
    }


def repair_uv(data):
    """Preserve the sampled swatches while providing finite UE tangent bases.

    AC3D supports sampling a single texel or line, e.g. on blade edges and
    tiny internal details. glTF importers may rebuild tangents by dividing
    by UV area. Expand only degenerate UVs by <= 1/8 texel of an 8K atlas.
    Existing two-dimensional UV islands stay in place.
    """
    tri = data.reshape(-1, 3, 16)
    mask = tri[:, 0, 14] >= 10
    tex = tri[mask, :, 12:14].astype(float)
    eps = 1 / 65536
    # Winglight and GLB use clamp-to-edge addressing. Move isolated points
    # beyond the atlas edge onto the same edge pixel before lifting them.
    a, b, c = tex.transpose(1, 0, 2)
    u, v = (b - a).T
    s, t = (c - a).T
    bad = np.abs(u*t - v*s) < 1e-12
    flat = np.clip(tex[bad], eps, 1-eps)
    edges = np.roll(flat, -1, axis=1) - flat
    lengths = np.linalg.norm(edges, axis=2)
    longest = np.argmax(lengths, axis=1)
    rows = np.arange(len(flat))
    size = lengths[rows, longest]
    point = size < eps
    flat[point, 1] = flat[point, 0] + [eps, 0]
    flat[point, 2] = flat[point, 0] + [0, eps]
    # Retain both ends of a collapsed line, shift the third point
    # perpendicularly away from it by a fraction of a source pixel.
    lines = rows[~point]
    i = longest[lines]
    delta = edges[lines, i] / size[lines, None]
    flat[lines, (i+2) % 3] += np.column_stack((-delta[:, 1], delta[:, 0])) * eps
    tri[np.flatnonzero(mask)[bad], :, 12:14] = flat
    return int(bad.sum())


def check(data, audit, spec, axis):
    """Inspect final render triangles, not only the AC control hull."""
    assert np.isfinite(data).all()
    assert np.all(abs(np.linalg.norm(data[:, 4:7], axis=1) - 1) < .002)
    assert set(data[:, 14]) == {0, 10, 11, 12}
    assert not np.ptp(data[:, 14:].reshape(-1, 3, 2), axis=1).any()
    assert len(data) == sum(o["triangles"] * 3 for o in audit)
    views = {}
    start = 0
    for o in audit:
        end = start + o["triangles"] * 3
        views[o["name"]] = data[start:end, :3]
        start = end
    assert "WingtipFence" not in views and "Sharklet" in views
    fore = views["Fuselage"]
    fore = fore[(fore[:, 2] > -13) & (fore[:, 2] < -10)]
    tail = np.vstack([views[n] for n in sorted(STABS)])
    checks = []
    def measure(name, expected, actual):
        actual = float(actual)
        checks.append(dict(name=name, target=expected, actual=actual))
        if abs(expected - actual) >= .005:
            raise ValueError(checks[-1])
    measure("length", LENGTH, np.ptp(data[:, 2]))
    measure("span", SPAN, np.ptp(data[:, 0]))
    measure("bodyWidth", WIDTH, np.ptp(fore[:, 0]))
    measure("tailSpan", TAIL, np.ptp(tail[:, 0]))
    measure("finAboveCrown", 5.87, data[:, 1].max() - fore[:, 1].max())
    measure("sharkletAftFromNose", 23.45, views["Sharklet"][:, 2].max() + LENGTH / 2)
    for sign, side in [(-1, "L"), (1, "R")]:
        fan = data[(data[:, 15] == 6) & (sign * data[:, 0] > 0)]
        assert np.all(fan[:, 11] == sign) and np.all(fan[:, 14] == 11)
        xy = (fan[:, :2].min(0) + fan[:, :2].max(0)) / 2
        assert np.linalg.norm(xy - [sign * axis[0], axis[1]]) < .002
        measure("engineAxis" + side, AXIS, abs(xy[0]))
        shell = data[(data[:, 15] == 8) & (sign * data[:, 0] > 0)]
        measure("inletFromNose" + side, INLET, shell[:, 2].min() + LENGTH / 2)
        outer = next(p for n, p in views.items() if n.startswith("Engine") and n.endswith(side))
        measure("cowlWidth" + side, spec["width"], np.ptp(outer[:, 0]))
        measure("cowlHeight" + side, spec["height"], np.ptp(outer[:, 1]))
        assembly = np.vstack([p for n, p in views.items()
                              if n.startswith(("Engine", "Exhaust", "Intake"))
                              and sign * p[:, 0].mean() > 0])
        measure("nacelleLength" + side, spec["length"], np.ptp(assembly[:, 2]))
    return checks


def build(keys):
    validate_sources()
    frame, frame_audit = airframe()
    lights = lamps(frame)
    for key in keys:
        spec = SPECS[key]
        body, body_audit = antenna_fit(frame, frame_audit, key)
        engine, engine_audit, axis = engines(spec)
        data = np.vstack([body, engine])
        fixed = repair_uv(data)
        audit = body_audit + engine_audit
        dimensions = check(data, audit, spec, axis)
        ident = "a20n-" + key
        path = DEST / (ident + ".mesh")
        path.write_bytes(data.tobytes())
        build_bvh(data, path.with_suffix(".bvh"))
        shutil.copyfile(DEST / "airbus-windows.png", DEST / (ident + "-windows.png"))
        report = dict(id=ident, aircraft="a20n", family="a320", engine=key,
                      length=LENGTH, span=SPAN, bodyWidth=WIDTH, tailSpan=TAIL,
                      engineXY=axis, bodyCenterY=BODY_Y, finHeight=float(data[:, 1].max()),
                      lights=lights, textureSlots=SLOTS, triangles=len(data)//3,
                      vertices=len(data), sha256=hashlib.sha256(data.tobytes()).hexdigest(),
                      constraints=dimensions, objects=audit, engineName=spec["name"],
                      repairedDegenerateUVs=fixed)
        path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
        print(ident, report["triangles"], "triangles", len(dimensions), "checks", axis, flush=True)


if __name__ == "__main__":
    build(sys.argv[1:] or list(SPECS))
