"""Convert the first-generation ERJ 190-100 exterior to Winglight's vertex ABI.

Run .venv/bin/python scripts/expansion/e190.py from the project root.
Dimensions, part provenance, and uncertainty are in ThirdParty/Expansion/e190/NOTES.md.
"""
from pathlib import Path
import hashlib
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from convert_models import ROOT, DEST, build_bvh, mesh, read_ac, subdivide_surface

SRC = ROOT / "ThirdParty/Expansion/e190"
ASSET = "e190-cf34"
# APM-1901, Figs 2.1 and 2.4. Engine axis and inlet station are measured
# from the orthographic drawings, not specified dimensions.
LENGTH, SPAN, WIDTH, TAIL = 36.24, 28.72, 3.01, 12.08
AXIS, CENTER, INLET = 4.50, -1.80, 12.04
FAN_R = 53 * .0254 / 2
Z0 = INLET - LENGTH / 2
SLOTS = ["paint", "fin", "engine", "winglet", "wing", "marked-wing"]
SHA = "ebc03f4462bdefa0d8c36f265b08fce922f515d74912fc33b100aea5e04fd790"


def station(x):
    return (x + 16.84474) * LENGTH / (16.84474 + 18.98086)


def airframe_position(v, name):
    """AC x aft, y up, z port to model x starboard, y up, z aft."""
    x, y, z = v.T
    lateral = -z * WIDTH / 3.02042
    height = y - .700
    s = station(x)
    if name.startswith(("wing", "flap", "spoiler", "aileron")):
        # Wing root and tip stations shift together, so the leading edge of
        # each winglet meets the published 20.04 m station.
        r = np.abs(z)
        lateral = -z * SPAN / 28.200
        tip = 2.45942
        s += np.interp(r, [1.33, 4.33, 8.58, 13.493], [.78, .69, .56, 0])
        s += np.clip((r-8.58)/4.913, 0, 1) * (20.04-station(tip))
    elif name.startswith(("hstab", "elevator")):
        lateral = -z * TAIL / 11.26206
    elif name in ("vstab", "rudder"):
        lateral = -(z + .0118)
        height -= np.maximum(height-1.70, 0) * (7.6439-6.95)/(7.6439-1.70)
        s += .1842 * np.clip((32-s)/4.6442, 0, 1)
    elif name == "fuselage":  # The belly fairing, distinct from fuselage.001.
        s += .67
    else:
        # Preserve all shared seam vertices. Door panel stations use the APM
        # door references and an allowance for the visible frame around the
        # smaller clear openings specified by Fig 2.6.
        left = np.interp(s, [3.27, 4.308, 4.9812, 5.98, 6.4],
                         [3.27, 4.08, 4.71, 5.59, 6.4])
        right = np.interp(s, [3.27, 4.308, 4.6922, 5.6843, 6.4],
                          [3.27, 3.99, 4.27, 5.04, 6.4])
        door = np.where((s>3.27) & (s<6.4), np.where(z >= 0, left, right), s)
        s += (door-s) * np.clip((abs(z)-.30)/.43, 0, 1)
        s += np.interp(s, [27.0, 27.4142, 28.4073, 29.28],
                         [0, .1858, -.0473, 0])
    return np.column_stack((lateral, height, s - LENGTH/2))


def cowl_position(v):
    x, y, z = v.T
    # Preserve the UVs and the curved, rolled intake lip. Align the original
    # eccentric duct with the rotor, preserving blade clearance at every angle.
    side = -np.sign(z.mean())
    u, w = abs(z)-4.03651, y+1.045
    scale = 1.864 / 1.70364
    radius = np.hypot(u, w)
    angle = np.arctan2(w, u)
    distance = np.interp(x, [-5.40769, -5.205, -4.865, -4.04270, -3.156],
                         [0, .262, .765, 1.856, 2.69])
    section = np.interp(distance, [0, .175, .47, .63, .98, 1.7],
                        [.680, .628, .654, .680, .680, .38])
    # The inlet contracts upstream of the fan and expands back to a short
    # circular section. Farther aft retain the source bypass annulus.
    # Blend only the *inside* of the lip. Moving the outer wall with it
    # would cut a depression into the metal leading edge.
    inner = np.clip((.656-radius)/.02, 0, 1)
    inner = np.where((distance>.48) & (radius<.720), 1, inner)
    inner *= np.clip((1.4-distance)/.3, 0, 1)
    inner *= np.clip((distance-.025)/.10, 0, 1)
    r = radius*scale*(1-inner) + section*inner
    return np.column_stack((side*(AXIS+r*np.cos(angle)), CENTER+r*np.sin(angle),
                            Z0+distance))


