"""Rebuild 747-8 Intercontinental, GEnx-2B and three native FlightGear paints.

Run .venv/bin/python scripts/expansion/b748.py. All sources are local.
See ThirdParty/Expansion/b748/NOTES.md for provenance and limitations.
"""
from pathlib import Path
import copy
import hashlib
import json
import shutil
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from convert_models import read_ac, mesh, subdivide_surface, build_bvh

SOURCE = ROOT / 'ThirdParty/Expansion/b748'
MODELS = ROOT / 'Sources/Winglight/Resources/Models'
LIVERIES = MODELS.parent / 'Liveries'
OUTPUT = ROOT / '.build/expansion/b748'
ID = 'b748-genx'
REV = '008f79086c5c8cbf84cd5ee18ad65f532c63c054'
URL = f'https://raw.githubusercontent.com/FirstOfficerDelta/747-8i/{REV}/'
# Boeing 747-8 ACAP Rev E 2.2.2, GE Aerospace GEnx comparison table.
LENGTH, SPAN, BODY, TAIL = 76.25, 68.40, 6.50, 21.99
FAN_D = 104.7 * .0254
INNER, OUTER = 11.93, 21.18
CENTERS = [[-OUTER, -2.10], [-INNER, -3.28], [INNER, -3.28], [OUTER, -2.10]]
NOSE = -LENGTH/2
STATIONS = [35.86, 27.25, 27.25, 35.86]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_source():
    for item in (SOURCE / 'SHA256SUMS').read_text().splitlines():
        digest, rel = item.split('  ', 1)
        if sha(SOURCE / rel) != digest:
            raise ValueError(f'747-8 source differs from pinned revision: {rel}')


def liveries():
    rows = []
    for code, title, english, region, xml in [
        ('CCA', '中国国际航空', 'Air China', '中国', 'CCA'),
        ('DLH', '汉莎航空', 'Lufthansa (2018)', '欧洲', 'DLH_2018'),
        ('KAL', '大韩航空', 'Korean Air', '亚洲与中东', 'KAL')
    ]:
        model = SOURCE / 'Models'
        p = model / 'Liveries/748I' / (xml+'.xml')
        doc = ET.parse(p)
        images = []
        for section in ('livery', 'wings', 'turbofans'):
            src = model / doc.findtext(f'.//{section}/texture')
            # The XML has an underscore in a filename that uses a hyphen in Git.
            if src.name == 'DLH_2018_turbofan.png':
                src = src.with_name('DLH_2018-turbofan.png')
            dest = LIVERIES / ('ex-b748-' + src.name)
            shutil.copyfile(src, dest)
            with Image.open(dest) as im:
                size = list(im.size)
                im.verify()
            images.append(dict(file=dest.name, url=URL+src.relative_to(SOURCE).as_posix(),
                               sha256=sha(dest), size=size, bytes=dest.stat().st_size))
        rows.append(dict(id=ID+'-'+code, code=code, title=title, english=english, region=region,
                         aircraft='b748', model=ID, texture=images[0]['file'],
                         textures=[s['file'] for s in images], engineTexture=None,
                         resolution=max(images[0]['size']), textureSize=images[0]['size'],
                         note='GEnx-2B · 747-8i 原生涂装 · 机身 2048 × 1024 · 风扇几何适配',
                         special=False, sources=images, metadataURL=URL+p.relative_to(SOURCE).as_posix(),
                         credit='FirstOfficerDelta/747-8i, LincolnWorks, Grupo FGBr' +
                                (' · E-Savageair' if code=='CCA' else '')))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT/'rows.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n')


def clean(o):
    """Drop unreferenced Blender vertices, notably six opposite-side engine points."""
    ids = np.unique([i for f in o['faces'] for i in f[0]])
    remap = {i:ix for ix,i in enumerate(ids)}
    o['vertices'] = o['vertices'][ids]
    o['faces'] = [([remap[i] for i in refs], flags, uv) for refs,flags,uv in o['faces']]


