"""Airbus A350-1000 exterior for Winglight, metres, +X starboard +Y up +Z aft.

Run .venv/bin/python scripts/expansion/a35k.py from the project checkout.
See ThirdParty/Expansion/a35k/NOTES.md for drawings and applicability.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import mapbox_earcut
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from convert_models import read_ac, mesh, build_bvh, subdivide_surface
from convert_widebody import keep, assign, stow_a350

SRC = ROOT / "ThirdParty/Widebody/a350"
DEST = ROOT / "Sources/Winglight/Resources/Models"
ASSET = "a35k-xwb"
L, W, SPAN, TAIL_SPAN = 73.79, 5.96, 64.75, 18.79
DOORS = np.array([6.82, 23.30, 42.38, 59.53])
FAN_D = 118 * .0254
AXIS = np.array([10.50, -2.77])
# Centre of each donor door measured from its outermost points in the
# calibrated reference frame. Keep door outlines rigid at the target stations.
SOURCE_DOORS = np.array([6.75048, 18.73836, 37.818085, 52.420807])
FWD, AFT = 7 * .635, 4 * .635
SY = 6.09 / 5.902
SX = W / 5.94


def reference():
    """Same pre-subdivision reference space as the other A350-family asset."""
    items = [o for o in read_ac(SRC / "A350XWB-900.ac") if keep(o, "a350")]
    stow_a350(items, SRC)
    d = {o["name"]: o for o in items}
    assert len(d) == len(items)
    hull = d["Fuselage"]["vertices"]
    width = np.ptp(hull[:, 2])
    cy = (hull[:, 1].max() + hull[:, 1].min()) * .5
    pts = np.concatenate([o["vertices"] for o in items])
    lo, hi, span = pts[:, 0].min(), pts[:, 0].max(), np.ptp(pts[:, 2])
    slots = []
    for o in items:
        assign(o, "a350", "xwb", slots)
        z, y, side = o["vertices"].T
        x = -np.sign(side) * np.interp(abs(side), [0, width/2, span/2], [0, 2.97, 32.375])
        o["vertices"] = np.stack([x, (y-cy)*5.94/width, (z-(hi+lo)*.5)*66.8/(hi-lo)], axis=1)
    assert slots == ["wings.png", "paint"]
    return d


def door_edges(stations, length):
    return np.r_[0., (stations[:, None] + [-.66, .66]).ravel(), length]


# UV coordinates remain compatible with the four donor fuselage strips.
# Texture-space compression is confined to the extended passenger runs.
OLD_EDGES = door_edges(SOURCE_DOORS, 66.8)
NEW_EDGES = door_edges(DOORS, L)
PLUG_EDGES = OLD_EDGES + np.r_[0, 0, 0, FWD, FWD, FWD, FWD, FWD+AFT, FWD+AFT, FWD+AFT]


def windows_and_skin(d):
    """Split two complete circumferential 32-edge loops in the control cage.

    The new barrels join the original shared vertices before subdivision.
    The holes on both sides are triangulated with the *actual* glazing
    contours as inner rings, so glass, BVH, shadows and emission agree.
    """
    skin, panes = d["Fuselage"], d["cabin.windows"]
    # Keep the nose-gear well's sharp perimeter fixed through subdivision.
    # The deployed source uses smooth sidewalls; smoothing across that right
    # angle draws the boundary away from the separately stowed door mesh.
    cage = skin["vertices"]
    protected = []
    for ids, flags, uv in skin["faces"]:
        if cage[ids,2].mean() < -28 and cage[ids,1].min() < -1.8 and np.mean(uv,axis=0)[1]>.85:
            flags &= ~16
        protected.append((ids,flags,uv))
    skin["faces"]=protected
    v = skin["vertices"]
    # Move each measured split loop half way between the neighbouring panes.
    cuts = [(-19.07662, -19.2245, 7), (8.25511, 8.324, 4)]
    skin_z = v[:, 2]
    for src, split, layers in cuts:
        skin_z[abs(skin_z-src)<.001] = split
    def shift(z):
        s = z + 33.4
        for _, cut, n in cuts:
            s = s + (z > cut) * n * .635
        return s
    for o in [skin, panes, d["doors"], d["Cube.007"]]:
        z = o["vertices"][:, 2]
        z[:] = shift(z)
    points = skin["vertices"].tolist()
    glass = panes["vertices"].tolist()
    for src, cut, layers in cuts:
        station = float(shift(np.array([cut]))[0])
        loop = np.where(abs(v[:, 2]-station)<.001)[0]
        assert len(loop)==32
        ring = set(loop)
        # Index the UVs separately on either side of the crown and keel seams.
        seam = {}
        rebuilt = []
        for ids, flags, uv in skin["faces"]:
            if not ring.intersection(ids):
                rebuilt.append((ids, flags, uv))
                continue
            side = int(np.sign(v[ids, 0].mean()))
            for idx, pair in zip(ids, uv):
                if idx in ring:
                    seam[side,idx] = pair
            if v[ids, 2].max()>station+.001:
                assert v[ids, 2].min()>=station-.001
                # Actual indices for the aft copy, appended below.
                ids = [len(points)+(layers-1)*32+int(np.searchsorted(loop,i)) if i in ring else i
                       for i in ids]
            rebuilt.append((ids, flags, uv))
        skin["faces"] = rebuilt
        rows = [loop]
        for n in range(1,layers+1):
            rows.append(np.arange(len(points),len(points)+32))
            for idx in loop:
                x,y,_ = v[idx]
                points.append([x,y,station+n*.635])
        angle = np.arctan2(v[loop,1]+.034, v[loop,0])
        order = np.argsort(angle)
        for n, (left,right) in enumerate(zip(rows,rows[1:])):
            for a,b in zip(order,np.roll(order,-1)):
                x,y,z = v[loop[[a,b]]].mean(0)
                side = int(np.sign(x))
                if abs(x)>2.72 and 0<y<1.1:
                    continue  # these two edges are replaced by the aperture surround
                ids = [left[a],left[b],right[b],right[a]]
                uv = [seam[side,loop[k]].copy() for k in (a,b,b,a)]
                skin["faces"].append((ids,16,uv))
            for side in [-1,1]:
                keys = np.where((side*v[loop,0]>2.72) & (v[loop,1]>-.05) & (v[loop,1]<1.11))[0]
                keys = keys[np.argsort(v[loop[keys],1])]
                assert len(keys)==3
                ys = v[loop[keys],1]
                xs = v[loop[keys],0]
                uvrow = np.array([seam[side,loop[k]] for k in keys])
                outer = [*left[keys],*right[keys[::-1]]]
                # Port and starboard share section shape but separate skin UVs.
                theta = np.linspace(0,2*np.pi,20,endpoint=False)
                y = .523 + .220*np.sin(theta)
                z = station + (n+.5)*.635 + .1615*np.cos(theta)
                pts = np.stack([np.interp(y,ys,xs),y,z],axis=1)
                inner = list(range(len(points),len(points)+len(y)))
                points.extend(pts.tolist())
                ids = outer+inner
                coords = np.array([points[k] for k in ids])
                # Keep the two collinear mid-edge control points in the earcut
                # topology. Only its 2D predicate sees this outward perturbation.
                plane = np.ascontiguousarray(coords[:,1:])
                plane[[1,4],1] += [-1e-6,1e-6]
                triangles = mapbox_earcut.triangulate_float64(
                    plane,np.array([len(outer),len(ids)],np.uint32)
                ).reshape(-1,3)
                assert len(triangles)==len(ids)
                for face in triangles:
                    a,b,c = coords[face]
                    if np.cross(b-a,c-a)[0]*side<0:
                        face = face[::-1]
                    uv = [[uvrow[0,0],np.interp(coords[i,1],ys,uvrow[:,1])] for i in face]
                    skin["faces"].append(([ids[k] for k in face],16,uv))
                first = len(glass)
                glass.extend(pts.tolist())
                glass.append(pts.mean(0).tolist())
                for i in range(len(y)):
                    tri = [first+len(y),first+i,first+(i+1)%len(y)]
                    if side>0:
                        tri.reverse()
                    panes["faces"].append((tri,16,[[0.,1.]]*3))
    skin["vertices"] = np.array(points)
    panes["vertices"] = np.array(glass)
    # Place the four rigid doors and the calibrated outer silhouette. Corrections
    # between stations are <1% in the long runs, independent of plug lengths.
    for o in [skin, panes, d["doors"], d["Cube.007"]]:
        v = o["vertices"]
        unfolded = v[:,2].copy()
        target = np.interp(unfolded,PLUG_EDGES,NEW_EDGES)
        if o is skin:
            # Evaluate inverse station mapping, preserving seams and artwork.
            virtual = np.interp(target,NEW_EDGES,OLD_EDGES)
            for ids,flags,uv in o["faces"]:
                u,vv = np.mean(uv,axis=0)
                if not (.01 < vv < .619):
                    continue
                if vv<.15:
                    scale,offset = -.020907365,.98738322
                elif vv<.30:
                    scale,offset = -.020952246,1.6552468
                elif vv<.46:
                    scale,offset = .020933912,.27874765
                else:
                    scale,offset = .020947066,-.38541646
                for i,pair in zip(ids,uv):
                    s = unfolded[i]
                    for _,cut,n in cuts:
                        start = cut+33.4
                        s -= np.clip(s-start,0,n*.635)
                    # Keep detail islands (antennas, cap) and source UV residuals.
                    if abs(pair[0]-(offset+scale*s))<.004:
                        pair[0] = offset + scale*virtual[i]
        v[:,0]*=SX
        v[:,1]*=SY
        v[:,2]=target-L/2
    d["doors"]["part"]=1


def powerplants(d):
    """Fit the project donor nacelle and individual XWB blade meshes."""
    axis = np.array([10.31758,-2.934542])
    fan = d["fan_eng2"]["vertices"][:,:2]-axis
    fan[:,1]*=1.02725
    fan_scale = .5*FAN_D / np.linalg.norm(fan,axis=1).max()
    mouth = d["Nacelle"]["vertices"]
    z0 = mouth[:,2].min()
    for name in ["Nacelle","eng.reverser","cone_eng1","cone_eng2","fan_eng1","fan_eng2",
                 "Engine.000","Engine.001","engine_chrome","Cube","Cube.001","Cube.002",
                 "Cube.003","Cube.004","Cube.030"]:
        o = d[name]
        v = o["vertices"]
        side = np.sign(v[:,0])
        local = np.stack([abs(v[:,0])-axis[0],v[:,1]-axis[1]],axis=1)
        local[:,1]*=1.02725
        r = np.linalg.norm(local,axis=1)
        if name.startswith(("fan_eng","cone_eng")):
            local *= fan_scale
        elif name=="Nacelle":
            # Allow the full fan sweep inside an approximately circular duct.
            # Taper the extra clearance back to the external cowling contour.
            factor = np.interp(r,[0,1.475,1.62,1.935],[1.05,1.05,1.014,1.010])
            local *= factor[:,None]
        elif name=="Cube.004":
            local *= 1.078
            o.update(part=4,textureIndex=0)
        else:
            local *= 1.010
        v[:,0] = side*(AXIS[0]+local[:,0])
        v[:,1] = AXIS[1]+local[:,1]
        # Keep the strut blended into the fixed wing.
        if name.startswith("Engine."):
            v[:,1]-=.16*np.clip((v[:,1]+1.7)/.8,0,1)
        v[:,2]+=25.78-L/2-z0
        if name=="engine_chrome":
            o["part"]=12
        # The donor blades use a single near-black texel. Render the actual
        # separate blades with the fan material and preserve the cone artwork.
        if name.startswith("fan_eng"):
            o["textureIndex"]=0
        if name in ["Cube","Cube.001","Cube.002","Cube.003","Cube.030"]:
            o.update(part=4,textureIndex=0)


def wing_stations(v):
    # The root and the characteristic upturned outer wing have separate
    # planform constraints. Both wings and all moveable surfaces use this map.
    x = abs(v[:,0])
    z = v[:,2].copy()
    wing_z = 33.4+z+3.81
    tip_offset = 50.58-(33.4+12.954513+3.81)
    inner = np.interp(x,[3.1428,5.2,10.5,18,22],[0,.30,.30,.12,0])
    rear = np.interp(x,[3.1428,10.4,20.35,28.6,32.375],[2.687269,2.779,6.62,9.96,12.95])
    lead = np.interp(x,[3.1428,10.4,20.35,28.6,32.375],[-11.335581,-5.686,1.433,7.285,12.5])
    aft = np.clip((z-lead)/(rear-lead),0,1)
    # Reconcile the donor root chord with the published 13.47 m root span.
    root = np.clip((10.5-x)/(10.5-3.1428),0,1)
    wing_z+=root*(.23-(2.687269+11.335581-13.47)*aft)
    wing_z+=inner*np.clip((aft-.55)/.45,0,1)+tip_offset*np.clip((x-10.5)/21.865,0,1)
    v[:,2]=wing_z-L/2


def build():
    d=reference()
    windows_and_skin(d)
    powerplants(d)
    for name,o in d.items():
        v=o["vertices"]
        if name.startswith(("hstab","elevator","rudder")):
            v[:,2]+=L/2-33.4
            if name.startswith(("hstab","elevator")):
                v[:,0]*=TAIL_SPAN/19.16078712157682
                v[:,1]*=1.04
            else:
                # Jacked VT tip relative to the fuselage centre, §2-3-0.
                v[:,1]*=1+.018*np.clip((v[:,1]-2.5)/8.86,0,1)
        elif (name.startswith(("wing","aileron","slat","flap","sb","left.main","right.main"))
              or name in ["Cube.005","Cube.006","Cube.011","Cube.014"]):
            # Lengthen the centre wheel bay one frame, blending to zero at the
            # fairing ends. The aircraft is shown clean with doors closed.
            x,z=abs(v[:,0]),v[:,2]
            z+=.635*np.clip((3.7-x)/.72,0,1)*np.interp(z,[-2.,1.74,7.85],[0,1,0])
            wing_stations(v)
        elif name in ["Cube.013","Cube.009"]:
            # Beacon housings follow the positions shown in §2-10-0.
            upper=name=="Cube.013"
            v[:,2]+=(14.2 if upper else 33.85)-L/2-(v[:,2].max()+v[:,2].min())/2
            v[:,1]+=(3.018 if upper else -3.746)-(v[:,1].max()+v[:,1].min())/2
        elif v[:,2].max()<-24:
            v[:,0]*=SX
            v[:,1]*=SY
            v[:,2]=np.interp(v[:,2]+33.4,OLD_EDGES,NEW_EDGES)-L/2
    print("Subdividing revised control cage",flush=True)
    subdivide_surface(d["Fuselage"],3)
    subdivide_surface(d["Nacelle"],2)
    nac=d["Nacelle"]["vertices"]
    for s in [-1,1]:
        mask=s*nac[:,0]>0
        nac[mask,0]=s*AXIS[0]+(nac[mask,0]-s*AXIS[0])*3.94/np.ptp(nac[mask,0])
    print("Building triangle data",flush=True)
    data,audit=mesh(list(d.values()),"generic")
    for obj in audit:
        if obj["name"]=="Fuselage":
            obj["source"]="A350XWB-900.ac + A35K inserted barrels"
    parts={}
    i=0
    for obj in audit:
        j=i+obj["triangles"]*3
        a=data[i:j]
        n=obj["name"]
        if n=="Nacelle":
            tri=a.reshape(-1,3,16)
            lip=tri[:,:,2].mean(1)<25.78-L/2+.235
            tri[lip,:,15]=8
            radial=np.linalg.norm(np.stack([abs(a[:,0])-AXIS[0],a[:,1]-AXIS[1]],axis=1),axis=1)
            inner=(radial.reshape(-1,3).max(1)<1.632)&~lip
            tri[inner,:,14]=0
            tri[inner,:,8:11]=[.03,.04,.05]
        if n in ["Cube","Cube.001","Cube.002","Cube.003","Cube.004","Cube.030"]:
            a[:,8:11]=[.03,.04,.05]
        if n.startswith(("wing.","slat","hstab")):
            # Metallic slats and the wing's flat-colour swatches should not
            # request texture sampling at a degenerate tangent basis.
            tri=a.reshape(-1,3,16)
            flat=np.max(np.ptp(tri[:,:,12:14],axis=1),axis=1)<1e-5
            tri[flat,:,14]=0
            if n.startswith("slat"):
                tri[:,:,14]=0
                tri[:,:,15]=12
        if n.startswith("lgdoor.") or n in ["Fuselage","Fuselage.003"]:
            tri=a.reshape(-1,3,16)
            # The nested black well sidewalls of the gear-down source are
            # visible at the edge of the closed NLG doors. Continue the
            # port/starboard belly paint onto the exposed returns.
            mask=(tri[:,:,2].max(1)<-31.5)&(tri[:,:,1].min(1)<-1.94)&(abs(tri[:,:,0]).mean(1)<1.22)
            if n.endswith("front.2"):
                mask &= tri[:,:,13].min(1)>.85  # preserve NLG registration
            x,y,z=tri[mask,:,0],tri[mask,:,1],tri[mask,:,2]
            port=x.mean(1)[:,None]<0
            tri[mask,:,12]=np.where(port,.685+.012*(z+L/2),.752-.012*(z+L/2))
            tri[mask,:,13]=np.where(port,.429,.134)-(y+2.1)*.003
        parts[n]=a[:,:3]
        i=j
    return data,audit,parts


def section(points,axis,coord):
    """Intersect every triangle edge with a station plane."""
    t=points.reshape(-1,3,3).astype(float)
    a=t.reshape(-1,3)
    b=np.roll(t,1,axis=1).reshape(-1,3)
    active=(a[:,axis]<coord)!=(b[:,axis]<coord)
    a,b=a[active],b[active]
    return a+(b-a)*((coord-a[:,axis])/(b[:,axis]-a[:,axis]))[:,None]


def lamp_positions(parts):
    def on_edge(part,x):
        cut=section(parts[part],0,x)
        p=cut[cut[:,2].argmin()].copy()
        p[2]-=.044
        return p.tolist()
    def beacon(part,upper):
        v=parts[part]
        return [0,float(v[:,1].max()+.035 if upper else v[:,1].min()-.035),
                float((v[:,2].min()+v[:,2].max())/2)]
    x=3.75
    cut=section(parts["hstab"],0,x)
    z=cut[:,2].min()+.76
    # The exact skin intersection at the spotlight's centre.
    tri=parts["hstab"].reshape(-1,3,3).astype(float)
    a,b,c=tri.transpose(1,0,2)
    M=np.stack([(b-a)[:,[0,2]],(c-a)[:,[0,2]]],axis=-1)
    good=np.abs(np.linalg.det(M))>1e-10
    uv=np.linalg.solve(M[good],([x,z]-a[good][:,[0,2]])[:,:,None])[:,:,0]
    valid=(uv.min(1)>=0)&(uv.sum(1)<=1)
    h=a[good,1]+uv[:,0]*(b-a)[good,1]+uv[:,1]*(c-a)[good,1]
    logo=[x,float(h[valid].max()+.040),float(z)]
    tail=parts["Fuselage"]
    tail=tail[tail[:,2]>tail[:,2].max()-.04]
    return dict(nav=on_edge("wing.right.3",29.4),strobe=on_edge("winglet.right",30.83),
                upper=beacon("Cube.013",True),lower=beacon("Cube.009",False),
                landing=on_edge("wing.right.1",3.80),
                tail=[0.,float(tail[:,1].min()+.003),float(tail[:,2].max()+.04)],
                logo=logo,logoTarget=[0.,7.42,31.32])


def validate(data,parts):
    assert np.isfinite(data).all() and np.all(abs(np.linalg.norm(data[:,4:7],axis=1)-1)<.02)
    pts=data[:,:3]
    checks=[]
    def check(key,value,target):
        checks.append(dict(name=key,actual=float(value),target=float(target)))
        assert abs(value-target)<.005,checks[-1]
    check("length",np.ptp(pts[:,2]),L)
    check("span",np.ptp(pts[:,0]),SPAN)
    check("bodyWidth",np.ptp(parts["Fuselage"][:,0]),W)
    check("tailSpan",np.ptp(np.concatenate([parts["hstab"],parts["hstab.003"]])[:,0]),TAIL_SPAN)
    check("wingtipAftStation",float(parts["winglet.right"][:,2].max())+L/2,50.58)
    check("inletStation",float(parts["Nacelle"][:,2].min())+L/2,25.78)
    n=parts["Nacelle"]
    check("nacelleWidth",np.ptp(n[n[:,0]>0,0]),3.94)
    for i,side in enumerate([-1,1],1):
        a=parts[f"fan_eng{i}"][:,:2]
        axis=AXIS*[side,1]
        assert np.linalg.norm((a.min(0)+a.max(0))/2-axis)<.002
        check("fanDiameter"+str(i),2*np.linalg.norm(a-axis,axis=1).max(),FAN_D)
    for i,s in enumerate(DOORS,1):
        z=parts["doors"][:,2]+L/2
        z=z[abs(z-s)<1]
        check("door"+str(i),.5*(z.min()+z.max()),s)
    return checks


def main():
    data,audit,parts=build()
    lights=lamp_positions(parts)
    checks=validate(data,parts)
    report=dict(id=ASSET,aircraft="a35k",family="a350",engine="xwb",engineVariant="Trent XWB-97",
                length=L,span=SPAN,bodyWidth=W,tailSpan=TAIL_SPAN,engineXY=AXIS.tolist(),bodyCenterY=0,
                finHeight=float(data[:,1].max()),lights=lights,textureSlots=["wings.png","paint"],
                triangles=len(data)//3,vertices=len(data),sha256=hashlib.sha256(data).hexdigest(),
                constraints=checks,objects=audit,
                adaptation="A350-1000 exterior derived from GPL A350-900, with two new windowed barrels, "
                "independent wing, tail, door, lighting and XWB-97 station corrections. "
                "See ThirdParty/Expansion/a35k/NOTES.md.")
    print("Building BVH",flush=True)
    build_bvh(data,DEST/(ASSET+".bvh"))
    data.tofile(DEST/(ASSET+".mesh"))
    (DEST/(ASSET+".json")).write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(ASSET,len(data)//3,report["sha256"])


if __name__=="__main__":
    main()
