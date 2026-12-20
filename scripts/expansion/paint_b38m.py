"""737 MAX 8 exterior paint, doors, cabin mask and overlay UV in calibrated metres.

Regenerate with .venv/bin/python scripts/expansion/paint_b38m.py. The mesh converter
imports assign_uv. The registration-specific decal work and source credits are
documented in ThirdParty/Expansion/paint_b38m/NOTES.md.
"""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

if __package__:
    from .paint_b38_wings import assign_wing_uv, paint_wings
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from paint_b38_wings import assign_wing_uv, paint_wings

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "Sources/Winglight/Resources"
LIV = RES / "Liveries"
SRC = ROOT / "ThirdParty/Expansion/paint_b38m"
WORK = ROOT / ".build/expansion/paint_b38m"
N = 4096
BODY_LEFT_X, BODY_M, BODY_Y, DY = 75, 100, 252, 532
FIN_X, FIN_Y, FIN_M = 80, 1155, 202
COWL_X, COWL_Y, COWL_M = 2490, 1200, 175
TIP_X, TIP_Y, TIP_M = 3260, 1200, 210
LENGTH = 39.47
TAGS = {
    "CSN": ("中国南方航空", "China Southern Airlines", "中国", "B-205P"),
    "CXA": ("厦门航空", "XiamenAir", "中国", "B-20DX"),
    "UAL": ("美国联合航空", "United Airlines", "美洲", "N27251"),
}
SOURCES = {
    "CSN": (LIV / "extra-af350f85175fd4.png", "https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/A350/CSN.png",
            "2395d5a5d53eb8c4df8635d5010cd4c9d403547c08ff6d6588e82d98ecfadedf"),
    "CXA": (LIV / "geofs-xiamen.webp", "https://raw.githubusercontent.com/kolos26/GEOFS-LiverySelector/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b787-9/xiamen.webp",
            "e272c6b771d40f3e6072d3fa6cd8964ad464513672413ad6ae924fd842e365fb"),
    "UAL": (SRC / "UAL-2019.png", "https://raw.githubusercontent.com/naviat-dev/737-family/d9e099249d29d3e5e67a3290bb7b817c7fc8de3d/Models/Liveries-9/UAL-2019.png",
            "7d3f29c75ed5984d220de0dbf437bd9e3e8b310ee77d3dceb0b83a8edcf248d0"),
}


def assign_uv(data, audit):
    """Set only UV and paint slots. Both sides of centerline triangles stay in one island."""
    start = 0
    for obj in audit:
        end = start + obj["triangles"] * 3
        v = data[start:end]
        start = end
        n = obj["name"].lower()
        if not len(v):
            continue
        p = int(v[0, 15])
        station = v[:, 2] + LENGTH / 2
        y = v[:, 1]
        if p == 1:
            starboard = np.repeat(v[:, 0].reshape(-1,3).mean(1) > 0, 3)
            u = BODY_LEFT_X + station * BODY_M
            t = BODY_Y + DY * starboard - y * BODY_M
        elif p == 3:
            u = FIN_X + (station-28.5) * FIN_M
            t = FIN_Y + (9.05-y) * FIN_M
        elif "cowling" in n and p == 4:
            u = COWL_X + (station-13.35) * COWL_M
            t = COWL_Y + (-.4-y) * COWL_M
        elif n.startswith("winglet.at-"):
            u = TIP_X + (station-22.9) * TIP_M
            t = TIP_Y + (2.75-y) * TIP_M
        else:
            continue
        assert u.min() >= 8 and u.max() < N-8 and t.min() >= 8 and t.max() < 2816-8, n
        v[:, 12] = u / N
        v[:, 13] = t / N
        v[:, 14] = 10
    assert start == len(data)
    assign_wing_uv(data, audit)
    return data

