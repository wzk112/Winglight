"""Build A321neo aircraft from independent GPL v2 FlightGear meshes, in metres.

.venv/bin/python scripts/expansion/a21n.py [--preview] [leap|pw|leap-acf|pw-acf]
"""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts/expansion"))
import a20n
from convert_models import build_bvh, mesh, read_ac, subdivide_surface

SRC = ROOT / "ThirdParty/Expansion/a21n"
DEST = ROOT / "Sources/Winglight/Resources/Models"
WORK = ROOT / ".build/expansion/a21n"
LENGTH, SPAN, WIDTH, TAIL = 44.51, 35.80, 3.95, 12.45
ENGINE_X, INLET = 5.75, 15.40
ASSEMBLIES = ("leap", "pw", "leap-acf", "pw-acf")


def remove_inner_skin(obj):
    # In the pinned AC source, the nose contains a second skin with reversed
    # winding, offset about 0.1 mm. Only remove a face with a verified,
    # oppositely wound twin. Keep the unpaired vent and windscreen surrounds.
    v, faces = obj["vertices"], obj["faces"]
    def face_normal(ids):
        p = v[ids]
        n = np.cross(p[1]-p[0],p[2]-p[0])
        return n/max(np.linalg.norm(n),1.e-12)
    front = faces[5563:6490]
    centres = np.array([v[ids].mean(0) for ids,_,_ in front])
    skip = set()
    for k,(ids,_,_) in enumerate(faces[4715:5563],4715):
        dist = np.linalg.norm(centres-v[ids].mean(0),axis=1)
        j = int(np.argmin(dist))
        if dist[j] < .0003 and face_normal(ids) @ face_normal(front[j][0]) < -.995:
            skip.add(k)
    assert 740 < len(skip) < 800
    obj["faces"] = [f for i,f in enumerate(faces) if i not in skip]
    a20n.clean_vertices(obj)


