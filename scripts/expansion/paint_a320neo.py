"""A320neo JA212A and JA201P, using the native FlightGear airframe/engine UVs.

Run after a20n.py. The first two rows target two different engine assemblies.
Source attributions and the paintkit layer selection are in the adjacent NOTES.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'ThirdParty/Expansion/paint_a320neo'
OUT = ROOT / 'Sources/Winglight/Resources/Liveries'
WORK = ROOT / '.build/expansion/paint_a320neo'
MESH = OUT.parent / 'Models/a20n-leap.mesh'
BASE = 'https://raw.githubusercontent.com/legoboyvdlp/A320-family/fec1ecba767c8fffd145337b27012e89c01e3ade/Models/'
KIT = 'https://raw.githubusercontent.com/legoboyvdlp/A320-family-liveries/6673dc43d191163c1a4456b3bd7b00ace35f47f6/'
SOURCES = {
    'airbus-ANA.png': (KIT+'Liveries/PW-NEO/4k/ANA-fuselage.png', '4e1185f4bbb379c6acb52e7b29e02281beedefec5555fb9df35d559fb67bd433'),
    'ANA-engine.png': (KIT+'Liveries/PW-NEO/2k/ANA-engine.png', 'f579c9b4436e1a70f15917ada1ecc8b91c79d087f91563763ae1acfbc27a617e'),
    'Static-Elements.png': (BASE+'Fuselage/res/Static-Elements.png', '8685bfe5fd628f3ca3bc2b949b4f0e2d6ac8eff480c685ae84728e935ecaefc9'),
    'CFM-LEAP-white.png': (BASE+'Liveries/CFM-NEO/2k/CFM-LEAP-white.png', '25fbe58831d779f81f7deb738e28dbdb0e5feba7ecde9a2292d192cd962128a6'),
    'paintkit.png': (KIT+'PAINTKIT/A320-Family-Fuselage-Paintkit-v21b4K.zip', '87b4eacd4e4b40e90c796bb256727d724609c848c0838ea53dd39ee0866f82dd'),
}
PINK = (204, 31, 126)
VIOLET = (198, 92, 194)
WHITE = (243, 243, 243)
VIVID = (178, 20, 107)
STATIC = 'ex-a20n-Static-Elements.png'
ANA_ENGINE = 'ex-a20n-ANA-engine.png'
PEACH_ENGINE = 'ex-a20n-APJ-engine.png'
PEACH_SKIN = 'ex-a20n-APJ.png'


def validate():
    WORK.mkdir(exist_ok=True, parents=True)
    for fname, (_, sha) in SOURCES.items():
        src = (OUT if fname.startswith('airbus-') else ART)/fname
        assert hashlib.sha256(src.read_bytes()).hexdigest() == sha, src
    (OUT/STATIC).write_bytes((ART/'Static-Elements.png').read_bytes())
    (OUT/ANA_ENGINE).write_bytes((ART/'ANA-engine.png').read_bytes())


def paint_leap():
    # Cowl and reverser doors occupy distinct strips above and below the
    # pylon islands. No tint is applied to the inlet lip, fan or exhaust.
    ref = np.asarray(Image.open(ART/'CFM-LEAP-white.png').convert('RGB'))
    image = ref.copy()
    y, x = np.mgrid[0:2048, 0:2048] * (1000/2048)
    select = (x>=109) & (x<284) & ((y<375) | (y>625))
    m = np.fromfile(MESH,dtype='<f4').reshape(-1,3,16)
    mask = Image.new('L',(2048,2048))
    draw = ImageDraw.Draw(mask)
    for uv in m[m[:,0,15]==6,:,12:14]:
        draw.polygon((uv*2048).reshape(-1).tolist(),255)
    select &= np.asarray(mask.filter(ImageFilter.MaxFilter(7)))==0
    px = ref[select].astype(np.float32)
    image[select] = np.clip(px / 255 * PINK, 0, 255)
    Image.fromarray(image).save(OUT/PEACH_ENGINE)


def samples(triangles, size):
    """Rasterize the supplied UV triangles. Interpolate actual model positions,
    including the distinct dorsal, belly, door and rudder UV islands."""
    uv = triangles[:, :, 12:14].astype('f8') * size - .5
    corner = np.ceil(uv.min(1)).astype(int).clip(0, size)
    extent = np.floor(uv.max(1)).astype(int).clip(-1, size-1) - corner + 1
    count = np.prod(extent, axis=1)
    delta = uv[:, 1:] - uv[:, :1]
    det = np.linalg.det(delta)
    keep = np.flatnonzero((count > 0) & (np.abs(det) > 1e-6))
    partitions = np.cumsum(count[keep]) // 175000
    for f in np.split(keep, np.flatnonzero(np.diff(partitions))+1):
        if not len(f):
            continue
        idx = np.repeat(f, count[f])
        offsets = np.arange(len(idx)) - np.repeat(np.cumsum(count[f])-count[f], count[f])
        u = corner[idx,0] + offsets % extent[idx,0]
        v = corner[idx,1] + offsets // extent[idx,0]
        dx = u - uv[idx,0,0]
        dy = v - uv[idx,0,1]
        b = (dx*delta[idx,1,1]-dy*delta[idx,1,0])/det[idx]
        c = (dy*delta[idx,0,0]-dx*delta[idx,0,1])/det[idx]
        ink = (b>=-1e-6) & (c>=-1e-6) & (b+c<=1.000001)
        hit = idx[ink]
        pos = np.einsum('ni,nij->nj', np.stack([1-b[ink]-c[ink], b[ink], c[ink]],1),
                        triangles[hit,:,:3])
        yield u[ink],v[ink],pos,hit


def insignia(text):
    # Rasterized registration marks are included for non-macOS regeneration.
    if text == 'peach':
        return np.asarray(Image.open(ART/'peach.png').getchannel('A'))
    f = ART/('text-'+text+'.png')
    if not f.exists():
        font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 140)
        mask = Image.new('L',(1600,240))
        ImageDraw.Draw(mask).text((10,0),text,font=font,fill=255)
        mask.crop(mask.getbbox()).save(f)
    return np.asarray(Image.open(f))


def mark(rgb, image, u, v, color):
    h,w = image.shape
    x = np.rint(u*(w-1)).astype(int)
    y = np.rint(v*(h-1)).astype(int)
    valid = (x>=0)&(y>=0)&(x<w)&(y<h)
    a = image[y[valid], x[valid],None].astype('f4') / 255
    rgb[valid] = (1-a)*rgb[valid]+a*color


def peach():
    m = np.fromfile(MESH,dtype='<f4').reshape(-1,3,16)
    tip = (m[:,0,15]==2)&(np.abs(m[:,:,0]).min(1)>16.28)
    selected = (m[:,0,14]==10)&(np.isin(m[:,0,15], [1,3])|tip)
    triangles = m[selected]
    wingtip = tip[selected]
    # Face orientation identifies the inboard face of each sharklet.
    a,b,c = triangles[:,:,:3].transpose((1,0,2))
    surface = np.cross(b-a,c-a)
    outer = surface[:,0]*a[:,0]>0
    size = 4096
    logo = insignia('peach')
    registration = insignia('JA201P')
    family = insignia('A320neo')
    data = np.zeros((size,size,4), dtype='u1')
    for u,v,p,tri in samples(triangles, size):
        x,y,z = p.T
        direction = np.where(x>0,-1,1)
        rgb = np.full((len(u),3),WHITE,dtype='f4')
        # White nose and sweeping fuselage stripes derived from the documented
        # JA201P side elevations. Points are measured in aircraft metres.
        fore = np.interp(y,[-2.7,-2.05,-1.91,-1.73,-1.47,-1.05,-.56,0,.5,1,1.5,1.93,2.6],
                         [-17.8,-16.1,-14.4,-13.2,-11.85,-10.53,-9.31,-8.34,-7.56,-6.95,-6.47,-6.10,-5.7])
        aft = np.interp(y,[-2.7,-1.93,-1.37,-.92,-.4,-.1,.15,.34,.45,.61,.89,1.25,1.75],
                        [9.0,9.25,9.7,10.15,10.8,11.41,12.19,13.33,15.1,16.9,18.95,20,21])
        sweep = np.interp(y,[-2.7,-2.1,-1.3,-.55,.19,.75,1.22,1.67,1.92,2.72],
                          [10.15,9.0,8.36,7.53,6.55,5.52,4.32,2.61,.75,-3])
        colored = (z>fore)&(z<aft)
        rgb[colored]=PINK
        rgb[colored&(z<sweep)&(z>fore)&(z<fore+.105)]=VIOLET
        rgb[colored&(z>sweep)]=VIOLET
        # Concentric violet and pink waves across the fin and aft panels.
        radius = np.hypot((z-15.90)/3.13,(y-4.38)/3.35)
        rgb[(radius<1.04)&colored]=(246,133,199)
        rgb[(radius<.962)&colored]=PINK
        rgb[(radius<.835)&colored]=(185,25,113)
        rgb[(radius<.845)&colored&(z>15.41-.65*(y-3.53))]=PINK
        # Port and starboard lettering read correctly from the two sides.
        theta = np.radians(50.5)
        along = (z-14.49)*np.cos(theta)+(y-4.26)*np.sin(theta)
        down = (z-14.49)*np.sin(theta)-(y-4.26)*np.cos(theta)
        mark(rgb,logo,.5+direction*along/7.40,.46+down/2.34,WHITE)
        mark(rgb,logo,.50+direction*(z+10.75)/3.94,(1.52-y)/.89,VIVID)
        mark(rgb,registration,.5+direction*(z-12.25)/1.28,(.02-y)/.28,(28,28,32))
        mark(rgb,family,.5+direction*(z-12.45)/.88,(.22-y)/.105,(28,28,32))
        rgb[np.hypot(y+.105,z-13.23)<.091]=(185,16,27)
        choose = wingtip[tri]
        if choose.any():
            # Recessed, readable lettering only on the inboard winglet faces.
            t = np.radians(58)
            a = (z-3.48)*np.cos(t)+(y-1.48)*np.sin(t)
            b = (z-3.48)*np.sin(t)-(y-1.48)*np.cos(t)
            rgb[choose]=PINK
            rgb[choose&(b<-.21)]=WHITE
            inside = choose&~outer[tri]
            piece = rgb[inside]
            mark(piece,logo,.5-direction[inside]*a[inside]/1.75,
                 .5+(b[inside]-.012)/.445,WHITE)
            rgb[inside]=piece
        data[v,u,:3]=rgb
        data[v,u,3]=255
    # Bleed the edge paint into a few adjacent unused UV texels to prevent
    # white seams in mipmapped views, while preserving the original panel art.
    for _ in range(5):
        blank = data[:,:,3]==0
        for off,axis in [(-1,0),(1,1),(1,0),(-1,1)]:
            neighbor=np.roll(data, off, axis)
            fill=blank & (neighbor[:,:,3]>0)
            data[fill]=neighbor[fill]
    base = np.asarray(Image.open(ART/'paintkit.png').convert('RGB')).copy()
    painted = (data[:,:,3]>0)&(data[:,:,0]!=WHITE[0])
    # Keep the reference paintkit's pane tint. Door and overwing exit borders
    # change to white where the actual airplane has contrast outlines.
    y,x = np.nonzero(painted)
    u,v = x*(1200/size), y*(1200/size)
    raw = base[painted].astype('f4')
    rgb = data[y,x,:3].astype('f4')
    lit = raw[:,:1]/np.where((v>516)[:,None],214,241)
    new = np.clip(rgb*lit,0,255)
    windows = (((abs(v-116.33)<6.4)|(abs(v-402.36)<6.4)) &
               (u>187)&(u<889)&(raw[:,0]<177))
    new[windows]=raw[windows]
    doors = (((abs(u-941)<16.5)&((abs(v-110)<36.5)|(abs(v-408)<37))) |
             ((abs(u-474)<23)&((abs(v-118)<17)|(abs(v-403)<17))))
    new[doors&~windows&(raw[:,0]<221)]=WHITE
    # The registration and Japan marking need an untinted contrast ground.
    mono = (data[:,:,3]>0)&(data[:,:,0]<80)
    base[painted]=new
    base[mono]=data[mono,:3]
    # Re-use the base layer's Hinomaru and repaint both under/over-wing
    # registrations at the same chordwise stations with JA201P.
    ana = np.asarray(Image.open(OUT/'airbus-ANA.png').convert('RGB'))
    for cx,cy in [(645,728)]:
        x0,y0 = round((cx-18)*size/1200),round((cy-18)*size/1200)
        x1,y1 = round((cx+18)*size/1200),round((cy+18)*size/1200)
        base[y0:y1,x0:x1]=ana[y0:y1,x0:x1]
    out = Image.fromarray(base)
    for u,v,theta in [(315,853,-65.4),(831,895,114.6)]:
        mask=Image.fromarray(registration).resize((393,74),Image.Resampling.LANCZOS)
        # The wing UVs are mirrored relative to the actual wing surface.
        mask=mask.transpose(Image.Transpose.FLIP_TOP_BOTTOM).rotate(theta,expand=True,resample=Image.Resampling.BICUBIC)
        pos = (round(u*size/1200-mask.width/2),round(v*size/1200-mask.height/2))
        out.paste(Image.new('RGB',mask.size,(27,27,27)),pos,mask)
    out.save(OUT/PEACH_SKIN)


def generate():
    validate()
    paint_leap()
    peach()
    rows=[]
    for code, title, english, model, files, origins, note in [
        ('ANA','全日空','All Nippon Airways (JA212A)','a20n-pw',
          ['airbus-ANA.png', ANA_ENGINE, STATIC],
          ['airbus-ANA.png','ANA-engine.png','Static-Elements.png'],
          'PW1127G · 4K 原生机身与 2K 专用发动机贴图'),
        ('APJ','乐桃航空','Peach Aviation (JA201P)','a20n-leap',
          [PEACH_SKIN, PEACH_ENGINE, STATIC],
          ['paintkit.png','CFM-LEAP-white.png','Static-Elements.png'],
          'LEAP-1A · 参照 JA201P 两侧实机照片重绘，标志与色带位置近似'),
    ]:
        sources=[]
        for filename,origin in zip(files,origins):
            image = OUT/filename
            size = Image.open(image).size
            sources.append(dict(file=filename, url=SOURCES[origin][0],
                                sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                                size=list(size), bytes=image.stat().st_size,
                                sourceFile=origin,sourceSHA256=(
                                    '04e51d568dbe313facb2e27c7e3b6b1e92b1bb679c92de0f4d4213ecd8e0e312'
                                    if origin=='paintkit.png' else SOURCES[origin][1]),
                                inputSHA256=SOURCES[origin][1],
                                license='GPL-2.0-only'))
        rows.append(dict(id=model+'-'+code,code=code,title=title,english=english,
                         region='亚洲与中东',aircraft='a20n',model=model,
                         texture=files[0],textures=files,engineTexture=None,
                         resolution=4096,textureSize=[4096,4096],note=note,
                         credit=('Semir Gebran (semir), FlightGear A320-family contributors' if code=='ANA'
                                 else 'Winglight repaint, FlightGear A320-family paintkit contributors'),
                         special=False,sources=sources))
    (WORK/'rows.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    print('A320neo', [r['id'] for r in rows])


if __name__=='__main__':
    generate()
