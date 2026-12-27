"""AKL / MEL exterior lofts. Coordinates are metres, measured aft from the nose.
See ThirdParty/Expansion/oceania/NOTES.md for the assumptions behind each station.
"""
from dataclasses import dataclass
import json
from math import pi
import sys
import shutil

import numpy as np

from integrate import ROOT, MODELS, CORE, dump
from export_glb import digest

sys.path.insert(0, str(ROOT / "scripts"))
from convert_models import build_bvh


@dataclass(frozen=True)
class Frame:
    engine: str
    length: float
    span: float
    width: float
    height: float
    ground: float
    tailspan: float
    # wing: semispan station, leading edge, chord, height
    wing: tuple
    # fin: root LE, TE, tip LE, TE, horizontal tail root LE, tip LE, height
    tail: tuple
    # engine centre, leading station, cowl radius, prop radius, blade count
    engines: tuple
    # nose and tail transition lengths, body depth and forward windscreen edge
    body: tuple
    # window band start/end/count, elevation, entry doors
    decks: tuple

    @property
    def top(self):
        return self.height - self.ground

    @property
    def prop(self):
        return self.engines[0][4] > 0


FRAMES = {
    'at76': Frame('pw127',27.17,27.05,2.865,7.65,2.38,8.57,
        ((.35,10.44,3.35,1.22),(5.8,10.49,3.18,1.26),(12.9,11.03,1.53,1.57),(13.525,11.18,1.20,1.62)),
        (19.54,25.58,23.49,25.98,22.88,25.47,5.04),
        ((4.15,.40,8.10,.61,1.965,6),),(4.12,6.9,2.87,1.35),
        ((6.42,20.25,19,.30,(3.95,5.65,21.12)),)),
    'dh8c': Frame('pw123',25.68,27.43,2.69,7.49,2.52,8.23,
        ((.45,9.92,3.58,1.29),(5.2,10.08,3.19,1.36),(13.5,10.88,1.46,1.71),(13.715,10.96,1.27,1.72)),
        (18.14,24.25,21.73,24.61,21.40,23.97,4.79),
        ((4.36,.46,7.56,.62,1.98,4),),(4.19,6.59,2.74,1.38),
        ((4.67,17.64,15,.30,(3.85,18.49)),)),
    'dh8d': Frame('pw150',32.84,28.42,2.69,8.36,2.72,8.8,
        ((.48,13.31,3.87,1.27),(5.48,13.55,3.29,1.39),(13.93,14.43,1.43,1.79),(14.21,14.54,1.19,1.80)),
        (24.1,31.39,28.41,31.68,28.30,30.96,5.39),
        ((4.55,.44,10.82,.67,2.055,6),),(4.19,7.7,2.74,1.38),
        ((4.76,23.86,21,.30,(3.87,24.65)),)),
    'sf34': Frame('ct7',19.73,21.44,2.31,6.97,2.22,7.5,
        ((.36,7.14,3.48,-.75),(3.56,7.46,2.82,-.55),(10.32,8.32,1.24,.03),(10.72,8.53,.91,.10)),
        (12.98,18.69,16.97,19.32,15.77,17.83,1.20),
        ((3.53,.05,5.45,.53,1.675,4),),(3.28,5.1,2.44,1.16),
        ((3.95,13.86,11,.28,(3.23,14.47)),)),
    'a223': Frame('pw1500g',38.70,35.10,3.70,11.50,3.65,12.57,
        ((.55,12.76,7.18,-1.30),(6.78,15.98,4.94,-.84),(15.79,20.67,1.87,.22),
         (16.48,21.14,1.50,.47),(17.55,22.61,.58,2.58)),
        (27.77,37.44,35.2,38.4,31.77,36.5,1.23),
        ((5.62,-1.74,12.7,1.31,0,18),),(5.98,9.07,3.86,1.93),
        ((5.84,30.25,33,.47,(5.03,17.45,31.14)),)),
    'a388': Frame('trent900',72.72,79.75,7.14,24.09,7.36,30.37,
        ((.6,20.67,18.82,-2.43),(6.0,23.63,16.42,-2.32),(14.5,30.12,11.58,-1.54),
         (28.5,40.18,6.55,.13),(39.875,48.08,3.32,2.01)),
        (51.23,69.89,65.86,72.37,54.11,68.05,2.25),
        ((13.32,-4.14,24.49,1.89,0,24),(25.77,-2.70,34.64,1.89,0,24)),
        (10.42,17.96,8.41,2.68),
        ((7.82,61.51,73,-.41,(6.68,19.82,34.59,49.25,62.64)),
         (10.49,56.12,63,2.14,(20.45,35.06,56.94)))),
}


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def loft_sections(keys, step=.11):
    """Monotone cubic Hermite interpolation, avoiding overshoot near pointed ends."""
    table = np.asarray(keys, float)
    x, y = table[:,0], table[:,1:]
    dx = np.diff(x)
    d = np.diff(y, axis=0) / dx[:,None]
    v = np.zeros_like(y)
    v[0],v[-1] = d[0],d[-1]
    a,b = d[:-1],d[1:]
    np.divide(2*a*b,a+b,out=v[1:-1],where=a*b>0)
    xx = np.concatenate([np.linspace(s,t,max(2,int((t-s)/step)),endpoint=False)
                         for s,t in zip(x,x[1:])] + [x[-1:]])
    i = np.clip(np.searchsorted(x,xx)-1,0,len(d)-1)
    h = dx[i,None]
    t = (xx-x[i])[:,None]/h
    yy = (y[i]*(1+2*t) + h*v[i]*t)*(1-t)**2 + (y[i+1]*(3-2*t) - h*v[i+1]*(1-t))*t**2
    return np.column_stack([xx,yy])


