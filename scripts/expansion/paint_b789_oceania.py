"""Transfer the FlightGear 787 legacy Oceania paintings onto the current native UVs.

Run from the Winglight checkout with .venv/bin/python scripts/expansion/paint_b789_oceania.py
See ThirdParty/Expansion/paint_b789_oceania/NOTES.md for provenance and limits.
The 787-9 airframe UVs and positions are identical across engine options.
"""
from pathlib import Path
import hashlib
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'ThirdParty/Expansion/paint_b789_oceania'
OUT = ROOT / 'Sources/Winglight/Resources/Liveries'
MODELS = OUT.parent / 'Models'
BLANK = '787-79f92d8e8c83d8.png'
SIZE = 4096

def checked_image(path, digest):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    return Image.open(path).convert('RGB')

def barycentric_samples(coords, attrs, width, height):
    """Sample texel centres. Bound scratch space even on the narrow rudder polygons."""
    lo = np.maximum(np.ceil(coords.min(axis=1)-.5).astype(int), 0)
    hi = np.minimum(np.floor(coords.max(axis=1)-.5).astype(int), (width-1,height-1))
    shape = np.maximum(hi-lo+1,0)
    hits = shape.prod(1)
    ends = np.cumsum(hits)
    for first in range(0,int(ends[-1]),300000):
        flat = np.arange(first,min(first+300000, int(ends[-1])))
        indices = np.searchsorted(ends,flat,side='right')
        index = flat - (ends[indices]-hits[indices])
        x = lo[indices,0] + index % shape[indices,0]
        y = lo[indices,1] + index // shape[indices,0]
        A, B, C = coords[indices].transpose(1,0,2)
        ax,ay = (A-C).T
        bx,by = (B-C).T
        cx,cy = x+.5-C[:,0], y+.5-C[:,1]
        det = ax*by - ay*bx
        inv = np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-8)
        a = (cx*by-cy*bx)*inv
        b = (ax*cy-ay*cx)*inv
        keep = (inv!=0)&(a>=-1e-5)&(b>=-1e-5)&(a+b<=1.00001)
        if not np.any(keep):
            continue
        A,B,C = attrs[indices[keep]].transpose(1,0,2)
        values = C+(A-C)*a[keep,None]+(B-C)*b[keep,None]
        yield y[keep],x[keep],values

def bilinear(pixels,x,y):
    x,y = x*4-.5,y*4-.5
    i,j = np.clip(x.astype(int),0,pixels.shape[1]-2),np.clip(y.astype(int),0,pixels.shape[0]-2)
    a,b = np.clip(x-i,0,1)[:,None],np.clip(y-j,0,1)[:,None]
    up = pixels[j,i]*(1-a)+pixels[j,i+1]*a
    down = pixels[j+1,i]*(1-a)+pixels[j+1,i+1]*a
    return up*(1-b)+down*b

def normalize_sides(im):
    # Both painted sides contain independent reading-order lettering. Store
    # them here in common nose-to-tail coordinates without mirroring glyphs.
    a = np.asarray(im)
    port = a[416*4:516*4,:1019*4].copy()
    starboard = a[149*4:249*4,:1019*4][:,::-1].copy()
    return [port,starboard]

def erase_old_windows(im):
    """Bridge only old cabin glazing, retaining the surrounding artwork."""
    # Legacy glass was painted across the fern and 100 roundels. Use nearby
    # rows to reconstruct the substrate. The new UV template supplies its
    # own pane edges and the 3D model supplies individual window glass.
    top,bottom = 135,174
    ramp = (np.arange(top,bottom)-top+1)/(bottom-top+1)
    for x in range(950,3310):
        stripe = im[top:bottom,x].astype(int)
        grey = stripe[14:23]
        if not np.any((np.ptp(grey,axis=1)<20)&(grey[:,0]>22)&(grey[:,0]<175)):
            continue
        im[top:bottom,x] = np.rint((1-ramp[:,None])*im[top-1,x]+ramp[:,None]*im[bottom,x]).astype(np.uint8)
    return im

def remove_frame(a,x0,y0,x1,y1,direction):
    x0,x1,y0,y1 = round(x0*4),round(x1*4),round((y0-416)*4),round((y1-416)*4)
    if direction=='x':
        a=a.transpose(1,0,2)
        x0,y0,x1,y1=y0,x0,y1,x1
    w = np.arange(1,y1-y0+1)[:,None,None]/(y1-y0+1)
    a[y0:y1,x0:x1] = np.rint(a[y0-1,x0:x1]*(1-w)+a[y1,x0:x1]*w).astype(np.uint8)