def stowed_wheel(o):
    # E1 only: the outer tyre face is visible through the cutout when
    # stowed. Use the XML retracted rotation, then register the outer tyre
    # face against the calibrated fairing. The inboard tyre is internal.
    x, y, z = o["vertices"].T
    o["faces"] = [f for f in o["faces"] if np.all(np.abs(z[f[0]])>2.53)]
    c, s = np.cos(np.radians(75)), np.sin(np.radians(75))
    d, w = y+1.9614, abs(z)-3.02483
    side = -np.sign(z.mean())
    o["vertices"] = np.column_stack((side*(.873+d*s+w*c),
                                     -2.03+d*c-w*s, station(x)+.67-LENGTH/2))
    o["name"] = "stowed-"+o["name"]
    o["textureIndex"], o["part"] = 14, 2
    return o


def airframe():
    path = SRC / "erj190.ac"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA
    assert ET.parse(SRC / "Embraer190-set.xml").findtext("sim/engine") == "GE_CF34-10E"
    objs = []
    source = {o["name"]: o for o in read_ac(path)}
    # The artist's outer wing and winglet have different chords left/right.
    # Mirror the intact left panel and reverse both the corner and UV order.
    # The national marking still has independent top and underside slots.
    for left, right in (("wing.003","wing.009"), ("winglet.l","winglet.r")):
        panel = source[left]
        source[right] = {**panel, "name":right, "source":"erj190.ac / mirrored "+left,
                         "vertices":panel["vertices"]*[1,1,-1],
                         "faces":[(ids[::-1], flags, uv[::-1]) for ids, flags, uv in panel["faces"]]}
    for o in source.values():
        n, v = o["name"], o["vertices"]
        if n in ("tire.l","tire.r"):
            objs.append(stowed_wheel(o))
            continue
        # Nose doors are closed in the source. The XML's gear=0 rotation
        # equals zero. Keep their exterior skin but not the exposed gear.
        if (not o["faces"] or n.endswith(".in") or
                n.startswith(("gear.", "tire.", "beacon", "fan.", "cylinder", "exhaust"))):
            continue
        part, tid = 2, 14
        if n.startswith(("nacelle", "reverser")):
            part, tid = 4, 12
            o["vertices"] = cowl_position(v)
        elif n.startswith("pylon"):
            x, y, z = v.T
            side = -np.sign(z.mean())
            # The forward fairing follows the new cowl. The aft end stays
            # inside the wing near the original mounting seam.
            shift = np.interp(x, [-4.702, -3.0, -2., .33], [.715, .795, .7, .48])
            o["vertices"] = np.column_stack((side*(abs(z)-4.02863+AXIS), y-.70,
                                              station(x)-LENGTH/2+shift))
        else:
            o["vertices"] = airframe_position(v, n)
            if n.startswith(("fuselage", "door.", "geardoor.", "box")):
                part, tid = 1, 10
            elif n in ("vstab", "rudder"):
                part, tid = 3, 11
            elif n.startswith("winglet."):
                part, tid = 2, 13
            elif n.startswith("PassengerWindow"):
                part, tid = 13, 0
            elif n == "Windscreen":
                part, tid = 5, 0
            elif n == "windshieldbars":
                part, tid = 9, 0
        o["part"], o["textureIndex"] = part, tid
        # On the outboard wing the native atlas is shared. The roundel
        # belongs on the right upper skin and left lower skin only.
        if n in ("wing.009", "wing.003"):
            start = 0 if n == "wing.009" else 6
            marked = {**o, "faces": o["faces"][start:start+6],
                      "name": n+"-marked", "textureIndex": 15}
            o["faces"] = o["faces"][:start] + o["faces"][start+6:]
            objs.append(marked)
        levels = 3 if n == "fuselage.001" else 2 if n == "fuselage" or n.startswith("door.") else 0
        if levels:
            subdivide_surface(o, levels)
        objs.append(o)
    return objs