class Mesh:
    def __init__(self, length):
        self.length = length
        self.chunks = []

    def surface(self, grid, part, *, outward=None, closed=True, axis=None, dark=False, mapping=None):
        """Loft rows of corresponding points. Preserve smooth normals through the UV seams."""
        p = np.asarray(grid,float)
        if closed:
            cross = np.roll(p,-1,1)-np.roll(p,1,1)
        else:
            cross = np.gradient(p,axis=1)
        n = unit(np.cross(cross, np.gradient(p,axis=0)))
        if outward is not None and np.sum(n*np.asarray(outward))<0:
            n *= -1
        rows, cols = p.shape[:2]
        a = np.arange(rows*cols).reshape(rows,cols)[:-1]
        b = np.roll(a,-1,axis=1)
        if not closed:
            a,b = a[:,:-1],b[:,:-1]
        ids = np.stack([a,b,b+cols,a,b+cols,a+cols],-1).reshape(-1,3)
        pts = p.reshape(-1,3)[ids]
        normals = n.reshape(-1,3)[ids]
        face = np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
        # At the exact leading edge both halves of the tip cap meet.
        singular = np.linalg.norm(normals,axis=-1)<.1
        if singular.any():
            normals[singular] = np.broadcast_to(unit(np.asarray(outward,float)),normals.shape)[singular]
        flip = (face*normals.mean(1)).sum(1)<0
        pts[flip], normals[flip] = pts[flip,::-1], normals[flip,::-1]
        valid = np.linalg.norm(face,axis=1)>1e-9
        pts,normals = pts[valid],normals[valid]
        out = np.zeros((len(pts),3,16),'<f4')
        out[:,:,:3] = pts-[0,0,self.length/2]
        out[:,:,3] = 1
        out[:,:,4:7] = normals
        out[:,:,8:11] = 0 if dark else .8
        if axis:
            out[:,:,8:10] = axis
            out[:,:,11] = np.sign(axis[0])
        out[:,:,15] = part
        if mapping:
            mapping(out)
        self.chunks.append(out.reshape(-1,16))

    def tube(self, rows, part, *, segments=48, inside=False, **kwargs):
        # Ring stations are (s, x, y, half-width, half-height).
        s,x,y,w,h = np.asarray(rows).T[:,:,None]
        a = np.arange(segments)*2*pi/segments
        points = np.stack(np.broadcast_arrays(x+w*np.cos(a),y+h*np.sin(a),s),-1)
        self.surface(points, part, outward=(points-np.stack([x,y,s],-1))*(-1 if inside else 1), **kwargs)

    def data(self):
        return np.concatenate(self.chunks)


