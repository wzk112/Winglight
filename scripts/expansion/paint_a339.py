"""A330-941 Delta fuselage + three dedicated Trent 7000/wingtip and underside sets.

Run after paint_a339_chh.py and paint_a339_ceb.py. --delta-only prepares a
preview row independently. Artwork and photo credits in ThirdParty/Expansion.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / 'Sources/Winglight/Resources'
LIV = RES / 'Liveries'
TEMP = ROOT / '.build/expansion/paint_a339'
TEMP.mkdir(parents=True, exist_ok=True)
CAT = {r['id']:r for r in json.loads((LIV/'catalog.json').read_text())}
S = 4
LANCZOS = Image.Resampling.LANCZOS
BLUE = (0, 51, 102)
RED = (231, 5, 35)
YELLOW = (255, 203, 8)
WHITE = (251, 251, 251)
SPEC = {
    'DAL':('达美航空', 'Delta Air Lines', '美洲', 'a333-pw-DAL', 'N401DZ', BLUE, BLUE, BLUE),
    'CHH':('海南航空', 'Hainan Airlines', '中国', 'a332-rr-CHH', 'B-32MU', WHITE, RED, (250,249,247)),
    'CEB':('宿务太平洋航空', 'Cebu Pacific Air', '亚洲与中东', 'a333-rr-CEB', 'RP-C3908', WHITE, YELLOW, YELLOW)
}
# Short, self-contained condensed registration lettering. Strokes follow the
# measurements of the donor registration text (13 px and 7 px high).
GLYPHS = {
 '0': [[(2,0),(5,0),(7,2),(7,8),(5,10),(2,10),(0,8),(0,2),(2,0)]],
 '1': [[(1,2),(4,0),(4,10)],[(1,10),(7,10)]],
 '3': [[(0,0),(7,0),(7,1),(3,5),(5,5),(7,7),(7,8),(5,10),(1,10),(0,9)]],
 '4': [[(5.5,10),(5.5,0),(0,7),(7,7)]],
 'N': [[(0,10),(0,0),(7,10),(7,0)]],
 'D': [[(0,0),(4,0),(7,3),(7,7),(4,10),(0,10),(0,0)]],
 'Z': [[(0,0),(7,0),(0,10),(7,10)]],
}


def lettering(canvas, label, rect, foreground, background):
    x,y,w,h = rect
    scale = 8
    patch = Image.new('RGB',(scale*w,scale*h),background)
    draw = ImageDraw.Draw(patch)
    for k,glyph in enumerate(label):
        for chain in GLYPHS[glyph]:
            points = [((k*10+1+a)*w*scale/len(label)/10,(1+b)*h*scale/12) for a,b in chain]
            draw.line(points, foreground, max(5,int(scale*h*.125)), joint='curve')
    canvas.paste(patch.resize((w,h),LANCZOS), (x,y))


def delta():
    old = CAT['a333-pw-DAL']
    f = LIV/old['texture']
    assert checksum(f)==old['sources'][3]['sha256']
    atlas = Image.open(f).convert('RGB')
    assert atlas.size == (2048,1024)
    # New fleet and registration marks for the N401DZ reference, both sides.
    # Erase old paint before adding positive lettering, retaining the flag.
    draw = ImageDraw.Draw(atlas)
    for x,y in [(460,369),(1510,855)]:
        draw.rectangle((x-1,y-1,x+76,y+13),'white')
        lettering(atlas,'N401DZ',(x,y,73,12),BLUE,'white')
    for x,y in [(64,63),(1956,549)]:
        draw.rectangle((x-1,y-1,x+26,y+7), BLUE)
        lettering(atlas,'3401',(x,y,25,7),'white',BLUE)
    # Delete the old A333 SkyTeam stickers on the nose. On the reference
    # N401DZ photo there is no visible blue swirl beside 1R.
    for rect in [(1887,364,1910,387),(136,850,160,874)]:
        draw.rectangle(rect,fill='white')
    # Give the black unused texels a few pixels of padding at island edges.
    # Corrects the dark fringe at the dorsal seam and the rudder tip on mips.
    rgb = np.array(atlas)
    empty = rgb.max(axis=2)<12
    for _ in range(8):
        for axis,offset in [(0,1),(0,-1),(1,1),(1,-1)]:
            tofill=empty & ~np.roll(empty,offset,axis)
            if axis==0: tofill[0 if offset>0 else -1,:]=False
            else: tofill[:,0 if offset>0 else -1]=False
            rgb[tofill]=np.roll(rgb,offset,axis)[tofill]
            empty[tofill]=False
    Image.fromarray(rgb).save(LIV/'ex-a339-dal.png')


def engine(code):
    """Unroll one scoop of the cowling along the half-circumference.

    Four independently mirrored islands. Access panels and fasteners are
    approximate, deliberately lower contrast than the nacelle cutlines.
    """
    color = SPEC[code][5]
    patch = Image.new('RGB',(512*S,544*S), color)
    d=ImageDraw.Draw(patch, 'RGBA')
    def line(pts, c, width=.7):
        d.line([(round(x*S),round(y*S)) for x,y in pts],c,max(1,round(width*S)))
    def rect(x0,y0,x1,y1):
        return tuple(round(q*S) for q in (x0,y0,x1,y1))
    def access(x,y,w,h):
        d.rounded_rectangle(rect(x,y,x+w,y+h),4*S,outline=panel,width=S//2)
        for xo in range(3,w-2,4):
            for yy in [y+2,y+h-2]:
                d.ellipse(rect(x+xo-.38,yy-.38,x+xo+.38,yy+.38),fill=dot)
    high=(255,255,255,38 if code=='DAL' else 120)
    cut=(8,14,21,147 if code=='DAL' else 125)
    panel=(0,10,26,120 if code=='DAL' else 78)
    dot=(6,12,22,185 if code=='DAL' else 131)
    # Intake split, thrust-reverser sleeve and aft edge. Shadow by actual
    # geometry, no baked directional shading on the painted skin.
    for x in [31,148,291,470,489]:
        line([(x+1,0),(x+1,544)],high,.85)
        line([(x,0),(x,544)],cut if x in [148,291] else panel,.9)
    for x in [34,145,151,288,294,473]:
        for y in range(11,533,4):
            d.ellipse(rect(x-.27,y-.27,x+.27,y+.27),fill=dot)
    for y in [105,356]:
        line([(31,y),(148,y)],panel,.5)
    access(69,53,48,19)
    access(84,299,34,13)
    access(199,193,32,15)
    access(197,374,39,17)
    access(362,344,24,16)
    for y in [291,375]:
        for x in [125,161,265,302]:
            d.rounded_rectangle(rect(x,y,x+11,y+5),S,outline=panel,width=2)
            d.rectangle(rect(x+1.5,y+1.5,x+6,y+3.5),fill=dot)
    for x in [74,131,247,353]:
        y=448
        d.rounded_rectangle(rect(x,y,x+12,y+6),2*S,outline=panel,width=2)
        line([(x+1,y+3),(x+11,y+3)],dot,1)
    # Contrasting small service registration marks behind the lip.
    for y in (279,350):
        for k in range(4):
            line([(100,y+1.3*k),(107-k%2*1.2,y+1.3*k)],(31,41,52,160) if code!='DAL' else high,.45)
        line([(109,y+2),(113,y+2)],(187,20,23,188),1)
    return patch.resize((512,544), LANCZOS)


def tip(code):
    color=SPEC[code][6]
    tip=Image.new('RGB',(512*S,480*S),color)
    d=ImageDraw.Draw(tip,'RGBA')
    # Each face extends over a swept, variable-chord panel. Y runs from
    # outermost tip down to the inboard join. Smooth, unbroken leading edge.
    d.polygon([((512-i)*S,j*S) for i,j in [(0,0),(17,0),(31,320),(27,480),(0,480)]],(207,211,213,255))
    d.line([(481*S,320*S),(485*S,480*S)],(51,58,61,133),width=S)
    for y in (241,407):
        d.line([(31*S,y*S),(510*S,y*S)],(5,11,20,63),width=2)
    if code=='CHH':
        donor=Image.open(LIV/CAT['a332-rr-CHH']['texture']).convert('RGB')
        # Reuse the phoenix on the donor's right-facing wing fence, with
        # the surrounding old panel and old shadow removed.
        mark=np.array(donor.crop((668,70,925,229)),dtype=float)
        mask=np.clip((mark[:,:,1]-12)/172,0,1)
        mask[mark[:,:,0]<80]=0
        matte=Image.fromarray((mask*255).astype('uint8'))
        matte=matte.crop(matte.getbbox()).resize((370*S,157*S),LANCZOS)
        tip.paste((255,210,0),(80*S,183*S,450*S,340*S),matte)
    if code=='CEB':
        # Small swept bird on the yellow outboard panel, stylised from
        # the passenger-window view rather than sampling the photo.
        def bezier(points):
            t=np.linspace(0,1,100)
            factors=np.array([(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3]).T
            return [tuple(map(int,p)) for p in (factors@np.asarray(points))*S]
        for pts1,pts2,c in [
            ([(71,278),(188,194),(231,291),(439,296)],[(439,296),(250,328),(228,227),(71,278)],(255,255,255)),
            ([(86,289),(186,221),(270,313),(415,307)],[(415,307),(218,338),(208,245),(86,289)],(0,118,200)),
            ([(190,244),(263,268),(308,250),(378,205)],[(378,205),(286,292),(262,287),(190,244)],(0,156,155))]:
            d.polygon(bezier(pts1)+bezier(pts2),fill=c)
    return tip.resize((512,480),LANCZOS)


def nacelle_map(code):
    canvas=Image.new('RGB',(2048,1024))
    pod=engine(code)
    blade=tip(code)
    for i in range(4):
        # Port outboard and starboard inboard are nose-left, the other
        # two nose-right. Tip prototype is painted nose-right.
        canvas.paste(pod if i in (0,3) else ImageOps.mirror(pod),(512*i,0))
        canvas.paste(ImageOps.mirror(blade) if i in (0,3) else blade,(512*i,544))
    canvas.save(LIV/('ex-a339-'+code.lower()+'-nacelle.png'))


def underside(code):
    # This map is 48 m long by 6 m wide. Only |z|<15, |x|<1.47 is visible.
    canvas=Image.new('RGB',(2048,256),SPEC[code][7])
    if code=='DAL':
        src=Image.open(LIV/'ex-a339-dal.png').convert('RGB')
        colors=np.asarray(src.crop((1571,349,1803,387))).min(axis=2).astype(float)
        # Convert the side logotype into a single white-on-navy mark.
        mask=Image.fromarray((np.clip((241-colors)/218,0,1)*255).astype('uint8'))
        mask=mask.resize((695,100),LANCZOS)
        canvas.paste((255,255,255),(505,78,1200,178),mask)
    elif code=='CEB':
        f=TEMP.parent/'paint_a339_ceb'/'wordmark.png'
        word=Image.open(f).convert('RGBA').transpose(Image.Transpose.ROTATE_180)
        word=word.resize((913,107),LANCZOS)
        canvas.paste(word,(470,75),word)
    canvas.save(LIV/('ex-a339-'+code.lower()+'-belly.png'))


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def row(code):
    name,english,region,donor,registration,*_=SPEC[code]
    donor_meta=CAT[donor]
    main=f'ex-a339-{code.lower()}.png'
    textures=list(CAT['a333-rr-CEB']['textures'][:5])
    textures[3]=main
    textures+=['ex-a339-'+code.lower()+'-'+suffix+'.png' for suffix in ('nacelle','belly')]
    metadata=[]
    for item in textures:
        f=LIV/item
        with Image.open(f) as image:
            size=list(image.size)
            image.verify()
        if item.startswith('ex-'):
            info={'file':item,'sha256':checksum(f),'size':size,'bytes':f.stat().st_size,
                  'recipe':'scripts/expansion/paint_a339.py','license':'GPL-2.0-only'}
            if item==main:
                sub=code.lower()
                if code!='DAL':
                    info['recipe']='scripts/expansion/paint_a339_'+sub+'.py'
                info['donor']=next(j for j in donor_meta['sources'] if j['file']==donor_meta['texture'])
            elif code=='CHH' and 'nacelle' in item:
                info['donor']=next(j for j in donor_meta['sources'] if j['file']==donor_meta['texture'])
        else:
            info=next(j for j in CAT['a333-rr-CEB']['sources'] if j['file']==item)
            assert info['sha256']==checksum(f)
        metadata.append(info)
    size=metadata[3]['size']
    return {'id':'a339-rr-'+code,'code':code,'title':name,'english':english,'region':region,
            'aircraft':'a339','model':'a339-rr','texture':main,'textures':textures,
            'engineTexture':None,'textureSize':size,'resolution':size[0],
            'note':'Trent 7000 · 参考 '+registration+(' 交付涂装' if code=='CHH' else '')+'，标识与窗位近似',
            'special':False,'sources':metadata,'credit':'JMaverick16/Airbus_A330, GPL-2.0 · Winglight A330-900 adaptation'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delta-only',action='store_true')
    args=parser.parse_args()
    delta()
    codes=['DAL'] if args.delta_only else list(SPEC)
    rows=[]
    for code in codes:
        nacelle_map(code)
        underside(code)
        rows.append(row(code))
    path=TEMP/('delta-preview.json' if args.delta_only else 'rows.json')
    path.with_suffix('.partial').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    path.with_suffix('.partial').replace(path)
    print(path,[(r['id'],r['textureSize'])for r in rows])
