"""Classic Korean Air A350-900 HL8598, first service appearance, 2025.
Repaint on Winglight's native A359 UV atlas. See ThirdParty/Expansion/paint_a359kal/NOTES.md.
"""
from pathlib import Path
import json
import hashlib
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
LIV = ROOT / 'Sources/Winglight/Resources/Liveries'
OUT = ROOT / '.build/expansion/paint_a359kal'
CAT = {r['id']: r for r in json.loads((LIV / 'catalog.json').read_text())}
TEMPLATE = CAT['a359-xwb-JAL-extra']
ALLIANCE = CAT['a359-xwb-AFR-extra']
TITLES = CAT['boeing-KAL']
SKY = (129, 211, 246)
BELLY = (249, 250, 252)
BAND = (185, 190, 195)
NAVY = (13, 48, 142)
RED = (220, 7, 28)
SILVER = (201, 205, 215)
RESAMPLE = Image.Resampling.LANCZOS


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(row):
    path = LIV / row['texture']
    record = row['source'] if 'source' in row else next(s for s in row['sources'] if s['file'] == path.name)
    assert sha(path) == record['sha256']
    return Image.open(path).convert('RGB')


def logo(size, border=.038):
    """Construct the three-colour Taeguk geometry at subpixel resolution."""
    dim = size * 6
    sim = Image.new('RGBA',(dim,dim))
    d = ImageDraw.Draw(sim)
    d.ellipse((0,0,dim-1,dim-1),fill=SILVER)
    edge = round(border*dim*.5)
    d.ellipse((edge,edge,dim-1-edge,dim-1-edge),fill='white')
    # Smooth cubics measured from the bundled GPLv2 KAL tail emblem.
    theta=np.linspace(math.pi+.31,2*math.pi+.48,200)
    path=np.stack((np.cos(theta),np.sin(theta)),axis=1).tolist()
    def cubic(p1,p2,p3):
        p0=np.array(path[-1])
        t=np.linspace(0,1,48)[:,None]
        path.extend(((1-t)**3*p0 + 3*t*(1-t)**2*np.array(p1) +
                     3*t*t*(1-t)*np.array(p2) + t**3*np.array(p3)).tolist())
    cubic((1.01,.06),(.85,-.59),(.275,-.61))
    cubic((.086,-.62),(-.045,-.542),(-.048,-.29))
    cubic((-.048,.066),(-.247,.277),(-.508,.277))
    cubic((-.79,.277),(-.99,.02),path[0])
    for side,colour in ((1,RED),(-1,(7,45,150))):
        d.polygon([(round(dim*.5 + side*x*(dim*.5-edge-1)),
                    round(dim*.5 + side*y*(dim*.5-edge-1))) for x,y in path], fill=colour)
    return sim.resize((size,size), RESAMPLE)


def draw_flag():
    """Taegeukgi, 3:2, with all four corner trigrams."""
    flag = Image.new('RGB', (600, 400), 'white')
    d = ImageDraw.Draw(flag)
    theta = math.atan2(2, 3)
    cs, sn = math.cos(theta), math.sin(theta)
    def point(x, y):
        return 300 + x * cs - y * sn, 200 + x * sn + y * cs
    d.pieslice((200, 100, 400, 300), math.degrees(theta), math.degrees(theta) + 180, fill=(0, 71, 160))
    d.pieslice((200, 100, 400, 300), math.degrees(theta) + 180, math.degrees(theta) + 360, fill=(205, 46, 58))
    for side, col in ((-1, (205, 46, 58)), (1, (0, 71, 160))):
        x, y = point(50 * side, 0)
        d.ellipse((x - 50, y - 50, x + 50, y + 50), fill=col)
    for sx, sy, pattern in ((-1, -1, '111'), (1, 1, '000'), (1, -1, '010'), (-1, 1, '101')):
        ux, uy = sx * cs, sy * sn
        def loc(dist, across):
            return 300 + ux * dist - uy * across, 200 + uy * dist + ux * across
        for i, solid in enumerate(pattern):
            dist = 150 + i * 25
            for lo, hi in ([(-50, 50)] if solid == '1' else [(-50, -4), (4, 50)]):
                d.polygon([loc(dist, lo), loc(dist + 16.7, lo), loc(dist + 16.7, hi), loc(dist, hi)], fill='#101010')
    return flag.resize((48, 32), RESAMPLE)