WHITE = (248,249,251)
INK = (29,37,50)
CSN = (0,143,200)
CXA = (14,124,196)
UAL = (0,55,163)
WINDOW_H = .465
CHINESE = {
    "CSN":[(1822,1903),(1962,2042),(2101,2191),(2248,2337),(2396,2486),(2542,2628)],
    "CXA":[(465,493),(501,530),(540,569),(576,605)]
}
# Nose datum to the first and last visible side openings and two overwing exits.
# Derived by digitising the spacing in a port view; specific window blanks can vary.
WINDOWS = tuple((x-28)/30.85 for x in (
    230,245,261,277,293,308,325,343,359,377,396,411,428,462,495,510,
    526,542,570,590,607,622,640,656,671,688,706,722,738,755,770,786,
    802,821,836,853,870,885,901,918,934,949))
EXITS = [WINDOWS[17],WINDOWS[18]]
RESAMPLE = Image.Resampling.LANCZOS


def rgb(text):
    return tuple(bytes.fromhex(text))


def pt(s,y,r=0):
    return round(BODY_LEFT_X+s*BODY_M), round(BODY_Y+r*DY-y*BODY_M)


def box(x0,y0,x1,y1,r=0):
    return pt(x0,y0,r) + pt(x1,y1,r)


def wordmark(label, color=INK, italic=False):
    family = 'Arial Bold Italic.ttf' if italic else 'Arial Bold.ttf'
    fonts = [Path('/System/Library/Fonts/Supplemental')/family,
             Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')]
    font = ImageFont.truetype(next(str(q) for q in fonts if q.exists()), 145)
    x,y,x1,y1 = font.getbbox(label)
    tile = Image.new('RGBA',(x1-x+6,y1-y+6))
    ImageDraw.Draw(tile).text((3-x,3-y),label,font=font,fill=color)
    return tile


def decal(im, art, s0, s1, y, height, r=0, mirror=True):
    """Source letters read normally. Right-hand side is sampled from the sheet in reverse."""
    if r and mirror:
        art = ImageOps.mirror(art)
    art = art.resize((round(BODY_M*(s1-s0)), round(BODY_M*height)),RESAMPLE)
    im.paste(art, pt(s0,y+height/2,r), art if art.mode=='RGBA' else None)


def dark_ink(src, crop, color=INK):
    # Remove panel seams/white paint and retain only the high contrast logotype.
    pixels = np.asarray(src.crop(crop)).astype('f')[:,:,0]
    opacity = np.clip((235-pixels)/(227 if color==INK else 211),0.,1.)
    out = Image.new('RGB',(pixels.shape[1],pixels.shape[0]),color)
    out.putalpha(Image.fromarray(np.round(opacity*255).astype('uint8')))
    return out


def flower(src, size):
    cap = src.crop((1708,3495,2086,3879)).convert('RGB')
    a = np.asarray(cap).astype('f')
    # Use red in the emblem and its original white halo, eliminating the donor fin.
    rgba = np.zeros(a.shape[:2]+(4,),dtype=np.uint8)
    rgba[:,:,:3] = np.where((a[:,:,1] > 117)[:,:,None], 255, [232,18,43])
    rgba[:,:,3] = np.where((a[:,:,0]>a[:,:,1]*1.25)|(a[:,:,0]>195),255,0)
    return Image.fromarray(rgba).resize(size,RESAMPLE)


def bird(color, wh):
    """Vectorised gull from the MIT XiamenAir atlas. Rebuild the long thin leading edge."""
    target = Image.new('RGBA',(1600,540))
    draw = ImageDraw.Draw(target)
    def curve(points):
        a,b,c,d = np.asarray(points,'f')
        t = np.linspace(0,1,40)[:,None]
        return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
    points = [curve(q) for q in [
        [(5,27),(63,11),(123,40),(150,36)],
        [(150,36),(185,31),(202,24),(253,41)],
        [(253,41),(472,109),(780,496),(955,85)],
        [(955,85),(968,54),(976,20),(1006,20)],
        [(1006,20),(1210,20),(1340,20),(1593,7)],
        [(1593,7),(1128,221),(946,552),(1592,375)],
        [(1592,375),(1040,853),(521,116),(5,27)]]]
    draw.polygon([tuple(q) for q in np.concatenate(points)],fill=color)
    return target.resize(wh,RESAMPLE)


def united_title():
    # Reconstruct the letters across the new windows (the donor has painted glazing).
    art = Image.new('RGBA',(1900,242))
    d=ImageDraw.Draw(art)
    c=rgb('003299')
    d.rounded_rectangle((0,-100,263,238),89,c)
    d.rounded_rectangle((68,-110,195,182),52,(0,0,0,0))
    d.polygon([(383,0),(441,0),(583,140),(583,0),(646,0),(646,234),(590,234),
               (447,95),(447,234),(383,234)],c)
    d.rectangle((776,0,846,234),c)
    d.rectangle((948,0,1195,55),c)
    d.rectangle((1036,40,1105,234),c)
    d.polygon([(1308,0),(1514,0),(1515,53),(1371,53),(1371,91),(1490,91),
               (1490,142),(1371,142),(1371,180),(1521,180),(1521,234),(1308,234)],c)
    d.rounded_rectangle((1632,0,1899,234),112,c)
    d.rectangle((1632,0,1764,234),c)
    d.rounded_rectangle((1699,56,1825,178),60,(0,0,0,0))
    d.rectangle((1699,56,1761,178),(0,0,0,0))
    return art


def stripe(d, r, points, fill):
    d.polygon([pt(x,y,r) for x,y in points],fill)


def paint_belly(d, code, r):
    s = np.linspace(-.5,39.75,1200)
    def band(lo, hi, color, end=41., taper=0):
        # Taper gives the stepped diagonal ends of the China Southern stripes.
        x = s[s<end]
        upper = np.broadcast_to(hi,s.shape)[:len(x)]
        lower = np.broadcast_to(lo,s.shape)[:len(x)]
        stripe(d,r,list(zip(x,upper))+list(zip(x[::-1]-taper,lower[::-1])),color)
    if code=='CSN':
        lower = np.maximum(0,1-s/7.9)**3
        upper = np.maximum(0,1-s/4.5)**3
        def h(v):
            return v-upper*.21-lower*(.35-v)*.38
        band(h(-.61),h(-.455),CSN,27.34,.15)
        band(h(-.465),h(-.42),rgb('e1a945'),27.49,.04)
        band(h(-.43),h(-.025),rgb('002450'),28.87,.37)
        band(h(-.028),h(.015),rgb('e2ab47'),29.73,.035)
        band(h(.009),h(.178),CSN,29.94,.16)
    elif code=='CXA':
        # Three swooping bands, each peaking at a different station.
        top = -.836+.2*np.exp(-(s/2.3)**2)+.79*np.exp(-((s-21.4)/11.3)**2)
        bottom = -2.33+1.936*np.maximum(0,(s-24.0)/9.4)**1.9
        cyan = -1.216-.129*np.cos((s-4)*.193)+.26*np.sin((s-8)*.165)
        cyan = np.minimum(top-.02,cyan)
        mid = -1.71+.358*np.sin((s-8)*.27)+.132*np.sin((s-8)*.12)
        band(-2.37,top,rgb('81cce3'),16.6)
        band(-2.37,cyan,rgb('effaff'),16.6)
        blue_top = np.where(s<16.6,np.minimum(cyan-.055,top),top)
        # Merge the tip of the cyan band without a visible discontinuity.
        f = np.clip((s-11)/5.6,0,1)
        blue_top = (1-f)*blue_top+f*top
        blue_top -= np.maximum(0,(s-29)/4.4)**2*.34
        bottom = np.minimum(bottom,blue_top)
        band(bottom,blue_top,CXA,33.6)
        seam = np.minimum(mid+.22*np.exp(-((s-14.9)/5.6)**2),blue_top-.13)
        band(-2.37,seam+.012,WHITE,28.66)
        band(-2.37,seam-.065,rgb('02366d'),28.66)
    else:
        h = -.75+.304*np.sin((s-4.0)*.179)+.0115*np.maximum(s-25,0)**2-.014*np.maximum(5.-s,0)**2
        band(-2.35,h-.135,rgb('c3c6ca'))
        band(h-.095,h,rgb('082852'))


def fuselage(im, mask, code, src, right):
    d = ImageDraw.Draw(im)
    em = ImageDraw.Draw(mask)
    r = int(right)
    reg = TAGS[code][3]
    paint_belly(d,code,r)
    if code=='CSN':
        for i,(a,b) in enumerate(CHINESE[code]):
            glyph=dark_ink(src,(a-2,1378,b+2,1460))
            decal(im,glyph,5.91+i*.94,6.48+i*.94,1.105,.5,r)
        decal(im,dark_ink(src,(2888,1393,3658,1460)),12.08,16.85,1.1,.36,r)
        decal(im,wordmark('BOEING 737-8',WHITE,True),25.74,27.41,-.231,.127,r)
    elif code=='CXA':
        decal(im,bird(CXA,(380,150)),6.14,8.06,1.201,.637,r,False)
        for i,(a,b) in enumerate(CHINESE[code]):
            glyph=dark_ink(src,(a-1,298,b+1,330),rgb('022e5e'))
            decal(im,glyph,8.24+i*.756,8.89+i*.756,1.198,.559,r)
        decal(im,dark_ink(src,(651,298,876,330),rgb('022e5e')),11.415,16.245,1.197,.598,r)
        decal(im,dark_ink(src,(153,331,190,369),rgb('273f62')),3.645,4.15,.74,.52,r)
        decal(im,wordmark('737-8',INK,True),3.56,4.215,-.383,.127,r)
    else:
        decal(im,united_title(),6.249,16.222,.813,1.281,r)
        decal(im,src.crop((878,1621,987,1753)).convert('RGB'),3.58,4.143,.712,.677,r)
        decal(im,wordmark('Connecting people. Uniting the world.',UAL),2.61,4.12,-.272,.074,r)
        flag = Image.new('RGB',(130,72),'white')
        g=ImageDraw.Draw(flag)
        for k in range(7):
            g.rectangle((0,k*11,129,k*11+5),rgb('bb273e'))
        g.rectangle((0,0,53,38),rgb('1b3c76'))
        for j in range(5):
            for i in range(6):
                g.rectangle((4+i*8,3+j*7,6+i*8,5+j*7),'white')
        decal(im,flag,30.08,30.62,.985,.274,r,False)
    decal(im,wordmark(reg,INK),28.38,29.95,1.02,.258,r)

    for s in (4.61 if r else 4.97,31.899):
        d.rounded_rectangle(box(s-.398,1.406,s+.398,-.432,r),10,outline=rgb('727c84'),width=2)
        d.rounded_rectangle(box(s-.36,1.369,s+.36,-.395,r),8,outline=rgb('c2c5c9'),width=1)
        d.rounded_rectangle(box(s-.378,.191,s+.378,-.357,r),8,outline=rgb('e8eced'),width=1)
        d.ellipse(box(s-.062,.956,s+.062,.835,r),fill=INK,outline=rgb('91949a'))
        d.rounded_rectangle(box(s-.173,.553,s+.173,.494,r),1,fill=rgb('636972'))
        d.line((pt(s-.19,.607,r),pt(s-.19,.742,r),pt(s-.07,.742,r)),fill=rgb('bb3541'),width=1)
        d.line((pt(s-.346,-.427,r),pt(s+.346,-.427,r)),fill=INK,width=4)
        for step in [0,.054,.105]:
            d.line((pt(s-.071,.313-step,r),pt(s+.071,.313-step,r)),rgb('787d83'),width=1)
    if r:
        for s,w in [(8.56,1.21),(28.016,1.1)]:
            d.rounded_rectangle(box(s-w*.5,-.76,s+w*.5,-1.761,r),8,outline=rgb('8b939d'),width=2)
            d.rounded_rectangle(box(s-.109,-.849,s+.109,-.932,r),2,outline=rgb('818a90'),width=1)
    for s in EXITS:
        d.rounded_rectangle(box(s-.318,.865,s+.318,-.17,r),11,outline=rgb('e7ecef'),width=5)
        d.rounded_rectangle(box(s-.302,.836,s+.302,-.14,r),10,outline=rgb('8b9195'),width=1)
        d.line((pt(s-.061,.722,r),pt(s+.061,.722,r)),rgb('97333a'),width=2)
    # All three repaints use the same normalized cabin UV. The emitting mask is
    # inset from the painted rubber seals, so no alignment depends on hue.
    for k,s in enumerate(WINDOWS):
        h=WINDOW_H
        d.rounded_rectangle(box(s-.147,h+.194,s+.147,h-.194,r),9,fill=rgb('c4c9ce'))
        d.rounded_rectangle(box(s-.122,h+.167,s+.122,h-.167,r),8,fill=rgb('3a414b'))
        d.rounded_rectangle(box(s-.098,h+.142,s+.098,h-.142,r),6,fill=rgb('202d3f'))
        d.line((pt(s-.074,h+.105,r),pt(s+.074,h+.105,r)),rgb('495864'),width=2)
        em.rounded_rectangle(box(s-.099,h+.139,s+.099,h-.139,r),6,fill=255)

    # Radome seam and pitot/static details.
    d.line([pt(.919-.161*h,h,r) for h in np.linspace(-1.46,.333,32)],rgb('89929d'),width=1)
    for s,y in ((1.413,-.35),(1.45,-.72),(6.66,-.05),(7.45,-.658)):
        d.ellipse(box(s-.035,y+.035,s+.035,y-.035,r),fill=rgb('6b747e'),outline=rgb('e2e5e8'))


def fin(im, src, code):
    d = ImageDraw.Draw(im)
    color = {"CSN":CSN,"CXA":CXA,"UAL":UAL}[code]
    d.rectangle((0,1080,2380,2775),color)
    def fp(s,y):
        return round(FIN_X+(s-28.5)*FIN_M),round(FIN_Y+(9.05-y)*FIN_M)

    if code == 'CSN':
        art = flower(src,(round(2.834*FIN_M),round(2.726*FIN_M)))
        im.paste(art,fp(34.765,6.153),art)
    elif code == 'CXA':
        art = bird(WHITE,(round(2.95*FIN_M),round(1.23*FIN_M)))
        im.paste(art,fp(34.745,5.06),art)
    else:
        # Fit the donor 737-9 fin artwork to the actual chord of the MAX 8 fin.
        # The dorsal fillet is much longer than the forward edge of the main fin.
        t=np.asarray(src.crop((6850,2870,8170,4100)).convert('RGB'))
        q=np.asarray(im.crop((0,1080,2380,2776))).copy()
        xv=np.arange(q.shape[1])
        stations=28.5+(xv-FIN_X)/FIN_M
        for k in range(len(q)):
            y=9.05-(k+1080-FIN_Y)/FIN_M
            yy=round(np.clip(138+(9.01-y)*137.15,137,1110))
            row=t[yy]
            actual=np.nonzero((row[:,0]<185)&(row[:,2]>105))[0]
            if len(actual)<5:
                continue
            lo,hi=actual[0]+1,actual[-1]-1
            a=32.4+(y-3.1)*.899
            b=37.515+(y-1.905)*.254
            sx=np.clip((stations-a)/(b-a),0,1)
            u=np.round(lo+(hi-lo)*sx).astype(int)
            q[k]=row[u]
            if y<3.75:
                q[k,stations<a]=rgb('003299')
        im.paste(Image.fromarray(q),(0,1080))
    edge=[(28.73,1.995),(31.32,2.69),(32.1,2.938),(32.414,3.1),
          (32.69,3.306),(32.916,3.5),(33.33,3.915),(37.760,9.036)]
    d.line([fp(s+.034,y) for s,y in edge],fill=rgb('c2c7ca'),width=11)
    # Fin access panel and rudder hinge follow the ACS form in the reference.
    d.line([fp(s,y) for s,y in ((35.769,1.75),(38.416,8.725),(39.304,8.725))],
           fill=tuple(round(a*.86) for a in color),width=2)
    d.line([fp(s,y) for s,y in ((38.79,8.43),(38.38,8.55),(38.44,8.764),(39.21,8.764))],
           fill=tuple(round(a*.60) for a in color),width=4)


def parts(im, src, code):
    d=ImageDraw.Draw(im)
    def engine(s,y):
        return round(COWL_X+(s-13.35)*COWL_M),round(COWL_Y+(-.4-y)*COWL_M)
    def tip(s,y):
        return round(TIP_X+(s-22.9)*TIP_M),round(TIP_Y+(2.75-y)*TIP_M)
    wing_color={"CSN":CSN, "CXA":WHITE, "UAL":UAL}[code]
    d.rectangle((3195,1100,4040,2070),wing_color)
    if code=='CSN':
        art=flower(src,(112,102))
        im.paste(art,tip(24.055,1.738),art)
    if code=='UAL':
        d.polygon([tip(s,y) for s,y in [(23.25,.435),(25.45,.435),(25.45,-.53),(23.25,-.53)]],
                  fill=rgb('1789d2'))
    coat=UAL if code=='UAL' else WHITE
    edge=rgb('003987') if code=='UAL' else rgb('c6cbd0')
    d.rectangle((2410,1100,3160,1860),coat)
    for s in [13.443,13.535,14.949,14.97,16.19]:
        d.line((engine(s,-.391),engine(s,-2.81)),fill=edge,width=2)
    for s in [13.55,14.923,16.155]:
        for y in np.arange(-.58,-2.66,-.092):
            d.point(engine(s,y),rgb('7c8c9c'))
    for s in [13.85,14.117]:
        d.rounded_rectangle(engine(s-.055,-1.58)+engine(s+.055,-1.624),2,
                            fill=rgb('687176'),outline=WHITE,width=1)
    d.line((engine(14,-1.65),engine(14,-2.619)),fill=rgb('ce3e37'),width=2)
    d.ellipse(engine(14.094,-1.48)+engine(14.185,-1.57),outline=rgb('ce3e37'),width=2)
    d.ellipse(engine(15.616,-1.52)+engine(15.753,-1.641),outline=edge,width=3)
    d.line((engine(13.492,-2.122),engine(14.93,-2.122)),fill=edge,width=1)
    for x in [13.603,13.661,14.741,14.797]:
        d.line((engine(x,-1.785),engine(x,-1.998)),fill=rgb('616972'),width=2)
        d.line((engine(x,-2.02),engine(x,-2.075)),fill=rgb('616972'),width=3)


def main():
    WORK.mkdir(exist_ok=True,parents=True)
    mask=Image.new('L',(N,N))
    rows=[]
    for code,(title,english,region,registration) in TAGS.items():
        png=LIV/('ex-b38m-'+code+'.png')
        donor,source_url,digest=SOURCES[code]
        if hashlib.sha256(donor.read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Unexpected donor image {donor}')
        im=Image.new('RGB',(N,N),WHITE)
        with Image.open(donor) as src:
            for right in [False,True]:
                fuselage(im,mask,code,src,right)
            fin(im,src,code)
            parts(im,src,code)
            src_size=list(src.size)
        paint_wings(im,code)
        im.save(png)
        original=dict(file=donor.name,url=source_url,sha256=digest,size=src_size,
                      bytes=donor.stat().st_size)
        src_entry=dict(file=png.name,url=source_url,sha256=hashlib.sha256(png.read_bytes()).hexdigest(),
                       size=[N,N],bytes=png.stat().st_size,inputs=[original],
                       recipe='scripts/expansion/paint_b38m.py')
        credits={'CSN':'sriemmanuel787 / FG-Liveries', 'CXA':'B-20AJ / TCA Design, GeoFS LiverySelector',
                 'UAL':'naviat-dev / 737-family'}
        rows.append(dict(id='b38m-leap-'+code,code=code,title=title,region=region,
                         english=f'{english} ({registration})',aircraft='b38m',model='b38m-leap',
                         textures=[png.name],texture=png.name,engineTexture=None,
                         resolution=N,textureSize=[N,N],special=False,sources=[src_entry],
                         note=f'LEAP-1B · 参照 {registration} 重绘，标识与窗位近似适配',
                         credit=credits[code]+'. Winglight 737-8 repaint. See ThirdParty/Expansion/paint_b38m/NOTES.md.'))
        print(code,png.name,png.stat().st_size)
    mask.resize((2048,2048),RESAMPLE).convert('RGBA').save(RES/'Models/b38m-leap-windows.png')
    (WORK/'rows.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    main()
