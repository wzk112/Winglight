"""Small offline CPU rasterizer. No dependency on Blender or a running display."""
import ctypes, hashlib, subprocess
from pathlib import Path

import numpy as np
from PIL import Image

CACHE = Path(__file__).resolve().parents[2]/'.build/expansion/paint_b77w'
CACHE.mkdir(parents=True, exist_ok=True)
KERNEL = r"""
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

typedef struct { float x,y,z; } XYZ;
typedef struct { float x,y,z,w,nx,ny,nz,pad,r,g,b,a,u,v,tid,part; } Vertex;
typedef struct { uint8_t r,g,b; } RGB;
typedef struct { int w,h; RGB *pix; } Image;
static inline RGB lookup(Image *im, float x, float y) {
    x = fminf(im->w - 1.001f, fmaxf(0, x-0.5f));
    y = fminf(im->h - 1.001f, fmaxf(0, y-0.5f));
    int i = (int)y * im->w + (int)x;
    float fx = x - (int)x, fy = y - (int)y;
    const RGB *p=im->pix+i, *q=p+im->w;
    #define BILINEAR(c) (uint8_t)roundf( (1-fy)*((1-fx)*p[0].c+fx*p[1].c) + fy*((1-fx)*q[0].c+fx*q[1].c) )
    return (RGB){BILINEAR(r), BILINEAR(g), BILINEAR(b)};
}
static inline XYZ axis(Vertex v,int view,int width,int height) {
    return view ? (XYZ){(view<0 ? 37.5f+v.z:37.5f-v.z)*width/75.f,
                          (13.f-v.y)*width/75.f,view*v.x+100.f}
                : (XYZ){v.u*width,v.v*height,fabsf(v.x)+1.f};
}
// Project UV points back onto the 3D exterior or draw a diagnostic side view.
void draw(Vertex *vertices,int count,int view,int width,int height,XYZ *map,
          float *depth,RGB *picture,Image *materials,int engine) {
    for (int i=0;i<count;i+=3) {
        Vertex a=vertices[i],b=vertices[i+1],c=vertices[i+2];
        XYZ A=axis(a,view,width,height),B=axis(b,view,width,height),C=axis(c,view,width,height);
        int x0=fmaxf(0,ceilf(fminf(A.x,fminf(B.x,C.x))-.5f));
        int y0=fmaxf(0,ceilf(fminf(A.y,fminf(B.y,C.y))-.5f));
        int x1=fminf(width-1,floorf(fmaxf(A.x,fmaxf(B.x,C.x))-.5f));
        int y1=fminf(height-1,floorf(fmaxf(A.y,fmaxf(B.y,C.y))-.5f));
        float dx=B.x-A.x,dy=B.y-A.y,ex=C.x-A.x,ey=C.y-A.y,det=dx*ey-ex*dy;
        if(fabsf(det)<1.e-7f) continue;
        float inv=1.f/det;
        int material=(int)a.tid-10, part=(int)a.part;
        for(int y=y0;y<=y1;y++) {
            for(int x=x0;x<=x1;x++) {
                float xx=(x+.5f)-A.x,yy=(y+.5f)-A.y;
                float f=(xx*ey-yy*ex)*inv,g=(yy*dx-xx*dy)*inv,h=1.f-f-g;
                if(f<-.00001f || g<-.00001f || h<-.00001f) continue;
                int j=y*width+x;
                float d=h*A.z+f*B.z+g*C.z;
                if(d<depth[j]) continue;
                depth[j]=d;
                #define LERP(p) (h*a.p+f*b.p+g*c.p)
                if(!view) {
                    map[j]=(XYZ){LERP(x),LERP(y),LERP(z)};
                    continue;
                }
                RGB rgb=(RGB){195,198,203};
                if(material>=0 && materials[material].pix)
                    rgb=lookup(materials+material,LERP(u)*materials[material].w,LERP(v)*materials[material].h);
                if(part==5||part==13) rgb=(RGB){25,40,49};
                if(part==8||part==12) rgb=(RGB){151,159,172};
                float light=.84f+.14f*LERP(ny)*(view*LERP(nx)>0?1:-1);
                picture[j]=(RGB){rgb.r*light,rgb.g*light,rgb.b*light};
            }
        }
    }
}
void bleed(XYZ *map,int width,int height,float *depth,int radius) {
    // Extend paint beyond island boundaries for bilinear/mip filtering.
    for(int k=0;k<radius;k++) {
        float limit=-k-.5f;
        for(int y=0;y<height;y++) for(int x=0;x<width;x++) {
            int i=y*width+x;
            if(depth[i]!=0.f) continue;
            int n=-1;
            #define PICK(j) if(depth[j]!=0.f && depth[j]>limit) n=j
            if(x>0){ PICK(i-1); }
            if(x+1<width){ PICK(i+1); }
            if(y>0){ PICK(i-width); }
            if(y+1<height){ PICK(i+width); }
            if(n>=0) { map[i]=map[n];depth[i]=-k-1; }
        }
    }
}
void apply(RGB *out,int count,XYZ *map,Image *sides,int engine) {
    for(int i=0;i<count;i++) {
        XYZ p=map[i];
        if(p.y<-90) continue;
        int side=p.x>0;
        RGB c;
        if(engine) {
            // GE90 logo center for each side of the nacelles.
            float u=(p.z+36.93f-27.78f)/.84f+.5f,v=(-p.y-2.83f)/.84f+.5f;
            if(u<=0||v<=0||u>=1||v>=1) continue;
            if(p.x>0) u=1.f-u;
            c=lookup(sides,u*sides[0].w,v*sides[0].h);
        } else c=lookup(sides+side,100.f*(36.93f+p.z),100.f*(13.f-p.y));
        RGB b=out[i];
        #define MIX(k) (uint8_t)((b.k*c.k+127)/255)
        // Keep door instructions and markings over the livery.
        if(b.r>170 && b.g<130 && b.b<130) continue;
        out[i]=(RGB){MIX(r),MIX(g),MIX(b)};
    }
}
"""
def library():
    lib=CACHE/('raster-'+hashlib.sha256(KERNEL.encode()).hexdigest()[:16]+'.so')
    if not lib.is_file():
        subprocess.run(['cc','-std=c99','-O3','-ffp-contract=off','-shared','-fPIC','-x','c','-','-o',str(lib)],check=True,input=KERNEL.encode())
    return ctypes.CDLL(str(lib))

