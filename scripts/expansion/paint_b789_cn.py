"""Bake CSH and CSN graphics in the original 787-9 UV, including the belly islands.

Inputs, licensing and photographic references in ThirdParty/Expansion/paint_b789_cn.
Run with .venv/bin/python scripts/expansion/paint_b789_cn.py on macOS (Xcode CLI).
No model edits. No source livery windows, cockpit or door outlines are transferred.
"""
import ctypes as ct
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / 'Sources/Winglight/Resources/Liveries'
GEO = ROOT / 'Sources/Winglight/Resources/Models/b789-genx.mesh'
WORK = ROOT / '.build/expansion/paint_b789_cn'
SRC = ROOT / 'ThirdParty/Expansion/paint_b789_cn'
NEUTRAL = LIB / '787-79f92d8e8c83d8.png'
WORK.mkdir(parents=True, exist_ok=True)
PPM = 144
W, H = 64 * PPM, 16 * PPM
WHITE, BLACK = '#ffffff', '#13171d'
CSN, BLUE, RED = '#1c65a9', '#78c1e2', '#de152c'

# POSIX C helper rasterizes each model face into its UV island. The two side
# views use the same physical longitudinal axis. Glyphs are oriented per side.
KERNEL = r"""
#include <stdint.h>
#include <stdlib.h>
#include <math.h>
static inline int clamp(int x,int lo,int hi){return x<lo?lo:(x>hi?hi:x);}
void bake(int n,const float *v,int ppm,int res,uint8_t *base,
          const uint8_t *port,const uint8_t *starboard){
    int w=ppm*64, h=ppm*16;
    uint8_t *a=calloc(res*res,1);
    for(int t=0;t<n;++t,v+=48){
        if(v[14]!=10 || !(v[15]==1 || v[15]==3 || v[15]==2)) continue;
        // All wing islands are below the fuselage and use their own markings.
        if(v[15]==2 && (v[13]>.315f || v[29]>.315f || v[45]>.315f))continue;
        float x0=v[12]*res-.5f,x1=v[28]*res-.5f,x2=v[44]*res-.5f;
        float y0=v[13]*res-.5f,y1=v[29]*res-.5f,y2=v[45]*res-.5f;
        int l=clamp(ceilf(fminf(x0,fminf(x1,x2))),0,res-1);
        int r=clamp(floorf(fmaxf(x0,fmaxf(x1,x2))),0,res-1);
        int u=clamp(ceilf(fminf(y0,fminf(y1,y2))),0,res-1);
        int b=clamp(floorf(fmaxf(y0,fmaxf(y1,y2))),0,res-1);
        float d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0);
        if(fabsf(d)<1e-8f)continue;
        for(int y=u;y<=b;++y) for(int x=l;x<=r;++x){
            float s=((x-x0)*(y2-y0)-(x2-x0)*(y-y0))/d;
            float f=((x1-x0)*(y-y0)-(x-x0)*(y1-y0))/d;
            float g=1-s-f;
            if(s<-.0001f || f<-.0001f || g<-.0001f) continue;
            int p=y*res+x;
            if(a[p])continue;
            a[p]=1;
            float X=v[0]*g+v[16]*s+v[32]*f;
            float Y=v[1]*g+v[17]*s+v[33]*f;
            float Z=v[2]*g+v[18]*s+v[34]*f;
            float tx=(32+Z)*ppm,ty=(12-Y)*ppm;
            int i=clamp((int)tx,0,w-2),j=clamp((int)ty,0,h-2);
            tx-=i;ty-=j;
            const uint8_t *src=(X<0?port:starboard)+3*(j*w+i);
            uint8_t *dst=base+3*p;
            // Keep the native door and panel ink, including window outlines.
            int frame=Z>17.5f && Z<19.5f && Y>-.32f && Y<1.85f &&
                      dst[0]>48 && abs((int)dst[2]-(int)dst[0])<10;
            for(int c=0;c<3;++c){
                float k=(src[c]*(1-tx)+src[c+3]*tx)*(1-ty)+
                        (src[c+3*w]*(1-tx)+src[c+3*w+3]*tx)*ty;
                float ink=dst[c]/255.f;
                if(frame && src[1]<130) ink=powf(ink,2.f);
                dst[c]=(uint8_t)(.5f+k*ink+(frame&&src[1]<130 ? 255.f*(1.f-ink):0.f));
            }
        }
    }
    // Dilate opaque paint into island gutters for bilinear and mip filtering.
    for(int d=1;d<=10;++d){
        for(int p=res+1;p<res*res/2-res;++p){
            if(a[p])continue;
            int q=a[p-1]==d?p-1:a[p+1]==d?p+1:a[p-res]==d?p-res:a[p+res]==d?p+res:0;
            if(q){a[p]=d+1;for(int c=0;c<3;++c)base[3*p+c]=base[3*q+c];}
        }
    }
    free(a);
}
"""


