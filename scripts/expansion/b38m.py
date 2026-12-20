"""Winglight 737-8 exterior. Aircraft coordinates are right, up, aft in metres."""
from pathlib import Path
import hashlib
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'ThirdParty/Expansion/b38m'
OUT = ROOT / 'Sources/Winglight/Resources/Models'
CACHE = ROOT / '.build/expansion/b38m'
sys.path[:0] = [str(ROOT / 'scripts'), str(SRC), str(Path(__file__).resolve().parent)]
from convert_models import read_ac, mesh, build_bvh, subdivide_surface

ID = 'b38m-leap'
SHA = '4b3ea8f7e39faff3449b42f69ed547f830a7bc2dba6ed2513f77c8613d8ef172'
L, W, B, H, T, FL = 39.47, 35.92, 3.76, 4.01, 14.35, 39.12
AXIS = [4.82, -1.70]
INLET = 13.00
CY = (.12774 + 4.16213) / 2
NOSE, APU, AFT = -17.91117, 20.98185, 21.35004
# FlightGear artwork uses one continuous fuselage including the centre fairing.
# Use the uninterrupted forebody for beam, never the wing-body fillet.
YS = H / (4.16213 - .12774)
XS = B / (2 * 1.87567)
ZS = FL / (APU - NOSE)
TAIL_SCALE = T / (2 * 7.24703)


def position(vertices, name):
    a, h, lateral = vertices.T
    w = abs(lateral)
    # Match the axes of the inboard slats and pylon skirt, keeping the wing
    # junctions and all shared vertices welded. Stabilizers have separate spans.
    x = np.interp(w, [0, 2.12, 5.03, 16.93443, 18.08693],
                  [0, 2.12*XS, 4.82, 16.65, W/2])
    y = (h-CY)*YS
    s = (a-NOSE)*ZS
    if name.startswith(('elevator.', 'h-stab.', 'hstab.')):
        x = w * TAIL_SCALE
        s = (a-APU)*(L-FL)/(AFT-APU) + FL
        # Only the final 37 cm need the separate endpoint constraint.
        s = np.where(a <= APU, (a-NOSE)*ZS, s)
    if name.startswith(('v-stab', 'rudder', 'sensor.v-stab')):
        y -= .046 * np.clip((h-4.16)/7.1, 0, 1)
    if name.startswith(('wing.', 'winglet.', 'aileron.', 'flap.', 'slat.',
                        'spoiler.', 'light.nav', 'light.strobe', 'light.landing')):
        # Sweep reference is the aft end of the advanced-technology winglet.
        # Use one shared deformation for moving surfaces, skins and light bases.
        u = np.clip((w-2.12)/(16.93443-2.12), 0, 1)
        s += (25.34-(7.80234-NOSE)*ZS)*u
        f = np.clip((w-16.93443)/.85, 0, 1)
        y += f * (np.interp(h,[1.90181,2.62,4.73810],[-.21,.48,2.71])-y)
    return np.column_stack([-np.sign(lateral)*x, y, s-L/2])


def part(n):
    if n in ('fuselage', 'gpu.cover', 'apu.cover', 'press.cover') or n.startswith(
            ('cargo.door', 'nlg.door')) or (n.startswith('door.') and not n.endswith('handle')):
        return 1
    if n in ('v-stab', 'rudder'):
        return 3
    if n == 'windshield':
        return 5
    if n == 'windshield-frame':
        return 7
    if n.startswith(('wiper.', 'mlg.tire', 'press.intake', 'apu.intake', 'apu.exhaust')):
        return 9
    if '.chrome' in n or n.endswith('-handle') or n == 'sensors':
        return 12
    return 2


def selected(n):
    if n.startswith('nlg.'):
        return n.startswith('nlg.door')
    if n.startswith('mlg.'):
        return n.startswith(('mlg.cover', 'mlg.tire', 'mlg.bay'))
    if n.startswith('gpu.'):
        return n == 'gpu.cover'
    return n not in ('cabin', 'cargo.bay') and not n.startswith(
        ('placards.', 'light.', 'static.', 'n1.', 'n2.'))