def airframe(preview):
    """Apply the five exterior transforms from the A321neo model hierarchy."""
    model = ET.parse(SRC / "Models/A321neo.xml")
    objects = []
    offsets = {}
    for item in model.findall("model"):
        path = item.findtext("path")
        folder = path.split("/")[-2]
        if folder not in {"Fuselages", "Wings"}:
            continue
        ref = SRC / "Models" / folder / Path(path).name
        ac = ref.parent / ET.parse(ref).findtext("path")
        delta = np.array([float(item.findtext("offsets/"+k+"-m", "0"))
                          for k in ("x", "z", "y")])
        delta[2] *= -1
        offsets[ac.name] = delta
        for obj in read_ac(ac):
            n = obj["name"]
            if not obj["faces"] or n.endswith("Int"):
                continue
            obj["vertices"] += delta
            if ac.name == "a321neo.fuselage.ac":
                if n == "Windows":
                    part, tex = 13, 0
                else:
                    part, tex = 1, 10
                if n == "Fuselage" and len(obj["faces"]) > 200:
                    # The forward glass is a material on the fuselage, not a
                    # separate AC object. Preserve the exact 38 source faces.
                    block = next(b for b in ac.read_text().split("OBJECT poly")
                                 if 'name "Fuselage"' in b and "mat 3" in b)
                    mats = list(map(int, re.findall(r"mat (\d+)", block)))
                    assert len(mats) == len(obj["faces"]) and mats.count(3) == 38
                    pairs = list(zip(mats, obj["faces"]))
                    ids = sorted({i for m, f in pairs if m == 3 for i in f[0]})
                    index = {old: i for i, old in enumerate(ids)}
                    glass = dict(obj, name="Windshield", textureIndex=0, part=5,
                                 vertices=obj["vertices"][ids].copy(),
                                 faces=[([index[i] for i in f[0]], 0, f[2])
                                        for m, f in pairs if m == 3])
                    objects.append(glass)
                    obj["faces"] = [f for m, f in pairs if m != 3]
                    remove_inner_skin(obj)
                    fus = obj
            elif ac.name == "a320.vstab.ac":
                part, tex = 3, 10
            elif ac.name == "a320.hstab.ac":
                part, tex = 2, 0
            elif ac.name == "a320neo.winglets.ac":
                part, tex = 2, 10
            else:
                if n == "FairingPylons":
                    # Duplicate backfaces in this shell produce z fighting.
                    assert len(obj["faces"]) == 548
                    obj["faces"] = obj["faces"][:274]
                    a20n.clean_vertices(obj)
                part, tex = 2, 12
            obj.update(part=part, textureIndex=tex)
            objects.append(obj)
    assert len(offsets) == 5
    hull = fus["vertices"]
    nose = hull[:,0].min()
    x_scale = LENGTH / np.ptp(hull[:,0])
    mid = hull[(hull[:,0] > 6) & (hull[:,0] < 12), 2]
    body_center = (mid.max()+mid.min())*.5
    shell_scale = WIDTH/np.ptp(mid)
    spans = {}
    for family in ("wing", "tail"):
        pts = np.concatenate([o["vertices"][:,2] for o in objects
                              if ("wing" in o["file"] if family=="wing"
                                  else o["file"] == "a320.hstab.ac")])
        spans[family] = ((pts.max()+pts.min())*.5, (SPAN if family=="wing" else TAIL)/np.ptp(pts))
    tip = next(o for o in objects if o["name"]=="WingletL")["vertices"]
    tip_sweep = 27.72 - (tip[:,0].max()-nose)*x_scale
    target_tip_y = .32+2.43
    tip_rise = target_tip_y - tip[:,1].max()
    for obj in objects:
        v = obj["vertices"]
        file = obj["file"]
        center, scale = (body_center, shell_scale)
        if "wing" in file:
            center, scale = spans["wing"]
        elif file == "a320.hstab.ac":
            center, scale = spans["tail"]
        elif file == "a320.vstab.ac":
            center = 0
        obj["vertices"] = np.stack((-(v[:,2]-center)*scale, v[:,1],
                                    (v[:,0]-nose)*x_scale-LENGTH/2), axis=1)
        if "wing" in file:
            # Preserve the lower wing and slat joins, shimming only the
            # outboard 1.61 m around the 16.29 m Airbus sharklet station.
            pts = obj["vertices"]
            frac = np.clip((abs(pts[:,0])-16.29)/(SPAN/2-16.29),0,1)
            pts[:,2] += frac*tip_sweep
            pts[:,1] += frac*tip_rise
        if not preview:
            levels = 2 if obj is fus else 1 if obj["name"]=="Belly" else 0
            if levels:
                subdivide_surface(obj, levels)
    # On this triangulated airframe the Catmull-Clark limit shrinks the
    # barrel slightly. Re-fit the entire shell group together, including the
    # pane edges and door seams, using the post-subdivision forward cylinder.
    hull = fus["vertices"]
    fore = hull[(hull[:,2]>-15)&(hull[:,2]<-10)]
    factor = WIDTH / np.ptp(fore[:,0])
    for obj in objects:
        if obj["file"] == "a321neo.fuselage.ac":
            obj["vertices"][:,0] *= factor
    return objects, nose, x_scale


@lru_cache(maxsize=2)
def engines(code):
    """Use the same nacelle constraints and fan calibration as the A320neo."""
    data, audit, axis = a20n.engines(a20n.SPECS[code])
    translation = np.array([0., .12 - .0936, INLET - LENGTH/2 - (a20n.INLET - a20n.LENGTH/2)])
    data[:, :3] += translation
    axis[1] += translation[1]
    for obj in audit:
        for key in ("min", "max"):
            obj[key] = (np.asarray(obj[key]) + translation).tolist()
    return data, audit, axis


def project(triangles, pts, axis, sign):
    """Project a set of points onto the outermost triangles along one axis."""
    i, j = (axis+1)%3, (axis+2)%3
    selected = np.ones(len(triangles),bool)
    for k in (i,j):
        selected &= (triangles[:,:,k].max(1)>=pts[:,k].min()-.001)
        selected &= (triangles[:,:,k].min(1)<=pts[:,k].max()+.001)
    a, b, c = triangles[selected].astype(float).transpose(1,0,2)
    ab, ac = b-a, c-a
    det = ab[:,i]*ac[:,j]-ac[:,i]*ab[:,j]
    nz = abs(det)>1.e-10
    a, ab, ac, det = a[nz], ab[nz], ac[nz], det[nz]
    result = []
    for p in pts:
        x = p[i]-a[:,i]
        y = p[j]-a[:,j]
        u = (x*ac[:,j] - y*ac[:,i])/det
        v = (y*ab[:,i] - x*ab[:,j])/det
        good = (u>=-1.e-5)&(v>=-1.e-5)&(u+v<=1.00001)
        hits = a[good,axis]+ab[good,axis]*u[good]+ac[good,axis]*v[good]
        result.append(sign * np.max(sign*hits) if len(hits) else np.nan)
    return np.array(result)