def component(name, side, vertices, faces, part, tint=None):
    # Flat swatches in the nacelle artwork keep the black CF34 spinner
    # unmarked, with a separate titanium finish on the curved blades.
    vertices = np.array(vertices)
    indices = np.asarray(faces)
    # Unwrap in the local dominant plane of each surface. Cylindrical
    # parts receive a planar cap and side charts within a single swatch.
    p = vertices[indices]
    normal = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
    alternate = np.cross(p[:, 2]-p[:, 0], p[:, 3]-p[:, 0])
    axes = np.argmax(abs(normal + alternate), axis=1)
    uv = (vertices-vertices.min(0))/np.maximum(np.ptp(vertices, axis=0), 1e-6)
    uv = np.take_along_axis(uv[indices], (axes[:,None,None]+[1,2])%3, axis=2)
    uv = (uv-.5)*[.17, .24] + [.5 if tint is None else tint, .66]
    return dict(name=name + (".l" if side < 0 else ".r"), file="Winglight CF34-10E",
                part=part, textureIndex=0 if tint is None else 12, texture="",
                vertices=vertices + [side*AXIS, CENTER, Z0],
                faces=[(ids, 16, coords) for ids, coords in zip(faces, uv)])


def lathe(name, side, profile, part, tint=None, chevrons=False):
    # Profile in axial metres from inlet and radius in metres.
    count = 96
    theta = np.arange(count)*2*np.pi/count
    vertices = []
    for z, radius in profile:
        zig = np.abs(np.mod(np.arange(count)/6, 1)-.5)*2
        edge = z + (.298*zig if chevrons and z == 3.44 else 0)
        vertices.extend(np.column_stack((radius*np.cos(theta), radius*np.sin(theta),
                                         np.broadcast_to(edge, theta.shape))))
    faces = []
    for j in range(len(profile)-1):
        for k in range(count):
            a, b = j*count+k, j*count+(k+1)%count
            faces.append([a, b, b+count, a+count])
    return component(name, side, vertices, faces, part, tint)


def fan(side):
    # A twisted, curved wide-chord section around the shaft. Chord, twist
    # and camber are visual estimates, not a compressor performance model.
    vertices, faces = [], []
    nr, nc = 12, 8
    for blade in range(24):
        base = len(vertices)
        for face in (-1, 1):
            for i in range(nr+1):
                t = i/nr
                r = .182 + (FAN_R-.182)*t
                for j in range(nc+1):
                    chord = j/nc
                    thickness = (.002+.005*np.sin(np.pi*chord))*(1-.6*t)
                    a = 2*np.pi*blade/24 + .046*t - .080*t*t
                    a += (chord-.5)*(.29-.046*t) + .028*np.sin(chord*np.pi)
                    a += face*thickness/r
                    z = .736 + .052*t*t + (.225-.110*t)*(chord-.50)
                    z += .021*np.sin(chord*np.pi) - face*thickness
                    vertices.append([r*np.cos(a), r*np.sin(a), z])
        cols = nc+1
        size = (nr+1)*cols
        for i in range(nr):
            for j in range(nc):
                k = base+i*cols+j
                f = [k, k+cols, k+cols+1, k+1]
                faces.extend([f, [q+size for q in f[::-1]]])
        border = [*range(nc), *range(nc, nr*cols+nc, cols),
                  *range(size-1, nr*cols, -1), *range(nr*cols, 0, -cols)]
        for a, b in zip(border, border[1:]+border[:1]):
            faces.append([base+a, base+a+size, base+b+size, base+b])
    return component("CF34-10E fan", side, vertices, faces, 6, .25)


