"""747-400 passenger exterior. Run .venv/bin/python scripts/expansion/b744.py.

Source attribution and references are in ThirdParty/Expansion/b744/NOTES.md.
AC3D input (aft, up, port) -> Winglight (starboard, up, aft), metres.
"""
from pathlib import Path
import copy
import hashlib
import json
import shutil
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from convert_models import read_ac, subdivide_surface, mesh, build_bvh

SRC = ROOT / 'ThirdParty/Expansion/b744'
FG = SRC / 'Models'
MODELS = ROOT / 'Sources/Winglight/Resources/Models'
LIVERIES = MODELS.parent / 'Liveries'
BUILD = ROOT / '.build/expansion/b744'
REV = '887ff4746c373e7167e664457200165fb6dfaa22'
URL = f'https://raw.githubusercontent.com/FGMEMBERS/747-400/{REV}/'
# Boeing D6-58326-1, Rev F, section 2.2.1, page 2-14.
LENGTH, SPAN, WIDTH, TAIL = 70.67, 64.92, 6.50, 22.17
NOSE, BARREL, HSTAB = -LENGTH/2, 68.63, 69.85
BASE = ['paint', '747-400_wingtop.png', '747-400_wingbottom.png', '747-400_misc.png']
SLOTS = {'cf6': BASE+['747-400_engine.png'], 'pw': BASE+['pw_extra.png', 'pw_fan.png', 'pw_inside.png']}
# [inner station, outer station, nacelle width, fan diameter].
ENGINE = {'cf6': (23.01,32.16,2.84,2.362), 'pw': (23.24,32.41,2.79,2.3876)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_source():
    for item in (SRC/'SHA256SUMS').read_text().splitlines():
        sha, path = item.split('  ', 1)
        if digest(SRC/path) != sha:
            raise ValueError(f'747-400 source differs from pinned revision: {path}')


def tidy_paint(original, dest, code):
    """Remove template artefacts without redrawing airline marks."""
    a = np.array(Image.open(original).convert('RGB'))
    if code == 'CCA':
        # Red L-shaped drafting marks, and white blocks across the lower
        # baggage doors. Fill only the marks using neighbouring grey.
        for x,y in ((626,196),(1712,477)):
            patch = a[y-2:y+46,x-2:x+23]
            mask = patch[:,:,0].astype(int)-patch[:,:,1]>12
            patch[mask] = a[y-2:y+46,x+25:x+50][mask]
        patch = a[505:524,1910:1971]
        mask = patch.min(2)>148
        patch[mask] = a[482:501,1910:1971][mask]
        patch = a[497:516,856:917]
        mask = patch.min(2)>148
        patch[mask] = a[478:497,856:917][mask]
    else:
        # The upstream template still had TD, mirrored on the port side.
        # D-ABVA photos show VA. Draw those two simple letters on each face.
        for x,mirror in ((449,False),(1028,True)):
            colour = tuple(a[668,x-7])
            tile = Image.new('RGB',(96,64),colour)
            d = ImageDraw.Draw(tile)
            d.line([(7,8),(22,54),(37,8)],fill='white',width=8,joint='curve')
            d.line([(44,55),(61,10),(78,55)],fill='white',width=8,joint='curve')
            d.line([(50,39),(73,39)],fill='white',width=7)
            tile = tile.resize((24,16),Image.Resampling.LANCZOS)
            if mirror:
                tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            a[663:679,x:x+24] = np.asarray(tile)
    Image.fromarray(a).save(dest)


def paint_rows():
    pw = json.loads((MODELS/'a332-pw.json').read_text())['textureSlots']
    catalog = json.loads((LIVERIES/'catalog.json').read_text())
    donor = next(r for r in catalog if r.get('model') == 'a332-pw' and r['code'] == 'CSN')
    pw_sources = dict(zip(pw, donor['sources']))
    rows = []
    for key, code, title, english, region, note in [
        ('pw','CCA','中国国际航空','Air China (B-2447)','中国',
         'PW4056 · 747-400 原生机身涂装 · PW4000 网格按 94 英寸风扇适配'),
        ('cf6','DLH','汉莎航空','Lufthansa (D-ABVA)','欧洲',
         'CF6-80C2B1F · 747-400 原生涂装 · 历史涂装')
    ]:
        ident = 'b744-'+key
        xml = FG/'Liveries'/(code+'.xml')
        paint = FG/ET.parse(xml).findtext('.//livery/texture')
        sources = []
        for name in SLOTS[key]:
            if name.startswith('pw_') and name in pw_sources:
                src = pw_sources[name]
                assert digest(LIVERIES/src['file']) == src['sha256']
                sources.append(src)
                continue
            original = paint if name == 'paint' else FG/name
            dest = LIVERIES/('ex-b744-'+original.name)
            if name=='paint':
                tidy_paint(original,dest,code)
            else:
                shutil.copyfile(original, dest)
            with Image.open(dest) as image:
                size = list(image.size)
                image.verify()
            sources.append(dict(file=dest.name, url=URL+original.relative_to(SRC).as_posix(),
                                sha256=digest(dest), size=size, bytes=dest.stat().st_size))
            if name=='paint':
                sources[-1].update(derivedFrom=[dict(file=original.name,url=sources[-1]['url'],
                                    sha256=digest(original),size=size,bytes=original.stat().st_size)],
                                   recipe='scripts/expansion/b744.py',license='GPL-2.0-only')
        rows.append(dict(id=ident+'-'+code, code=code, title=title, english=english, region=region,
                         aircraft='b744', model=ident, texture=sources[0]['file'],
                         textures=[e['file'] for e in sources], engineTexture=None,
                         resolution=max(sources[0]['size']), textureSize=sources[0]['size'],
                         note=note, special=False, sources=sources,
                         metadataURL=URL+xml.relative_to(SRC).as_posix(),
                         credit='FGMEMBERS/747-400, Gijs de Rooy et al.'+
                                (' · PW4000: JMaverick16/Airbus_A330' if key=='pw' else '')))
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD/'rows.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')