def letters(txt, wh, korean=False):
    if korean:
        path = Path('/System/Library/Fonts/AppleSDGothicNeo.ttc')
    else:
        path = Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
    if korean and not path.is_file():
        # Portable fallback from the same GPLv2 737 title source.
        sample = load(TITLES).crop((1505, 135, 1585, 149)).convert('L')
        return sample.point(lambda p: max(0, min(255, (214-p)*1.28))).resize(wh, RESAMPLE)
    font = ImageFont.truetype(str(path) if path.is_file() else 'DejaVuSans-Bold.ttf', 150)
    a = Image.new('L', (1200, 260), 0)
    ImageDraw.Draw(a).text((10, 0), txt, font=font, fill=255)
    return a.crop(a.getbbox()).resize(wh, RESAMPLE)


def titles(source):
    # The original 737 title spans 377 pixels. Extract the lettering as coverage
    # only, eliminating the donor's panel seams and rebuilding the O separately.
    q = np.asarray(source.crop((1203, 36, 1586, 71))).astype('f4')
    alpha = np.clip((194 - q[:, :, 1]) / 188, 0, 1)
    alpha[:, 51:90] = 0
    mask = Image.fromarray(np.round(alpha * 255).astype('uint8')).resize((838, 87), Image.Resampling.BICUBIC)
    mask = mask.point(lambda p: max(0,min(255,(p-83)*2.85)))
    mark = Image.new('RGBA', mask.size, NAVY)
    mark.putalpha(mask)
    mark.alpha_composite(logo(84, .028), (112, 1))
    return mark


def center(im, patch, x, y):
    pos = (round(x - patch.width/2), round(y - patch.height/2))
    if patch.mode == 'RGBA':
        im.paste(patch, pos, patch)
    else:
        im.paste(patch, pos)