def retract(name, v, xml):
    """Preserve the visible underside of the stowed main tires (737 open wells)."""
    if not name.startswith('mlg.tire'):
        return v
    anim = next(a for a in xml.findall('animation')
                if name in [i.text for i in a.findall('object-name')]
                and a.findtext('type') == 'rotate'
                and a.findtext('property', '').endswith('position-norm'))
    c = anim.find('center')
    pivot = np.array([float(c.findtext('x-m')), float(c.findtext('z-m')), -float(c.findtext('y-m'))])
    angle = np.deg2rad(float(anim.findtext('interpolation/entry/dep')))
    co, si = np.cos(angle), np.sin(angle)
    rot = np.array([[1,0,0], [0,co,-si], [0,si,co]])
    return (v-pivot) @ rot.T + pivot


def airframe(levels):
    source = SRC / '737-8.ac'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == SHA
    objects = read_ac(source)
    xml = ET.parse(SRC / '737-common.xml')
    out, lamps = [], {}
    for o in objects:
        n = o['name']
        if n.startswith('light.'):
            lamps[n] = position(o['vertices'], n)
        if not o['faces'] or not selected(n):
            continue
        if n == 'windshield':
            # Exterior six glass panes; do not duplicate the inner faces.
            o['faces'] = o['faces'][:6]
        o['vertices'] = position(retract(n, o['vertices'], xml), n)
        o['part'] = part(n)
        o['textureIndex'] = 0
        if n == 'fuselage' and levels:
            subdivide_surface(o, levels)
        if n.startswith('door.') and not n.endswith('handle') and levels:
            subdivide_surface(o, 1)
        out.append(o)
    return out, lamps


def pylons():
    # Closed loft through the MAX pylon's leading fairing, wing saddle and
    # aft boat-tail. Stations relative to the foremost LEAP inlet plane.
    # Columns: aft, lower skin, upper skin (both relative to axis), half-width.
    profile = np.array([
        [1.32,1.16,1.24,.045], [1.40,1.12,1.285,.14],
        [1.56,1.09,1.335,.222], [1.84,1.04,1.355,.275],
        [2.25,.98,1.34,.306], [2.72,.91,1.303,.32],
        [3.10,.84,1.25,.334], [3.42,.72,1.205,.326],
        [3.65,.61,1.178,.293], [3.89,.56,1.16,.266],
        [4.18,.47,1.145,.239], [4.42,.40,1.125,.212],
        [4.69,.35,1.115,.188], [5.09,.31,1.11,.154],
        [5.47,.33,1.10,.133], [5.95,.405,1.086,.118],
        [6.33,.52,1.05,.091], [6.66,.675,.98,.067],
        [6.80,.775,.925,.046], [6.87,.831,.87,.018],
    ])
    count = 32
    a = np.arange(count)*2*np.pi/count
    def corner(f):
        return np.sign(f)*np.abs(f)**.60
    cos, sin = corner(np.cos(a)), corner(np.sin(a))
    for side in [-1,1]:
        rows = []
        for station,lo,hi,half in profile:
            rows.append(np.array([side*AXIS[0]+half*cos,
                                  AXIS[1]+(lo+hi)/2+sin*(hi-lo)/2,
                                  np.full(count,INLET-L/2+station)]).T)
        faces = []
        for j in range(len(rows)-1):
            for k in range(count):
                a, b = j*count+k, j*count+(k+1)%count
                faces.append(([a,b,b+count,a+count], 16, [[0.,0.]]*4))
        faces += [(list(reversed(range(count))), 0, [[0.,0.]]*count),
                  (list(range((len(rows)-1)*count,len(rows)*count)), 0, [[0.,0.]]*count)]
        yield dict(name='pylon.'+('L' if side<0 else 'R'), file='b38m.py',
                   vertices=np.concatenate(rows), faces=faces, part=2,
                   texture='', textureIndex=0, crease=62.)


def light_points(lamps):
    # Retain the measured upstream lamp stations. Move emissive centres just
    # outside their skin to avoid blocking a ray at the source itself.
    def centre(w):
        return (w.min(0) + w.max(0)) / 2
    beacon = lamps['light.beacon']
    top, base = beacon[beacon[:,1]>0], beacon[beacon[:,1]<0]
    p = dict(upper=[0, top[:,1].max(), centre(top)[2]],
             lower=[0, base[:,1].min(), centre(base)[2]],
             nav=centre(lamps['light.navR'])+[0,0,-.057],
             strobe=centre(lamps['light.strobeR'])+[.05,0,-.055],
             landing=centre(lamps['light.landingR'])+[0,-.025,-.055],
             # The project currently uses the same aft white visibility
             # convention as the 737NG. These are explicitly estimates.
             wingRear=[16.925,.503,4.752],
             tail=[0,1.55,FL-L/2+.035],
             logo=[3.60,1.490,16.82], logoTarget=[0,5.1,16.8])
    return {key:np.round(q,6).tolist() for key,q in p.items()}