def window_mask():
    """Extract actual window positions at source size from both native skins."""
    images = [np.asarray(Image.open(FG/'Liveries'/(code+'.png')).convert('RGB'))
              for code in ('DLH','CCA')]
    mask = Image.new('L',(4096,1024))
    draw = ImageDraw.Draw(mask)
    counts = []
    for top in (56,145,337,426):
        candidates = []
        for image in images:
            pixels = image[top:top+12,:2340]
            neutral = (pixels.max(-1)<195)&(pixels.min(-1)>88)&(np.ptp(pixels,-1)<28)
            candidates.append(neutral.sum(0)>=6)
        xs = np.flatnonzero(candidates[0] & candidates[1])
        runs = np.split(xs,np.where(np.diff(xs)>1)[0]+1)
        windows = [s for s in runs if 7<=len(s)<=11]
        counts.append(len(windows))
        for s in windows:
            draw.rounded_rectangle((int(s[0]),top,int(s[-1]),top+11), radius=2, fill=255)
    assert min(counts)>15 and sum(counts)>185, counts
    mask.convert('RGBA').save(MODELS/'b744-windows.png')
    return counts


def offsets():
    result = {}
    for file in ('747-400.xml','747-400_wings.xml'):
        for node in ET.parse(FG/file).findall('model'):
            position = node.find('offsets')
            if position is None:
                continue
            k = node.findtext('name') or ('logo' if 'light-logo' in node.findtext('path','') else '')
            if k:
                a,s,u = [float(position.findtext(key+'-m','0')) for key in 'xyz']
                result[k] = np.array([a,u,-s])
    return result