def side_uv(tri, length, top):
    x,y,z = tri[:,:,0],tri[:,:,1],tri[:,:,2]
    side = x.mean(1,keepdims=True)>0
    tri[:,:,12] = .5+.98*z/length
    tri[:,:,13] = .5*side+.02+(top-y)*.98/length
    # Fin end caps lie parallel to the horizontal datum. Use the thickness
    # as a small vertical offset so the end caps keep a two-dimensional UV.
    caps = (tri[:,0,15]==3)&(np.ptp(y,axis=1)<1e-6)
    tri[caps,:,13] += x[caps]*.55/length
    tri[:,:,14] = 10
    if tri[:,:,13].min()<0 or (tri[:,:,13]-.5*side).max()>.499:
        raise ValueError('Paint escaped the side UV band')


def body(mesh, key, f, paint):
    l,r = f.length,f.width/2
    nose,tail,depth,screen = f.body
    h = depth/2
    chin = -.30 if key!='a388' else -.23
    # Radome, flight deck, constant section and upswept taper.
    profile = [(0,.003,.003,chin),(.015,.16,.112,chin),(.064,.34,.26,chin+.008),
               (.16,.53,.445,chin+.052),(.295,.682,.599,chin+.121),
               (.415,.78,.703,chin+.171),(.58,.896,.887,-.048),(.79,.98,.984,-.008),(1,1,1,0)]
    if key=='a388':
        profile = [(0,.002,.002,-.225),(.015,.17,.12,-.225),(.074,.4,.273,-.21),(.205,.645,.46,-.15),
                   (.29,.73,.521,-.125),(.41,.839,.685,-.058),(.6,.943,.887,-.015),(.83,.99,.988,0),(1,1,1,0)]
    tip = .63 if f.prop else .46
    stations = [(t*nose,w*r,b*h,y*h) for t,w,b,y in profile]
    stations.extend((l-tail+t*tail,w*r,b*h,y*h) for t,w,b,y in (
        (0,1,1,0),(.20,.972,.963,.028),(.43,.845,.814,.129),(.63,.645,.567,.291),
        (.83,.364,.317,tip*.82),(.976,.086,.086,tip), (1,.007,.007,tip)))
    s,w,b,y = loft_sections(stations,l/290).T
    mesh.tube(np.column_stack([s,s*0,y,w,b]),1,segments=96,mapping=paint)

    def shell(s, angle, side, lift):
        def interp(a):
            return np.interp(s, stations_s,a)
        return np.stack((side*(interp(w)+lift)*np.sin(angle),
                         interp(y)+(interp(b)+lift)*np.cos(angle),s),-1)

    stations_s = s
    # Each windscreen panel wraps from centre post to side sill. The black
    # A220 surround and bright borders on the older types are separate meshes.
    for side in (-1,1):
        for u0,u1 in [(.018,.69),(.735,1.19),(1.235,1.57)]:
            for surround in [True,False]:
                du = .021 if surround else 0
                v,t = np.meshgrid(np.linspace(0,1,8),np.linspace(u0-du,u1+du,17),indexing='ij')
                # Wrap each pane from the centreline onto the side, dropping
                # the lower edge below the crown as it turns the corner.
                az = np.clip(t*.84,.012,1.42)
                sta = screen + nose*(.233*(1-np.cos(az)) + .168*(t/1.57)**4 +
                                     v*(.175-.118*t/1.57)) + (v-.5)*du*nose
                angle = az * (1.042-.253*v+du*(1-2*v))
                grid = shell(sta,angle,side,.010 if surround else .019)
                mesh.surface(grid,(9 if key=='a223' else 7) if surround else 5,
                             closed=False,outward=[side,.55,-1])
        for first,last,count,level,doors in f.decks:
            for pos in np.linspace(first,last,count):
                if min(abs(pos-q) for q in doors)<.64:
                    continue
                # Rounded double seals and individual night-lit panes follow the hull.
                for part,scale,offset in [(7,1.15,.008),(13,1,.015)]:
                    t = np.arange(24)*pi/12
                    a = np.sign(np.cos(t))*np.abs(np.cos(t))**.71
                    c = np.sign(np.sin(t))*np.abs(np.sin(t))**.71
                    radius = np.array([.001,.5,1])[:,None]
                    width = .158 if f.prop else .141
                    sta = pos + scale*width*radius*a
                    alt = level + scale*(.187 if f.prop else .191)*radius*c
                    theta = np.arccos(np.clip((alt-np.interp(sta,s,y))/np.interp(sta,s,b),-.98,.98))
                    mesh.surface(shell(sta,theta,side,offset),part,outward=[side,0,0])
    # Ventral fairing over the main undercarriage / wing box.
    top = f.wing[0][3]
    if key=='at76' or top<0:
        centre = f.wing[0][1]+f.wing[0][2]*.66
        for side in (-1,1):
            size = 1.72 if key=='at76' else 1.09
            a = np.linspace(-1.54,1.54,35)
            mesh.tube([(centre+np.sin(t)*r*size*1.65,side*r*.68,-h*.69,
                        r*.56*np.cos(t),h*.42*np.cos(t)) for t in a],1,mapping=paint)
    else:
        mesh.tube([(f.wing[0][1]+1.6+3.05*np.sin(t),0,h*.85,
                   r*.9*np.cos(t),.61*np.cos(t)) for t in np.linspace(-1.54,1.54,26)],1,mapping=paint)
    if key=='at76':
        mesh.tube([(f.wing[0][1]+1.6+2.7*np.sin(t),0,h*.90,
                   r*.9*np.cos(t),.49*np.cos(t)) for t in np.linspace(-1.54,1.54,26)],1,mapping=paint)