def ptr(a):
    assert a.flags.c_contiguous
    return ctypes.c_void_p(a.ctypes.data)

class Source(ctypes.Structure):
    _fields_=[('w',ctypes.c_int),('h',ctypes.c_int),('img',ctypes.c_void_p)]
def sources(images):
    return (Source*len(images))(*(Source(a.shape[1],a.shape[0],ptr(a)) if a is not None else Source() for a in images))

def uv_map(v,w,h,bleed=5):
    assert v.shape[1]==16 and v.dtype==np.float32 and len(v)%3==0
    xyz=np.full((h,w,3),-100,dtype=np.float32)
    depth=np.zeros((h,w),np.float32)
    lib=library()
    lib.draw(ptr(v),len(v),0,w,h,ptr(xyz),ptr(depth),None,None,0)
    if bleed: lib.bleed(ptr(xyz),w,h,ptr(depth),bleed)
    return xyz

def apply(xyz,base,paint,engine=False):
    out=np.array(base,dtype=np.uint8,order='C',copy=True)
    assert xyz.shape==out.shape and out.shape[2]==3
    images=[np.asarray(pic.convert('RGB')) for pic in paint]
    library().apply(ptr(out),out.size//3,ptr(xyz),sources(images),int(engine))
    return Image.fromarray(out)

def preview(v,textures,view=-1,w=3600):
    h=int(.25*w)
    rgb=np.full((h,w,3),(171,192,210),np.uint8)
    depth=np.zeros((h,w),np.float32)
    images=[np.asarray(Image.open(f).convert('RGB')) if f else None for f in textures]
    library().draw(ptr(v),len(v),view,w,h,None,ptr(depth),ptr(rgb),sources(images),0)
    return Image.fromarray(rgb)
