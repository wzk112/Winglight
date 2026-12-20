"""American Airlines 787-9, with artwork positioned independently on the two sides.

Delivery-family scheme using N835AN as a visual reference. See
ThirdParty/Expansion/paint_b789/NOTES.md for paint source hashes and limitations.
"""
from pathlib import Path
import ctypes as ct
import subprocess

from PIL import Image, ImageDraw, ImageFont
import numpy as np

from paint_b78x_kal import C_SOURCE, asset

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / 'Sources/Winglight/Resources'
L = RES / 'Liveries'
OUT = ROOT / '.build/expansion/paint_b789'
SCALE = 144
ANTIALIAS = Image.Resampling.LANCZOS
INK = (52, 68, 86)
LIGHT = (208, 218, 224)


def clean_title(art):
    """Isolate the readable 777 title so no -8 exits show through on the -9."""
    src = np.asarray(art.crop((1296,556,2812,840))).astype(float)
    # Suppress grey substrate and the dark access panels below the m and e.
    alpha = np.clip((src[...,2]-src[...,0]-3)/29.,0,1)
    alpha[252:277,474:634] = 0
    # The tie-down obscuring the middle of the e is not part of the word.
    alpha[145:162,651:665]=1
    name = Image.new('RGBA',(src.shape[1],src.shape[0]),INK)
    name.putalpha(Image.fromarray((255*alpha).astype(np.uint8)))
    return name.crop(name.getbbox())


def flight_mark(art):
    # Preserve the two blue and red gradients plus the silver eagle crest.
    img = art.crop((884,512,1292,844)).convert('RGBA')
    poly = [(16,312),(148,155),(96,158),(103,145),(118,134),(149,126),
            (201,126),(224,136),(236,145),(237,162),(200,220),
            (145,299),(132,308),(117,312)]
    alpha=Image.new('L',img.size,0)
    d=ImageDraw.Draw(alpha)
    d.polygon(poly,fill=255)
    d.polygon([(174,121),(255,15),(257,0),(329,0),(327,16),(271,107),(258,117),(248,121)],fill=255)
    img.putalpha(alpha)
    return img.crop(img.getbbox())


def number(value):
    face=ImageFont.load_default(size=100)
    txt=Image.new('RGBA',(600,155),(0,0,0,0))
    d=ImageDraw.Draw(txt)
    for i,c in enumerate(value):
        d.text((40+78*i,85),c,font=face,fill=INK,anchor='mm',stroke_width=2,stroke_fill=INK)
    return txt.crop(txt.getbbox())


def design(name,mark,flag,right):
    """Lay out measured side-profile stations in metres, before projection."""
    p=Image.new('RGB',(70*SCALE,17*SCALE),LIGHT)
    d=ImageDraw.Draw(p)
    def xy(z,y): return round((35+z)*SCALE), round((13-y)*SCALE)
    def decal(img,centerz,centery,w,h,flip=False):
        piece=img.resize((round(w*SCALE),round(h*SCALE)),ANTIALIAS)
        if right and flip: piece=piece.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        p.paste(piece,xy(centerz-w/2,centery+h/2),piece if piece.mode=='RGBA' else None)
    # Blue and red tail flag bands continue down onto the empennage.
    def stripe(low,high,color):
        # The trailing limit follows the base of the APU fairing. The
        # uppermost red band leaves a silver gap below the fin stripes.
        left=lambda y: 17.36+1.04*y
        edge=lambda y: 26.04+.361*y
        d.polygon([xy(left(low),low),xy(edge(low),low),xy(edge(high),high),
                   xy(left(high),high)],fill=color)
    stripe(-.98,.175,(209,0,0))
    stripe(-.66,-.59,(163,5,8))
    stripe(-.59,-.215,(245,11,4))
    stripe(-.215,-.145,(163,5,8))
    stripe(.56,.966,(231,236,239))
    stripe(.49,.56,(161,181,193))
    stripe(.966,1.036,(161,181,193))
    stripe(1.456,2.79,(209,0,0))
    stripe(1.898,1.97,(163,5,8))
    stripe(1.97,2.36,(245,11,4))
    stripe(2.36,2.429,(163,5,8))
    # Text position is independent of the short -8 donor's exit layout.
    decal(name,-15.96,.957,12.27,1.902,True)
    decal(mark,-22.78,1.208,2.965,2.295)
    flag_z,reg_z=(12.56,14.19) if right else (13.46,15.13)
    decal(flag,flag_z,-.223 if right else -.784,.61,.314)
    decal(number('N835AN'),reg_z,-.22 if right else -.78,1.64,.322,True)
    return np.asarray(p)


def render():
    OUT.mkdir(exist_ok=True,parents=True)
    dylib=OUT/'native-paint.dylib'
    subprocess.run(['cc','-O3','-shared','-fPIC','-x','c','-','-o',str(dylib),'-lm'],
                   input=C_SOURCE.encode(),check=True)
    raster=ct.CDLL(str(dylib)).paint
    raster.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int]
    raster.restype=None
    skin=asset(L/'787-79f92d8e8c83d8.png','d7e35586de7b2003930fa19ff67a476e528706e6b63d08698a8fe050c00ece26')
    donor=asset(L/'787-da3c72e0b22274.png','a46791c3b65b81fd58dc41f2746079f949785a446b587a4832fcbb32f0bd877b')
    title=asset(L/'777-71bc36fbca6e3f.png','79fc67b446dee0216227ee2282c08bb6916a4d8e8e9ef40d6e57bc1a7fb8e717')
    name=clean_title(title)
    mark=flight_mark(title)
    flag=donor.crop((5616,1544,5689,1582))
    mesh=np.memmap(RES/'Models/b789-genx.mesh',dtype='<f4',mode='r').reshape(-1,16)
    sides=[design(name,mark,flag,side) for side in [False,True]]
    height=2600
    paint=np.full((height,skin.width,3),255,np.uint8)
    raster(mesh.ctypes.data,len(mesh),paint.ctypes.data,skin.width,height,
           sides[0].ctypes.data,sides[1].ctypes.data,SCALE)
    for top in range(0,height,128):
        bottom=min(top+128,height)
        strip=np.asarray(skin.crop((0,top,skin.width,bottom)))
        base=paint[top:bottom]
        applied=np.rint(strip.astype(np.float32)*base/255).astype(np.uint8)
        details=(strip.min(2)<210)&(strip.max(2)>85)&(np.ptp(strip,axis=2)<8)
        applied[details]=np.where((base.min(2)[details]<150)[:,None],242,strip[details])
        skin.paste(Image.fromarray(applied),(0,top))
    # The 787-8 and -9 fin/rudder islands are identical in this model.
    skin.paste(donor.crop((6464,2570,8192,3850)),(6464,2570))
    skin.save(L/'ex-b789-AAL.png')


if __name__=='__main__':
    render()