def engine(side):
    return [
        fan(side),
        lathe("CF34-10E spinner", side,
              [(.373, 0), (.376, .008), (.564, .148), (.605, .173),
               (.646, .189), (.692, .198), (.741, .201), (.869, .201)], 6, .50),
        lathe("engcore backing", side, [(.977, 0), (.977, .71)], 4),
        lathe("core cowl", side, [(2.33, .60), (2.642, .61), (2.75, .588),
                                 (2.94, .549), (3.381, .494), (3.44, .492)], 12),
        lathe("exhaust chevrons", side, [(3.36, .483), (3.44, .479),
                                         (3.44, .454), (3.36, .450)], 4, .25, True),
        lathe("exhaust plug", side, [(3.369, .44), (3.410, .33), (3.66, .308),
                                     (3.877, .262), (4.477, .039),
                                     (4.514, .019), (4.519, 0)], 4, .50),
        lathe("engcore exhaust backing", side, [(3.404, .515), (3.404, .325)], 4),
    ]


def project(data):
    """Assign a whole triangle to one side to avoid crossing atlas islands."""
    tri = data.reshape(-1, 3, 16)
    for tid in (10, 11):
        mask = tri[:, 0, 14] == tid
        right = tri[mask, :, 0].mean(1)[:, None] >= 0
        y, z = tri[mask, :, 1], tri[mask, :, 2]
        u = (z+LENGTH/2+1)/38.24 if tid == 10 else (z-8)/11
        v = (2.5-y)/10 if tid == 10 else (9-y)/20
        tri[mask, :, 12] = np.where(right, 1-u, u)
        tri[mask, :, 13] = v + .5*right
    cowl = (tri[:, 0, 14] == 12) & (tri[:, 0, 15] == 4)
    centroids = tri[:, :, :3].mean(1)
    dz = centroids[:, 2] - Z0
    radius = np.hypot(abs(centroids[:, 0])-AXIS, centroids[:, 1]-CENTER)
    lip = cowl & (dz < .249)
    inner = cowl & (dz >= .249) & (dz < 1.856) & (radius < .741)
    # Keep the outer side art. Continuous rows of metal and duct material
    # end at source quad rings. No interpolated IDs in the shader.
    tri[lip, :, 15] = 8
    tri[lip | inner, :, 14] = 0
    tri[inner, :, 8:11] = [.035, .065, .085]
    # Native UVs on the internal panel caps and mating faces reduce to a
    # single line. Leave those faces as plain material rather than sampling
    # a degenerate tangent frame in the UE and Metal import paths.
    a, b, c = tri[:, :, 12:14].astype(float).transpose(1,0,2)
    d, e = b-a, c-a
    flat = abs(d[:,0]*e[:,1]-d[:,1]*e[:,0]) < 1.e-12
    tri[flat, :, 14] = 0


def aligned_light(data, p, axis, sign, clearance):
    """Project to the exterior by barycentric intersection on final triangles."""
    pts = data.reshape(-1, 3, 16)[:, :, :3].astype(np.float64)
    x, y = [i for i in range(3) if i != axis]
    a = pts[:, 0]
    b, c, d = pts[:, 1]-a, pts[:, 2]-a, p-a
    det = b[:, x]*c[:, y]-b[:, y]*c[:, x]
    keep = abs(det)>1.e-10
    u = (d[keep, x]*c[keep, y]-d[keep, y]*c[keep, x])/det[keep]
    v = (b[keep, x]*d[keep, y]-b[keep, y]*d[keep, x])/det[keep]
    q = a[keep, axis]+u*b[keep, axis]+v*c[keep, axis]
    hits = q[(u>=-1.e-6)&(v>=-1.e-6)&(u+v<=1.000001)]
    assert len(hits), p
    p[axis] = float(sign*(max(sign*hits)+clearance))
    return p