def paint():
    ref = load(TEMPLATE)
    af = load(ALLIANCE)
    ke = load(TITLES)
    im = ref.copy()
    # Four forward/aft fuselage islands. For the A359 shell and the separate
    # passenger doors UV v is a side projection, V = datum - 88 * height in m.
    # Clean donor branding before tinting the original structural stencils.
    d = ImageDraw.Draw(im)
    for rect in [(1342,128,3225,242), (1857,1310,3830,1448),
                 (1790,1446,1868,1500), (2792,1445,2865,1500),
                 (1828,747,2216,840), (2400,737,2610,862), (1960,938,2215,980),
                 (2985,2070,3218,2181), (2580,2070,2790,2181), (2980,2244,3250,2301),
                 (911,1842,1150,1962), (911,2145,1150,2264)]:
        d.rectangle(rect, fill='white')
    # Neutral passenger door from the same atlas replaces the section through
    # which the donor's lettering crossed. Keep latches and escape markings.
    clean_door = ref.crop((3400,177,3538,379))
    door_centres = [(3469,278),(2439,278),(2282,873),(3536,873),
                    (1722,1492),(2751,1492),(1666,2195),(2917,2195)]
    for x,y in door_centres:
        d.rectangle((x-67,y-100,x+67,y+100),fill='white')
        im.paste(clean_door,(x-69,y-101))
    # First-service photos show a white nose radome instead of a flat
    # continuation of the blue coat. Keep the port and starboard cuts aligned.
    for left,top,right,bottom,datum in [
        (1100,1,4096,628,332.45), (1096,632,4096,1230,928.5),
        (1100,1240,4096,1831,1547.6), (1200,1938,4096,2526,2250.7),
        (0,2535,2070,2810,2512.6), (0,2842,2070,3142,2823.3)]:
        box=(left,top,right,bottom)
        a=np.asarray(im.crop(box)).astype('f4')
        y=(datum-np.arange(top,bottom)[:,None,None])/88.
        topcoat=np.clip((y+.47)*88+.5,0,1)
        lower=np.clip((y+1.25)*88+.5,0,1)
        colour=(np.array(SKY)*topcoat+np.array(BAND)*(1-topcoat))*lower+np.array(BELLY)*(1-lower)
        if datum==332.45 or datum==1547.6:
            x=np.arange(left,right)[None,:,None]
            nose=((x-1184)/85.64 if datum==332.45 else (4005.66-x)/85.75)
            radome=np.clip((nose-32.56)*48,0,1)
            colour=(1-radome)*colour+np.array(BELLY)*radome
        a=a*colour/255
        im.paste(Image.fromarray(a.round().astype('uint8')),(left,top))
    # Door outline, a conspicuous light border on this livery.
    d = ImageDraw.Draw(im)
    for x,y in door_centres:
        d.rounded_rectangle((x-53,y-88,x+53,y+88),radius=15,outline='#f6fcff',width=4)
    # Aircraft-specific titles, written correctly on both independent sides.
    title = titles(ke)
    sky_logo = af.crop((3535,215,3619,301))
    sky_logo = sky_logo.convert('L').point(lambda p: 255-p)
    model_stamp = ref.crop((1975,950,2208,974)).convert('L').point(lambda p: 255-p).resize((190,17),RESAMPLE)
    hangul = letters('대 한 항 공',(157,24),True)
    for x,y,side in [(2954,332,1),(2237,1548,-1)]:
        center(im,title,x,y-125)
        im.paste(NAVY,(x+side*670-42,y-98,x+side*670+42,y-12),sky_logo)
        im.paste(NAVY,(x+side*670-78,y+132,x+side*670+79,y+156),hangul)
    for x,y in [(2494,829),(2706,2151)]:
        im.paste(NAVY,(x-95,y-9,x+95,y+8),model_stamp)
    # The native atlas shares each engine's inside/outside UV shells.
    # Centred on the fan cowls, 0.76 m wide on a 3.82 m outer diameter.
    for x,y in [(756,325),(369,919)]:
        center(im,logo(106),x,y)
    # Wingtip insignia. Underlying UV island coordinates measured from mesh.
    # The four islands almost touch at a corner but never touch the nacelles.
    for x0,y0,x1,y1,split,x,y in [(126,1210,867,1551,1435,594,1350),
                                 (180,1571,860,1892,1806,453,1714),
                                 (156,1804,884,2146,2040,430,1949),
                                 (142,2150,876,2468,2365,580,2286)]:
        if y0==1804:
            d.polygon([(156,1804),(387,1804),(884,2060),(884,2146),(156,2146)],fill='#bdc6cf')
            d.polygon([(156,1804),(387,1804),(860,2040),(156,2040)],fill=SKY)
        else:
            d.rectangle((x0,y0,x1,y1),fill='#bdc6cf')
            d.rectangle((x0,y0,x1,split),fill=SKY)
        center(im, logo(80),x,y)
    # The fin, registration and flag are not part of the aft fuselage island.
    d.rectangle((0,3164,2392,4008),fill=SKY)
    d.rectangle((866,3369,1466,3552), fill='#d1dbe7')  # Separate wing stencil
    reg = letters('HL8598',(118,25))
    for xx,yy,sgn,dx,dy in [(2737.52,4134.67,-1,80.82,82.53),(-390.5,4140.51,1,82.06,83.77)]:
        def pos(z,h):
            return int(xx+sgn*dx*z),int(yy-dy*h)
        center(im,logo(round(3.49*dy)),*pos(28.50,6.69))
        center(im,draw_flag(),*pos(30.99,10.63))
        x,y=pos(24.16,3.16)
        im.paste(NAVY,(x-59,y-12,x+59,y+13),reg)
    # Forward gear doors are retracted, with the last three registration digits.
    digits=letters('598',(148,60))
    im.paste(NAVY,(955,1879,1103,1939),digits)
    im.paste(NAVY,(955,2165,1103,2225),digits.transpose(Image.Transpose.ROTATE_180))
    return im


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    file = LIV / 'ex-a359-KAL.png'
    atlas = paint()
    assert atlas.size == (4096,4096)
    atlas.save(file,compress_level=8)
    wing = TEMPLATE['sources'][0]
    assert sha(LIV/wing['file']) == wing['sha256']
    sources = [wing,dict(file=file.name,sha256=sha(file),bytes=file.stat().st_size,
                         size=list(atlas.size),derivedFrom=[TEMPLATE['sources'][1]['url'],
                         ALLIANCE['sources'][1]['url'],TITLES['source']['url']],
                         recipe='scripts/expansion/paint_a359kal.py')]
    row = dict(id='a359-xwb-KAL',code='KAL',title='大韩航空',english='Korean Air (HL8598)',
               region='亚洲与中东',aircraft='a359',model='a359-xwb',texture=file.name,
               textures=[wing['file'],file.name],engineTexture=None,resolution=atlas.width,
               textureSize=list(atlas.size),special=False,fictional=False,
               note='Trent XWB · 2025 年首航蓝白涂装 · 参照 HL8598 重绘，标志及细节为近似适配',
               sources=sources,credit='Winglight adaptation of sriemmanuel787, YV3399 and FGMEMBERS artwork. GPL v2.')
    (OUT/'rows.json').write_text(json.dumps([row],ensure_ascii=False,indent=2)+'\n')
    print(row['id'],file.stat().st_size,sha(file))


if __name__=='__main__':
    main()
