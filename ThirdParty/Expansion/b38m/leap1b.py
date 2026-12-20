"""CFM LEAP-1B exterior, in Winglight coordinates (starboard, up, aft) in metres.

Original geometry for Winglight under GPL-2.0-only. See LEAP.md for references,
accuracy boundaries and the meaning of the engine mounting coordinates.
"""
from math import pi, sin, cos, sqrt
import numpy as np

FAN_RADIUS = .880
N_BLADES = 18
N_RIM = 180  # 10 samples per chevron pitch, explicit roots and rounded ends


def _object(name, part, pts, faces, side, *, crease=58):
    return dict(name='leap1b.'+('R' if side > 0 else 'L')+'.'+name,
                file='leap1b.py',source='ThirdParty/Expansion/b38m/leap1b.py',
                texture='', textureIndex=10 if 'cowling' in name else 0,
                vertices=np.asarray(pts,dtype=float), faces=faces, part=part, crease=crease)


def _surface(name, part, side, rings, inside=False, crease=58):
    """Connect successive closed cross-sections CCW about +Z, welded at the seam."""
    pts=np.asarray(rings).reshape(-1,3)
    n=len(rings[0])
    faces=[]
    for q in range(len(rings)-1):
        for k in range(n):
            a=q*n+k
            b=q*n+(k+1)%n
            ids=[a,b,b+n,a+n]
            if inside:
                ids.reverse()
            # Collapse degenerate quads at the spinner apex and duct stop.
            if np.array_equal(pts[a],pts[b]) or np.array_equal(pts[a+n],pts[b+n]):
                ids=list(dict((tuple(pts[i]),i) for i in ids).values())
            uv=[[min(1.,max(0.,pts[i,2]/3.8)),.5-pts[i,1]/2.60] for i in ids]
            faces.append((ids,0x10,uv))
    return _object(name,part,pts,faces,side,crease=crease)


def _turned(name, part, side, zr, n=96, inside=False):
    angles=np.arange(n)*2*pi/n
    return _surface(name,part,side,
                    [np.column_stack((r*np.cos(angles),r*np.sin(angles),
                                      np.full(n,z))) for z,r in zr],inside)


def _shaft(side):
    # Reference shape from photographs, with independent compressor spinner
    # and round fan axis: only part 6 is transformed by the runtime rotor.
    return [
        _turned('fan.spinner',6,side,[
            (.585,0),(.588,.021),(.601,.048),(.626,.081),(.679,.126),
            (.725,.154),(.794,.185),(.851,.201),(.90,.213),(.92,.215),
            (.924,.211),(.932,.211),(.937,.218),(.97,.229),(.98,.239),
            (1.00,.245),(1.36,.246),(1.36,0)]),
        _turned('duct.liner',4,side,[
            (.535,.888),(.702,.886),(.925,.886),(1.352,.886),
            (1.402,.886),(1.402,0)],N_RIM,True),
    ]