def airfoil(mesh, rows, side, thickness=.114, vertical=False, mapping=None, part=2):
    # Cosine-spaced NACA section. Split slat and control seams follow the sweep.
    station,le,chord,level = np.array(rows,float).T
    t = np.unique(np.r_[np.linspace(station[0],station[-1],25),station])[:,None]
    a,c,y = [np.interp(t,station,values) for values in (le,chord,level)]
    def sample(u,sign):
        profile = 5*thickness*(.2969*np.sqrt(u)-.126*u-.3516*u**2+.2843*u**3-.1015*u**4)
        z = a+c*u
        ordinate = y+sign*c*profile
        if not vertical:
            ordinate += c*.048*u*(1-u)
        p = (ordinate,t,z) if vertical else (side*t,ordinate,z)
        return np.stack(np.broadcast_arrays(*p),-1)
    for sign in [-1,1]:
        normal = [sign,0,0] if vertical else [0,sign,0]
        u = (1-np.cos(np.linspace(0,pi,42)))/2
        mesh.surface(sample(u,sign),part,closed=False,outward=normal,mapping=mapping)
        for line in ([.73] if vertical else [.145,.706]):
            stripe = sample(np.array([line,line+.0036]),sign)+np.asarray(normal)*.003
            mesh.surface(stripe,7,closed=False,outward=normal)
    for idx in [0,-1]:
        end = np.array([sample(u,sign)[idx] for sign in (-1,1)])
        direction = 1 if idx else -1
        mesh.surface(end,part,closed=False,mapping=mapping,
                     outward=[0,direction,0] if vertical else [side*direction,0,0])
    mesh.surface(np.stack([sample(1,sign)[:,0] for sign in (-1,1)],1),part,
                 closed=False,outward=[0,0,1],mapping=mapping)


def wings(mesh,key,f,paint):
    a,b,c,d,root,tip,level = f.tail
    start = f.width*.20
    end = f.top
    chord = b-a
    fin = [(start,a,chord,0),(start+.14*(end-start),a+.184*chord,.834*chord,0),
           (start+.255*(end-start),a+.265*chord,.77*chord,0),(end,c,d-c,0)]
    airfoil(mesh,fin,1,.095,True,paint,3)
    for side in (-1,1):
        airfoil(mesh,f.wing,side)
        end_chord = min(f.length-tip,f.tailspan*.14)
        tail = [(0,root,min(f.length-root,f.tailspan*.352),level),
                (f.tailspan/2,tip,end_chord,min(f.top-.11,level+f.tailspan*.042))]
        airfoil(mesh,tail,side,.092)
        if key=='a388':
            airfoil(mesh,[(.96,49.73,1.22,side*39.85),(2.0,48.06,3.35,side*39.85),
                          (3.91,50.31,.96,side*39.85)],side,.014,True,part=1)
        # Flap track canoes under the trailing edge.
        xs,ls,cs,ys = np.array(f.wing).T
        for x in np.array([.27,.44,.62,.79]) * f.span/2:
            le,ch,y = [np.interp(x,xs,k) for k in (ls,cs,ys)]
            w = .03*ch+.032
            mesh.tube([(le+ch*(.87+.326*np.sin(t)),side*x,y-.042*ch,
                        w*np.cos(t),1.25*w*np.cos(t)) for t in np.linspace(-1.56,1.56,19)],7,segments=22)