def airframe():
    body = read_ac(FG/'747-400_fuselage.ac')
    wings = read_ac(FG/'747-400_wings.ac')
    obj = {o['name']:o['vertices'] for o in body+wings}
    xmin = obj['nosecone'][:,0].min()
    end = obj['fuselage'][:,0].max()
    fin = obj['vstab'][:,0].max()
    h_end = obj['hstab'][:,0].max()
    wing_half = abs(obj['winglet_right'][:,2]).max()
    tail_half = np.ptp(obj['hstab'][:,2])/2
    barrel = obj['fuselage'][np.isclose(obj['fuselage'][:,0],-10)]
    radius = np.ptp(barrel[:,2])/2
    scale = WIDTH/(radius*2)

    def position(v, tail=False):
        a,u,s = np.asarray(v).T
        # Preserve fuselage-to-wing joins while calibrating the independent spans.
        x = -np.sign(s)*np.interp(abs(s),[0,radius,tail_half if tail else wing_half],
                                  [0,WIDTH/2,(TAIL if tail else SPAN)/2])
        z = NOSE+np.interp(a,[xmin,end,h_end,fin],[0,BARREL,HSTAB,LENGTH])
        return np.stack([x,(u-.35)*scale,z],axis=-1)

    parts = []
    pylons = []
    for o in body+wings:
        name, tex = o['name'], o['texture']
        if tex.startswith('747-400_'):
            # FlightGear repeats the image. The Metal and UE paths may clamp.
            # Move whole negative-U islands back onto the principal tile.
            for ids,flags,uv in o['faces']:
                for pair in uv:
                    if -1 <= pair[0] < 0:
                        pair[0] += 1
        if name.startswith(('cockpitshell','cockpitdoor','lav','fuselage.','wlg_left_door.',
                            'cargodoor1_0')):
            continue
        if name.startswith('eng.'):
            pylons.append(o)
            continue
        if tex == 'BOE.png':
            tex = 'paint'
        o['textureIndex'] = 10+BASE.index(tex) if tex else 0
        part = 2
        if tex=='paint' and not name.startswith('winglet'):
            part = 1
        if name in ('rudder','vstab'):
            part = 3
        if name=='cockpit.windows':
            part = 5
        if 'wiper' in name:
            part = 9
        o['part'] = part
        o['vertices'] = position(o['vertices'],name.startswith(('hstab','elevator')))
        if name in ('rudder','vstab'):
            # A linear fin transform keeps the long hinge line straight even
            # though the APU and stabilizer have separate reference stations.
            raw = obj[name].copy()
            if name=='rudder':
                raw[[0,2,4,6,9,11,12,14],1] = [7.665]*8
                raw[[8,10,13,15],1] = 13.5923
                ids = [2,3,6,7,8,9,12,13]
                raw[ids,0] = np.interp(raw[ids,1],[4.0162,14.3534],[33.2344,40.084])-.006
            anchor = obj['vstab'][:,0].min()
            z0 = position([anchor,0,0])[2]
            o['vertices'][:,2] = z0+(raw[:,0]-anchor)*(LENGTH/2-z0)/(fin-anchor)
            o['vertices'][:,1] = (raw[:,1]-.35)*scale
        if name=='nosecone':
            # The opening radome contains a second inward skin with UVs to a
            # blank blue patch. Keep only the closed exterior and its seam.
            o['faces'] = [f for f in o['faces'] if max(f[0])<225]
            v = o['vertices']
            v[np.isclose(v[:,2],position([-28.700211,0,0])[2]),2] = position([-28.700993,0,0])[2]
        if name=='cargodoor1' or name.startswith('nlg_'):
            # The source uses the same few pixels on both sides of the
            # hinges. Continue the matching cylindrical UV on the outer face.
            raw = obj[name]
            def coords(ids):
                a,u,_ = raw[ids].T
                if name=='cargodoor1':
                    uv = [1357.3-a*33.46,459.16-u*33.46]
                else:
                    uv = [1002.6+a*33.46,177.64-u*33.46]
                return (np.stack(uv,axis=-1)/[4096,1024]).tolist()
            o['faces'] = [(ids,flags,coords(ids)) for ids,flags,_ in o['faces']]
        if name in ('rudder','hstab','elevator_left','elevator_right'):
            # Hidden hinge caps in this AC source have UVs up to 1,770 repeats.
            # Point them at adjacent solid colour instead of aliasing the atlas.
            uv = [.090,.844] if name=='rudder' else [.70,.92]
            o['faces'] = [(ids,flags,[uv]*len(ids) if np.max(np.abs(coords))>3 else coords)
                          for ids,flags,coords in o['faces']]
        if name in ('fuselage','nosecone'):
            subdivide_surface(o,3 if name=='fuselage' else 2)
            if name=='nosecone':
                # Continue both cheatlines across the radome at the exact
                # fuselage UV scale. Do not interpolate between atlas islands.
                v = o['vertices']
                u = 42.3632+(v[:,2]-position([-28.700993,0,0])[2])*33.39
                t = 177.64-(v[:,1]/scale+.35)*33.4625
                uv = np.column_stack([u/4096,t/1024])
                o['faces'] = [(ids,flags,uv[ids].tolist()) for ids,flags,_ in o['faces']]
        parts.append(o)
    data,audit = mesh(parts,'generic')
    # Subdivision can carry the APU fairing UV just beyond the top of the
    # aft fuselage artwork into a blue patch. Keep each side within its tile.
    aft = (data[:,15]==1)&(data[:,2]>25)&(data[:,1]>3.8)&(data[:,14]==10)
    t = data[aft,13]
    data[aft,13] = np.maximum(t, np.where(t<.25,29,310)/1024)
    # Measure forebody diameter on the real level-3 skin. Keep the slightly
    # wider wing/body fairing, scaling laterally only around the forward barrel.
    sel = (data[:,15]==1)&(data[:,2]>-18)&(data[:,2]<-15)
    local = np.interp(data[:,2],[-29,-22,-15,-11],[0,1,1,0])
    data[:,0] *= 1 + local*(WIDTH/np.ptp(data[sel,0])-1)
    for item,start in zip(audit,np.cumsum([0]+[3*i['triangles'] for i in audit[:-1]])):
        xyz = data[start:start+3*item['triangles'],:3]
        item.update(min=xyz.min(0).tolist(),max=xyz.max(0).tolist())
    return data,audit,pylons,position