def project(triangles, points, axis, maximum=True):
    """Orthographic ray to the visible triangle, used for glass and lighting."""
    axes = [i for i in range(3) if i!=axis]
    a,b,c = triangles.transpose(1,0,2)
    lo = triangles.min(1)[:,axes]
    hi = triangles.max(1)[:,axes]
    result = []
    for p in points:
        q = p[axes]
        selected = (lo[:,0]<=q[0]) & (lo[:,1]<=q[1]) & (hi[:,0]>=q[0]) & (hi[:,1]>=q[1])
        v0 = b[selected]-a[selected]
        v1 = c[selected]-a[selected]
        v2 = p-a[selected]
        i,j = axes
        det = v0[:,i]*v1[:,j]-v0[:,j]*v1[:,i]
        with np.errstate(divide='ignore', invalid='ignore'):
            u = (v2[:,i]*v1[:,j]-v2[:,j]*v1[:,i])/det
            v = (v0[:,i]*v2[:,j]-v0[:,j]*v2[:,i])/det
            valid = (np.abs(det)>1e-10)&(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)
        z = a[selected,axis][valid]+u[valid]*v0[valid,axis]+v[valid]*v1[valid,axis]
        if not len(z):
            raise ValueError(f'No skin under point {p}')
        result.append(float(max(z) if maximum else min(z)))
    return np.array(result)


def airframe(raw):
    byname = {o['name']:o for o in raw}
    fus = byname['fuselage_1']
    f = fus['vertices']
    # Match all 40 glass vertices to the corresponding aperture boundary.
    # In the original the top course is recessed vertically by 76 mm.
    glazing = byname['cockpitshell_0_0']['vertices']
    for k,pt in enumerate(glazing):
        score = np.linalg.norm((f-pt)*[1,.1,1],axis=1)
        index = np.argmin(score)
        assert score[index] < .009
        glazing[k] = f[index]
    # Calibrate the cylindrical section, excluding the wing/body fairing.
    barrel = f[(f[:,0]>11)&(f[:,0]<16)]
    body_scale = BODY / np.ptp(barrel[:,2])
    xmin = byname['nosecone']['vertices'][:,0].min()
    xmax = byname['vstab']['vertices'][:,0].max()
    smax = np.max(np.abs(byname['wing.001']['vertices'][:,2]))
    tmax = max(np.max(np.abs(byname['hstab_'+i]['vertices'][:,2])) for i in ('L','R'))
    cy = (barrel[:,1].min()+barrel[:,1].max())/2
    def position(v, tail=False):
        a,y,s = np.asarray(v).T
        # Preserve the side tail and wing roots at the fuselage, correcting
        # each tip independently instead of stretching the cabin.
        side = np.interp(abs(s), [0,BODY/2/body_scale,tmax if tail else smax],
                         [0,BODY/2,(TAIL if tail else SPAN)/2])
        return np.stack([-np.sign(s)*side,(y-cy)*body_scale, NOSE+(a-xmin)*LENGTH/(xmax-xmin)],axis=-1)
    cabin = byname['cabinwindows']
    objects = []
    for o in raw:
        name, t = o['name'],o['texture']
        if name.endswith('.in') or name.startswith(('fuselage_in','fuselage.002','beacon.')):
            continue
        if t == 'fuselage.png':
            part = 3 if name in ('vstab','rudder_1') else 1
            tid = 10
            if name == 'cabinwindows':
                part, tid = 13, 0
        elif t == 'wings.png':
            part, tid = 2, 11
        elif name == 'cockpitshell_0_0':
            part, tid = 5, 0
        elif 'wiper' in name:
            part, tid = 9, 0
        elif name.startswith('pitot.'):
            part, tid = 12, 0
        elif name == 'exhaust_apu':
            part, tid = 4, 0
        else:
            continue
        o['part'] = part
        o['textureIndex'] = tid
        o['vertices'] = position(o['vertices'], name.startswith(('hstab_','elevator_')))
        if name in ('fuselage_1','fuselage_1.001','nosecone'):
            subdivide_surface(o, 3 if name=='fuselage_1' else 2)
        objects.append(o)
    # Catmull-Clark relaxes the cylindrical sides. Recalibrate after
    # smoothing and preserve the original endpoints at the outboard tips.
    fv = fus['vertices']
    mid_fuse = fv[(fv[:,2]>7)&(fv[:,2]<11.3)]
    r = np.ptp(mid_fuse[:,0])*.5
    for o in objects:
        before = o['vertices'][:,0]
        o['vertices'][:,0] = np.sign(before)*np.interp(abs(before),[0,r,5,SPAN/2],[0,BODY/2,5,SPAN/2])
    # The source models individual windows as 247 raised ten-vertex skins.
    # Re-seat on the smoothed barrel to avoid floating or buried panes.
    skin, _ = mesh([fus],'generic')
    tris = skin[:,:3].reshape(-1,3,3)
    panes = cabin['vertices']
    for sign in (-1,1):
        side = sign*panes[:,0]>0
        ts = tris[sign*tris[:,:,0].mean(1)>0]
        panes[side,0] = project(ts, panes[side], 0, sign>0) + sign*.008
    return objects,position


