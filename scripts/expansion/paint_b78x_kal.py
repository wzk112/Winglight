"""HL8515 delivery-era Korean Air over the FlightGear 787-10's actual UVs.

The neutral and donor images retain their original GPLv2 notices. See
ThirdParty/Expansion/paint_b78x_kal/NOTES.md. Regenerate on macOS from
the Winglight repository root, using the project asset Python environment.
"""
import ctypes as ct
from hashlib import sha256
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / 'Sources/Winglight/Resources'
L = R / 'Liveries'
SRC = ROOT / 'ThirdParty/Expansion/paint_b78x_kal'
TMP = ROOT / '.build/expansion/paint_b78x_kal'
BLUE, NAVY, RED = (140,214,242), (26,59,135), (219,30,45)
S = 144   # pixels per metre on each orthographic design plane
AA = Image.Resampling.LANCZOS

# Rasterize each of the split UV islands. A separate design plane for each
# side avoids reversing the lettering at the crown and on starboard.
C_SOURCE = r"""
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char byte;
static inline int lim(int i,int n){return i<0?0:i>=n?n-1:i;}
static inline void sample(byte *p, byte *tex, int w, int h, float x, float y){
    x=fminf(fmaxf(x-0.5f,0),w-1.01f); y=fminf(fmaxf(y-0.5f,0),h-1.01f);
    int i=(int)x,j=(int)y; float u=x-i,v=y-j;
    byte *s=tex+3*(i+j*w);
    for(int ch=0;ch<3;++ch,++s)
        p[ch]=roundf((s[0]*(1-u)+s[3]*u)*(1-v)+(s[w*3]*(1-u)+s[w*3+3]*u)*v);
}
void paint(float *g, int n, byte *dest, int w, int h, byte *port, byte *starboard, int scale) {
    byte *mask=calloc(w*h,1);
    for(int i=0;i<n;i+=3){
        float *a=g+i*16,*b=a+16,*c=b+16;
        if(a[14]!=10 || (a[15]!=1 && a[15]!=3)) continue;
        float x0=a[12]*w, y0=a[13]*w, x1=b[12]*w, y1=b[13]*w, x2=c[12]*w, y2=c[13]*w;
        float ax=x1-x0,bx=x2-x0,ay=y1-y0,by=y2-y0,det=ax*by-ay*bx;
        if(fabsf(det)<1e-7f)continue;
        int l=lim(floorf(fminf(fminf(x0,x1),x2)),w),r=lim(ceilf(fmaxf(fmaxf(x0,x1),x2)),w);
        int t=lim(floorf(fminf(fminf(y0,y1),y2)),h),d=lim(ceilf(fmaxf(fmaxf(y0,y1),y2)),h);
        for(int y=t;y<=d;++y)for(int x=l;x<=r;++x){
            float u=((x+.5f-x0)*by-(y+.5f-y0)*bx)/det, v=((y+.5f-y0)*ax-(x+.5f-x0)*ay)/det;
            if(u<-.0001f || v<-.0001f || u+v>1.0001f)continue;
            float q=1.f-u-v;
            float side=q*a[0]+u*b[0]+v*c[0],up=q*a[1]+u*b[1]+v*c[1],aft=q*a[2]+u*b[2]+v*c[2];
            sample(dest+(y*w+x)*3,side<0?port:starboard,70*scale,17*scale,(35+aft)*scale,(13-up)*scale);
            mask[y*w+x]=1;
        }
    }
    // Bleed texture edges into gutters only. Do not tint unoccupied UV space.
    for(int pass=1;pass<=12;pass++)for(int y=0;y<h;++y)for(int x=0;x<w;++x){
        int i=y*w+x; if(mask[i]) continue;
        int steps[]={x?i-1:i,x<w-1?i+1:i,y?i-w:i,y<h-1?i+w:i};
        for(int k=0;k<4;++k)if(mask[steps[k]]==pass) {
            memcpy(dest+i*3,dest+steps[k]*3,3);mask[i]=pass+1;break;
        }
    }
    free(mask);
}
"""

def asset(path,digest):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f"Source checksum mismatch: {path}")
    return Image.open(path).convert('RGB')

def rasterizer():
    TMP.mkdir(exist_ok=True,parents=True)
    lib=TMP/'native-paint.dylib'
    subprocess.run(['cc','-O3','-shared','-fPIC','-x','c','-','-o',str(lib),'-lm'],
                   input=C_SOURCE.encode(),check=True)
    return ct.CDLL(str(lib))

