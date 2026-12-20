"""Rebuild the G-XWBA study in the FlightGear A350 atlas, with A35K frames.
The registration and proportions are visual references, not an exact replica.
Run with .venv/bin/python scripts/expansion/paint_a35kbaw.py. See NOTES.md.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageChops

ROOT = Path(__file__).resolve().parents[2]
L = ROOT / "Sources/Winglight/Resources/Liveries"
OUT = ROOT / ".build/expansion/paint_a35kbaw"
BA_BLUE = (11, 31, 76)
RED = (219, 25, 49)
BLUE = (20, 39, 85)
WHITE = (254, 254, 254)
INK = (20, 29, 49)
WING = "350-8a761a7e2b430a.png"
base = "extra-8bca6395326f97.png"
art = "787-8d65f754af3a51.png"
badges = "extra-577a3b724f6843.png"
output = "ex-a35k-BAW.png"
sources = [WING,base,art,badges]
catalog = json.loads((L / "catalog.json").read_text())
metadata = {s['file']:s for row in catalog for s in row.get('sources',[]) if s.get('file') in sources}
for src in sources:
    assert hashlib.sha256((L / src).read_bytes()).hexdigest() == metadata[src]["sha256"]
OUT.mkdir(exist_ok=True,parents=True)

# The three-letter fin code and UK registration use hand-plotted technical capitals.
def stencil(text, size, color=INK):
    paths = {
        'W': [[(0,0),(2,10),(4.5,2),(7,10),(9,0)]],
        'G': [[(7,2),(5,0),(2,0),(0,2),(0,8),(2,10),(5,10),(7,8),(7,5.5),(4,5.5)]],
        'A': [[(0,10),(3.5,0),(7,10)],[(1.5,6.5),(5.5,6.5)]],
        'B': [[(0,0),(5,0),(7,1.5),(7,3.5),(5,5),(0,5),(5,5),(7,6.5),(7,8.5),(5,10),(0,10),(0,0)]],
        '-': [[(0,5),(4,5)]],
        'X': [[(0,0),(7,10)],[(7,0),(0,10)]]}
    mask = Image.new("L",(len(text)*160,160))
    d = ImageDraw.Draw(mask)
    x = 14
    for c in text:
        for path in paths[c]:
            d.line([(x+int(a*12),20+int(b*12)) for a,b in path],255,17,joint='curve')
        x += int((max(p[0] for path in paths[c] for p in path)+3.5)*12)
    mask=mask.crop(mask.getbbox()).resize(size,Image.Resampling.LANCZOS)
    im=Image.new('RGBA',size,color)
    im.putalpha(mask)
    return im

def bezier(*control):
    t=np.linspace(0,1,90)[:,None]
    a,b,c,d=np.array(control)
    return (1-t)**3*a + 3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d

def flag():
    """Draw the upper and lower flowing red ribbons and the central blue arrow.
    Coordinates are obtained by eye against the side view, not projected photos.
    """
    w,h = 1150,870
    im = Image.new("RGB",(w*2,h*2),WHITE)
    d = ImageDraw.Draw(im)
    def path(rgb,*curves):
        pts=np.concatenate([bezier(*c) for c in curves])
        d.polygon([tuple(2*p) for p in pts],fill=rgb)
    path(RED,[(260,465),(515,480),(628,70),(1160,115)],
             [(1160,115),(1160,192),(1160,230),(1160,344)],
             [(1160,344),(694,178),(620,443),(260,465)])
    path(BLUE,[(260,447),(580,543),(714,327),(1130,493)],
              [(1130,493),(1130,550),(1130,629),(1130,752)],
              [(1130,752),(744,413),(595,610),(260,447)])
    path(RED,[(120,355),(451,784),(600,456),(1050,915)],
             [(1050,915),(1010,944),(984,951),(950,960)],
             [(950,960),(450,608),(342,1047),(120,355)])
    # Graduated highlights follow the speedmarque curves on the fin.
    im=im.resize((w,h),Image.Resampling.LANCZOS)
    a=np.asarray(im,dtype=np.float32)
    yy,xx=np.ogrid[:h,:w]
    light = 0.51*np.exp(-((xx+yy*.46-667)/46)**2)+0.45*np.exp(-((xx+yy*.46-1098)/38)**2)
    shadow=.18*np.exp(-((xx+yy*.46-1035)/36)**2)
    mask=a[:,:,1]<228
    a[mask]=((a*(1-shadow[...,None]))*(1-light[...,None])+255*light[...,None])[mask]
    return Image.fromarray(np.clip(a,0,255).astype('uint8'))

def speedmarque():
    """Use the original D1 station with 0.704013 horizontal scaling aft of D1.
    Coordinates are local to the first door centre and the lower edge of the
    cabin window row, with positive x pointing aft and positive y down.
    """
    # Keep separate pieces of the curved red and blue ribbon around the nose.
    xp=[0,6.82,7.48,22.64,23.30]
    yp=[0,6.748,7.408,18.078,18.738]
    w,h=600,188
    im=Image.new("RGBA",(w*3,h*3))
    draw=ImageDraw.Draw(im)
    def path(rgb,*curves):
        pts=np.concatenate([bezier(*c) for c in curves])
        x=224+(np.interp(pts[:,0]+6.82,xp,yp)-6.748)*85.75
        y=100+pts[:,1]*87.9
        draw.polygon(list(zip(x*3,y*3)),fill=rgb)
    path(BLUE,[(-2.38,-.13),(-2.23,.17),(-1.21,.52),(-.62,.72)],
              [(-.62,.72),(-.25,.59),(.10,.48),(.51,.32)],
              [(.51,.32),(-.5,.14),(-1.11,-.18),(-1.92,-.55)],
              [(-1.92,-.55),(-2.12,-.45),(-2.36,-.32),(-2.38,-.13)])
    path(RED,[(-2.38,-.13),(-2.29,-1.06),(-1.41,-1.09),(.16,-1.06)],
             [(.16,-1.06),(2.1,-1.04),(4.36,-1.03),(5.88,-1.05)],
             [(5.88,-1.05),(4.19,-.62),(2.67,-.53),(-1.26,-.54)],
             [(-1.26,-.54),(-1.95,-.54),(-2.25,-.35),(-2.38,-.13)])
    a=np.array(im.resize((w,h),Image.Resampling.LANCZOS))
    yy,xx=np.ogrid[:h,:w]
    l=.55*np.exp(-((xx+yy*.65-114)/31)**2)
    a[:,:,:3] = a[:,:,:3]*(1-l[...,None])+255*l[...,None]
    return Image.fromarray(a)

def paint():
    im = Image.open(L/base).convert('RGB')
    d = ImageDraw.Draw(im)
    # Erase all original airline-specific decals and replace the belly and fairings.
    for rect in [(2550,114,3375,253),(3540,161,3580,218),(2415,788,2720,867),
                 (1615,1378,1660,1425),(1810,1325,2642,1461),(2480,2118,2795,2200)]:
        d.rectangle(rect,fill=WHITE)
    # y stations from y = a - 88 * height on each of the four separate islands.
    # Front belly below ~−1.77 m rises slightly toward the radome. At the rear,
    # the upwards curve of the fuselage takes the stripe below the silhouette.
    for x0,x1,y,yl in [(1150,4095,486,615),(1130,4095,1701,1835)]:
        pts=[(x0,y),(x1,y),(x1,yl),(x0,yl)]
        d.polygon(pts,fill=BA_BLUE)
    for x0,x1,y,yl in [(1160,4050,1083,1212),(1230,4050,2405,2530)]:
        d.rectangle((x0,y,x1,yl),fill=BA_BLUE)
    d.rectangle((0,2540,2092,2817),fill=WHITE)
    d.rectangle((0,2818,2092,3155),fill=WHITE)
    d.rectangle((0,2668,2092,2817),fill=BA_BLUE)
    d.rectangle((0,2979,2092,3155),fill=BA_BLUE)
    d.rectangle((2093,2540,4095,3155),fill=BA_BLUE)
    # Nose wheel door UV, shortened fleet code retained on both sides.
    d.rectangle((879,1842,1212,2275),fill=BA_BLUE)
    for y in (1895,2170):
        t=stencil('WBA',(212,57),WHITE)
        if y>2000:t=t.transpose(Image.Transpose.ROTATE_180)
        im.paste(t,(941,y),t)
    for y in (1972,2112):
        d.rounded_rectangle((1060,y,1189,y+37),radius=4,fill=(183,35,28))
        d.line([(1074,y+17),(1175,y+17)],fill=WHITE,width=4)
        d.polygon([(1157,y+7),(1176,y+17),(1157,y+27)],fill=WHITE)
    # Left/port and right/starboard. Readable titles on both sides. Separate UK crest.
    with Image.open(L/art) as src:
        title=src.crop((924,1432,2145,1547)).convert('RGB')
        crest=src.crop((2170,1431,2294,1554)).convert('RGB')
    ink=np.array(title,dtype=np.float32)
    cov=np.clip((223-ink[:,:,0])/204,0,1)
    title=Image.fromarray((255*(1-cov[:,:,None])+cov[:,:,None]*np.array(BA_BLUE)).astype('uint8'))
    title=title.resize((725,93),Image.Resampling.LANCZOS)
    crest=crest.resize((63,79),Image.Resampling.LANCZOS)
    mark=speedmarque()
    for port,cx,cy in [(True,1721,1501),(False,3466,286)]:
        if port:
            sig=mark;px=cx-224;tx=cx+91;ux=cx+846
        else:
            sig=mark.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            px=cx-(mark.width-224);tx=cx-91-title.width;ux=cx-846-crest.width
        # Multiply to retain door frames and maintenance lettering over the mark.
        patch=im.crop((px,cy-100,px+mark.width,cy+mark.height-100))
        mix=ImageChops.multiply(patch,sig.convert('RGB'))
        im.paste(mix,(px,cy-100),sig)
        im.paste(title,(tx,cy+38))
        im.paste(crest,(ux,cy+56))
        d.rounded_rectangle((cx-59,cy-104,cx+59,cy+81),radius=13,outline=(179,183,188),width=4)
        d.rounded_rectangle((cx-53,cy-98,cx+53,cy+75),radius=11,outline=(246,245,236),width=3)
    for pos in ((2630,2331),(2429,1009)):
        t=stencil("G-XWBA",(135,27))
        im.paste(t,pos,t)
    d.polygon([(2518,2353),(2547,2334),(2547,2343),(2594,2343),(2594,2359),(2547,2359),(2547,2368)],fill=(218,96,31))
    d.line([(2545,2351),(2586,2351)],fill=WHITE,width=4)
    # Red metallic APU cowl wrapping over the tail-cone centre line.
    for rect in [(1250,747,1389,915),(3811,2069,3950,2237)]:
        d.rectangle(rect,fill=RED)
    for rect in [(1211,747,1249,915),(3951,2069,3989,2237)]:
        d.rectangle(rect,fill=(174,180,184))
    # The two Trent nacelle islands and their mirrored Rolls-Royce badges.
    with Image.open(L/badges) as rr:
        for x0,y0,x1,y1,bx,by in [(122,0,1011,625,682,309),(122,625,1011,1210,403,902)]:
            section=np.asarray(im.crop((x0,y0,x1,y1)),dtype=np.float32)
            color=np.array(BA_BLUE)*1.32
            blue=np.clip((217-section[:,:,0])/217,0,1)
            delta=np.abs(section[:,:,2]-section[:,:,0])>28
            q=delta&(section[:,:,2]>section[:,:,0])
            section[q]=(section[q]*(1-blue[q,None])+color*blue[q,None])
            im.paste(Image.fromarray(section.clip(0,255).astype('uint8')),(x0,y0))
            logo=rr.crop((bx,by,bx+40,by+66)).convert('RGB')
            d.rounded_rectangle((bx-2,by-2,bx+41,by+67),radius=6,fill=WHITE)
            im.paste(logo,(bx,by))
    # Fin and both outside and inside winglet faces. The rudder and fin are
    # separate meshes but sample a common plane. Keep the wing serial island clear.
    fin=flag()
    d.rectangle((0,3174,2350,4095),fill=(187,194,203))
    for port,x in [(True,1202),(False,30)]:
        stamp=fin if port else fin.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        im.paste(stamp,(x,3190))
        t=stencil('WBA',(75,20))
        im.paste(t,((2158 if port else 145),3217),t)
    d.rectangle((861,3355,1468,3556),fill=(191,198,206))
    t=stencil('G-XWBA',(468,105))
    im.paste(t,(928,3412),t)
    # Adapt the flag to the swept A350 tip, using individual strips from the
    # donor to match the local leading and trailing edges at every height.
    for y0,y1,mirrored in [(1216,1462,False),(1584,1812,True),(1820,2064,True),(2152,2386,False)]:
        clip=np.array(im.crop((120,y0,869,y1)))
        ok=np.ptp(clip,axis=2)>70
        src=np.asarray(fin)
        for r in range(len(clip)):
            hit=np.flatnonzero(ok[r])
            if len(hit)<4:continue
            t=r/len(clip)
            xr=np.arange(max(0,hit[0]-2),min(hit[-1]+3,clip.shape[1]))
            frac=(xr-hit[0])/(hit[-1]-hit[0])
            if mirrored:frac=1-frac
            left=816-730*t
            right=1144-344*t
            xx=(left+(right-left)*frac).clip(0,fin.width-1).astype(int)
            clip[r,xr]=src[int(36+t*806),xx]
        im.paste(Image.fromarray(clip),(120,y0))
    return im

if __name__ == '__main__':
    im=paint()
    dest=L/output
    im.save(dest,compress_level=8)
    im.resize((1440,1440),Image.Resampling.LANCZOS).save(OUT/'overview.png')
    upstream=[metadata[f] for f in [base,art,badges]]
    derivative=dict(file=output, sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                    size=list(im.size), bytes=dest.stat().st_size, url=metadata[base]['url'],
                    derivedFrom=upstream,recipe='scripts/expansion/paint_a35kbaw.py',license='GPL-2.0-only')
    row=dict(id="a35k-xwb-BAW",code="BAW",title="英国航空",english="British Airways (G-XWBA reference)",
             region="欧洲",aircraft="a35k",model="a35k-xwb",texture=output,textures=[WING,output],
             engineTexture=None,resolution=4096,textureSize=list(im.size),special=False,
             note="Trent XWB-97 · 参考 G-XWBA 双侧照片绘制，标志与接缝为近似适配",
             sources=[metadata[WING],derivative],credit="sriemmanuel787 / Naviat, IskenderWang and 787 contributors, Sbyx and A350XWB contributors. Winglight A350-1000 adaptation.")
    (OUT/'rows.json').write_text(json.dumps([row],ensure_ascii=False,indent=2)+'\n')
    print(dest,derivative['sha256'])