def recover_fern(left,right):
    # Use the opposing flank in the vicinity of the legacy cargo access panel.
    left[(480-416)*4:(510-416)*4,783*4:810*4] = right[(480-416)*4:(510-416)*4,783*4:810*4]
    # Reconstruct the frond contours under the legacy fourth exit. Control
    # points are sampled on either side of the door, not from a photograph.
    def leaf(rows,xmin,xmax):
        levels,x0,x1 = np.array(rows).T
        X=(np.arange(left.shape[1])+.5)/4
        for i in range(round((levels.min()-416)*4),round((levels.max()-416)*4)):
            y=416+(i+.5)/4
            l=np.interp(y,levels,x0)
            r=np.interp(y,levels,x1)
            f=np.clip(np.minimum(X-l,r-X)*4+.5,0,1)[:,None]
            s=slice(4*xmin,4*xmax)
            left[i,s] = np.round(left[i,s]*(1-f[s])).astype(np.uint8)
    # Only fill the bounded door artwork before restoring its local black
    # shapes, preserving the source shading on the rest of the fern.
    left[round((438-416)*4):round((462-416)*4),833*4:856*4]=255
    leaf([(438,830.7,830.7),(439,829.7,831),(441,829,832.3),(443,827.9,833.7),
          (447,826.5,834.6),(451,826.2,834.8),(454,826.2,834.5),(458,827,833.7),
          (461,828,828.9),(462,827.1,827.1)],833,838)
    leaf([(438,840.5,842),(440,839.5,842.8),(442,838.2,843.7),(444,837.5,844.2),
          (448,836.8,844.4),(451,836.7,844),(453.5,837,844.2),(454.5,837.3,842.8),
          (457.2,837.7,837.7)],833,847)
    leaf([(438,849,851.7),(440,848.3,852.8),(443,847.2,853.8),(447,846.7,854),
          (449.5,846.8,853.6),(453,847.4,847.4)],843,855)
    leaf([(438,856.7,861),(441,856.3,861.8),(445,856.5,862),
          (448,856.8,856.8)],853,856)
    leaf([(449,860.2,860.2),(452,854.3,856.2),(455,849.4,852),
          (458,853.5,855.8),(461,858.3,866.1),(462,861,861)],846,856)
    leaf([(460,839.4,839.4),(462,838.2,842.2),(465,844,846.2),(468,846.7,856)],833,856)
    # Old sill and handholds below the exit.
    for iy in range(4*(470-416),4*(475-416)):
        y=416+(iy+.5)/4
        l=np.interp(y,[470,472.6,474,475],[832.7,835.6,837,837.75])
        r=np.interp(y,[470,472.6,474,475],[835.2,839.2,844.5,850])
        end=np.interp(y,[470,472.6,474,475],[848,849.5,850,850.1])
        X=(np.arange(4*830,4*856)+.5)/4
        alpha=np.clip(np.maximum(l-X,np.minimum(X-r,end-X))*4+.5,0,1)
        left[iy,830*4:856*4]=np.rint(255*alpha)[:,None].astype(np.uint8)
    # Remove low-contrast ghosts from the legacy window row.
    a=left[132:178,746*4:826*4]
    a[:]=np.rint(np.clip((a.astype(float)-112)*.031,0,1)*255).astype(np.uint8)
    # Rejoin the spine through the exit cut-out.
    for ix in range(4*832,4*857):
        x=(ix+.5)/4
        height=457.98-.549*(x-835)
        row=np.arange(4*100)/4+416.125
        band=np.clip(np.minimum(row-height,height+3.6-row)*4+.5,0,1)
        left[:,ix]=np.maximum(left[:,ix],np.rint(255*band)[:,None].astype(np.uint8))

def prep(art,name):
    sides = normalize_sides(art)
    for i,a in enumerate(sides):
        erase_old_windows(a)
        # Remove frame, sill and handle detail on the old exit coinciding
        # with the wordmark. Native exits are recomposited in the final pass.
        remove_frame(a,379.5,438,400,439.75,'y')
        remove_frame(a,379.5,438,381,448.5,'x')
        remove_frame(a,398.5,438,400.5,448.5,'x')
        remove_frame(a,384,442,395,445.5,'y')
    if name=='ANZ':recover_fern(*sides)
    return sides