def emblem(side=480, rim=True):
    # Taegeuk on the original 1984-2025 livery, including the white ribbon.
    d=side*3
    img=Image.new('RGBA',(d,d))
    pen=ImageDraw.Draw(img)
    if rim:
        pen.ellipse((0,0,d-1,d-1),(190,193,197,255))
    k=round(d*(.035 if rim else .004))
    pen.ellipse((k,k,d-k-1,d-k-1),(254,253,252,255))
    # Two curved lobes. The second follows the same path rotated through
    # 180 degrees. The white visible in between follows the sweep of both.
    t=np.linspace(0,1,140)[:,None]
    def arc(a,b,c,e):
        a,b,c,e=(np.array(v) for v in [a,b,c,e])
        return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*e
    angle=np.linspace(np.pi*1.14,np.pi*2.044,400)
    edge=np.stack([.5+np.cos(angle)*.5,.5+np.sin(angle)*.5],axis=1)
    boundary=np.vstack([edge,
        arc(edge[-1],(.98,.04),(.47,.11),(.47,.418)),
        arc((.47,.418),(.47,.729),(-.048,.694),edge[0])])
    for path,color in [(boundary,RED),(1-boundary,NAVY)]:
        pen.polygon([tuple(pt) for pt in (path*(d-2*k-1)+k)],fill=color)
    return img.resize((side,side),AA)

def decal_from_plane(donor,rect,bg,source_ink,ink=NAVY):
    a=np.asarray(donor.crop(rect),dtype=np.float32)
    vec=np.array(source_ink)-np.array(bg)
    opacity=np.clip(((a-bg)@vec)/(vec@vec),0,1)
    opacity=np.clip((opacity-.07)/.88,0,1)
    img=Image.new('RGBA',opacity.shape[::-1],ink)
    img.putalpha(Image.fromarray(np.uint8(opacity*255)))
    return img

def wordmark(src):
    # Isolate outlines and restore the bicolour O. Render each side to
    # independent islands, including the crown slice above door 2.
    img=decal_from_plane(src,(226,836,534,875),(149,214,235),(0,83,156))
    img=img.resize((308*10,390),Image.Resampling.BICUBIC)
    opacity=img.getchannel('A').point(lambda v:max(0,min(255,(v-84)*3))).filter(ImageFilter.GaussianBlur(1.8))
    img.putalpha(opacity)
    logo=emblem(361,False)
    img.alpha_composite(logo,(375,18))
    return img

def lettering(txt,color=NAVY,font="Arial.ttf",tracking=0):
    face=ImageFont.truetype('/System/Library/Fonts/Supplemental/'+font,144)
    im=Image.new('RGBA',(int(face.getlength(txt)+len(txt)*(tracking+20)),240))
    d=ImageDraw.Draw(im)
    x=12
    for c in txt:
        d.text((x,2),c,fill=color,font=face)
        x+=face.getlength(c)+tracking
    return im.crop(im.getbbox())

def taegeukgi():
    a=Image.new('RGBA',(300,200),'white')
    d=ImageDraw.Draw(a)
    d.ellipse((100,50,200,150),RED)
    d.pieslice((100,50,200,150),0,180,NAVY)
    d.ellipse((100,75,150,125),RED);d.ellipse((150,75,200,125),NAVY)
    a.paste(a.rotate(-33,resample=Image.Resampling.BICUBIC).crop((99,49,201,151)),(99,49))
    for cx,cy,degs,split in [(60,40,-33,0),(240,40,33,5),(60,160,33,2),(240,160,-33,7)]:
        elem=Image.new('RGBA',(80,80))
        pen=ImageDraw.Draw(elem)
        for j in range(3):
            x=23+j*13
            pen.rectangle((x,14,x+8,66),'black')
            if split&(1<<j):pen.rectangle((x,38,x+8,42),'white')
        a.alpha_composite(elem.rotate(degs,resample=Image.Resampling.BICUBIC),(cx-40,cy-40))
    return a