def lamps(body, nose, scale):
    tri = body[:,:3].reshape(-1,3,3)
    doc = ET.parse(SRC / "Models/A321neo.xml")
    def source(name):
        node = next(m for m in doc.findall("model") if m.findtext("name")==name)
        return [float(node.findtext("offsets/"+key+"-m")) for key in ("x","y","z")]
    def station(name):
        fwd,x,y = source(name)
        return [x,y,(fwd-nose)*scale-LENGTH/2]
    def at_skin(p, axis, sign, stand=.035):
        z = project(tri,np.asarray([p]),axis,sign)[0]
        if not np.isfinite(z):
            raise ValueError(("no skin at",p))
        p[axis] = float(z+sign*stand)
        return p
    # Clear the sharklet leading edge, using two separate lens centres.
    nav = station("Right nav light")
    strobe = station("Right strobe light")
    strobe[0] += .18
    landing = station("Starboard landing light")
    landing[2] += .14  # station on the calibrated slat underside
    return dict(nav=at_skin(nav,2,-1,.045),strobe=at_skin(strobe,2,-1,.055),
                upper=at_skin(station("Top beacon light"),1,1),
                lower=at_skin(station("Bottom beacon light"),1,-1),
                landing=at_skin(landing,1,-1,.12),
                tail=[0,1.15,LENGTH/2+.045],
                logo=at_skin([2.35,0,18.72],1,1),
                logoTarget=[0,5.1,18.9])


def rounded(width,height,r):
    # Ordered points around each fillet followed by straight sections.
    out=[]
    for i in range(4):
        a=np.pi*.5*i
        center=np.sign([np.cos(a+np.pi/4),np.sin(a+np.pi/4)])*np.array([width/2-r,height/2-r])
        ang=np.linspace(a,a+np.pi/2,8)
        arc=center+np.column_stack((np.cos(ang),np.sin(ang)))*r
        out.extend(arc)
        n=48 if i%2 else 24
        out.extend(np.linspace(arc[-1],arc[-1]*np.array([1,-1] if i%2 else [-1,1]),n,endpoint=False)[1:])
    return np.array(out)


def door_details(body, acf):
    """Wrap raised seals, ports and catches to the triangulated cabin skin."""
    tri = body.reshape(-1,3,16)
    tri = tri[np.isin(tri[:,0,15],[1,13]),:,:3]
    doors = ([(5.04,.81,1.85),(18.70,.57,1.04),(19.54,.57,1.04),
              (26.82,.76,1.52),(36.47,.81,1.85)] if acf else
             [(5.02,.81,1.85),(13.84,.76,1.52),(24.79,.76,1.52),(36.58,.81,1.85)])
    objs=[]
    def wrap(name, part, station, yc, width, height, radius, edge, lift):
        center = station-LENGTH/2
        outer = rounded(width,height,radius)
        if edge:
            inner = rounded(width-2*edge,height-2*edge,radius-edge)
        else:
            # Interior remains flush along the vertical curvature of the barrel.
            inner = outer * [0,1]
        cross = np.vstack((outer, inner))
        p = np.column_stack((np.zeros(len(cross)),yc+cross[:,1],center+cross[:,0]))
        k = len(outer)
        for sign in (-1,1):
            x = project(tri,p,0,sign)
            bad = ~np.isfinite(x)
            if bad.any():
                # A ray through a source door's narrow seam can miss the shell.
                # Interpolate from the closest points of the same contour.
                good = np.where(~bad)[0]
                x[bad] = np.interp(np.where(bad)[0],good,x[good],period=len(p))
            p[:,0] = x+lift*sign
            assert np.min(abs(p[:,0]))>.95,(name,p[abs(p[:,0]).argmin()])
            ids = [[j,(j+1)%k,(j+1)%k + k,j+k] for j in range(k)]
            faces=[]
            for q in ids:
                if not edge:
                    # Avoid degenerate fan faces spanning a straight end cap.
                    if abs(p[q[0],1]-p[q[1],1]) < 1.e-8:continue
                if sign>0:q.reverse()
                faces.append((q,16,[[0.,0.]]*4))
            objs.append(dict(name=name+("L" if sign<0 else "R"),file="Winglight detail",
                             texture="",textureIndex=0,part=part,vertices=p.copy(),faces=faces))
    for number,(station,width,height) in enumerate(doors,1):
        overwing = width<.6
        center = .34 if overwing else .47 if height>1.8 else .41
        wrap("Seal"+str(number),9,station,center,width,height,.09,.014,.008)
        if not overwing:
            wrap("SightGlass"+str(number),5,station+.17,.495,.083,.135,.04,0,.009)
            wrap("DoorRecess"+str(number),9,station-.13,.425,.064,.233,.026,0,.01)
            wrap("DoorHandle"+str(number),12,station-.13,.425,.032,.19,.013,0,.015)
    if acf:
        # New glazing fitted over the closed D2 panel and original D3 bay.
        for station in (13.63,14.17,24.43,24.96,25.50):
            wrap("ACFPane"+str(station),13,station,.495,.26,.382,.117,0,.007)
    return mesh(objs,"generic"),[v[0] for v in doors]