# Boundary samples measured on the centenary paint, omitting overlaid old
# doors, static ports and window apertures. Rebuild the belly as a continuous
# surface including native belly fairings and both cargo-door UV islands.
QEDGE = np.array([
    (223,516),(233,509),(248,503),(260,500),(280,495),(300,490.5),
    (320,486.5),(340,482.7),(360,479.5),(380,476.6),(400,473.7),(420,471.4),
    (440,469.4),(460,468.2),(480,467.85),(500,468.15),(520,469.3),
    (540,471.15),(560,473.6),(580,476),(600,478.5),(620,481.1),
    (640,483.7),(660,486.3),(680,488.3),(700,490.1),(714,490.55),
    (722,490.4),(733,489.5),(743,488.1),(753,485.7),(763,482.9),
    (773,480),(783,476.8),(793,473),(803,468.8),(813,463.7),
    (823,458.3),(833,450.8),(843,442.6),(854,431.1),(864,417),(875,400)])
RED = np.array([226,5,22])
BLACK = np.array([9,11,15])

def body(xyz,sides,name,art):
    x,y,z=xyz.T
    sx=np.interp(z,[-31.41,-25.20,-12.87,4.33,18.44,29.14],
                 [130.5,217.45,390.25,631.5,844.75,999.5])
    sy=454.8-(y-.796)*14.1
    paint=np.full((len(x),3),255.,float)
    def patch(bounds, yshift=0,xshift=0):
        x0,y0,x1,y1 = bounds
        use=(sx>=x0+xshift)&(sx<=x1+xshift)&(sy>=y0+yshift)&(sy<=y1+yshift)
        for side,a in enumerate(sides):
            k=use&((x>0)==side)
            if k.any():paint[k]=bilinear(a,sx[k]-xshift,sy[k]-416-yshift)

    if name=='ANZ':
        # Black rear sweep. Place the fern from the cleaner port artwork
        # on both flanks, then restore the side-specific registrations.
        opacity=np.clip((sx-757.1+(sy-418.5)*1.892)*2+.5,0,1)
        paint+=(BLACK-255)*opacity[:,None]
        fern=(sx>738)&(sx<907)&(sy>421)&(sy<514)
        if fern.any():
            X,Y=sx[fern],sy[fern]
            top = np.interp(X,[738,821,876,907],[419.9,420.7,423.4,429.8])
            low = np.interp(X,[738,773,875,907],[514,514,496,490])
            # Continue the upper sliver over the curved crown.
            a = bilinear(sides[0],X,np.maximum(Y,top)-416)
            a = np.where((Y>low)[:,None],0,a)
            paint[fern] = BLACK + (255-BLACK)*a/255
        patch((241,426.5,498,448.4),.5)
        patch((190,449,203,460))
        k=(sx>866)&(sx<894)&(sy>468)&(sy<476)
        patch((866,468,894,476))
        paint[k]=BLACK+(255-BLACK)*paint[k]/255
    else:
        edge=np.interp(sx,QEDGE[:,0],QEDGE[:,1])
        opacity=np.clip((sy-edge)*2+.5,0,1)
        paint+=(RED-255)*opacity[:,None]
        patch((242,427,357,470.9))
        patch((357,427,496,448))
        patch((496,426,621.25,446))
        patch((642,426,827,446))
        patch((651,463.2,794,476.5))
        patch((164,462,188,481),2.5,-5)
        patch((228,449,236,458))
        # Include the tail logo's small extension to the aft fuselage.
        tail=(sx>859)&(sx<937)&(sy<459)
        if tail.any():
            X,Y=sx[tail],sy[tail]
            top=np.interp(X,[859,887,895,936],[422.3,423.7,425.1,432.8])
            a=bilinear(sides[0],X,np.maximum(Y,top)-416)
            paint[tail]=np.where(((Y<top)&(X<889))[:,None],RED,a)
        redpixels=(paint[:,0]>paint[:,1]+28)&(paint[:,0]>=238)
        paint[redpixels]-=(255-RED[0])*np.array([1.,-.17,-.76])*(1-paint[redpixels,1:2]/255)
        # Dedicated centenary logo under the belly fairing.
        belly=(y<-2.4)&(z>-10.4)&(z<-2.15)&(np.abs(x)<1.87)
        if belly.any():
            a=bilinear(art,544.5+(z[belly]+6.275)*16.6,588+x[belly]*16.6)
            paint[belly]=RED+(255-RED)*a[:,1:2]/255
    return np.clip(paint,0,255).astype(np.uint8)