def repair_precision(data):
    # An almost-collinear tab-face sliver can reverse only when exported in
    # float32. Preserve the outward source normal and the three exact corners.
    tris = data.reshape(-1,3,16)
    a,b,c = tris[:,:,:3].astype(float).transpose(1,0,2)
    cross = np.cross(b-a,c-a)
    area = np.linalg.norm(cross,axis=1)
    assert area.min()>0
    flip = np.einsum('ij,ij->i',cross,tris[:,:,4:7].mean(axis=1)) < 0
    assert np.all(area[flip]<1.e-5)
    tris[flip] = tris[flip,::-1].copy()


def check(data, audit):
    p = data[:,:3]
    assert np.isfinite(data).all()
    assert np.max(abs(np.linalg.norm(data[:,4:7], axis=1)-1)) < .001
    fore = (data[:,15]==1) & (p[:,2] > -13.1) & (p[:,2] < -11)
    tip = (p[:,0]>16.65) & (p[:,2]>3)
    t = (p[:,2] > 13)
    fan = p[(data[:,15]==6) & (p[:,0]>0)]
    fanXY = .5*(fan[:,:2].min(0)+fan[:,:2].max(0))
    inlet = p[(data[:,15]==8) & (p[:,0]>0)]
    measurements = [
        ('length',L,np.ptp(p[:,2])),
        ('span',W,np.ptp(p[:,0])),
        ('bodyWidth',B,np.ptp(p[fore,0])),
        ('bodyHeight',H,np.ptp(p[fore,1])),
        ('tailSpan',T,np.ptp(p[t,0])),
        ('noseToAPU',FL,np.ptp(p[data[:,15]==1,2])),
        ('wingletHeight',2.92,np.ptp(p[tip,1])),
        ('wingletAftStation',25.34,p[tip,2].max()+L/2),
        ('engineOffset',AXIS[0],fanXY[0]),
        ('inletStation',INLET,inlet[:,2].min()+L/2),
        ('fanDiameter',1.76,2*np.max(np.linalg.norm(fan[:,:2]-AXIS,axis=1))),
    ]
    assert sum(o['triangles'] for o in audit)*3 == len(data)
    for name,target,measured in measurements:
        assert abs(target-float(measured))<.005,(name,target,measured)
    return [dict(name=name,target=target,actual=float(measured))
            for name,target,measured in measurements]


def main(preview=False):
    from leap1b import engines
    objs, lamps = airframe(3)
    objs.extend(pylons())
    objs.extend(engines(*AXIS, INLET-L/2))
    data, audit = mesh(objs, 'generic')
    repair_precision(data)
    constraints = check(data, audit)
    if not preview:
        from paint_b38m import assign_uv
        assign_uv(data, audit)
        assert np.isfinite(data).all()
        assert set(np.unique(data[:,14])) == {0,10}
        assert np.all(data[np.isin(data[:,15], [1,3]),14] == 10)
    dest = CACHE / 'unpainted' if preview else OUT
    dest.mkdir(parents=True, exist_ok=True)
    path = dest/(ID+'.mesh')
    path.write_bytes(data.tobytes())
    build_bvh(data,dest/(ID+'.bvh'))
    report = dict(id=ID,aircraft='b38m',family='b737',engine='leap',
                  length=L,span=W,bodyWidth=B,tailSpan=T,engineXY=AXIS,
                  bodyCenterY=0,finHeight=float(data[:,1].max()),
                  lights=light_points(lamps),textureSlots=['paint'],
                  triangles=len(data)//3,vertices=len(data),
                  sha256=hashlib.sha256(data).hexdigest(),
                  constraints=constraints,objects=audit,
                  adaptation='FlightGear B38M. Calibrated 737-8 with new LEAP-1B, pylons, stowed main wheels and a dedicated livery projection. See ThirdParty/Expansion/b38m/NOTES.md.')
    (dest/(ID+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(path, report['triangles'], report['sha256'], flush=True)


if __name__ == '__main__':
    main('--preview' in sys.argv)
