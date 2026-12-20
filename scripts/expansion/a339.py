"""Calibrated A330-900 exterior. See ThirdParty/Expansion/a339/NOTES.md.

Run .venv/bin/python scripts/expansion/a339.py after building the donor A333.
Axes in metres: x starboard, y up relative to FDL, z aft from mid-length.
"""
from pathlib import Path
import hashlib
import json
import shutil
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from convert_models import build_bvh

MODELS = ROOT / "Sources/Winglight/Resources/Models"
NAME = "a339-rr"
LENGTH = 63.69
NOSE = -LENGTH/2
EX, EY, EZ = 9.37, -2.45, NOSE + 21.05
D = np.pi
GENERATED = "Winglight A330-900 reconstruction"
ATLAS = 15


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-16)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def curve(controls, subdivisions=3):
    """Interpolate profile stations without overshooting radial extrema."""
    pts = np.array(controls)
    delta = np.diff(pts, axis=0)
    tangents = (delta[:-1]+delta[1:])/2
    tangents = np.sign(tangents)*np.minimum(abs(tangents),2*np.minimum(abs(delta[:-1]),abs(delta[1:])))
    tangents[delta[:-1]*delta[1:]<=0] = 0
    tangents = np.vstack((delta[0], tangents, delta[-1]))
    t = np.arange(subdivisions)[None,:,None] / subdivisions
    result = pts[:-1,None]+smooth(t)*delta[:,None] + t*(1-t)*((1-t)*tangents[:-1,None]-t*tangents[1:,None])
    return np.vstack((result.reshape(-1,pts.shape[1]),pts[-1]))