def surface_of_revolution(name, rings, part, center):
    count = len(rings[0])
    faces = []
    for i in range(len(rings)-1):
        for j in range(count):
            a,b = i*count+j,i*count+(j+1)%count
            faces.append(([a,b,b+count,a+count],16,[[0.,0.]]*4))
    return dict(name=name, vertices=np.vstack(rings), faces=faces, part=part, texture='',
                textureIndex=0, file='b748.py', source='Winglight GEnx-2B inlet', fanCenter=center)


def powerplants(raw):
    """Retain the 747 cowl, reverser, chevrons, pylons and hot nozzle.
    Match four independently calibrated GEnx-2B inlet and fan stations.
    """
    result = []
    # Remove the source's small toe-in for a common axial rotation basis.
    angle = np.radians(2.)
    def engine_space(v):
        aft,up,side = v.T
        out = abs(side)>16
        x = np.abs(side)-np.where(out,21.0716,11.9072)
        y = up+np.where(out,1.30961,2.48954)
        z = aft-np.where(out,2.66,-5.981)
        x,z = x*np.cos(angle)-z*np.sin(angle), z*np.cos(angle)+x*np.sin(angle)
        root = np.where(out,OUTER,INNER)
        pos = np.column_stack([-np.sign(side)*(root+x*(3.20/3.5194)),
              np.where(out,-2.1,-3.28)+y*(3.20/3.5194),
              NOSE+np.where(out,35.86,27.25)+.99+z])
        return pos
    for o in raw:
        name = o['name']
        if name.startswith(('turbofan_capa','line')):
            o['vertices'] = engine_space(o['vertices'])
            p = o['vertices']
            if name.startswith('line'):
                # Bend only the upper mount into the wing box. Limiting the
                # correction to its top prevents displacing the nacelle.
                outer = name == 'line.001'
                fade = np.clip((p[:,1]+(1.1 if outer else 1.93))/.45, 0., 1.)
                dz = p[:,2]
                rise = (np.interp(dz,[0,2.25,5,7.5,8.7],[.05,.285,.18,.14,.105])
                        if outer else np.interp(dz,[-8,-6,-4,0],[.03,.245,.08,0]))
                p[:,1] += fade * rise
            if name.startswith('turbofan_capa_noz.'):
                # Move the old 24-sided inner-wall start behind the fan.
                # A new continuous duct occupies this interval.
                z0 = NOSE + np.where(abs(p[:,0])>16,35.86,27.25)
                p[:,2] = np.maximum(p[:,2], z0+1.57)
            o['part'] = 4
            o['textureIndex'] = 12
            if name.startswith(('turbofan_capa_L','turbofan_capa_R','turbofan_capa_rev')):
                subdivide_surface(o,2)
            result.append(o)
    # Native blade mesh uses 25 low-poly blades. Use the existing GPL GEnx
    # family rotor with 18 curved blades and adapt just that stage to -2B.
    donor = read_ac(ROOT/'ThirdParty/Widebody/b787/GEnx.ac')
    blade = next(o for o in donor if o['name']=='eng1fan')
    cone = next(o for o in donor if o['name']=='eng1fanb')
    fv = blade['vertices']
    axis = (fv.max(0)+fv.min(0))/2
    radius = np.linalg.norm(fv[:,1:]-axis[1:],axis=1).max()
    scale = (FAN_D/2)/radius
    for j,center in enumerate(CENTERS):
        idx = j+1
        x,y = center
        z = STATIONS[j]+NOSE
        for donor_part,label in [(blade,'fan'),(cone,'spinner')]:
            rotor = copy.deepcopy(donor_part)
            a,u,s = (rotor['vertices']-axis).T*scale
            rotor.update(name=f'GEnx2B_{label}_{idx}',texture='',textureIndex=0,part=6,
                         vertices=np.column_stack([x-s,y+u,z+1.14+a]),
                         source='b787/GEnx.ac (resized rotating stage)',fanCenter=center)
            if label=='spinner':
                # Project the original spiral island onto the detailed dome.
                uv = np.column_stack([.8018+s*.096, .8351-u*.096])
                rotor['faces'] = [(ids,flags,uv[ids].tolist()) for ids,flags,_ in rotor['faces']]
                rotor['textureIndex'] = 12
            result.append(rotor)
        # Join the original 24-sided inlet flange to a circular throat.
        # A smaller visual spinner and dimensioned rotor replace the source
        # painted disk. The duct encloses the blade tips through all angles.
        lipname = ['intake','intake.003','intake.002','intake.001'][j]
        flange = engine_space(next(o for o in raw if o['name']==lipname)['vertices'])
        azimuth = np.arctan2(flange[:,1]-y,flange[:,0]-x)
        pts = flange[abs(flange[:,2]-z-(.385-.084*np.sin(azimuth)))<.025]
        # Two halves share endpoints. Weld duplicated stations by azimuth.
        bins = np.rint(np.arctan2(pts[:,1]-y,pts[:,0]-x)*12/np.pi).astype(int)%24
        pts = np.array([pts[bins==k].mean(0) for k in np.unique(bins)])
        assert len(pts)==24, (idx, len(pts))
        order = np.argsort(np.arctan2(pts[:,1]-y,pts[:,0]-x))
        pts = pts[order]
        # Include all four arc subdivisions along the original cowl seam.
        outer = np.array([p+(q-p)*i/4 for p,q in zip(pts,np.roll(pts,-1,axis=0))
                          for i in range(4)])
        theta = np.arctan2(outer[:,1]-y,outer[:,0]-x)
        def ring(r,delta):
            return np.column_stack((x+r*np.cos(theta),y+r*np.sin(theta),
                                    z+delta+np.zeros_like(theta)))
        def inclined(r,delta):
            return ring(r,delta+.045*(1-np.sin(theta)))
        # Match the original upper/lower inlet asymmetry, then converge
        # smoothly to the common circular fan duct.
        offset = .037*np.sin(theta)
        rings = [outer, inclined(1.435+offset,.207),inclined(1.420+.84*offset,.09),
                 inclined(1.405+.72*offset,.032),inclined(1.385+.61*offset,.008),
                 inclined(1.367+.55*offset,0),inclined(1.346+.45*offset,.005),
                 inclined(1.328,.028),inclined(1.311,.075),inclined(1.305,.158)]
        result.append(surface_of_revolution('Inlet_'+str(idx),rings,8,center))
        # Single continuous dark duct and backstop, no line of sight through the engine.
        duct = [rings[-1],ring(1.309,.285),ring(1.331,.495),ring(1.354,.79),
                ring(1.354,1.39),ring(1.35,1.425),ring(.332,1.425),ring(.332,1.285),ring(0,1.285)]
        result.append(surface_of_revolution('engcore_duct_'+str(idx),duct,4,center))
    return result