def component_uv(data, f):
    """Map wing chord, propeller radius and nacelle stations into the common detail sheet."""
    p = data.reshape(-1,3,16)
    x = abs(p[:,:,0])
    s = p[:,:,2]+f.length/2
    # Only map the two main wings. Leave tailplanes and pylons separate.
    le = np.interp(x,*np.array(f.wing).T[[0,1]])
    chord = np.interp(x,*np.array(f.wing).T[[0,2]])
    u = (s-le)/chord
    y = np.interp(x,*np.array(f.wing).T[[0,3]])
    part = p[:,0,15]
    wing = (part==2)&(u.min(1)>-.001)&(u.max(1)<1.001)&(abs(p[:,:,1]-y)<chord*.105).all(1)
    # End caps have no span extent and need their own thickness projection.
    # Keep the native solid metal on those faces instead of smearing the slats.
    wing &= np.ptp(x,axis=1)>1e-5
    p[wing,:,12] = .02+.96*x[wing]/(f.span/2)
    p[wing,:,13] = .02+.585*u[wing]
    p[wing,:,14] = 11
    if f.prop:
        ex,ey,_,_,radius,_ = f.engines[0]
        d = np.hypot(x-ex,p[:,:,1]-ey)
        blade = (part==6)&(d.max(1)>radius*.18)
        p[blade,:,12] = .02+.96*d[blade]/radius
        p[blade,:,13] = .77+.07*(s[blade]-f.engines[0][2])/radius
        p[blade,:,14] = 11
    for ex,ey,station,r,_,_ in f.engines:
        # Use a station/elevation projection for access lines and cowl fasteners.
        engine = (part==4)&(p[:,0,8]>.1)&(abs(x-ex)<r*1.25).all(1)
        z = (s-station)/r
        t = (p[:,:,1]-ey)/r
        engine &= (z.min(1)>-.2)&(z.max(1)<(12 if f.prop else 2.25))
        p[engine,:,12] = .04+z[engine]*(.076 if f.prop else .4)
        p[engine,:,13] = .909-.043*t[engine]
        p[engine,:,14] = 11


def rotor(mesh,x,y,s,r,count,prop):
    axis = (x,y)
    # Twist tapers towards the tips. Sweep and edge thickness vary along the blade.
    for phase in np.arange(count)*2*pi/count:
        u = np.linspace(.13,1,24)[:,None]
        v = np.arange(18)*pi/9
        chord = np.interp(u,[.13,.26,.56,.82,.955,1],
                          [.067,.13,.135,.12,.094,.057] if prop else [.064,.137,.216,.236,.235,.203])
        twist = np.interp(u,[.13,.36,1],[1.02,.71,.29] if prop else [1.06,.87,.69])
        lateral = np.cos(v)*chord*.5
        thick = np.sin(v)*chord*.077
        angle = phase + (.13*u**3 if prop else -.19*u**2)
        offset = lateral*np.cos(twist)-thick*np.sin(twist)
        points = np.stack([x+r*(u*np.cos(angle)-offset*np.sin(angle)),
                           y+r*(u*np.sin(angle)+offset*np.cos(angle)),
                           s+r*(lateral*np.sin(twist)+thick*np.cos(twist)-.04*u)],-1)
        mesh.surface(points,6,axis=axis,outward=points-points.mean(1,keepdims=True))
        mesh.surface([points[-1],points[-1].mean(0)+.001*(points[-1]-points[-1].mean(0))],
                     6,axis=axis,outward=[np.cos(phase),np.sin(phase),0])
    mesh.tube([(s+r*z,x,y,r*k,r*k) for z,k in [(-.29,.005),(-.247,.075),(-.155,.129),(-.04,.166),(.093,.179)]],
              6,axis=axis)


