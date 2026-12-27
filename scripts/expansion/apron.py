"""Simplified extended landing gear, only for the parked GLB export.
Coordinates are station distances in metres. Placements approximate, see Oceania notes.
"""
import numpy as np

from oceania import Mesh, unit

# nominal body datum above the ramp, nose station, nose wheel radius,
# main wheel radius, (track half-width, bogie station, number of axles, leg top Y).
GEAR = {
    'at76': (2.38,2.91,.265,.416,[(1.96,13.51,1,-.95)]),
    'dh8c': (2.52,2.35,.268,.426,[(4.36,12.25,1,.22)]),
    'dh8d': (2.72,2.42,.30,.489,[(4.55,16.24,1,.18)]),
    'sf34': (2.22,1.86,.221,.353,[(3.53,9.06,1,-.12)]),
    'a223': (3.65,4.09,.358,.548,[(3.36,19.31,1,-.96)]),
    'a388': (7.36,5.38,.60,.704,[(7.17,34.36,2,-2.28),(2.65,38.86,3,-2.81)]),
    'b763f': (4.68,3.98,.45,.592,[(4.66,26.83,2,-1.02)]),
    'b788': (5.16,4.66,.473,.655,[(4.9,27.43,2,-1.15)]),
    'b38m': (3.31,3.02,.343,.55,[(2.86,18.56,1,-1.28)]),
    'boeing': (2.655,3.02,.343,.55,[(2.86,18.56,1,-.61)]),
    'e190': (3.02,3.28,.344,.485,[(2.99,17.46,1,-1.13)]),
    'a20n': (3.99,5.07,.384,.581,[(3.795,17.71,1,-1.42)]),
    'a21n': (3.98,5.07,.384,.581,[(3.795,21.98,1,-1.39)]),
}


def gear(meta):
    key = meta['aircraft']
    clearance,nose,rn,rm,groups = GEAR[key]
    mesh = Mesh(meta['length'])
    def strut(a,b,radius,part=7):
        a,b = np.asarray(a),np.asarray(b)
        delta = b-a
        norm = unit(delta)
        e = unit(np.cross(norm,np.eye(3)[np.argmin(abs(norm))]))
        f = np.cross(norm,e)
        t = np.arange(14)[:,None]*(np.pi/7)
        ring = radius*(e*np.cos(t)+f*np.sin(t))
        p = [a+delta*h+ring*rad for h,rad in [(0,.01),(.016,1),(.984,1),(1,.01)]]
        mesh.surface(p,part,outward=ring)

    def wheel(x,y,s,r):
        t = np.arange(32)*np.pi/16
        def turn(rows,part):
            a,b = np.array(rows).T[:,:,None]
            surface = np.stack(np.broadcast_arrays(x+r*a,y+r*b*np.cos(t),s+r*b*np.sin(t)),-1)
            mesh.surface(surface,part)
        turn([(-.29,.45),(-.327,.69),(-.31,.87),(-.233,.969),(-.14,.996),(-.05,1),
              (.05,1),(.14,.996),(.233,.969),(.31,.87),(.327,.69),(.29,.45)],9)
        turn([(-.346,.008),(-.346,.147),(-.243,.205),(-.249,.412),(-.33,.449),(-.328,.483),
              (.328,.483),(.33,.449),(.249,.412),(.243,.205),(.346,.147),(.346,.008)],7)
        for sign in [-1,1]:
            for angle in np.arange(8)*np.pi/4:
                dy,dz = r*.305*np.cos(angle),r*.305*np.sin(angle)
                strut([x+sign*.236*r,y+dy,s+dz],[x+sign*.266*r,y+dy,s+dz],.055*r,9)

    wheels = 0
    for across,s,axles,top in [(0,nose,1,-.28*meta['bodyWidth'])]+groups:
        r = rm if across else rn
        y = -clearance+r
        for sign in ([-1,1] if across else [1]):
            x = across*sign
            foot = np.array([x,y,s])
            mount = np.array([x,top,s-.19*r])
            if key=='at76' and across:
                mount[0] *= .64
            halfway = foot*.54+mount*.46
            strut(foot,halfway,r*.144,12)
            strut(halfway,mount,r*.232)
            strut(halfway-[0,.09*r,0],halfway+[0,.17*r,0],r*.269)
            brace = mount.copy()
            brace[2] += r*(1.95 if across else 1.47)
            if across and key not in ('dh8c','dh8d','sf34'):
                brace[0] *= .68
            strut(halfway,brace,r*.095)
            if axles>1:
                half = r*1.17*(axles-1)
                strut(foot-[0,0,half],foot+[0,0,half],r*.23)
            for j in range(axles):
                z = s + (j-(axles-1)*.5)*r*2.34
                strut([x-.66*r,y,z],[x+.66*r,y,z],r*.194,12)
                for side in [-1,1]:
                    wheel(x+side*r*(.665 if across else .51),y,z,r)
                    wheels += 1
    data = mesh.data().reshape(-1,3,16)
    if abs(data[:,:,1].min()+clearance)>.001:
        raise ValueError('Misaligned tyres for '+key)
    return data,clearance,wheels