def convert(code, frame, nose, scale, preview):
    acf = code.endswith("-acf")
    motor = code.split("-")[0]
    base,audit = frame
    body = base.copy()
    if acf:
        # Two former panes on each side occupy the new D3 station. Their
        # exterior surfaces remain seated in the cut-outs as painted plugs.
        panes = body.reshape(-1,3,16)
        station = panes[:,:,2].mean(1)+LENGTH/2
        plugs = (panes[:,0,15]==13)&(station>26.32)&(station<27.34)
        assert plugs.sum()>0
        panes[plugs,:,14:16] = [10,1]
    (extras,added),exits = door_details(body,acf)
    engine,eng_audit,axis = engines(motor)
    data = np.concatenate((body,extras,engine))
    audit = audit + added + eng_audit
    if not preview:
        from paint_a321neo import apply_uv
        apply_uv(data)
        a20n.repair_uv(data)
    assert np.isfinite(data).all() and np.all(np.abs(np.linalg.norm(data[:,4:7],axis=1)-1)<.02)
    assert sum(o["triangles"] for o in audit)*3 == len(data)
    assert set(data[:,14])=={0,10,11,12}
    ident = "a21n-"+code
    work = WORK if preview else DEST
    work.mkdir(exist_ok=True, parents=True)
    path = work/(ident+".mesh")
    pts = data[:,:3]
    fore = pts[(data[:,15]==1)&(pts[:,2]>-15)&(pts[:,2]<-10)]
    fan = pts[(data[:,15]==6)&(pts[:,0]>0)]
    winglet = pts[(data[:,15]==2)&(data[:,14]==10)]
    checks = [
        ("length", LENGTH, np.ptp(pts[:,2])),
        ("span", SPAN, np.ptp(pts[:,0])),
        ("bodyWidth", WIDTH, np.ptp(fore[:,0])),
        ("tailSpan", TAIL, np.ptp(pts[pts[:,2]>14,0])),
        ("sharkletAftFromNose", 27.72, winglet[:,2].max()+LENGTH/2),
        ("inletFromNose", INLET, pts[data[:,15]==8,2].min()+LENGTH/2),
        ("engineAxis", ENGINE_X, (fan[:,0].min()+fan[:,0].max())/2)]
    assert all(abs(t-v)<.005 for _,t,v in checks),checks
    metadata = dict(id=ident, aircraft="a21n", family="a321", engine=motor,
                    length=LENGTH, span=SPAN, bodyWidth=WIDTH, tailSpan=TAIL,
                    engineXY=axis,bodyCenterY=-.0936,finHeight=float(pts[:,1].max()),
                    lights=lamps(body,nose,scale),textureSlots=["paint","engine","wing"],
                    cabin="ACF" if acf else "standard",exitStationsM=exits,
                    triangles=len(data)//3,vertices=len(data),
                    sha256=hashlib.sha256(data).hexdigest(),
                    constraints=[dict(name=n,target=t,actual=float(v)) for n,t,v in checks],
                    objects=audit)
    path.write_bytes(data.tobytes())
    build_bvh(data,work/(ident+".bvh"))
    (work/(ident+".json")).write_text(json.dumps(metadata,indent=2)+"\n")
    print(ident, len(data)//3,metadata["lights"],flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("engines",nargs="*")
    args = parser.parse_args()
    for item in json.loads((SRC/"manifest.json").read_text())["files"]:
        assert hashlib.sha256((SRC/item["path"]).read_bytes()).hexdigest()==item["sha256"]
    a20n.validate_sources()
    objects,nose,scale = airframe(args.preview)
    frame = mesh(objects,"generic")
    for code in args.engines or ASSEMBLIES:
        assert code in ASSEMBLIES
        convert(code, frame, nose, scale, args.preview)


if __name__ == "__main__":
    main()