def engines(mesh,key,f):
    for side in (-1,1):
        for across,y,s,r,prop,count in f.engines:
            x = side*across
            def ring(rows,part,**extra):
                mesh.tube([(s+z*r,x,y+dy*r,r*w,r*h) for z,w,h,dy in rows],part,segments=64,**extra)
            if prop:
                aft = 11.6 if key.startswith('dh') else 9.2
                ring([(-.01,.69,.68,0),(.23,.82,.85,-.105),(1.65,1.02,1.05,-.139),
                      (3.4,1.01,1.20,-.11),(5.6,.93,1.34,.20),(aft*.84,.64,.94,.28),(aft,.06,.08,.47)],4)
                # Chin intake, dark throat and exhaust on the outer flank.
                ring([(-.095,.35,.197,-.662),(.04,.46,.268,-.662),(.97,.49,.26,-.657)],8,axis=(x,y))
                ring([(-.105,.002,.002,-.662),(-.1,.34,.19,-.662)],4,dark=True)
                for j in (-1,1):
                    mesh.tube([(s+k*r,x+j*r*z,y-.22*r,r*w,r*w*.79)
                               for k,z,w in [(2,.81,.135),(2.68,1.13,.24),(3.52,1.18,.203)]],12)
                    mesh.tube([(s+k*r,x+j*r*1.18,y-.22*r,r*w,r*w*.79)
                               for k,w in [(3.52,.202),(3.54,.001)]],4,dark=True)
                rotor(mesh,x,y,s-r*.3,prop,count,True)
            else:
                ring([(0,.874,.874,0),(.012,.94,.94,0),(.068,.981,.981,0),(.136,1,1,0)],8,axis=(x,y))
                ring([(.132,1,1,0),(.45,1.024,1.024,0),(.93,1.016,1.016,.004),
                      (1.74,.963,.96,.038),(2.21,.856,.84,.09)],4)
                ring([(0,.875,.875,0),(.139,.823,.823,0),(.574,.81,.81,0),(.658,.01,.01,0)],4,inside=True,dark=True)
                ring([(2.19,.86,.847,.09),(2.27,.849,.84,.09),(2.28,.56,.56,.09)],12)
                ring([(2.24,.62,.62,.09),(2.78,.541,.541,.07),(3.01,.446,.446,.038),(3.016,.02,.02,.038)],4,dark=True)
                ring([(2.98,.312,.312,.02),(3.54,.025,.025,.02)],12)
                rotor(mesh,x,y,s+.485*r,.807*r,count,False)
                wy = np.interp(across,*np.array(f.wing).T[[0,3]])
                airfoil(mesh,[(y+r*.54,s+r*.74,2.23*r,x),(wy+.045,s+r*1.92,2.53*r,x)],side,.126,True)