def engines(key,pylons,position,stations):
    inner,outer,cowl_d,fan_d = ENGINE[key]
    slots = SLOTS[key]
    is_pw = key=='pw'
    if is_pw:
        raw = [o for o in read_ac(ROOT/'ThirdParty/Widebody/a330/pw4000.ac')
               if o['vertices'][:,2].mean()>0 and o['name']!='pw.pylon0' and o['faces']]
        fan_name, skin_name, lip_name = 'fan0','pw.nacelle0','pw.rim0'
    else:
        raw = read_ac(FG/'GE_CF6-80C2B1F.ac')
        fan_name, skin_name, lip_name = 'Blades','engine_body_1','engine_chrome'
    obj = {o['name']:o['vertices'] for o in raw}
    fan = obj[fan_name]
    skin = obj[skin_name]
    center = (fan.min(0)+fan.max(0))/2
    lip = obj[lip_name][:,0].min()
    scale = cowl_d/np.ptp(skin[:,2])
    # Preserve the original CF6 fore/aft stations. Reproportion the longer
    # 100-inch donor PW4000 in three axes for the 94-inch 747 installation.
    ax = scale if is_pw else 1.
    transforms = []
    for p in pylons:
        index = int(p['name'].split('.')[1][0])
        origin = stations[f'engine.{index}']
        signed = 1 if index>2 else -1
        external = index in (1,4)
        x,y = signed*(21.00 if external else 11.68),float(position(origin)[1])
        z = NOSE+(outer if external else inner)
        # Preserve 747-400 pylon profile. Move the leading attachment to
        # the new cowl and ease the aft attachment onto the swept wing.
        pl = copy.deepcopy(p)
        v = position(pl['vertices'])
        offset = z-v[:,2].min()
        weight = np.clip((v[:,2]-v[:,2].min()-2.7)/6,0,1)
        v[:,0] += x-position(origin)[0]
        v[:,1] += (0 if external else -.13)*weight
        v[:,2] += (.45 if is_pw else .12)+offset*(1-.5*weight)
        # The front of the pylon has to stay out of the resized rotor disk.
        v[:,1] = np.maximum(v[:,1],y+1.29-np.maximum(0,v[:,2]-z-1.7)*.36)
        if external:
            # Choose the matching unpainted pylon instead of the source's
            # orange-marked alternative, unused on both references.
            pl['faces'] = [(ids,flags,[[u,t+.078125] for u,t in coords])
                           for ids,flags,coords in pl['faces']]
        pl.update(vertices=v,part=2,textureIndex=10+slots.index(pl['texture']))
        transforms.append((x,y,z,pl))
    transforms.sort(key=lambda t:t[0])

    template = []
    for o in raw:
        name = o['name']
        v = o['vertices']
        spin = name in (fan_name,'Cone','fan.cone0')
        origin = center if spin else (skin.min(0)+skin.max(0))/2
        if not is_pw and not spin:
            origin = np.zeros(3)
        # The same radial scale is used for all mating non-rotating skins.
        # Spinner and blade fan retain their own actual centre of rotation.
        radial = fan_d/np.ptp(fan[:,2]) if spin else scale
        v = np.column_stack([-(v[:,2]-origin[2])*radial,(v[:,1]-origin[1])*radial,(v[:,0]-lip)*ax])
        r = np.linalg.norm(v[:,:2],axis=1)
        if name==fan_name:
            tips = r>fan_d*.48
            v[tips,:2] *= fan_d/(2*r[tips,None])
        elif name=='pw.rim0':
            # The 100-inch variant has an inlet taper that would otherwise
            # cut through the resized fan. Fair its inner two rings to the
            # 94-inch rotor, keeping the joint to the outer skin untouched.
            inside = (v[:,2]>.70)&(r<1.25)
            v[inside,:2] *= 1.223/r[inside,None]
        elif name=='engine_body_0':
            inside = (v[:,2]>1.15)&(r>1.1)
            v[inside,:2] *= np.maximum(1.,1.26/r[inside,None])
        part = 6 if spin else (8 if name==lip_name else 4)
        tex = o['texture']
        if tex=='BOE.png':
            tex = 'paint'
        if tex=='223_blank.png':
            tex = 'paint'
            if part==8:
                tex = ''
            else:
                # Reproject the replacement PW4000 cowl onto the two plain
                # grey engine islands of the native Air China 747-400 skin.
                def paint(ids):
                    u = .666 + v[ids,2]*.012
                    t = .126 - v[ids,1]*.055
                    if v[ids,0].mean()>0:
                        u = 1.317-u
                    return np.column_stack([u,t]).tolist()
                o['faces'] = [(ids,flags,paint(ids)) for ids,flags,_ in o['faces']]
        if name=='engine_body_0':
            o['name']='duct-CF6'
        if is_pw and name=='cylinder':
            o['name']='duct-PW4000'
            o['faces'] = [(ids,flags,[[u,t/8.14385] for u,t in coords])
                          for ids,flags,coords in o['faces']]
        o.update(vertices=v,part=part,textureIndex=10+slots.index(tex) if tex else 0)
        if name in (skin_name,lip_name,'engine_reverser','pw.reverser0','engine_body_0','pw.nozzle0',
                    'engine_nozzle','pw.nacelle0_','fan.cone0','Cone'):
            subdivide_surface(o,2 if name in (skin_name,'engine_reverser','pw.reverser0') else 1)
        template.append(o)
    # Close any residual sight lines through the blade roots.
    angles = np.arange(96)*np.pi/48
    stop = max(o['vertices'][:,2].max() for o in template if o['part']==6)+.035
    ring = np.column_stack([np.cos(angles)*fan_d*.51,np.sin(angles)*fan_d*.51,np.full(len(angles),stop)])
    template.append(dict(name='engcore-backstop',vertices=np.vstack([[0,0,stop],ring]),
                         file='b744.py',part=4,texture='',textureIndex=0,
                         faces=[([0,i+1,(i+1)%96+1],0,[[0,0]]*3) for i in range(96)]))
    objects = []
    for index,(x,y,z,pylon) in enumerate(transforms,1):
        objects.append(pylon)
        for donor in template:
            o = copy.copy(donor)
            o.update(name=f'{donor["name"]}.{index}',vertices=donor['vertices']+[x,y,z])
            if o['part'] in (6,8):
                o['fanCenter'] = [x,y]
            objects.append(o)
    data,report = mesh(objects,'generic')
    centers,zs = [],[]
    for x,y,z,_ in transforms:
        stripe = abs(data[:,0]-x)<2.
        moving = stripe&(data[:,15]==6)
        lip_rows = stripe&(data[:,15]==8)
        data[moving|lip_rows,8:10] = [x,y]
        data[moving|lip_rows,11] = np.sign(x)
        centers.append([x,y])
        rotor = data[moving,:3]
        axis = (rotor.max(0)+rotor.min(0))/2
        zs.append(float(axis[2]))
        assert np.linalg.norm(axis[:2]-[x,y])<.002, (axis,x,y)
        assert abs(2*np.linalg.norm(rotor[:,:2]-[x,y],axis=1).max()-fan_d)<.00001
        assert abs(float(data[lip_rows,2].min())-z)<.005
        assert abs(float(np.ptp(data[stripe,0]))-cowl_d)<.005
    for item in report:
        if item['name'].startswith((fan_name,'Cone.','fan.cone0.',lip_name)):
            item['fanCenter'] = centers[int(item['name'].split('.')[-1])-1]
    return data,report,centers,zs