def _fan(side):
    """Wide-chord blade lofts. The two faces meet at LE/TE and blade tip.

    Blade radii, azimuth and axial stations are authored as a single twisted
    surface in cylindrical coordinates so neither tips nor roots hit the duct.
    The opposite powerplant has the same handedness and rotates identically.
    """
    radii=np.array([.237,.252,.280,.330,.380,.430,.480,.530,.580,.630,
                    .675,.715,.750,.780,.807,.830,.850,.868,FAN_RADIUS])
    u=np.array([0,.017,.056,.135,.26,.43,.61,.78,.91,.975,1.])
    chord=np.concatenate([u,u[-2:0:-1]])
    sign=np.where(np.arange(len(chord))<len(u),1.,-1.)
    grid=[]
    for r in radii:
        t=(r-radii[0])/(FAN_RADIUS-radii[0])
        # Concave midspan, then recurve into the swept tip.
        sweep=.112*np.sin(pi*t)**1.7-.025*t+.034*np.sin(2*pi*t)
        zle=1.025-.083*t+.096*np.sin(pi*t)**1.65
        axial=.249-.042*t+.026*t*t
        arc=.038+.239*t**1.13
        camber=.037*4*chord*(1-chord)*(.94-.42*t)
        half=.021*(1.-.74*t)*np.sqrt(4*chord*(1-chord))*sign
        hyp=sqrt(axial**2+arc**2)
        a=sweep+(arc*chord+(camber+half)*axial/hyp)/r
        z=zle+axial*chord-(camber+half)*arc/hyp
        grid.append(np.column_stack((r*np.cos(a),r*np.sin(a),z)))
    base=np.concatenate(grid)
    faces=[]
    m=len(chord)
    for j in range(len(radii)-1):
        for k in range(m):
            p=j*m+k
            q=j*m+(k+1)%m
            faces.append(([p,p+m,q+m,q],0x10,[[0,0]]*4))
    # Close the airfoil end with a strip following its curvature.
    for end in (0,len(radii)-1):
        for k in range(len(u)-1):
            ids=list(dict.fromkeys(end*m+i for i in (k,(m-k)%m,m-1-k,k+1)))
            if end==0: ids.reverse()
            faces.append((ids,0,[[0,0]]*len(ids)))
    out=[]
    for ids, _, _ in faces:
        ids.reverse()
    for n in range(N_BLADES):
        a=2*pi*n/N_BLADES
        rot=np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
        out.append(_object('fan.blade.%02d'%(n+1),6,base@rot,faces,side,crease=75))
    return out


