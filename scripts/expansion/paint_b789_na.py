"""Aeroméxico and WestJet, painted in physical coordinates on the 787-9.

Use the 787-9 UV baker in paint_b789_cn (same neutral atlas and geometry).
Sources and historical scheme references in ThirdParty/Expansion/paint_b789_na.
"""
from pathlib import Path
import json
import hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import paint_b789_cn as uv
from paint_b789_cn import PPM, W, H, WHITE, shape, stamp, stripe, bez, xy

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'ThirdParty/Expansion/paint_b789_na'
WORK=ROOT/'.build/expansion/paint_b789_na'
LIB=ROOT/'Sources/Winglight/Resources/Liveries'
MESH=LIB.parent/'Models/b789-genx.mesh'
NAVY='#032145'
TEAL='#00859d'
WJ='#101e40'
INK='#1e2228'
AA=Image.Resampling.LANCZOS

def checked(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise RuntimeError('Wrong source revision '+str(path))
    return Image.open(path).convert('RGB')

def text(s,ink,font='Arial Bold'):
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/'+font+'.ttf',160)
    img=Image.new('RGBA',(3200,240))
    ImageDraw.Draw(img).text((0,0),s,font=f,fill=ink)
    return img.crop(img.getbbox())

def decal(src,rect,ink,invert=False,smooth=False):
    mask=src.crop(rect).convert('L')
    if not invert:mask=ImageOps.invert(mask)
    if smooth:
        mask=mask.resize((4*mask.width,4*mask.height),Image.Resampling.BICUBIC)
        mask=mask.filter(ImageFilter.GaussianBlur(1.6))
    mask=mask.point(lambda v: max(0,min(255,(v-(183 if invert else 105))*10)) if smooth else max(0,min(255,(v-32)*1.35)))
    img=Image.new('RGBA',mask.size,ink)
    img.putalpha(mask)
    return img

def block(canvas,src,rect,box,star=False):
    stamp(canvas,src.crop(rect).convert('RGBA'),box,star)

def amx(canvas,star,src):
    # XA-ADG in the legacy Eagle Knight scheme. Cubic sweep follows the
    # second door centre line and the fore/aft groups of window panes.
    edge=bez([(10.85,3.14),(15.3,2.86),(18.8,-.76),(22.65,-.62),
              (26.6,-.47),(27.12,1.46),(30.9,2.26)])
    shape(canvas,edge+[(32,12),(10.85,12)],NAVY)
    shape(canvas,edge+bez([(30.9,2.26),(27.6,1.56),(26.67,-.26),(22.65,-.31),
                             (18.78,-.18),(15.66,3.21),(10.85,3.14)]),'#3189cd')
    shape(canvas,bez([(27.75,11.55),(28.99,11.65),(30.13,11.37),(31.1,11.10)])
          +[(31.1,12),(27.75,12)],'#da1820')
    stripe(canvas,bez([(18.85,2.83),(20.1,2.84),(20.62,3.72),(21.4,4.6),
                       (23.3,6.59),(26.88,10.48),(28.47,11.77)]),.18,'#c6c9cc')
    eagle=decal(src,(1823,128,1969,249),'#fafbff',True,True)
    stamp(canvas,eagle,(23.24,3.62,27.16,6.99))
    stamp(canvas,text('ADG',WHITE),(28.12,10.68,28.89,10.99),star)
    # Replace the partially obscured C and O at the source's second exit.
    mark=decal(src,(299,286,665,330),NAVY,smooth=True)
    upper=mark.crop((290*4,7*4,366*4,25*4))
    mark.paste(ImageOps.flip(upper),(290*4,25*4))
    stamp(canvas,mark,(-22.93,1.315,-11.78,2.35),star)
    shape(canvas,bez([(-22.92,.12),(-14.12,-1.62),(-10.21,3.01),(.71,1.13),
                       (-9.86,3.7),(-14.46,-1.28),(-22.92,.12)]),'#c21d34')
    block(canvas,src,(677,292,718,319),(-11.44,1.61,-10.43,2.14),star)
    stamp(canvas,decal(src,(147,329,180,363),NAVY),(-27.59,.30,-26.63,1.26),star)
    stamp(canvas,text('GUADALUPE',INK,'Arial'),(-25.31,-.84,-22.79,-.55),star)
    stamp(canvas,text('XA-ADG',INK),(14.65,-.76,17.17,-.29),star)
    stamp(canvas,decal(src,(1398,362,1527,390),INK),(10.84,-.54,14.47,.16),star)

def westjet_letters():
    # Construct closed silhouettes over the gaps left by the source's
    # windows. The model's own glazing and door outlines remain in place.
    k=5
    img=Image.new('RGBA',(411*k,94*k))
    draw=ImageDraw.Draw(img)
    def poly(points):
        draw.polygon([(round(x*k),round(y*k)) for x,y in points],fill=WJ)
    poly([(1,4),(20,4),(33,45),(45,18),(41,4),(59,4),(72,45),(89,4),
          (107,4),(79,66),(61,66),(53,40),(41,66),(23,66)])
    def e(x):
        poly([(x+11,4),(x+56,4),(x+54,16),(x+28,16),(x+26,28),(x+50,28),
              (x+48,39),(x+24,39),(x+21,54),(x+48,54),(x+46,66),(x,66)])
    def t(x):
        poly([(x+3,4),(x+59,4),(x+57,17),(x+39,17),(x+30,66),(x+11,66),
              (x+20,17),(x+1,17)])
    e(102)
    poly(bez([(206,9),(195,1),(173,1),(165,11),(154,27),(167,35),(178,41),
              (193,51),(176,60),(160,49)])+[(155,61)]+
         bez([(155,61),(169,72),(197,70),(202,54),(208,35),(192,31),(184,25),
              (176,17),(190,12),(201,20)])+[(206,9)])
    t(211)
    poly([(277,4),(296,4),(286,60)]+bez([(286,60),(284,78),(268,90),(257,92)])+
         [(247,81)]+bez([(247,81),(259,78),(265,71),(267,59)]))
    e(295);t(351)
    return img

def wja(canvas,star,src):
    # C-GUDH. A gradient and two overlapping maple leaf silhouettes
    # continue smoothly from the root into the fin and rudder UV islands.
    edge=bez([(3.84,-3.26),(8.64,-1.7),(14.94,.71),(17.66,3.09)])
    shape(canvas,edge+[(17.66,12),(32,12),(32,-4)],TEAL)
    def graded(paths,top,bottom,y0,y1):
        a,b=xy(17.3,y1); c,d=xy(32,y0)
        ramp=np.linspace(top,bottom,d-b)
        band=Image.fromarray(np.rint(ramp[:,None,:]).astype('uint8')).resize((c-a,d-b))
        mask=Image.new('L',band.size)
        ImageDraw.Draw(mask).polygon([(xx-a,yy-b) for xx,yy in (xy(*p) for p in paths)],255)
        canvas.paste(band,(a,b),mask)
    graded([(20.72,4.1),(23.12,5.92),(23.76,5.08),(23.29,8.61),(26.11,7.88),
            (28.02,10.58),(28.33,8.43),(28.55,8.18),(30.9,9.3),(29.89,6.64),
            (30.18,5.93),(27.25,5.9),(23.8,5.12)],(251,253,255),(120,178,198),4.0,10.57)
    shape(canvas,[(20.98,4.12),(24.78,5.19),(28.21,5.84),(24.79,-.44),
            (25.76,3.95),(21.6,3.64)],'#fdfdfd')
    shape(canvas,bez([(19.39,2.90),(20.38,2.34),(21.73,1.24),(20.72,.31)])+
          [(20.25,-.26),(22.31,.21)]+bez([(22.31,.21),(23.66,.52),(24.13,.23),(23.62,-.94)])+
          [(24.79,-.44),(26.5,4.89),(20.91,4.16)],WJ)
    shape(canvas,[(28.5,12),(28.9,9.66),(29.2,9.48),(30.8,10.19),(31,12)],'#075a7d')
    stripe(canvas,bez([(19.34,2.98),(20.28,3.12),(20.53,3.51),(21.4,4.61),
                       (23.56,6.91),(26.62,10.23),(28.5,11.79)]),.16,'#d4d8da')
    stamp(canvas,text('901',WHITE),(28.25,10.76,28.89,11.04),star)
    stamp(canvas,westjet_letters(),(-22.78,-.30,-10.18,2.31),star)
    phrase="L’esprit du Canada" if star else 'The Spirit of Canada'
    stamp(canvas,text(phrase,WJ,'Arial Italic'),(-7.94,1.09,-.81,1.90),star)
    block(canvas,src,(147,328,184,357),(-27.52,.43,-26.64,1.19),star)
    stamp(canvas,text('CLIVE BEDDOE',INK),(-27.39,-.34,-25.97,-.182),star)
    stamp(canvas,text('C-GUDH',WHITE,'Arial'),(14.94,-.40,16.82,-.12),star)
    stamp(canvas,text('BOEING 787-9',WHITE,'Arial Bold Italic'),(14.83,-.94,17.32,-.73),star)
    stamp(canvas,decal(src,(1258,365,1398,397),INK),(7.44,-.68,11.10,.06),star)

def skin(code,fn,mesh):
    sides=[]
    src=checked(SRC/('aeromexico.webp' if code=='AMX' else 'westjet.webp'),
                '7fe93d993020f2fbba0030422502be5e16204d3aa3e786de02f2db00b71b5dec' if code=='AMX' else
                '3eb74369bd058b069e7dfa7fe2b80da30e07764f6b1de7ba82ad91577a212d9b')
    for star in (False,True):
        canvas=Image.new('RGB',(W,H),WHITE)
        (amx if code=='AMX' else wja)(canvas,star,src)
        sides.append(np.asarray(canvas))
        (ImageOps.mirror(canvas) if star else canvas).resize((2048,512),AA).save(WORK/(code+str(star)+'.png'))
    atlas=np.asarray(checked(LIB/'787-79f92d8e8c83d8.png',
        'd7e35586de7b2003930fa19ff67a476e528706e6b63d08698a8fe050c00ece26')).copy()
    door=[(x*8,y*8) for x,y in ((207,29),(818,175),(690,29),(336,175))]
    frames=[]
    for x,y in door:
        p=atlas[y-139:y+139,x-94:x+94]
        frames.append((p,(np.ptp(p,axis=2)<7)&(p[:,:,0]>120)&(p[:,:,0]<211)))
    fn(len(mesh)//3,mesh.ctypes.data,PPM,8192,atlas.ctypes.data,
       sides[0].ctypes.data,sides[1].ctypes.data)
    for p,mask in frames:
        p[mask&(p[:,:,2].astype(int)-p[:,:,0]>25)]=[229,236,244]
    out=LIB/f'ex-b789-{code}.png'
    Image.fromarray(atlas).save(out,compress_level=6)
    print(out,flush=True)

def nacelles(fn,mesh):
    # Restrict the teal lower sweep to the GEnx outer cowl and reverser UVs.
    start=0; keep=[]
    for obj in json.loads(MESH.with_suffix('.json').read_text())['objects']:
        end=start+3*obj['triangles']
        if obj['name'] in ('no1enge','no2enge','lhreverser','rhreverser'):
            tr=mesh[start:end].reshape(-1,3,16)
            keep.append(tr[(tr[:,:,12].max(1)<.319)&(tr[:,:,13].min(1)>=0)])
        start=end
    v=np.concatenate(keep).reshape(-1,16).copy()
    v[:,1]+=1.3
    v[:,14:16]=[10,1]
    plane=Image.new('RGB',(W,H),WHITE)
    shape(plane,bez([(-10.75,-3.24),(-9.09,-2.93),(-6.84,-2.36),(-5.13,-.81)])+
          [(-4.35,-4),(-10.75,-4)],TEAL)
    atlas=np.asarray(checked(LIB/'787-2a8774bd162d54.png',
          '0c9b0403638681a6f9c246f9c2893853c810fca0a9721dce6288c3b10bd263bb')).copy()
    src=np.asarray(plane)
    fn(len(v)//3,v.ctypes.data,PPM,4096,atlas.ctypes.data,src.ctypes.data,src.ctypes.data)
    out=LIB/'ex-b789-WJA-engine.png'
    Image.fromarray(atlas).save(out,compress_level=6)
    print(out,flush=True)

if __name__=='__main__':
    WORK.mkdir(parents=True,exist_ok=True)
    uv.WORK=WORK
    project=uv.load_kernel()
    mesh=np.memmap(MESH,mode='r',dtype='<f4').reshape(-1,16)
    for code in ['AMX','WJA']: skin(code,project,mesh)
    nacelles(project,mesh)