def surface(tris, point, axis, high=True):
    """Place a lamp just outside the physical surface along its normal axis."""
    p = np.array(point,dtype=float)
    i,j = [n for n in range(3) if n!=axis]
    a,b,c = tris.transpose(1,0,2)
    u,v,w = b-a,c-a,p-a
    den = u[:,i]*v[:,j]-u[:,j]*v[:,i]
    with np.errstate(divide='ignore',invalid='ignore'):
        s = (w[:,i]*v[:,j]-w[:,j]*v[:,i])/den
        t = (u[:,i]*w[:,j]-u[:,j]*w[:,i])/den
        ok = (abs(den)>1e-9)&(s>=-1e-5)&(t>=-1e-5)&(s+t<=1.00001)
        hits = (a[:,axis]+s*u[:,axis]+t*v[:,axis])[ok]
    if not len(hits):
        raise ValueError(f'No skin behind {point} along {axis}')
    p[axis] = hits.max()+.045 if high else hits.min()-.045
    return p.tolist()


def emitters(data,position,refs):
    tris = data[:,:3].reshape(-1,3,3)
    def place(name,axis,high=True,tail=False):
        return surface(tris,position(refs[name],tail),axis,high)
    # Position and strobe are at the lower end of the 747-400 winglet.
    # Slide each lens to the nearest exterior at its original source station.
    nav = position(refs['GreenLight'])
    strobe = position(refs['StrobeLight.R'])
    wing = data[(data[:,0]>31.65)&(data[:,1]<1.16),:3]
    front = wing[wing[:,2]<wing[:,2].min()+.01]
    nav = front[np.argmax(front[:,0])].astype(float)+[.028,0.,-.032]
    strobe = np.array(surface(tris,strobe,0))
    aft = wing[np.argmax(wing[:,2])].copy()
    aft[2] += .045
    lamps = dict(nav=nav.tolist(), strobe=strobe.tolist(), wingRear=aft.tolist(),
                 upper=place('Beacon.Upper',1), lower=place('Beacon.Lower',1,False),
                 landing=place('LandingLight.Inbd.Right',2,False),
                 landingOuter=place('LandingLight.Outbd.Right',2,False),
                 tail=place('StrobeLight.Tail',2),logo=place('logo',1,True,True),
                 logoTarget=position([33.,9.2,0.]).tolist())
    lamps['logo'][0] = abs(lamps['logo'][0])
    return lamps