def donor_normals(vertices, old):
    """Carry crease-aware normals along when rotating individual skin facets."""
    v = vertices.reshape(-1,3,16)
    def normal(t):
        return unit(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    n, m = normal(old.reshape(-1,3,3)), normal(v[:,:,:3])
    axis = np.cross(n,m)[:,None]
    c = 1 + (n*m).sum(1)[:,None,None]
    v0 = v[:,:,4:7]
    cross = np.cross(axis,v0)
    v[:,:,4:7] = unit(v0 + cross + np.cross(axis,cross)/np.maximum(c,1e-8))


def split_paint(vertices, field, role):
    """Cut paint panels in barycentric space, retaining the original metallic skin."""
    tri = vertices.reshape(-1,3,16)
    dist = field(tri[:,:,:3])
    inside = np.all(dist>=0,axis=1)
    edge = ~inside & np.any(dist>=0,axis=1)
    frags = []
    for t,d in zip(tri[edge],dist[edge]):
        for painted in (False,True):
            polygon = []
            for i in range(3):
                if (d[i-1]>=0) != (d[i]>=0):
                    ratio = d[i-1]/(d[i-1]-d[i])
                    pt = t[i-1]+ratio*(t[i]-t[i-1])
                    pt[4:7] = unit(pt[4:7])
                    polygon.append(pt)
                if (d[i]>=0)==painted:
                    polygon.append(t[i])
            for k in range(1,len(polygon)-1):
                a,b,c = polygon[0],polygon[k],polygon[k+1]
                if np.linalg.norm(np.cross(b[:3]-a[:3],c[:3]-a[:3]))>1e-10:
                    frags.append((painted,[a,b,c]))
    if not frags:
        return vertices
    addition = np.array([f[1] for f in frags],dtype='<f4')
    edited = np.concatenate((tri[~edge],addition))
    select = np.r_[inside[~edge],[f[0] for f in frags]]
    if role=="belly":
        edited[select,:,12] = .5 + edited[select,:,2]/48
        edited[select,:,13] = .5 + edited[select,:,0]/6
        edited[select,:,14:] = [16,2]
    else:
        edited[select,:,14:] = [0,9]
    return edited.reshape(-1,16)


def belly(t):
    return np.minimum(np.minimum(1.47-abs(t[:,:,0]),-2.39-t[:,:,1]),15-abs(t[:,:,2]))


def visor(t):
    """Radiused raccoon mask around the six original cockpit panes."""
    y,z = t[:,:,1],t[:,:,2]
    yc = 1.04 + .022*np.clip(z+30,0,2)
    return .37 - ((abs(y-yc))**3 + np.maximum(0,z+28.40)**3)**(1/3)


class Exterior:
    def __init__(self):
        self.chunks = []
        self.objects = []
        self.base = json.loads((MODELS/"a333-rr.json").read_text())

    def add(self,name,v,source=GENERATED):
        xyz = v[:,:3]
        self.chunks.append(v)
        self.objects.append(dict(name=name,source=source,triangles=len(v)//3,
                                 min=xyz.min(0).tolist(),max=xyz.max(0).tolist()))

    def patch(self,name,xyz,part,*,uv=None,flip=False,closed=False,dark=False):
        """Tensor-product panels with an explicit seam and area-weighted normals."""
        m,n = xyz.shape[:2]
        i = np.arange(m*n).reshape(m,n)[:-1,:-1]
        tri = i[:,:,None] + np.array([0,n,n+1,0,n+1,1])
        tri = tri.reshape(-1,3)
        if flip:
            tri = tri[:,::-1]
        p = xyz.reshape(-1,3)[tri]
        normals = np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        ok = np.linalg.norm(normals,axis=1)>1e-10
        tri = tri[ok]
        normals = normals[ok]
        smooth_n = np.zeros((m*n,3))
        face_n = unit(normals)
        np.add.at(smooth_n,tri.ravel(),np.repeat(face_n,3,axis=0))
        smooth_n = smooth_n.reshape(m,n,3)
        if closed:
            smooth_n[:,0] += smooth_n[:,-1]
            smooth_n[:,-1] = smooth_n[:,0]
        v = np.zeros((len(tri)*3,16),dtype='<f4')
        v[:,:3] = p[ok].reshape(-1,3)
        v[:,3] = 1
        nrm = unit(smooth_n.reshape(-1,3))[tri]
        # Preserve sharp trailing edges at the end of each twisted fan blade.
        nrm = np.where(np.sum(nrm*face_n[:,None],axis=-1,keepdims=True)>.45,
                       nrm,face_n[:,None])
        v[:,4:7] = nrm.reshape(-1,3)
        v[:,8:11] = [.035,.065,.085] if dark else [.38,.47,.54]
        if part==6:
            v[:,11] = np.sign(v[:,0])
        if uv is not None:
            v[:,12:14] = uv.reshape(-1,2)[tri.ravel()]/[2048,1024]
            v[:,14] = ATLAS
        v[:,15] = part
        self.add(name,v)

    def donor(self):
        data = np.fromfile(MODELS/"a333-rr.mesh",dtype="<f4").reshape(-1,16)
        assert hashlib.sha256(data).hexdigest()==self.base["sha256"]
        start = 0
        for obj in self.base["objects"]:
            n = obj["name"]
            end = start + obj["triangles"]*3
            v = data[start:end].copy()
            start = end
            if obj["source"]!="a330-300-main.ac" or n.startswith("winglet"):
                continue
            # Discard the entire fence and turned-up connection of the -300.
            tip = n=="cylinder" and abs(v[:,0]).max()>29
            if tip:
                t = v.reshape(-1,3,16)
                v = t[abs(t[:,:,0]).max(axis=1)<29.01].reshape(-1,16)
            old = v[:,:3].astype(float)
            x,y,z = old.T
            a = abs(x)
            if n in ("vstab","rudder"):
                factor = np.clip((y-2.82)/(10.497913-2.82),0,1)
                v[:,1] += factor*(11.12-10.497913)
                v[:,2] += .03 - 1.11*factor
            elif n.startswith(("hstab","elevator")):
                v[:,0] *= 19.40/self.base["tailSpan"]
                v[:,2] += .07+.400494*smooth(a/9.3865)
                v[:,1] -= .218358*smooth(a/9.25)
            elif np.min(z)>-9.2 and np.max(z)<10 and a.min()>2.67 and not n.endswith("GearRodDoor"):
                # Match published planform at the root, nacelle and outer ribs.
                le = np.interp(a,[2.7,3.5,5,7,9.37,19.44,28.33,28.705,29.001],
                                [-8.86,-7.696,-6.705,-5.555,-4.227,1.302,6.183,6.467,6.8353])
                te = np.interp(a,[2.7,8.05,19.44,28.33,28.705,29.001],
                                [1.64,1.97,5.796,8.8365,8.9594,9.0765])
                calibratedLE = np.interp(a,[2.7,3.5,8,19.44,28.33,28.705,29.001],
                                         [-8.86,-8.99,-6.10,.95,6.735,6.969,7.155])
                calibratedTE = np.interp(a,[2.7,8.05,19.44,24,28.33,28.705,29.001],
                                         [1.64,2.05,5.934,7.645,9.42,9.60,9.735])
                v[:,2] = calibratedLE+(z-le)*(calibratedTE-calibratedLE)/(te-le)
                cy = np.interp(a,[2.7,9.37,19.44,28.33,28.705,29.001],[-1.1,-.56,.08,.644,.6725,.70325])
                v[:,1] += np.interp(a,[2.7,9.37,19.44,28.33,28.705,29.001],[0,-.07,.067,.24,.242,.237])
                v[:,1] += .62*(y-cy)*smooth((a-24)/5)
            else:
                v[:,2] += -.015*smooth((-z-25)/6.83) + .477*smooth((z-24)/6.51816)
            donor_normals(v,old)
            if n in ("wing.in0","wing.in1"):
                # The vertical inner rib is an unpainted end cap, not a UV
                # island of the wing skin. Give it plain wing material.
                tri = v.reshape(-1,3,16)
                inner = np.all(abs(abs(tri[:,:,0])-2.709414)<.001,axis=1)
                tri[inner,:,14] = 0
            if n=="cylinder" and np.all(v[:,15]==7):
                n="A330neo windscreen pillars"
                v[:,15]=9
            if n=="fuselage" and len(v)>30000:
                self.body_width = float(np.ptp(v[:,0]))
                # Unfold the narrow crown/keel strips that collapse to one
                # scanline in the donor's orthogonal fuselage projection.
                x,y = v[:,0],v[:,1]
                f = smooth((abs(y)-2.50)/.2)
                v[:,13] += .006*np.sign(y)*abs(x-.0062)*f*smooth((.79-abs(x))/.39)
                v = split_paint(v,visor,"visor")
            if n in ("fuselage","bellyfairing","LeftGearDoor","RightGearDoor") and v[:,1].min()<-2.39:
                v = split_paint(v,belly,"belly")
            self.add(n,v,obj["source"])
            if tip:
                self.wingtip(v)

    def wingtip(self,v):
        side = int(np.sign(v[0,0]))
        # Walk the 29 directed open edges of the actual donor wing. At the splice
        # every new vertex is bit-identical to the corresponding cut vertex.
        t = v.reshape(-1,3,16)[:,:,:3]
        e = np.stack([t.reshape(-1,3),np.roll(t,-1,axis=1).reshape(-1,3)],axis=1)
        e = e[np.all(abs(e[:,:,0])>28.99,axis=1)]
        mapping = {tuple(a):tuple(b) for a,b in e}
        assert len(mapping)==29
        ring = [min(mapping,key=lambda pt:pt[2])]
        for _ in mapping:
            ring.append(mapping[ring[-1]])
        assert ring[-1]==ring[0]
        if ring[1][1]>ring[0][1]:
            ring.reverse()
        ring = np.array(ring,dtype=float)
        trailing = np.argmax(ring[:,2])
        chord = (ring[:,2]-ring[:,2].min())/np.ptp(ring[:,2])
        ym = (ring[:,1].max()+ring[:,1].min())/2
        thickness = (ring[:,1]-ym)/np.ptp(ring[:,1])
        # A330 ACAP 2-2-0 and 2-3-0. Interpolate outline samples. The small
        # trailing-station correction enforces 43.97 m at the rounded tip.
        lines = curve([
            [abs(ring[0,0]),ym,ring[:,2].min()-NOSE,ring[:,2].max()-NOSE,np.ptp(ring[:,1])],
            [29.25,.960,39.24,41.70,.263],[29.50,.985,39.49,41.84,.258],
            [30,1.04,40.04,42.16,.230],[30.5,1.115,40.69,42.54,.195],
            [31,1.28,41.49,42.94,.165],[31.5,1.60,42.41,43.42,.125],
            [31.8,1.91,43.017,43.76,.081],[31.95,2.091,43.36,43.91,.054],
            [31.99,2.136,43.55,43.97,.027],[32,2.15,43.85,43.865,.001]],4)
        x,cy,le,te,h = lines.T[:,:,None]
        y = cy+h*thickness
        z = NOSE+le+chord*(te-le)
        xyz = np.stack([np.broadcast_to(side*x,y.shape),y,z],axis=-1)
        xyz[0] = ring
        station = np.cumsum(np.r_[0,np.hypot(np.diff(x[:,0]),np.diff(cy[:,0]))])
        for idx,seg in enumerate((slice(0,trailing+1),slice(trailing,None))):
            column = (2 if side>0 else 0)+idx
            u = 12+512*column+488*(chord if column in (0,3) else 1-chord)
            w = 1012-456*station/station[-1]
            uv = np.stack(np.broadcast_arrays(u[None,:],w[:,None]),axis=-1)
            self.patch(f"curved tip {side} {idx}",xyz[:,seg],2,uv=uv[:,seg],flip=side<0)
        # Rounded cap, anchored to the final profile.
        self.patch(f"tip cap {side}",np.stack([xyz[-1],np.broadcast_to(xyz[-1].mean(0),xyz[-1].shape)]),
                   2,flip=side<0,closed=True)

    def engine(self,side):
        """Rolls-Royce Trent 7000 loft, no geometry from the Trent 700 donor."""
        suffix = " port" if side<0 else " starboard"
        # (axial station aft of intake, width, upper/lower radial extent, lip rake)
        # Sections A-A, B-B, C-C, D-D, E-E from ACAP 2-12-0, page 20.
        shell = curve([
            [.24,3.408,1.680,1.728,.102],[.44,3.51,1.718,1.786,.079],
            [.78,3.615,1.776,1.842,.044],[1.39,3.71,1.81,1.88,0],
            [2.07,3.706,1.803,1.877,0],[2.97,3.664,1.779,1.869,0],
            [3.59,3.63,1.75,1.85,0],[4.37,3.42,1.666,1.71,0],
            [5.02,3.17,1.55,1.61,0],[5.57,2.91,1.45,1.50,0]],4)

        def rings(label,profile,part,dark=False,paint=False):
            for index in range(2 if paint else 1):
                if paint:
                    orient = side*(-1 if index else 1)
                    theta = orient*np.linspace(0,D,64+1)
                else:
                    orient = 1
                    theta = np.linspace(0,2*D,128+1)
                sn,cs = np.sin(theta),np.cos(theta)
                s,w,u,v,rake = profile.T[:,:,None]
                # Flatten the lower cowl slightly just above the drainage mast.
                x = EX*side+w*.5*sn
                y = EY+np.where(cs<0,v,u)*cs
                z = EZ+s-rake*cs
                xyz = np.stack([x,y,z],axis=-1)
                uv = None
                if paint:
                    column = (2 if side>0 else 0)+index
                    t = (s-shell[0,0])/(shell[-1,0]-shell[0,0])
                    u = 12+512*column+488*(t if column in (0,3) else 1-t)
                    v = 10+abs(theta)*522/D
                    uv = np.stack(np.broadcast_arrays(u,v),axis=-1)
                self.patch(label+suffix+(" inboard" if index else ""),xyz,part,
                           flip=orient<0,uv=uv,dark=dark,closed=not paint)
                if part==8:
                    self.chunks[-1][:,11] = side

        # Follow the annulus continuously from the duct around the polished lip
        # onto the outer shell and back in through the bypass nozzle.
        rings("inlet duct",curve([[1.92,2.93,1.465,1.465,0],[1.39,2.89,1.445,1.445,0],
                                 [.62,2.757,1.3785,1.3785,.05],[.31,2.71,1.355,1.355,.095]],4),4,True)
        rings("intake",curve([[.31,2.71,1.355,1.355,.095],[.22,2.73,1.365,1.365,.105],
                              [.149,2.796,1.395,1.401,.113],[.117,2.943,1.453,1.484,.117],
                              [.124,3.102,1.535,1.566,.117],[.168,3.28,1.614,1.666,.114],
                              shell[0]],3),8)
        rings("Trent 7000 nacelle",shell,4,paint=True)
        rings("bypass lining",curve([shell[-1],[5.602,2.87,1.427,1.477,0],
                                    [5.555,2.807,1.399,1.402,0],[5.10,2.904,1.45,1.455,0],
                                    [4.45,3.026,1.513,1.513,0],[2.36,3.00,1.50,1.50,0],
                                    [1.92,2.93,1.465,1.465,0]],3),4,True)
        def lathe(label,p,part=4,dark=False):
            pts = np.array([[z,2*r,r,r,0] for z,r in p])
            rings(label,pts,part,dark)
        lathe("compressor backing",[(2.22,1.515),(2.22,.001)],4,True)
        lathe("bypass rear baffle",[(2.25,.74),(2.25,1.515)],4,True)
        lathe("inner core",[(2.12,.76),(2.57,.91),(3.61,.98),(5.18,.973),(5.57,.948)],4,True)
        lathe("primary nozzle",[(5.57,.948),(5.88,.87),(5.88,.824),(6.22,.781),
                                (6.35,.755),(6.35,.70),(6.22,.682)],12)
        lathe("turbine outlet",[(6.22,.682),(6.19,.675),(6.19,.13)],4,True)
        lathe("exhaust plug",[(6.16,.628),(6.35,.615),(6.46,.574),(8.15,.075),(8.15,.0003)],12)
        lathe("fan spinner",curve([[.74,.0001],[.79,.05],[.99,.182],[1.22,.295],
                                  [1.42,.368],[1.62,.378],[1.794,.37]],4),6)
        lathe("hub",[(1.77,.36),(1.82,.387),(1.856,.46),(1.994,.639),(2.24,.80)],4,True)

        # Each fan blade is a swept, twisted solid. These are visual sections,
        # not measured blade profiles. There is 20 mm clearance at the case.
        r = np.linspace(0,1,24)[:,None]
        radius = .358+1.067*r
        phi = np.linspace(0,2*D,23)
        f = .5-.5*np.cos(phi)
        thickness = (.037-.026*r)*np.sin(phi)*(1-.36*f)
        arc = (.026+.29*r-.206*r*r+.072*r**5)
        width = .194+.144*r
        angle = arc + (f-.49)*width + (.017+.028*r)*np.sin(f*D) + thickness
        z = EZ+1.46 + .103*r**2 - .075*r + (.295-.145*r)*f - .036*np.sin(f*D)-.48*thickness
        for j in range(20):
            a = 2*D*j/20 + angle
            blade = np.stack([side*EX+radius*np.sin(a),EY+radius*np.cos(a),z],axis=-1)
            self.patch(f"Trent 7000 fan blade {j+1}"+suffix,blade,6,closed=True)
            cap = np.broadcast_to(blade[-1].mean(0),blade[-1].shape)
            self.patch(f"Trent 7000 fan tip {j+1}"+suffix,np.stack([blade[-1],cap]),6,closed=True)
        # A separate, closed, faired support penetrates the lower wing skin.
        pylon = curve([
            [-9.72,.017,-.674,-.748],[-9.56,.121,-.58,-.827],
            [-9.16,.237,-.472,-.868],[-8.11,.346,-.305,-.938],
            [-6.85,.406,-.29,-1.01],[-5.66,.394,-.30,-1.149],
            [-5.26,.352,-.385,-1.333],[-4.73,.330,-.491,-1.497],
            [-4.48,.307,-.588,-1.692],[-4.22,.264,-.694,-1.714],
            [-3.74,.246,-.797,-1.522],[-2.38,.202,-.815,-1.248],
            [-1.25,.132,-.857,-1.089],[-.30,.012,-.872,-.941]],3)
        z,rad,high,low = pylon.T[:,:,None]
        a = np.linspace(0,2*D,49)
        co = np.cos(a)
        support = np.stack([side*EX+rad*np.sin(a),(high+low)/2+(high-low)/2*co,
                            np.broadcast_to(z,(len(z),len(a)))],axis=-1)
        self.patch("neo pylon"+suffix,support,4,closed=True)
        # Separate inboard vortex generator on the upper inboard barrel.
        section = np.array([[-9.86,.04],[-9.47,.20],[-8.90,.29],[-8.55,.23],
                            [-8.45,.045],[-8.44,-.08],[-9.89,-.08],[-9.86,.04]])
        z,s = section.T
        a = np.array([.949,.959])[:,None]
        radial = np.interp(z-EZ,shell[:,0],shell[:,1])*.5+s
        chine = np.stack([side*(EX-radial*np.sin(a)),EY+radial*np.cos(a),
                          np.broadcast_to(z,(2,len(z)))],axis=-1)
        self.patch("nacelle strake edge"+suffix,chine,12,closed=True)
        for j in range(2):
            cap = np.broadcast_to(chine[j].mean(0),chine[j].shape)
            self.patch(f"nacelle strake face {j}"+suffix,np.stack([chine[j],cap]),12,
                       closed=True,flip=(j==0)==(side>0))

    def export(self):
        data = np.concatenate(self.chunks)
        assert np.isfinite(data).all()
        assert np.all(abs(np.linalg.norm(data[:,4:7],axis=1)-1)<.02)
        tri = data[:,:3].reshape(-1,3,3)
        def height(x,z,top=True):
            # Vertical intersections of the actual mesh, including the fairing.
            a,b,c = tri.transpose(1,0,2)
            u,v = b-a,c-a
            det = u[:,0]*v[:,2]-u[:,2]*v[:,0]
            ok = abs(det)>1e-9
            a,u,v,det = a[ok],u[ok],v[ok],det[ok]
            r = ((x-a[:,0])*v[:,2]-(z-a[:,2])*v[:,0])/det
            s = ((z-a[:,2])*u[:,0]-(x-a[:,0])*u[:,2])/det
            h = (a[:,1]+r*u[:,1]+s*v[:,1])[(r>=-1e-5)&(s>=-1e-5)&(r+s<=1.00001)]
            return float(h.max()+.033 if top else h.min()-.033)

        upper,lower = NOSE+26.80,NOSE+24.15
        lights = dict(nav=[29.17,.865,7.265],strobe=[29.27,.875,7.362],
                      upper=[0,height(0,upper),upper],lower=[0,height(0,lower,False),lower],
                      landing=[3.49,-1.46,-8.953],
                      logo=[3.63,height(3.63,26.62),26.62],logoTarget=[0,7.20,26.89],
                      tail=[0,1.91,31.032])
        actual = dict(length=np.ptp(data[:,2]),span=np.ptp(data[:,0]),bodyWidth=self.body_width,
                      tailSpan=np.ptp(data[data[:,2]>18,0]),finHeight=data[:,1].max(),
                      engineSpacing=2*EX, intakeStation=data[data[:,15]==8,2].min()-NOSE,
                      fanDiameter=2*np.linalg.norm(np.abs(data[data[:,15]==6,:2])-[EX,abs(EY)],axis=1).max())
        expected = dict(length=LENGTH,span=64.,bodyWidth=5.64,tailSpan=19.4,finHeight=11.12,
                        engineSpacing=18.74,intakeStation=21.05,fanDiameter=2.85)
        assert all(abs(actual[k]-v)<.005 for k,v in expected.items()),actual
        path = MODELS/(NAME+".mesh")
        meta = dict(id=NAME,aircraft="a339",family="a330",engine="rr",length=LENGTH,span=64.,
                    bodyWidth=5.64,tailSpan=19.4,engineXY=[EX,EY],bodyCenterY=0,finHeight=11.12,
                    lights=lights,textureSlots=self.base["textureSlots"][:5]+["neo engines and winglets","belly"],
                    triangles=len(data)//3,vertices=len(data),sha256=hashlib.sha256(data).hexdigest(),
                    constraints=[dict(name=k,target=v,actual=float(actual[k])) for k,v in expected.items()],
                    objects=self.objects, engineName="Rolls-Royce Trent 7000",
                    adaptation="GPL A330-300 exterior donor with rebuilt outer wing, engines, pylons and revised empennage. Visual approximation.")
        data.tofile(path)
        build_bvh(data,path.with_suffix(".bvh"))
        shutil.copyfile(MODELS/"a333-windows.png",MODELS/(NAME+"-windows.png"))
        path.with_suffix(".json").write_text(json.dumps(meta,indent=2,allow_nan=False)+"\n")
        print(NAME,meta["triangles"],meta["sha256"],meta["lights"])


if __name__=="__main__":
    plane = Exterior()
    plane.donor()
    for s in (-1,1):
        plane.engine(s)
    plane.export()