def design(mark,skyteam,hangul,reverse):
    im=Image.new('RGB',(70*S,17*S),(253,253,252))
    d=ImageDraw.Draw(im)
    def xy(z,y):return (round((35+z)*S),round((13-y)*S))
    def place(img,z,y,w,h):
        obj=img.resize((round(w*S),round(h*S)),AA)
        if reverse:obj=obj.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        im.paste(obj,xy(z-w/2,y+h/2),obj.getchannel('A'))
    d.rectangle((0,0,*xy(35,.0)),BLUE)
    d.rectangle((*xy(-35,.0),*xy(35,-.69)),(193,195,194))
    # Narrow, unpainted strip along the exposed fin leading edge.
    d.polygon([xy(21.94,2.76),xy(23.66,4),xy(30.75,11.50),
               xy(31.04,11.50),xy(23.98,4),xy(22.8,2.86)],fill=(224,224,219))
    place(mark,-15.61,1.89,14.63,1.51)
    place(skyteam,-30.05,.80,1.05,1.02)
    place(hangul,-29.81,-1.055,2.58,.375)
    place(lettering('BOEING 787-10',font='Arial Bold Italic.ttf',tracking=9),
          18.68,1.41,2.46,.161)
    place(lettering('DREAMLINER',(139,142,147),'Arial Italic.ttf',15),
          17.55,-1.39,3.26,.24)
    place(lettering('HL8515',tracking=5),24.56,3.20,1.53,.359)
    place(emblem(),28.59,6.06,3.49,3.56)
    place(taegeukgi(),31.35,10.98,.76,.497)
    return im

def main():
    project=rasterizer().paint
    project.argtypes=[ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_int]
    project.restype=None
    neutral=asset(SRC/'787-10.png','aac66bb5016d6ba90c83ec71ab5020bf59e7bb31500e1049642a81653ec65963')
    engine=asset(L/'787-2a8774bd162d54.png','0c9b0403638681a6f9c246f9c2893853c810fca0a9721dce6288c3b10bd263bb')
    a333=asset(L/'330-7ffc2e39a0ede0.png','9c13ed2dc404e83e3f5f69a7dd28ec56027eec8d829522d9c6230af126c69db6')
    b738=asset(L/'boeing-KAL.png','f8db826ed28b09ca6870400513c993e4a31bf76239465c8b94f096aa1a88d9d8')
    mark=wordmark(a333)
    skyteam=decal_from_plane(b738,(284,282,340,329),(137,202,211),(24,59,120))
    hangul=decal_from_plane(b738,(477,360,551,372),(231,231,231),(0,0,132))
    mesh=np.memmap(R/'Models/b78x-genx.mesh',dtype='<f4',mode='r').reshape(-1,16)
    sides=[np.asarray(design(mark,skyteam,hangul,s)) for s in (False,True)]
    # UV atlas uses full width and only the first 0.475 of V for cabin + fin.
    w=neutral.width
    h=3850
    paint=np.full((h,w,3),255,dtype='uint8')
    project(mesh.ctypes.data,len(mesh),paint.ctypes.data,w,h,
            sides[0].ctypes.data,sides[1].ctypes.data,S)
    del sides
    # Preserve the paint kit's rivets, window openings, seams, and door details.
    # White door framing is characteristic of the delivery-era Korean livery.
    for start in range(0,h,128):
        stop=min(start+128,h)
        strip=np.array(neutral.crop((0,start,w,stop)))
        out=np.uint8(np.rint((strip.astype('f')/255.0)*paint[start:stop]))
        for x,y in [(158,12.5),(414,12.5),(679.4,12.5),(914.5,12.5),
                    (90,158.7),(325.4,158.7),(590.6,158.7),(846.7,158.7)]:
            l,b,r,t=round(x*8),round(y*8),round((x+21)*8),round((y+31.7)*8)
            if b>=stop or t<start:continue
            sel=np.s_[max(0,b-start-2):min(stop-start,t-start+2),l-2:r+2]
            p=strip[sel]
            frame=(p[:,:,0]>=140)&(p[:,:,0]<=202)&(np.ptp(p,axis=2)<5)
            out[sel][frame]=[235,242,242]
        neutral.paste(Image.fromarray(out),(0,start))
    # Registration suffix on the nose gear doors.
    for k,y in enumerate((269.15,276.78)):
        badge=lettering('515').resize((64,36),AA)
        if k: badge=badge.transpose(Image.Transpose.ROTATE_180)
        neutral.paste(badge,(593,round(8*y)),badge)
    neutral.save(L/'ex-b78x-KAL.png')
    # UVs fitted independently on the exterior side of each GEnx nacelle.
    # The second engine island is vertically inverted.
    icon=emblem(227)
    for y in (895.6,194.1):
        flag=icon if y>500 else icon.transpose(Image.Transpose.ROTATE_180)
        engine.paste(flag,(round(102.4*4-113.5),round(y*4-113.5)),flag)
    engine.save(L/'ex-b78x-KAL-engine.png')

if __name__=='__main__': main()