def main():
    check_source()
    counts = window_mask()
    data,audit,pylons,position = airframe()
    poses = offsets()
    lights = emitters(data,position,poses)
    for key in ENGINE:
        ident = 'b744-'+key
        nacelles,detail,centers,zs = engines(key,pylons,position,poses)
        out = np.concatenate([data,nacelles])
        assert np.isfinite(out).all()
        assert np.max(abs(np.linalg.norm(out[:,4:7],axis=1)-1))<.02
        assert set(out[:,14]).issubset({0,*range(10,10+len(SLOTS[key]))})
        v = out[:,:3]
        barrel = v[(out[:,15]==1)&(out[:,2]>-18)&(out[:,2]<-15)]
        hs = v[(v[:,2]>22)&(v[:,1]>1)&(v[:,1]<4.5)]
        checks = [dict(name=n,target=t,actual=float(a)) for n,t,a in [
            ('length',LENGTH,np.ptp(v[:,2])),('span',SPAN,np.ptp(v[:,0])),
            ('bodyWidth',WIDTH,np.ptp(barrel[:,0])),('tailSpan',TAIL,np.ptp(hs[:,0]))]]
        assert all(abs(c['target']-c['actual'])<.005 for c in checks),checks
        path = MODELS/(ident+'.mesh')
        path.write_bytes(out.tobytes())
        build_bvh(out,MODELS/(ident+'.bvh'))
        report = dict(id=ident, aircraft='b744', family='b747', engine=key, length=LENGTH,span=SPAN,
                      bodyWidth=WIDTH,tailSpan=TAIL,engineXY=centers[2],engineCenters=centers,engineZ=zs,
                      bodyCenterY=0,finHeight=float(v[:,1].max()),lights=lights,textureSlots=SLOTS[key],
                      triangles=len(out)//3,vertices=len(out),sha256=digest(path),constraints=checks,
                      objects=audit+detail,windowMaskPanes=counts,
                      source=URL,engineStationTargets=ENGINE[key])
        (MODELS/(ident+'.json')).write_text(json.dumps(report,indent=2)+'\n')
        print(ident,report['triangles'],checks,centers,zs,flush=True)
    paint_rows()


if __name__=='__main__':
    main()
