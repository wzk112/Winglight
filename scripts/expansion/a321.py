"""Rebuild the A321-200 with CFM56-5B, either wingtip fences or Sharklets.

Run .venv/bin/python scripts/expansion/a321.py from the project root.
Inputs, licenses and assumptions are described in ThirdParty/Expansion/a321/NOTES.md.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from convert_models import ROOT, DEST, read_ac, mesh, subdivide_surface, build_bvh
from expansion.a20n import repair_uv

SRC = ROOT / 'ThirdParty/Expansion/a321'
BODY = SRC / 'A320-family'
DONOR = ROOT / 'ThirdParty/A320'
LENGTH, WIDTH, TAIL = 44.51, 3.95, 12.45
AXIS, INLET = 5.75, 15.46
DOORS = {'DoorL1': 5.02, 'Cargo1': 8.16, 'DoorL2': 13.84, 'DoorL3': 24.79,
         'Cargo2': 29.62, 'Cargo3': 33.22, 'DoorL4': 36.58}
WINGS = {'a320.wings.ac', 'a320.winglets.ac'}


def center(v):
    return (v.min(0) + v.max(0)) * .5


def offsets(path):
    result = {}
    for item in ET.parse(path).findall('model'):
        key = item.findtext('name') or Path(item.findtext('path')).stem
        result[key] = np.array([float(item.findtext(f'offsets/{k}-m', '0'))
                                for k in ('x', 'z', 'y')]) * [1, 1, -1]
    return result


def seal_shell(objs):
    """Close the nose and cargo hatches at the matching AC perimeter vertices."""
    fus = next(o for o in objs if o['name'] == 'Fuselage')
    hull = fus['vertices']
    for obj in objs:
        if obj['name'] not in ('Nose', 'Cargo1', 'Cargo2', 'Cargo3'):
            continue
        edges = Counter(tuple(sorted((a, b))) for ring, _, _ in obj['faces']
                        for a, b in zip(ring, ring[1:]+ring[:1]))
        boundary = np.unique([edge for edge, n in edges.items() if n == 1])
        v = obj['vertices']
        errors = np.linalg.norm(v[boundary, None] - hull[None], axis=2)
        assert errors.min(1).max() < .009
        match = errors.argmin(1)
        v[boundary] = hull[match]
        if obj['name'] != 'Nose':
            continue
        # The donor places a flat bulkhead behind the separate radome.
        # Keeping that disc would pull in the rim during curvature refinement.
        cap = np.flatnonzero(np.linalg.norm(hull - [-.7681, -.2111, -.0019], axis=1) < .0001)
        assert len(cap) == 1 and len(boundary) == 32
        kept = [f for f in fus['faces'] if cap[0] not in f[0]]
        assert len(fus['faces']) - len(kept) == 32
        fused = np.vstack((hull, v))
        kept.extend(([i+len(hull) for i in ids], flags, uv) for ids, flags, uv in obj['faces'])
        fus.update(vertices=fused, faces=kept)
    objs[:] = [o for o in objs if o['name'] != 'Nose']


def airframe():
    """Keep donor apertures. Calibrate each station on both sides and all joins."""
    xml = offsets(BODY / 'XMLs/A321.xml')
    objs = []
    for path, key in [('a321.fuselage.ac', 'Fuselage'),
                      ('Wings/a320.wings.ac', 'a320.wings'),
                      ('Wings/a320.winglets.ac', 'Winglets'),
                      ('a320.hstab.ac', 'Horizontal Stabilizer'),
                      ('a320.vstab.ac', 'Vertical Stabilizer')]:
        for o in read_ac(BODY / 'Models' / path):
            name = o['name']
            if not o['faces'] or name.endswith('Int') or name == 'GearNWell':
                continue
            o['vertices'] += xml[key]
            part = 1 if key == 'Fuselage' else 3 if key == 'Vertical Stabilizer' else 2
            part = {'CockpitWindows': 5, 'CockpitFrame': 7, 'Windows': 13}.get(name, part)
            o.update(part=part, textureIndex=10 if o['texture'] else 0)
            objs.append(o)
    by_name = {o['name']: o['vertices'] for o in objs}
    hull = by_name['Fuselage']
    nose, tail = by_name['Nose'][:, 0].min(), hull[:, 0].max()
    original, calibrated = [nose], [0]
    for k, target in DOORS.items():
        points = by_name[k][:, 0]
        original.extend([points.min(), points.max()])
        calibrated.extend([target - np.ptp(points)/2, target + np.ptp(points)/2])
    original.append(tail)
    calibrated.append(LENGTH)
    barrel = hull[(hull[:, 0] > 5) & (hull[:, 0] < 11), 2]
    side_center, body_scale = center(barrel), WIDTH / np.ptp(barrel)
    tips = np.vstack([by_name['WingletL'], by_name['WingletR']])
    tail_scale = TAIL / np.ptp(np.vstack([o['vertices'] for o in objs if o['file']=='a320.hstab.ac'])[:, 2])
    wing_scale = 34.10 / np.ptp(tips[:, 2])

    def station(x):
        return np.interp(x, original, calibrated) - LENGTH / 2

    seal_shell(objs)
    for o in objs:
        v, f = o['vertices'], o['file']
        z = station(v[:, 0])
        if f in WINGS:
            # Both source fence objects are exactly mirrored. Wing roots are
            # offset by 1.9 mm in the original, just as the fuselage is.
            lateral = (v[:, 2] - (0 if f == 'a320.winglets.ac' else side_center)) * wing_scale
            # Apply the same spanwise correction to all adjacent control
            # surfaces. Match the aft station of the original tip fence.
            aft_delta = 26.72 - LENGTH/2 - station(tips[:, 0].max())
            z += aft_delta * np.clip((abs(lateral)-6.) / 10., 0, 1)
        elif f == 'a320.hstab.ac':
            lateral = v[:, 2] * tail_scale
        elif f == 'a320.vstab.ac':
            lateral = v[:, 2]
        else:
            lateral = (v[:, 2] - side_center) * body_scale
        o['vertices'] = np.column_stack([-lateral, v[:, 1], z])

    # Keep the flaps, hinges and doors closed. Smooth closed skin only, with
    # aperture boundaries and multi-object interfaces held by the shared tool.
    for o in objs:
        if o['name'] == 'Fuselage':
            subdivide_surface(o, 2)
        elif o['name'] == 'Belly':
            subdivide_surface(o, 1)
    # Catmull-Clark reduces the diameter of this low-order barrel. Bring the
    # common equator back to the reference diameter without disturbing the
    # windows, rudder or adjoining cargo hatches. Use the same map on doors.
    v = next(o['vertices'] for o in objs if o['name'] == 'Fuselage')
    fore = v[(v[:, 2] > -14) & (v[:, 2] < -10), 0]
    factor = WIDTH / np.ptp(fore)
    for o in objs:
        if o['file'] == 'a321.fuselage.ac':
            v = o['vertices']
            w = np.clip((v[:, 2] + 18) / 2, 0, 1) * np.clip((11 - v[:, 2]) / 4, 0, 1)
            v[:, 0] = np.sign(v[:, 0]) * np.maximum(abs(v[:, 0]), np.minimum(
                abs(v[:, 0]) * (1 + w * (factor-1)), WIDTH/2))
    return objs, station, xml


def engines():
    parts = []
    for o in read_ac(DONOR / 'CFM56.ac'):
        name = o['name']
        if not o['faces'] or any(s in name for s in ('Placards', 'Spinning', 'Actuators')):
            continue
        v = o['vertices']
        side = np.sign(v[:, 2].mean())
        lateral = v[:, 2] + side * (AXIS - 5.63082)
        z = v[:, 0] + 7.50198 + INLET - LENGTH / 2
        y = v[:, 1].copy()
        # Blend only the upper mounting surface into the donor wing underside.
        if name.startswith(('Pylon', 'EngineFairing')):
            y += .135 * np.clip((v[:, 1] + 1.22) / .30, 0, 1)
        o['vertices'] = np.column_stack([-lateral, y, z])
        part = 6 if name.startswith('FanL') else 8 if name.startswith('Intake') else 4
        o.update(part=part, textureIndex=11 if o['texture']=='engine-CFM56.png' else 0)
        if name.startswith(('EngineCFM', 'Intake')):
            subdivide_surface(o, 1)
        parts.append(o)
    return parts


def boundary_loop(obj, mask):
    """Walk one open airfoil perimeter from the leading edge along its top."""
    edges = Counter(tuple(sorted((a, b))) for f, _, _ in obj['faces']
                    for a, b in zip(f, f[1:] + f[:1]))
    links = defaultdict(list)
    for (i, j), n in edges.items():
        if n == 1 and mask[i] and mask[j]:
            links[i].append(j)
            links[j].append(i)
    assert links and all(len(v) == 2 for v in links.values())
    v = obj['vertices']
    first = min(links, key=lambda i: v[i, 2])
    path = [first, max(links[first], key=lambda i: v[i, 1])]
    while True:
        nxt, = [i for i in links[path[-1]] if i != path[-2]]
        if nxt == first:
            break
        assert nxt not in path
        path.append(nxt)
    assert len(path) == len(links)
    return v[path]


def cuff(inner, outer, side):
    """Loft a short transition ring between the two unequal AC wing sections."""
    def distances(loop):
        d = np.linalg.norm(np.roll(loop, -1, axis=0)-loop, axis=1)
        return np.r_[0., np.cumsum(d) / d.sum()]
    a, b = distances(inner), distances(outer)
    ni, no = len(inner), len(outer)
    i = j = 0
    faces = []
    while i < ni or j < no:
        tri = [i % ni, ni + j % no]
        if j == no or (i < ni and a[i+1] <= b[j+1]):
            i += 1
            tri.append(i % ni)
        else:
            j += 1
            tri.append(ni + j % no)
        faces.append((tri if side < 0 else tri[::-1], 16, [[0, 0]] * 3))
    return dict(name='TipJoin' + ('R' if side > 0 else 'L'), file='Winglight',
                vertices=np.vstack((inner, outer)), faces=faces, texture='',
                textureIndex=0, part=2, crease=45.)


def tip_artwork(tip, donor):
    """Clip long panels at all four swatch borders before remapping their UVs.

    Several Sharklet polygons run from its bend to its tip. Simply clamping
    each endpoint folds that entire span into the narrow artwork square.
    """
    vertices = tip['vertices'].tolist()
    faces = []
    for ids, flags, _ in tip['faces']:
        q = donor[ids]
        if q[:, 1].mean() < .58 or np.mean(q[:, 0] - (1.61 + .99*q[:, 1])) < .045:
            faces.append((ids, flags, [[.55, .042]]*len(ids)))
            continue
        u = 101 + (q[:, 0] - 3.48)*171
        v = 500 - (q[:, 1] - 1.455)*171
        polys = [np.column_stack((tip['vertices'][ids], u, v))]
        for dim, edge in ((3, 6), (3, 196), (4, 405), (4, 595)):
            divided = []
            for poly in polys:
                if poly[:, dim].min() >= edge or poly[:, dim].max() <= edge:
                    divided.append(poly)
                    continue
                low, high = [], []
                for a, b in zip(poly, np.roll(poly, -1, axis=0)):
                    if a[dim] <= edge:
                        low.append(a)
                    if a[dim] >= edge:
                        high.append(a)
                    if (a[dim] - edge) * (b[dim] - edge) < 0:
                        t = (edge-a[dim]) / (b[dim]-a[dim])
                        point = a + t*(b-a)
                        low.append(point)
                        high.append(point)
                divided.extend([np.asarray(low), np.asarray(high)])
            polys = divided
        for poly in polys:
            index = len(vertices)
            vertices.extend(poly[:, :3].tolist())
            uv = np.clip(poly[:, 3:], [6, 405], [196, 595]) / 1024
            faces.append((list(range(index, len(vertices))), flags, uv.tolist()))
    tip.update(vertices=np.asarray(vertices), faces=faces)


def sharklet(original_tip):
    new_tip = next(o for o in read_ac(DONOR / 'A320-216.ac') if o['name'] == 'Sharklet')
    v = new_tip['vertices']
    wing = original_tip['vertices']
    new_side = v[:, 2] - center(v[:, 2])
    root = np.min(abs(new_side))
    old_root = np.min(abs(wing[:, 0]))
    near = abs(new_side) < root + .025
    old = wing[abs(wing[:, 0]) < old_root + .025]
    # Register the new root in chord and thickness to the final wing section,
    # then fade that small correction towards the tip.
    distance = abs(new_side) - root
    x = -np.sign(new_side) * np.interp(distance, [0, distance.max()], [old_root+.048, 17.9])
    y = v[:, 1] + center(old[:, 1]) - center(v[near, 1])
    z = v[:, 0] - v[near, 0].min() + old[:, 2].min()
    z += (v[:, 0] - v[near, 0].min()) * (np.ptp(old[:, 2])/np.ptp(v[near, 0])-1) * np.clip(1-distance/.4, 0, 1)
    z += (27.72 - LENGTH/2 - z.max()) * distance/distance.max()
    new_tip.update(vertices=np.column_stack((x, y, z)), part=2, textureIndex=10)
    seams = []
    for side in (-1, 1):
        a = boundary_loop(original_tip, abs(side * wing[:, 0] - old_root) < .025)
        b = boundary_loop(new_tip, abs(side * x - (old_root+.048)) < .025)
        seams.append(cuff(a, b, side))

    tip_artwork(new_tip, v)
    return [new_tip, *seams]


def ray_station(data, fixed, axis, outward):
    """Outermost intersection of the rendered skin at a lamp reference."""
    tri = data[:, :3].reshape(-1, 3, 3).astype(float)
    cols = [i for i in range(3) if i != axis]
    a, b, c = tri.transpose(1, 0, 2)
    b, c = b - a, c - a
    p = fixed - a[:, cols]
    def cross(v, w):
        return v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0]
    d = cross(b[:, cols], c[:, cols])
    valid = abs(d) > 1e-10
    d[~valid] = 1.
    u, v = cross(p, c[:, cols]) / d, cross(b[:, cols], p) / d
    valid &= (u >= -1e-6) & (v >= -1e-6) & (u+v <= 1.000001)
    stations = (a[:, axis] + b[:, axis]*u + c[:, axis]*v)[valid]
    if not len(stations):
        raise ValueError((fixed, axis))
    return float(np.max(stations * outward) * outward)


def emitters(data, is_sl, station, xml):
    def skin(x, z, side):
        return [x, ray_station(data, [x, z], 1, side) + side*.035, float(z)]
    lamps = {
        'upper': skin(0, station(xml['Top beacon light'][0]), 1),
        'lower': skin(0, station(xml['Bottom beacon light'][0]), -1),
        'logo': skin(2.3, station(38.65), 1),
        'logoTarget': [0, 5.25, float(station(38.75))],
        'tail': [0, 1.07, LENGTH/2 + .032],
    }
    x = abs(xml['Starboard landing light'][2])
    # The original XML coordinates sit slightly ahead of the wing. March down
    # the local chord until the entire aperture is under its lower surface.
    for delta in np.arange(0, .61, .025):
        try:
            lamps['landing'] = skin(x, station(xml['Starboard landing light'][0]) + delta, -1)
            break
        except ValueError:
            pass
    assert 'landing' in lamps
    if is_sl:
        # Corresponding donor lens assemblies are at the leading edge of
        # the tip and the rising bend. Place emitters outside their housing.
        t = data[(data[:, 0] > 16.33) & (data[:, 0] < 16.42), 2].min()
        lamps['nav'] = [16.55, .257, float(t+.015)]
        lamps['strobe'] = [17.20, .647, float(t+.79)]
    else:
        aft = 26.72 - LENGTH/2
        lamps['nav'] = [16.97, .299, aft-1.525]
        lamps['strobe'] = [17.02, .299, aft-1.395]
    return lamps


def generate():
    for source in json.loads((SRC / 'sources.json').read_text()):
        path = ROOT / source['path']
        if hashlib.sha256(path.read_bytes()).hexdigest() != source['sha256']:
            raise ValueError(f'Unexpected A321 source data at {path}')
    objects, station, xml = airframe()
    tip = next(o for o in objects if o['name'] == 'Wingtips')
    fixed = [o for o in objects if o['name'] not in ('Wingtips', 'WingletL', 'WingletR')]
    fences = [o for o in objects if o['name'] in ('Wingtips', 'WingletL', 'WingletR')]
    base_data, base_audit = mesh(fixed + engines(), 'generic')
    for is_sl, tip_objs in [(False, fences), (True, sharklet(tip))]:
        ident = 'a321-cfm-sl' if is_sl else 'a321-cfm'
        span = 35.80 if is_sl else 34.10
        tip_data, tip_audit = mesh(tip_objs, 'generic')
        data = np.vstack([base_data, tip_data])
        repaired = repair_uv(data)
        assert np.isfinite(data).all() and np.all(abs(np.linalg.norm(data[:, 4:7], axis=1)-1)<.02)
        p = data[:, :3]
        fwd = p[(p[:, 2] < -10) & (p[:, 2] > -14) & (data[:, 15] == 1)]
        tail = p[p[:, 2] > 14]
        fan = p[(data[:, 15] == 6) & (p[:, 0] > 0)]
        engine_xy = center(fan)[:2]
        lip = p[data[:, 15] == 8]
        constraints = [
            ('length', LENGTH, np.ptp(p[:, 2])), ('span', span, np.ptp(p[:, 0])),
            ('bodyWidth', WIDTH, np.ptp(fwd[:, 0])), ('tailSpan', TAIL, np.ptp(tail[:, 0])),
            ('engineOffset', AXIS, engine_xy[0]), ('engineStation', INLET, lip[:, 2].min()+LENGTH/2),
            ('wingtipAftStation', 27.72 if is_sl else 26.72, tip_data[:, 2].max()+LENGTH/2)]
        for o in fixed:
            if o['name'] in DOORS:
                constraints.append((o['name'], DOORS[o['name']], center(o['vertices'])[2]+LENGTH/2))
        assert all(abs(t-a)<.005 for _, t, a in constraints), constraints
        lights = emitters(data, is_sl, station, xml)
        profile = dict(id=ident, aircraft='a321', family='a321', engine='cfm',
                       wingtip='sharklet' if is_sl else 'fence', length=LENGTH,
                       span=span, bodyWidth=WIDTH, tailSpan=TAIL, engineXY=engine_xy.tolist(),
                       bodyCenterY=-.094, finHeight=float(p[:, 1].max()), lights=lights,
                       textureSlots=['paint', 'engine'], triangles=len(data)//3, vertices=len(data),
                       sha256=hashlib.sha256(data.tobytes()).hexdigest(),
                       constraints=[dict(name=n, target=t, actual=float(a)) for n, t, a in constraints],
                       engineName='CFM56-5B', repairedDegenerateUVs=repaired, objects=base_audit+tip_audit)
        path = DEST / (ident+'.mesh')
        path.write_bytes(data.tobytes())
        build_bvh(data, path.with_suffix('.bvh'))
        path.with_suffix('.json').write_text(json.dumps(profile, indent=2)+'\n')
        print(ident, profile['triangles'], constraints, lights, flush=True)


if __name__ == '__main__':
    generate()