def lamps(position, data):
    # Original 747 FlightGear model XML uses x aft, y starboard, z up.
    doc=ET.parse(SOURCE/'Models/747-8i.xml')
    def from_xml(name,tail=False,occurrence=0):
        m = [it for it in doc.findall('model') if it.findtext('name')==name][occurrence]
        x,y,z = [float(m.findtext('offsets/'+k+'-m')) for k in 'xyz']
        return position([x,z,-y],tail).tolist()
    out = {k:from_xml(n,k=='logo') for k,n in {
        'nav':'NavLight.Right','strobe':'Strobe.Right','upper':'Beacon.Upper',
        'lower':'Beacon.Lower','tail':'StrobeLight.Tail','logo':'light.logo1',
        'landing':'LandingLight.Outbd.Left'}.items()}
    # Two positive-Y offsets and their mirrors have the same upstream name.
    out['landingOuter'] = from_xml('LandingLight.Outbd.Left',occurrence=1)
    out['logoTarget'] = position([36.9,9.7,0]).tolist()
    tri = data[:,:3].reshape(-1,3,3)
    for key in ('upper','lower','logo'):
        p=np.array(out[key])
        out[key][1]=float(project(tri,[p],1,key!='lower')[0]+(-.04 if key=='lower' else .045))
    # Keep emitters above the surface at the XML stations.
    for key in ('nav','strobe','landing','landingOuter'):
        p=np.array(out[key])
        wing = tri[data[::3,14]==11]
        p[2]=float(project(wing,[p],2,False)[0]-.046)
        out[key]=p.tolist()
    p=np.array(out['nav'])
    p[2]=float(project(tri,[p],2)[0]+.05)
    out['wingRear']=p.tolist()
    tail = np.array(out['tail'])
    tail[0] = .05
    out['tail'][2] = float(project(tri,[tail],2)[0]+.052)
    return out