def load_kernel():
    target = WORK / 'uv-baker.dylib'
    subprocess.run(['clang','-O3','-dynamiclib','-x','c','-','-o',str(target)],
                   input=KERNEL.encode(),check=True)
    fn = ct.CDLL(str(target)).bake
    fn.argtypes = [ct.c_int,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p]
    fn.restype = None
    return fn


def xy(z,y):
    return round((32+z)*PPM), round((12-y)*PPM)


def bez(points):
    """Cubic Bézier path in physical metres, sampled at subpixel spacing."""
    ps = np.array(points)
    t = np.linspace(0,1,600)
    w = np.stack(((1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3),1)
    return [tuple(v) for i in range(0,len(ps)-1,3) for v in w@ps[i:i+4]]


def shape(canvas,points,ink):
    ImageDraw.Draw(canvas).polygon([xy(*v) for v in points],ink)


def stripe(canvas,points,width,ink):
    ImageDraw.Draw(canvas).line([xy(*v) for v in points],ink,
                               width=round(width*PPM),joint='curve')


def stamp(canvas,s,box,mirror=False):
    z0,y0,z1,y1=box
    x,y=xy(z0,y1)
    source=ImageOps.mirror(s) if mirror else s
    source=source.resize((round((z1-z0)*PPM),round((y1-y0)*PPM)),Image.Resampling.LANCZOS)
    canvas.paste(source,(x,y),source.getchannel('A'))


def extracted(src,rect,color,kind):
    img=src.crop(rect).convert('RGB')
    rgb=np.asarray(img,dtype=np.float32)
    if kind=='black':
        alpha=(245-np.mean(rgb,axis=2))/205
    elif kind=='blue':
        alpha=(rgb[:,:,2]-rgb[:,:,0]-25)/87
        alpha=np.minimum(alpha,(183-rgb[:,:,1])/61)
    elif kind=='white':
        alpha=(rgb[:,:,1]-125)/104
        alpha=np.minimum(alpha,(rgb[:,:,0]-128)/95)
        if rect[1]<240:
            alpha=np.minimum(alpha,(rgb[:,:,1]-165)/65)
        if rect[0]>1540:
            alpha=np.minimum((rgb[:,:,1]-102)/79,(rgb[:,:,0]-56)/121)
    elif kind=='flower':
        alpha=(rgb[:,:,0]-162)/51
    else:
        raise ValueError(kind)
    if color:
        img=Image.new('RGB',img.size,color)
    img.putalpha(Image.fromarray(np.clip(alpha*255,0,255).astype('uint8')))
    return img


def reg(text,color):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',120)
    img=Image.new('RGBA',(1200,220))
    ImageDraw.Draw(img).text((5,8),text,fill=color,font=font)
    return img.crop(img.getbbox())


def glyphs(mark,star,split):
    # On the right the physical order remains nose to tail, so undo only the
    # mirroring of individual Chinese glyphs imposed by the side projection.
    if not star:return mark
    result=Image.new('RGBA',mark.size)
    for x,y in zip(split,split[1:]):
        piece=ImageOps.mirror(mark.crop((x,0,y,mark.height)))
        result.paste(piece,(x,0))
    return result


def tail(canvas,src,code):
    # Positions fitted to the *model* swept fin cross sections and root.
    if code=='CSH':
        mark=extracted(src,(1783,97,1973,203),WHITE,'white')
        stamp(canvas,mark,(23.19,5.67,28.19,8.60))
    else:
        mark=extracted(src,(1837,120,1974,249),None,'flower')
        stamp(canvas,mark,(24.61,4.85,28.29,8.47))


def shanghai(canvas,src,star):
    # Paint curves are in metres in the Winglight mesh frame. They carry
    # through the fairings, belly UV split and vertical fin on both sides.
    leading=bez([(6.2,-1.23),(11.8,-.84),(17.9,1.22),(20.34,3.48)])
    shape(canvas,leading+[(20.34,12),(32,12),(32,-1.68)],RED)
    stripe(canvas,bez([(18.14,2.10),(19.85,2.68),(20.31,3.65),(21.32,4.74),
                        (23.5,7.03),(25.64,9.4),(28.03,11.93)]),.26,'#e5e6e7')
    center=bez([(-32,-2.62),(-28,-1.10),(-25,.04),(-19,-.43),
                (-12,-.70),(-5,-2.16),(3,-1.52),
                (11,-1.14),(21,.01),(31,2.5)])
    bottom=bez([(-32,-3.08),(-28,-1.70),(-25,-.49),(-19,-1.02),
                (-11,-1.40),(-7,-2.75),(0,-2.73),
                (13,-2.62),(18,-3.29),(31,-3.55)])
    shape(canvas,center+bottom[::-1],RED)
    stripe(canvas,center,.138,BLACK)
    stripe(canvas,[v for v in center if v[0]>6.4],.205,WHITE)
    stripe(canvas,[(z,y-.116) for z,y in center if z>6.4],.105,BLACK)
    cn=extracted(src,(289,280,571,336),BLACK,'black')
    en=extracted(src,(668,308,931,331),BLACK,'black')
    sky=extracted(src,(146,329,180,361),BLACK,'black')
    dream=extracted(src,(1503,412,1624,438),WHITE,'white')
    stamp(canvas,sky,(-27.44,.28,-26.57,1.15),star)
    stamp(canvas,glyphs(cn,star,[0,60,132,215,282]),(-23.50,1.135,-15.34,2.16))
    stamp(canvas,en,(-11.46,1.29,-3.75,1.72),star)
    stamp(canvas,reg("B-20D8",BLACK),(13.6,1.32,15.6,1.69),star)
    stamp(canvas,dream,(14.00,-1.36,17.51,-.71),star)
    tail(canvas,src,'CSH')


def southern(canvas,src,star):
    # The feather tips wrap over the upper crown and the lower fairing.
    front=bez([(-24.18,1.22),(-20.75,-1.24),(-18.30,2.06),(-10.25,3.24),
               (-8.48,3.49),(-4.40,3.83),(-1.40,3.35),
               (-6.2,2.25),(-10.14,1.70),(-13.8,-1.73),
               (-14.2,-1.97),(-14.65,-2.04),(-15.29,-2.12),
               (-14.97,-1.81),(-14.88,-1.51),(-14.84,-1.25),
               (-15.74,-2.04),(-16.8,-2.29),(-17.94,-2.36),
               (-17.10,-1.88),(-16.70,-1.56),(-16.33,-1.11),
               (-18.76,-2.10),(-19.52,-2.11),(-20.41,-2.11),
               (-19.44,-1.69),(-18.90,-1.33),(-18.53,-.96),
               (-20.87,-1.55),(-22.00,-1.39),(-23.17,-.91),
               (-22.57,-.93),(-21.98,-.82),(-21.72,-.64),
               (-22.95,-.48),(-23.98,-.03),(-24.73,.66),
               (-24.15,.44),(-23.71,.37),(-23.26,.35),
               (-23.49,.57),(-23.9,.84),(-24.18,1.22)])
    shape(canvas,front,BLUE)
    mid=bez([(-15.42,-3.28),(-9.41,-.16),(-6.58,2.63),(3.16,2.53),
             (1.95,2.37),(-.77,2.08),(-1.84,1.68),
             (3.18,.68),(4.37,-.11),(6.25,.25),
             (6.05,-.05),(5.61,-.29),(5.04,-.37),
             (6.03,-.36),(8.15,-1.20),(9.64,-1.16),
             (9.36,-.61),(8.60,-.05),(8.00,.13),
             (10.67,-.40),(13.27,-.39),(14.38,.37),
             (10.93,.27),(6.39,.93),(3.52,2.23),
             (7.13,1.37),(11.38,1.78),(13.67,2.63),
             (13.19,2.14),(12.63,1.88),(12.26,1.77),
             (15.20,2.22),(14.28,2.76),(13.79,2.96),
             (11.67,3.03),(10.63,2.57),(5.04,3.12)])
    shape(canvas,mid+[(3.9,4),(20,4),(20,-4),(-15.42,-4)],BLUE)
    shape(canvas,bez([(3.5,3.08),(8.55,1.75),(16.4,1.30),(21.68,3.83)])+
          [(21.68,4),(3.5,4)],BLUE)
    edge=bez([(5.02,-3.56),(11.45,-1.68),(16.68,.19),(20.31,3.58)])
    shape(canvas,edge+[(20.31,12),(32,12),(32,-4)],CSN)
    stripe(canvas,edge,.185,WHITE)
    stripe(canvas,bez([(20.15,3.40),(22.37,5.82),(25.69,9.50),(28.02,11.91)]),.205,'#d6dfe4')
    cn=extracted(src,(282,300,563,334),'#0d4c89','blue')
    en=extracted(src,(653,306,883,332),'#0d4c89','blue')
    boeing=extracted(src,(464,363,585,393),CSN,'blue')
    dream=extracted(src,(1548,398,1705,430),WHITE,'white')
    mini=extracted(src,(1693,318,1774,330),WHITE,'white')
    stamp(canvas,glyphs(cn,star,[0,39,87,137,190,240,281]),(-23.49,1.23,-15.34,2.01))
    stamp(canvas,en,(-11.68,1.26,-4.65,1.85),star)
    stamp(canvas,boeing,(-18.30,-.44,-14.89,.35),star)
    stamp(canvas,reg("B-20D7",'#0b4a81'),(15.08,1.28,16.28,1.59),star)
    stamp(canvas,dream,(15.89,-1.22,20.20,-.51),star)
    stamp(canvas,mini,(19.47,1.25,21.91,1.52),star)
    tail(canvas,src,'CSN')


def make(code,fn,mesh):
    name='shanghai' if code=='CSH' else 'China_Southern_787-9_Final'
    src=Image.open(SRC/(name+'.webp')).convert('RGB')
    sides=[]
    for star in [False,True]:
        canvas=Image.new('RGB',(W,H),WHITE)
        (shanghai if code=='CSH' else southern)(canvas,src,star)
        sides.append(np.asarray(canvas))
        if star:
            canvas=ImageOps.mirror(canvas)
        canvas.resize((1800,450),Image.Resampling.LANCZOS).save(WORK/f'{code}-view-{star}.png')
    atlas=np.array(Image.open(NEUTRAL).convert('RGB'))
    fn(len(mesh)//3,mesh.ctypes.data,PPM,atlas.shape[0],atlas.ctypes.data,
        sides[0].ctypes.data,sides[1].ctypes.data)
    image=Image.fromarray(atlas)
    out=LIB/f'ex-b789-{code}.png'
    image.save(out,compress_level=4)
    image.crop((0,0,8192,3880)).resize((1800,853),Image.Resampling.LANCZOS).save(WORK/f'{code}-atlas.png')
    print(out.name,image.size,out.stat().st_size,flush=True)


if __name__=='__main__':
    kernel=load_kernel()
    v=np.fromfile(GEO,dtype='<f4').reshape(-1,16)
    for airline in ('CSH','CSN'):
        make(airline,kernel,v)