def fin(xyz,art,name):
    x,y,z=xyz.T
    # The two fin islands in the new UV are rotated relative to each
    # other. Use 3D station and elevation, not UV atlas box positions.
    v=np.clip(269.6+(11.796-y)*14.12,272,409)
    aft=1016.95-(v-270)*.407
    front=np.interp(v,[275,300,333,365,383,400,409],[978,956,925,895.5,877.7,860,856])
    u=np.clip(1016.95-(30.581-z)*14.1,front+1.25,aft-1.25)
    # Constrain the tail root to its sloping bottom boundary.
    v=np.minimum(v,np.interp(u,[850,884,927,964],[398,400.7,406.2,411]))
    piece=bilinear(art,u,v)
    right=x>0
    piece[right]=bilinear(art,1019.-u[right],v[right]-267.)
    if name=='ANZ':
        piece=BLACK+(255-BLACK)*piece/255
    else:
        piece=np.clip(piece-(255-RED[0])*np.array([1.,-.17,-.76])*(1-piece[:,1:2]/255),0,255)
        piece[(v<276)&(u<1000)]=RED
    # Metal leading-edge strip, including the curved fillet at the base.
    edge=np.interp(y,[2.7,3,3.5,4,6,8,10,11,11.45],
                   [19.19,19.71,20.4,20.90,22.79,24.68,26.59,27.53,27.98])
    alpha=np.clip((edge+.16-z)*26,0,1)*np.clip((y-3.1)*1.7,0,1)
    piece=piece*(1-alpha[:,None])+np.array([162,166,169])*alpha[:,None]
    return piece.astype(np.uint8)

def fill_gutter(image,used,distance=10):
    """Bleed colours over UV seams to keep bilinear filtering inside the paint."""
    for _ in range(distance):
        grow=np.zeros_like(used)
        for axis,step in [(0,1),(0,-1),(1,1),(1,-1)]:
            bits=np.roll(used,step,axis=axis)&~used
            if axis==0:bits[0 if step==1 else -1]=False
            else:bits[:,0 if step==1 else -1]=False
            image[bits]=np.roll(image,step,axis=axis)[bits]
            grow|=bits
        used|=grow

def render():
    rows=1920
    base=checked_image(OUT/BLANK,'d7e35586de7b2003930fa19ff67a476e528706e6b63d08698a8fe050c00ece26')
    base=base.resize((SIZE,SIZE),Image.Resampling.LANCZOS)
    raw=np.memmap(MODELS/'b789-genx.mesh',mode='r',dtype='<f4').reshape(-1,3,16)
    samples=[]
    for p in [1,3]:
        v=raw[(raw[:,0,15]==p)&(raw[:,0,14]==10)]
        for j,i,xyz in barycentric_samples(v[:,:,12:14]*SIZE,v[:,:,:3],SIZE,rows):
            samples.append((p,j.astype(np.int32),i.astype(np.int32),xyz.astype(np.float32)))
    for name,asset,digest in [
        ('ANZ','ANZ2','876491449ce1b67bb8bc227f2f78e247cf70288029a176ee7c48642894dfe54d'),
        ('QFA','QFA-100','275656c89ff414c6826ad4b1d74ad61d7a292c89a10ff1f2f09defd1a2a388c1'),
    ]:
        art=checked_image(SRC/(asset+'.png'),digest)
        sides=prep(art,name)
        source=np.asarray(art)
        paint=np.full((rows,SIZE,3),255,np.uint8)
        used=np.zeros((rows,SIZE),bool)
        for p,j,i,xyz in samples:
            paint[j,i]=body(xyz,sides,name,source) if p==1 else fin(xyz,source,name)
            used[j,i]=True
        fill_gutter(paint,used)
        result=np.array(base)
        # Retain native service labels, hatch lines and windows, not legacy
        # ones. Outline the dark-skin exits in a lighter paint.
        mask=np.any(paint<254,axis=2)
        skin=result[:rows][mask].astype(float)
        coat=paint[mask].astype(float)
        values=skin*coat/255.
        grey=(skin.min(1)>56)&(skin.max(1)<246)&(np.ptp(skin,axis=1)<19)&(coat.max(1)<70)
        values[grey]+=np.minimum(150,(255-skin[grey])*.95)
        result[:rows][mask]=np.clip(values,0,255).astype(np.uint8)
        dest=OUT/f'ex-b789-{name}.png'
        Image.fromarray(result).save(dest)
        print(name,dest.name,dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())

if __name__=='__main__':
    render()
