"""Rebuild five A321neo liveries and three compatible UV islands from exterior stations.

The 2048-unit layout below is drawn at 2x to preserve vector details. Aeroplane
surfaces use the actual metrical geometry, not one resized A320 texture.
"""
from pathlib import Path
import hashlib
import json
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "ThirdParty/Expansion/paint_a321neo"
WORK = ROOT / ".build/expansion/paint_a321neo"
DEST = ROOT / "Sources/Winglight/Resources/Liveries"
LENGTH = 44.51
PPM = 2000 / LENGTH



def apply_uv(data):
    """Apply the paint slot only. Choose sides per triangle to avoid seam interpolation."""
    tri = data.reshape(-1, 3, 16)
    for part in (1, 2, 3):
        selected = np.all((tri[:, :, 14] == 10) & (tri[:, :, 15] == part), axis=1)
        group = tri[selected]
        assert len(group), ('missing A321neo paint surface', part)
        x, y, z = (group[:, :, k] for k in range(3))
        side = (x.mean(1, keepdims=True) > 0).astype(float)
        if part == 1:
            u = 1024 + PPM * z
            v = 151 + side * 284 - y * PPM
        elif part == 3:
            u = 40 + (z - 13) * 45 + side * 480
            v = 940 - y * 45
        else:
            u = 948 + (z - 2.4) * 82 + side * 300
            v = 845 - (y - .2) * 80
        uv = np.stack((u / 2048, v / 1024), axis=-1)
        assert np.all((0 <= uv) & (uv <= 1)), ('UV overflow', part, uv.min(), uv.max())
        tri[selected, :, 12:14] = uv
    return data


# The artwork uses a shared elevation for fuselage and fin. The independent
# UV islands preserve the chine and side lettering on port and starboard.
WHITE = (246, 246, 246)
BLACK = (18, 19, 22)
BLUE = (12, 43, 123)
CYAN = (0, 148, 210)
ORANGE = (252, 79, 22)
SILVER = (192, 195, 199)
PINK = (204, 31, 126)
VIOLET = (194, 92, 196)
HERE = SRC.parent
BASE = 'https://raw.githubusercontent.com/kolos26/GEOFS-LiverySelector/c8b037aaf12d634a7f16a71443c1b177f021587a/'
RECORDS = {
    'CSN': ('中国南方航空', 'China Southern Airlines', '中国', 'B-303G', 'leap', 'CSN_Non_ACF.webp', 'B-20AJ'),
    'ANA': ('全日空', 'All Nippon Airways', '亚洲与中东', 'JA131A', 'pw', 'ANA.webp', 'CP8888'),
    'APJ': ('乐桃航空', 'Peach Aviation', '亚洲与中东', 'JA901P', 'leap-acf', None, 'Winglight'),
    'CCA': ('中国国际航空', 'Air China', '中国', 'B-1067', 'pw', 'CCA_Non_ACF.webp', 'B-20AJ'),
    'JST': ('捷星航空', 'Jetstar Airways', '大洋洲', 'VH-OFE', 'leap-acf', None, 'Winglight'),
}
MERIDIAN = 384
RESAMPLE = Image.Resampling.LANCZOS


def flat(mask, color):
    result = Image.new("RGBA", mask.size, color)
    result.putalpha(mask)
    return result


def ink(image, box, color=BLACK, limit=180):
    gray = np.asarray(image.crop(box).convert('L')).astype(float)
    mask = np.uint8(np.clip((limit-gray) / (limit*.75),0,1)*255)
    return flat(Image.fromarray(mask),color)


def textmark(text, color=BLACK, weight='Bold'):
    path = Path('/System/Library/Fonts/Supplemental/Arial '+weight+'.ttf')
    font = ImageFont.truetype(str(path), 110) if path.exists() else ImageFont.load_default(size=110)
    im = Image.new('L',(2100,200))
    ImageDraw.Draw(im).text((10,5),text,fill=255,font=font)
    return flat(im.crop(im.getbbox()),color)