def _shell(side):
    a=np.arange(N_RIM)*(2*pi/N_RIM)
    c,s=np.cos(a),np.sin(a)
    # The circular throat blends into a fuller, gently flattened lower cowling.
    def ring(z,rx,top,bottom,squash=0.0):
        y=np.where(s<0,bottom*s*(1+squash*c*c),top*s)
        return np.column_stack((rx*c,y,z+0*s))

    # Moving out of the bore around the rolled lip, then aft along the skin.
    lip=[ring(z,r,r,r) for z,r in [
        (.535,.888),(.40,.890),(.28,.894),(.185,.901),(.118,.911),
        (.070,.923),(.035,.940),(.014,.959),(.003,.978),(0,.997)]]
    lip += [ring(*d) for d in [
        (.004,1.018,1.014,1.012),(.019,1.040,1.031,1.028),
        (.044,1.060,1.044,1.038),(.088,1.080,1.062,1.046,.024),
        (.165,1.105,1.087,1.054,.074),(.272,1.132,1.116,1.062,.123),
        (.415,1.166,1.152,1.071,.180)]]
    nacelle=[lip[-1]]+[ring(*d) for d in [
        (.55,1.192,1.177,1.079,.24),(.71,1.211,1.201,1.087,.29),
        (.9,1.226,1.225,1.095,.34),(1.13,1.236,1.245,1.101,.38),
        (1.39,1.240,1.258,1.105,.407),(1.63,1.239,1.266,1.106,.417),
        (1.84,1.235,1.268,1.106,.413),(1.96,1.230,1.265,1.106,.41)]]
    divider=ring(1.968,1.2295,1.264,1.106,.41)
    reverser=[divider]+[ring(*d) for d in [
        (2.05,1.225,1.259,1.106,.405),(2.25,1.211,1.244,1.106,.39),
        (2.5,1.191,1.215,1.106,.37),(2.75,1.165,1.176,1.104,.34),
        (3.0,1.133,1.127,1.101,.28),(3.22,1.101,1.084,1.091,.205),
        (3.39,1.074,1.057,1.077,.143),(3.49,1.055,1.040,1.065,.095)]]
    # Eight visible teeth on each cowl half. Root shoulder is broader than the
    # tooth end. Leave a strip at the pylon and the latch rail at six o'clock.
    sector=(np.arange(N_RIM)+N_RIM//4)%(N_RIM//2)
    # Cluster the final samples around the fillets, contrasting the broad
    # circular trough with the much smaller radius on the protruding tooth.
    k=sector%10
    d=np.minimum(k,10-k)
    profile=np.array([1.,.961,.548,.119,.031,0.])
    fraction=np.array([0.,.056,.418,.782,.894,1.])
    active=(sector>5)&(sector<85)
    depth=np.where(active,profile[d],0.)
    delta=(fraction[d]*5-d)*np.where(k<5,1,-1)*(2*pi/N_RIM)
    theta=a+np.where(active,delta,0.)
    ex,ey=np.cos(theta),np.sin(theta)
    edge=np.column_stack(((1.047-.060*depth)*ex,
                          np.where(ey<0,(1.059-.060*depth)*(1+.056*ex*ex),
                                   1.032-.054*depth)*ey,3.535+.237*depth))
    reverser.append(edge)
    inner_edge=edge.copy()
    inner_edge[:,:2]*=.988
    bypass=[inner_edge,ring(3.462,.985,.972,.989,.040),
            ring(3.35,.974,.967,.968),ring(3.04,.953,.953,.953),
            ring(2.66,.914,.914,.914),ring(2.30,.887,.887,.887),
            ring(2.30,.646,.646,.646)]
    return [
        _surface('inlet.lip',8,side,lip),
        _surface('cowling.forward',4,side,nacelle),
        _surface('reverser.joint',9,side,[nacelle[-1],divider]),
        _surface('cowling.reverser',4,side,reverser),
        _surface('chevrons.edge',12,side,[edge,inner_edge]),
        _surface('duct.bypass',4,side,bypass),
    ]


def _core(side):
    return [
        _turned('nozzle.core',12,side,[
            (2.30,.646),(2.55,.672),(2.82,.696),(3.0,.700),(3.24,.685),
            (3.46,.656),(3.66,.614),(3.94,.554),(4.0,.539),(4.0,.522),
            (4.05,.516),(4.245,.481),(4.254,.477),(4.254,.459)],N_RIM),
        _turned('duct.exhaust',4,side,[(4.254,.459),(4.08,.472),(4.,.476),
                                        (3.81,.484),(3.81,.372)],N_RIM),
        _turned('nozzle.plug',12,side,[
            (3.81,.372),(4.0,.367),(4.22,.348),(4.42,.300),
            (4.64,.231),(4.88,.149),(5.12,.060),(5.175,.043),
            (5.24,.043),(5.24,.033)],N_RIM),
        _turned('engcore.vent',4,side,[(5.24,.033),(5.16,.033),(5.16,0)],N_RIM),
    ]


def _strake(side):
    # Short chine on the fuselage-facing upper quadrant. A tapered, closed
    # wedge intersects only the thick part of the undisturbed forward cowl.
    sections=[]
    for reach,fore,aft,h in [(0,.53,1.57,.023),(.14,.72,1.53,.020),
                              (.27,.97,1.47,.014),(.38,1.27,1.39,.006)]:
        x=-side*(.93+reach)
        y=.61+reach*.42
        sections.extend([[x,y-h,fore],[x,y-h,aft],[x,y+h,aft],[x,y+h,fore]])
    refs=[[0,1,2,3],[12,15,14,13]]
    for k in (0,4,8):
        for i in range(4):
            a,b=k+i,k+(i+1)%4
            refs.append([a+4,b+4,b,a])
    faces=[(row if side<0 else row[::-1],0,[[0,0]]*4) for row in refs]
    return _object('cowling.strake',4,sections,faces,side)


def engines(x,y,z):
    """Two LEAP-1B assemblies. x is half spacing, y axis height, z inlet nose."""
    if x<=1.5 or not np.isfinite([x,y,z]).all():
        raise ValueError('Expected positive half-spacing and finite stations in metres')
    out=[]
    for side in (-1,1):
        parts=_shell(side)+_shaft(side)+_fan(side)+_core(side)+[_strake(side)]
        for obj in parts:
            obj['vertices'] += [side*x,y,z]
        out.extend(parts)
    return out