def lights(data):
    stations = {}
    for file in ("E190.xml", "E190-Model.xml"):
        for model in ET.parse(SRC/file).findall("model"):
            node = model.find("offsets")
            if node is not None:
                stations[model.findtext("name")] = [float(node.findtext(k, "0")) for k in ("x-m","z-m","y-m")]
    def position(key, part):
        x, y, d = stations[key]
        return airframe_position(np.array([[x, y, -d]]), part)[0].tolist()
    result = {}
    for label, key, sign in (("upper", "beaconT", 1), ("lower", "beaconB", -1)):
        result[label] = aligned_light(data, position(key,"fuselage.001"), 1, sign, .045)
    landing = position("RightWingLandinglight", "wing")
    result["landing"] = aligned_light(data, landing, 2, -1, .065)
    for label, key in (("nav", "GreenLight"), ("strobe", "RightStrobe")):
        p = position(key, "wing")
        if label == "strobe":
            p[0] += .055
            p[1] += .043
        result[label] = aligned_light(data, p, 2, -1, .04)
    result["logo"] = aligned_light(data, [2.45, 0., 14.33], 1, 1, .04)
    result["logoTarget"] = [0, 3.50, 14.76]
    result["tail"] = [0, 1.063, LENGTH/2+.035]
    return result


def convert():
    objects = airframe() + engine(-1) + engine(1)
    data, audit = mesh(objects, "generic")
    project(data)
    assert np.isfinite(data).all()
    assert np.all(abs(np.linalg.norm(data[:,4:7], axis=1)-1)<.002)
    assert set(np.unique(data[data[:,14]>=10,14])) == set(range(10, 10+len(SLOTS)))
    constraints = []
    def check(key, target, measured):
        assert abs(target-measured) < .005, (key, target, measured)
        constraints.append(dict(name=key, target=target, actual=float(measured)))
    cursor = 0
    parts = {}
    for rec in audit:
        end = cursor + 3*rec["triangles"]
        v = data[cursor:end, :3]
        rec["min"], rec["max"] = v.min(0).tolist(), v.max(0).tolist()
        parts[rec["name"]] = v
        cursor = end
    check("length", LENGTH, np.ptp(data[:, 2]))
    check("span", SPAN, np.ptp(data[:, 0]))
    check("bodyWidth", WIDTH, np.ptp(parts["fuselage.001"][:, 0]))
    check("tailSpan", TAIL, np.ptp(parts["hstab"][:, 0]))
    # A remapping error can preserve the envelope and still hide the windows.
    # Check the actual cabin glass on both sides at all 27 stations.
    for sign in (1, -1):
        glass = data[(data[:, 15] == 13) & (sign*data[:, 0] > 1.2), :3]
        z = np.sort(glass[:, 2])
        assert (np.diff(z) > .25).sum() == 26 and np.ptp(z)>20.
        wheel = parts["stowed-tire." + ("r" if sign == 1 else "l")]
        assert np.max(np.abs(wheel[:,0])) < 1.42 and wheel[:,1].min() > -2.17
    for side, name in ((1, "r"), (-1, "l")):
        fan_points = data[(data[:,15]==6) & (side*data[:,0]>0), :2]
        axis = np.array([side*AXIS, CENTER])
        check("fanDiameter."+name, FAN_R*2, 2*np.linalg.norm(fan_points-axis, axis=1).max())
        assert np.linalg.norm((fan_points.min(0)+fan_points.max(0))*.5-axis) < .002
        suffix = "" if side==1 else ".001"
        check("engineWidth."+name, 1.864, np.ptp(parts["nacelle"+suffix][:,0]))
        check("engineLength."+name, 4.519,
              parts["exhaust plug."+name][:,2].max() - parts["nacelle"+suffix][:,2].min())
    info = dict(id=ASSET, aircraft="e190", family="e190", engine="cf34",
                length=LENGTH, span=SPAN, bodyWidth=WIDTH, tailSpan=TAIL,
                engineXY=[AXIS, CENTER], bodyCenterY=0, finHeight=float(data[:,1].max()),
                lights=lights(data), textureSlots=SLOTS, triangles=len(data)//3,
                vertices=len(data), sha256=hashlib.sha256(data.tobytes()).hexdigest(),
                constraints=constraints, objects=audit)
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST/(ASSET+".mesh")).write_bytes(data.tobytes())
    build_bvh(data, DEST/(ASSET+".bvh"))
    (DEST/(ASSET+".json")).write_text(json.dumps(info, indent=2)+"\n")
    print(ASSET, info["triangles"], "triangles", info["lights"])
    print(constraints)


if __name__ == "__main__":
    convert()