def mark(target, art, x, y, w, h, starboard=False, angle=0):
    # Counter-mirror readable Latin text on the second (starboard) UV band.
    block = art.resize((round(2*w),round(2*h)),RESAMPLE)
    if starboard:
        block = ImageOps.mirror(block)
    if angle:
        block = block.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    target.paste(block,(round(x*2-block.width/2),round(y*2-block.height/2)),block)


def paint(code):
    name, _, _, reg, _, filename, _ = RECORDS[code]
    ref = Image.open(SRC/filename).convert('RGB') if filename else None
    atlas = Image.new('RGB',(4096,2048),WHITE)
    if code=='APJ':
        peach=Image.open(HERE/'paint_a320neo/peach.png').getchannel('A')
    if code=='CCA':
        # Use the accurately traced 8K calligraphy. Starboard retains the
        # same Chinese character order as photographed on B-1067.
        cca=Image.open(DEST/'airbus-CCA.png').convert('RGB')
        art=ink(cca,(3500,550,5160,740))
        word=ink(cca,(1750,595,2550,733))
        del cca
    if code=='ANA':
        ana=Image.open(DEST/'airbus-ANA.png').convert('RGB')
        word=ink(ana,(858,260,1076,348),BLUE)
        logo=ana.crop((860,259,1200,349)).convert('RGBA')
        logo.putalpha(Image.fromarray(np.uint8(np.clip((205.-np.array(logo.convert("L")))*3,0,255))))
        del ana
    if code=='JST':
        # Keep the wordmark and the geometric windows on separate layers.
        # A painted-window donor would punch a second row through the letters.
        logo=textmark('Jetstar',BLACK,'Black')
        jet3=textmark('Jet',BLACK,'Black')
    for side in range(2):
        im=Image.new('RGB',(4096,1024),SILVER if code=='JST' else WHITE)
        draw=ImageDraw.Draw(im)
        def pts(points):
            return [(round(x*2),round((MERIDIAN-y)*2)) for x,y in points]
        def shape(points,color):
            draw.polygon(pts(points),fill=color)
        def place(a,x,y,w,h,mirror=side,angle=0):
            mark(im,a,x,MERIDIAN-y,w,h,mirror,angle)
        def star(x,y,r,color):
            angles=np.radians(np.arange(10)*36+76)
            radii=r*np.tile([1,.42],5)
            shape(zip(x+radii*np.cos(angles),y+radii*np.sin(angles)),color)
        # Values in stations along the 44.51 m aircraft. All markings avoid
        # baked doors or cabin panes. Seals and windows are actual geometry.
        if code=='CCA':
            shape([(0,-26),(2048,-26),(2048,-127),(0,-127)],(205,207,208))
            shape([(0,1),(165,2),(2048,2),(2048,-4),(0,-4)],BLUE)
            shape([(0,-7),(215,-17),(2048,-17),(2048,-34),(145,-34),(0,-18)],BLUE)
            place(ref.crop((294,378,341,408)).convert('RGBA'),398,51,44,28)
            place(word,516,51,159,24)
            place(art,871,52,341,31)
            place(ref.crop((162,403,192,434)).convert('RGBA'),216,27,23,23)
            mask=np.array(ref.crop((1820,181,1958,328)).convert('RGB'))
            alpha=np.uint8(np.clip((185.-mask[:,:,1])*2,0,255))
            fin=flat(Image.fromarray(alpha),(219,22,30))
            place(fin,1850,199,131,140,0)
            place(textmark('AIRBUS A321neo'),1538,-48,75,8)
            place(textmark(reg),1554,47,84,17)
        elif code=='CSN':
            shape([(0,0),(1614,0),(1603,-10),(0,-10)],(0,136,199))
            shape([(0,-10),(1603,-10),(1599,-13),(0,-13)],(221,177,68))
            shape([(0,-13),(1543,-13),(1526,-30),(430,-30),(160,-38),(0,-46)],(7,29,75))
            shape([(0,-46),(160,-38),(430,-30),(1478,-30),(1474,-33),(430,-33),(160,-41),(0,-49)],(221,177,68))
            shape([(0,-49),(160,-41),(430,-33),(1474,-33),(1460,-44),(430,-44),(160,-51),(0,-60)],(0,136,199))
            for j,x in enumerate([287,343,401,459,517,574]):
                place(ink(ref,(x-20,373,x+20,410)),323+j*54,55,39,36)
            place(ink(ref,(675,379,980,407)),873,54,299,26)
            shape([(1628,88),(1690,82),(1970,67),(2048,70),(2048,382),(1628,382)],(0,132,199))
            flower=ref.crop((1816,196,1948,321))
            px=np.asarray(flower).astype(float)
            fin=flower.convert('RGBA')
            fin.putalpha(Image.fromarray(np.uint8(np.clip((px[:,:,0]-20)*1.5,0,255))))
            place(fin,1854,189,132,126,0)
            place(textmark('AIRBUS A321neo',WHITE),1453,-22,82,10)
            place(textmark(reg),1558,48,81,16)
        elif code=='ANA':
            shape([(0,-38),(1630,-38),(2000,51),(2024,20),(2048,-120),(0,-120)],(216,219,222))
            shape([(0,-45),(1682,84),(1712,97),(1940,341),(2004,341),(1949,88),(2040,46),(2040,40),(1892,29),(675,-47)],CYAN)
            shape([(0,-45),(1682,84),(1712,97),(1940,341),(1988,341),(1921,98),(1890,72),(1860,55),(1720,39),(565,-47)],BLUE)
            place(logo,490,59,140,37)
            place(ink(ref,(661,373,899,404),BLUE),853,54,242,23)
            place(ref.crop((318,379,352,406)).convert('RGBA'),381,54,34,24)
            place(ref.crop((177,392,209,430)).convert('RGBA'),207,38,24,26)
            place(flat(word.getchannel('A'),WHITE),1870,223,195,66,side,51)
            place(textmark(reg,BLACK,'Bold Italic'),1750,-27,64,14)
            place(ref.crop((318,379,352,406)).convert('RGBA'),1631,-28,23,17)
            place(textmark('AIRBUS A321neo'),1572,-30,74,8)
        elif code=='APJ':
            # JA901P's diagonal peach wordmark crosses the rudder root.
            shape([(263,-94),(446,-68),(588,-13),(738,93),(1122,93),(1250,84),(1410,12),(1518,-115),(263,-118)],PINK)
            shape([(1118,93),(1320,20),(1460,-114),(1554,-114),(1576,-61),(1623,-27),(1740,31),(2048,30),(2048,365),(1585,365),(1585,94)],VIOLET)
            shape([(1751,340),(2050,340),(2050,40),(1930,50),(1827,98),(1740,180)],PINK)
            shape([(1780,200),(2011,115),(1955,84),(1810,108)],(223,56,143))
            shape([(1790,157),(1976,81),(1940,64),(1846,84)],(217,111,197))
            place(flat(peach,(174,20,106)),478,61,179,46)
            place(flat(peach,WHITE),1835,182,336,86,side,49)
            place(textmark(reg),1760,-10,59,12)
            place(textmark('A321LR'),1760,5,34,7)
            draw.ellipse((3424,779,3441,796),fill=(191,25,39))
        else:
            shape([(350,-100),(622,-57),(797,-47),(1190,-66),(1480,-39),(1580,-15),(1650,37),(1700,116),(1800,377),(2048,377),(2048,-105)],ORANGE)
            place(logo,426,25,272,66)
            star(596,29,53,ORANGE)
            place(textmark('All day, every day, low fares',ORANGE),440,-36,262,17)
            place(jet3,1799,93,202,105,side,54)
            star(1890,231,66,SILVER)
            place(textmark(reg),1506,47,77,14)
        # Cut the fin and body out of the same elevation. The ratio of 45
        # to PPM is kept explicit for the fractional difference in UV units.
        band=im.crop((0,2*(MERIDIAN-151),4096,2*(MERIDIAN+133)))
        atlas.paste(band,(0,side*568))
        fin=im.transform((940,738),Image.Transform.AFFINE,
                         (PPM/45,0,2*(1024+PPM*(13-40/45)),0,PPM/45,2*(MERIDIAN-PPM*(940-568)/45)),
                         resample=Image.Resampling.BICUBIC)
        atlas.paste(fin,(960*side,1136))
        sx=948+side*300
        swatch={'CCA':WHITE,'CSN':(0,132,199),'ANA':BLUE,'JST':ORANGE,'APJ':PINK}[code]
        ImageDraw.Draw(atlas).rectangle((2*sx,1170,2*(sx+270),1730),swatch)
        if code=='CSN':
            mark(atlas,flower.convert('RGBA'),sx+170,765,42,41,False)
        if code=='CCA':
            mark(atlas,ref.crop((1820,181,1958,328)).convert('RGBA'),sx+170,765,39,43)
        if code=='ANA':
            mark(atlas,flat(word.getchannel('A'),WHITE),sx+181,743,97,34,side,63)
        if code=='APJ':
            mark(atlas,flat(peach,WHITE),sx+181,743,120,31,side,63)
    return atlas


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate():
    WORK.mkdir(exist_ok=True,parents=True)
    wing='ex-a21n-wing.png'
    wing_source=HERE/'a21n/Models/Wings/res/wings_texture.png'
    shutil.copyfile(wing_source,DEST/wing)
    eng1='ex-a21n-leap.png'
    eng2='ex-a21n-pw.png'
    shutil.copyfile(HERE/'paint_a320neo/CFM-LEAP-white.png',DEST/eng1)
    # The ANA-specific image omits the large generic PW promotional artwork.
    shutil.copyfile(HERE/'paint_a320neo/ANA-engine.png',DEST/eng2)
    upstream=json.loads((HERE/'a21n/manifest.json').read_text())['files']
    wing_url=next(r['url'] for r in upstream if r['path'].endswith('/wings_texture.png'))
    neo={r['code']:r for r in json.loads((WORK.parent/'paint_a320neo/rows.json').read_text())}
    rows=[]
    source_files=[]
    for code,(name,english,region,reg,config,filename,artist) in RECORDS.items():
        model='a21n-'+config
        path=DEST/('ex-a21n-'+code+'.png')
        paint(code).save(path)
        default_engine=eng2 if config=='pw' else eng1
        engine={'APJ':'ex-a20n-APJ-engine.png','ANA':'ex-a20n-ANA-engine.png'}.get(code,default_engine)
        files=[path.name,engine,wing]
        photo='https://commons.wikimedia.org/wiki/Category:'+reg+'_(aircraft)'
        source_url=BASE+'liveries/'+('airbus_a321-211/' if code=='ANA' else 'airbus_a321neo/')+filename if filename else photo
        if filename:
            source_files.append(dict(file=filename,source=source_url,sha256=digest(SRC/filename),credit=artist,license='MIT'))
        origins=[source_url,neo['ANA' if config=='pw' else 'APJ']['sources'][1]['url'],wing_url]
        srcs=[]
        for file,url in zip(files,origins):
            p=DEST/file
            with Image.open(p) as image:
                size=list(image.size)
                image.verify()
            srcs.append(dict(file=file,url=url,sha256=digest(p),size=size,bytes=p.stat().st_size))
        info='PW1100G' if config=='pw' else 'LEAP-1A'
        info+=' · ACF' if config.endswith('-acf') else ' · 标准四门'
        rows.append(dict(id=model+'-'+code,code=code,title=name,english=english+' ('+reg+')',
                         region=region,aircraft='a21n',model=model,texture=path.name,
                         textures=files,engineTexture=None,resolution=4096,textureSize=[4096,2048],
                         note=info+' · 参照 '+reg+' 重绘，标识及色带位置近似',
                         special=False,sources=srcs,reference=photo,credit=artist))
        print(rows[-1]['id'],[x['size'] for x in srcs],flush=True)
    (SRC/'manifest.json').write_text(json.dumps(source_files,indent=2)+'\n')
    (WORK/'rows.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    generate()