def save(model, data, report):
    path = MODELS / (model+'.mesh')
    if not np.isfinite(data).all() or np.max(abs(np.linalg.norm(data[:,4:7],axis=1)-1))>.001:
        raise ValueError('Invalid normals: '+model)
    size = np.ptp(data[:,:3],axis=0)
    if not np.allclose(size[[0,2]], [report['span'],report['length']], atol=.002):
        raise ValueError(f'Envelope mismatch {model} {size}')
    path.write_bytes(data.tobytes())
    build_bvh(data,path.with_suffix('.bvh'))
    report.update(id=model,triangles=len(data)//3,vertices=len(data),sha256=digest(path))
    dump(path.with_suffix('.json'),report)
    print(model,report['triangles'],size,flush=True)


def build(key):
    f = FRAMES[key]
    model = key+'-'+f.engine
    mesh = Mesh(f.length)
    def paint(v):
        side_uv(v,f.length,f.top)
    body(mesh,key,f,paint)
    wings(mesh,key,f,paint)
    engines(mesh,key,f)
    data = mesh.data()
    component_uv(data,f)
    x,y,s,r,prop,count = f.engines[0]
    half = f.length/2
    w,z,ch,h = f.wing[-1]
    a,b,c,d,root,tip,level = f.tail
    # Mount logo lamps on the underside of a T-tail, on top otherwise.
    tail_chord = .48*min(f.length-root,f.tailspan*.352)+.52*min(f.length-tip,f.tailspan*.14)
    level += .52*(min(f.top-.11,level+f.tailspan*.042)-level)
    below = level>.8*f.top
    source_y = level + tail_chord*(-.037 if below else .057) + (-.028 if below else .028)
    lights = dict(nav=[w,h,z-half+.035],strobe=[w,h,z-half+ch*.26],
                  upper=[0,f.body[2]/2+.045,-f.length*.196],lower=[0,-f.body[2]/2-.05,-f.length*.136],
                  logo=[f.tailspan*.26,source_y,root+(tip-root)*.52-half+.28*tail_chord],
                  logoTarget=[0,.66*f.top,(a+b+c+d)/4-half],
                  landing=[f.width*.71,f.wing[0][3],np.interp(f.width*.71,*np.array(f.wing).T[:2]).item()-half-.04],
                  tail=[0,(.63 if f.prop else .46)*f.body[2]/2,half+.025])
    parts = {1:'Hull',2:'Wing',3:'Fin',4:'Engine',5:'Windscreen',6:'Rotor',7:'Frame',8:'Intake',9:'Seal',12:'Alloy',13:'Pane'}
    objects = [dict(name=f'{parts[int(q[0,15])]}-{i}',triangles=len(q)//3) for i,q in enumerate(mesh.chunks)]
    report = dict(aircraft=key,family=key,objects=objects,engine=f.engine,length=f.length,span=f.span,bodyWidth=f.width,
                  bodyCenterY=0,tailSpan=f.tailspan,finHeight=f.top,engineXY=[x,y],
                  lights=lights,textureSlots=['paint','details'],rotorBlades=count,groundClearance=f.ground,
                  source='scripts/expansion/oceania.py')
    if len(f.engines)==2:
        stations = [(sign*x,y,s+.485*r-half) for sign in [-1,1] for x,y,s,r,_,_ in f.engines]
        report.update(engineCenters=[list(a[:2]) for a in stations],engineZ=[a[2] for a in stations])
    save(model,data,report)


def cargo():
    model = 'b763f-cf6'
    source = MODELS/'b763-cf6.json'
    report = json.loads(source.read_text())
    data = np.fromfile(source.with_suffix('.mesh'),'<f4').reshape(-1,3,16)
    # Retain the actual pane faces to seal the openings. Continue the new cargo
    # skin across their edges, with no passenger glass material or night emission.
    data[data[:,:,15]==13,15] = 1
    body = (data[:,0,14]==10) & np.isin(data[:,0,15],[1,3])
    projected = data[body]
    side_uv(projected,report['length'],report['finHeight'])
    data[body] = projected
    # Existing CF6 islands use the passenger template. Move the rotors to
    # untextured metal and paint the cowl with the neutral atlas swatch.
    cowl = (data[:,0,14]==10)&(data[:,0,15]==4)
    data[cowl,:,12:14] = .002+.0001*data[cowl][:,:,1:3]
    inlet = cowl & (data[:,:,2].mean(1)<-7.6)
    data[inlet,:,14:16] = [0,8]
    data[data[:,:,15]==6,14] = 0
    for obj in report['objects']:
        if obj['name'].lower()=='glass_fuselage':
            obj['name']='Cargo skin plugs'
    report['lights']['tail'][2] += .067
    report.update(aircraft='b763f',derivedFrom='b763-cf6',groundClearance=4.68)
    save(model,data.reshape(-1,16),report)


def max_fin():
    # The shared 737 MAX UV mirrors a directional wordmark on the starboard
    # rudder. Give that face a separate island in the unused apron below the cowl.
    parent,model = 'b38m-leap','b38m-leap-voz'
    report = json.loads((MODELS/(parent+'.json')).read_text())
    data = np.fromfile(MODELS/(parent+'.mesh'),'<f4').reshape(-1,3,16)
    right = (data[:,0,15]==3)&(data[:,:,0].mean(1)>0)
    data[right,:,12] = (2450+data[right,:,12]*4096*.64)/4096
    data[right,:,13] = (2110+(data[right,:,13]*4096-1080)*.396)/4096
    report.update(derivedFrom=parent)
    save(model,data.reshape(-1,16),report)
    shutil.copyfile(MODELS/(parent+'-windows.png'), MODELS/(model+'-windows.png'))


def legacy_report():
    geometry = next(p for p in json.loads(CORE.read_text()) if p['id']=='boeing')
    audit = json.loads((MODELS/'audit.json').read_text())['boeing']
    dump(MODELS/'boeing.json',dict(**geometry,aircraft='boeing',engine='cfm56',
         textureSlots=['paint'],triangles=audit['triangles'],sha256=audit['sha256']))


if __name__=='__main__':
    for key in FRAMES:
        build(key)
    cargo()
    max_fin()
    legacy_report()