def build():
    raw = read_ac(SOURCE/'Models/747-8i.ac')
    for o in raw:
        clean(o)
    objects,position = airframe(raw)
    objects += powerplants(raw)
    data,audit = mesh(objects,'generic')
    start=0
    byname={o['name']:o for o in objects}
    for item in audit:
        end = start+3*item['triangles']
        o=byname[item['name']]
        if o['part'] in (6,8):
            assert np.all(data[start:end,15]==o['part'])
            data[start:end,8:10] = o['fanCenter']
            item['fanCenter'] = o['fanCenter']
        start=end
    assert start==len(data) and np.isfinite(data).all()
    assert np.all(abs(np.linalg.norm(data[:,4:7],axis=1)-1)<.02)
    lights=lamps(position,data)
    pts=data[:,:3]
    htail=np.concatenate([o['vertices'] for o in objects if o['name'].startswith('hstab_')])
    aft_body = pts[(data[:,15]==1)&(pts[:,2]>7)&(pts[:,2]<11.3)]
    checks = [('length', LENGTH,np.ptp(pts[:,2])),('span',SPAN,np.ptp(pts[:,0])),
              ('bodyWidth',BODY,np.ptp(aft_body[:,0])),('tailSpan',TAIL,np.ptp(htail[:,0]))]
    for i,(x,y) in enumerate(CENTERS):
        f = data[(data[:,15]==6)&(abs(data[:,8]-x)<.0001)]
        rim = data[(data[:,15]==8)&(abs(data[:,8]-x)<.0001)]
        r = np.linalg.norm(f[:,:2]-[x,y],axis=1)
        checks.extend([(f'fanDiameter{i+1}', FAN_D,r.max()*2),
                       (f'inletStation{i+1}',STATIONS[i],rim[:,2].min()-NOSE)])
    checks=[dict(name=k,target=float(t),actual=float(a)) for k,t,a in checks]
    print(checks,flush=True)
    assert all(abs(c['actual']-c['target'])<.005 for c in checks),checks
    path=MODELS/(ID+'.mesh')
    path.write_bytes(data.tobytes())
    build_bvh(data,MODELS/(ID+'.bvh'))
    info=dict(id=ID,aircraft='b748',family='b747',engine='genx',length=LENGTH,span=SPAN,
              bodyWidth=BODY,tailSpan=TAIL,engineXY=CENTERS[2],engineCenters=CENTERS,
              engineZ=[q+NOSE+1.14 for q in STATIONS],
              bodyCenterY=0,finHeight=float(pts[:,1].max()),lights=lights,
              textureSlots=['paint','wings.png','engine'],triangles=len(data)//3,
              vertices=len(data),sha256=sha(path),constraints=checks,objects=audit)
    (MODELS/(ID+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
    print(ID,info['triangles'],'triangles',lights,flush=True)


if __name__=='__main__':
    verify_source()
    liveries()
    if '--paint-only' not in sys.argv:
        build()
