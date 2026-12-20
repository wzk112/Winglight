"""Cebu Pacific A330-900. Native A330 UV and hand-drawn 2016-scheme markings.
GPL-2.0-only. Reference and attribution in ThirdParty/Expansion/paint_a339_ceb/NOTES.md.
"""
from pathlib import Path
from hashlib import sha256
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'ThirdParty/Expansion/paint_a339_ceb'
LIBRARY=ROOT/'Sources/Winglight/Resources/Liveries'
QA=ROOT/'.build/expansion/paint_a339_ceb'
YELLOW='#FFCB08'
BLUE='#0076C8'
AQUA='#00ADA9'
SKY='#4BB9EB'
S=4
OUT=2
def path(segments):
    """Sample lines and cubic Bézier strokes in atlas coordinates."""
    points=[segments[0]]
    for entry in segments[1:]:
        if len(entry)==2:points.append(entry);continue
        a,b=points[-1]
        x,y,u,v,w,z=entry
        for i in range(1,51):
            t=i/50
            m=1-t
            points.append((a*m**3+3*x*m*m*t+3*u*m*t*t+w*t**3,
                           b*m**3+3*y*m*m*t+3*v*m*t*t+z*t**3))
    return points

def wordmark():
    """Draw the rounded lowercase wordmark. Letterforms have individually cut counters."""
    mask=Image.new('L',(1670*2,252*2))
    d=ImageDraw.Draw(mask)
    def glyph(dx,points,fill=255):
        d.polygon([((dx+x)*2,(y+44)*2) for x,y in path(points)],fill=fill)
    for offset in [0,1074,1526]:
        glyph(offset,[(141,13),(137,22,134,27,130,31),(113,24,103,22,89,22),
                      (60,22,46,37,46,67),(46,97,59,107,90,107),
                      (108,107,118,104,130,99),(137,102,141,111,139,119),
                      (128,129,105,135,79,135),(26,135,0,116,0,67),
                      (0,19,30,-1,83,-1),(107,-1,125,3,141,13)])
    glyph(152,[(145,66),(46,66),(45,92,55,106,91,106),(109,106,125,101,134,98),
               (140,100,143,108,142,117),(128,130,99,135,75,135),
               (22,135,0,110,0,67),(0,22,27,-1,80,-1),(132,-1,150,15,145,66)])
    glyph(152,[(45,47),(47,27,57,19,78,19),(98,19,107,28,106,47)],0)
    for offset,descender in [(322,False),(734,True)]:
        left=[(0,-40),(21,-40),(38,-40,45,-38,45,-28),(45,7)] if not descender else [(0,1),(24,1),(35,1,41,4,42,10)]
        right=[(46,124),(38,133,27,133,2,133),(0,133)] if not descender else [(45,124),(45,204),(0,204)]
        glyph(offset,left+[(62,-1,76,-2,93,-2),(136,-2,154,14,154,59),
                           (154,108,134,135,86,135),(66,135,55,131,46,124)]+right)
        glyph(offset,[(45,36),(51,26,64,22,76,22),(98,22,108,32,108,64),
                      (108,93,99,107,76,107),(62,107,52,103,45,98)],0)
    glyph(501,[(0,0),(22,0),(36,0,45,3,45,13),(45,82),(45,98,50,106,70,106),
               (86,106,96,103,104,95),(104,0),(126,0),(140,0,149,4,149,13),
               (149,132),(134,132),(114,132,109,129,104,120),
               (90,131,74,135,54,135),(12,135,0,121,0,92)])
    glyph(906,[(6,12),(24,2,51,-1,76,-1),(128,-1,140,10,140,44),
               (140,103),(140,115,142,124,145,131),(116,135,105,134,100,121),
               (88,130,70,135,48,135),(15,135,0,122,0,92),
               (0,54,30,44,98,43),(98,26,91,19,67,19),(46,19,29,22,14,30)])
    glyph(906,[(98,64),(56,64,42,71,42,88),(42,102,49,108,65,108),(78,108,93,103,98,96)],0)
    for offset in [1234,1450]:
        glyph(offset,[(0,0),(16,0),(37,0,45,4,45,18),(45,132),(27,132),
                      (6,132,0,128,0,111)])
        d.ellipse((offset*2,4,2*(offset+46),45),fill=255)
    glyph(1310,[(0,132),(0,5),(0,-30,21,-43,74,-43),(98,-43,110,-41,121,-38),
                (119,-23),(105,-25,97,-25,83,-25),(54,-25,45,-20,45,0),
                (104,0),(104,20),(45,20),(45,132)])
    result=Image.new('RGBA',mask.size,BLUE)
    result.putalpha(mask)
    result=result.crop(mask.getbbox())
    QA.mkdir(parents=True,exist_ok=True)
    result.save(QA/'wordmark.png')
    return result

def type_mask(text):
    fonts=[Path('/System/Library/Fonts/Supplemental/Arial.ttf'),
           Path('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf')]
    font=ImageFont.truetype(str(next(f for f in fonts if f.is_file())),160)
    tile=Image.new('L',(2200,245))
    ImageDraw.Draw(tile).text((5,5),text,fill=255,font=font)
    return tile.crop(tile.getbbox())

def paint():
    word=wordmark()
    src=SOURCE/'343_blank.png'
    assert sha256(src.read_bytes()).hexdigest()=='93ca24e8e3043eee1ec7e31dae78af09f2b4506409f6d9e104faef3e7ba969db'
    donor=LIBRARY/'330-fa6ad0160cff1b.png'
    assert sha256(donor.read_bytes()).hexdigest()=='6381170032a9b511b2c79c144123cc2bcff1b8cbf50e15525e21ae3f77c4926f'
    flags=Image.open(donor).convert('RGB')
    template=Image.open(src).convert('RGB')
    picture=Image.new('RGB',(2048*S,1024*S),'white')
    d=ImageDraw.Draw(picture)
    def box(x,y,r,b):
        a,b1=uv(x,y); c,d1=uv(r,b)
        return min(a,c),b1,max(a,c),d1
    def shape(colour,*points):
        d.polygon([uv(x,y) for x,y in path(points)],fill=colour)
    def text(text,rect):
        mask=type_mask(text)
        a,b,c,f=box(*rect)
        picture.paste('#292F34',(a,b,c,f),mask.resize((c-a,f-b),Image.Resampling.LANCZOS))
    for port in (False,True):
        def uv(x,y):
            return (round((2046-x if port else x)*S),round((y+(486 if port else 0))*S))
        # White curve on the yellow vertical stabilizer. Taper into the root.
        shape(YELLOW,(0,32),(314,32),(314,277),(408,305),
              (535,407,676,471,890,474),(1340,477,1757,519,1897,455),
              (1926,483,2010,479,2055,489),(2055,530),(1455,530),
              (1439,547),(658,547),(0,433))
        shape('white',(0,37),(48,37),(91,172,203,270,369,324),
              (213,309,102,227,0,148))
        # Lighter blue upper feather, two blue streamers and teal sea eagle.
        shape(SKY,(274,362),(329,394,407,403,498,399),
              (382,452,246,446,274,362))
        shape(SKY,(0,347),(141,361),(148,421,282,510,526,421),
              (447,471,422,482,363,551),(0,470))
        shape(SKY,(380,542),(408,505,450,471,490,451),(471,475,466,513,469,542))
        shape(AQUA,(503,397),(595,354,720,356,680,399),
              (680,386,654,386,632,394),(605,400,601,396,606,391),
              (576,388,542,391,503,397))
        shape(AQUA,(493,534),(513,441,775,347,726,454),
              (725,407,602,463,563,545))
        # Old RR atlas regions retained, while neo nacelle/winglets use slot 15.
        shape(YELLOW,(352,66),(933,66),(933,228),(352,228))
        # Titles are readable left to right on both sides; letters overlap L2/R2.
        a,b,c,f=box(1300,355,1817,431)
        title=word.resize((c-a,f-b),Image.Resampling.LANCZOS)
        picture.paste(title,(a,b),title.getchannel('A'))
        # Keep latches visible through the letters on doors.
        for rect in [(1449,361,1490,433),(406,357,451,433)]:
            d.rounded_rectangle(box(*rect),radius=5*S,outline='#F5F7F8',width=2*S)
        text('RP-C3908',(328,363,399,371))
        flag=flags.crop((94,922,134,942) if port else (1913,437,1953,457))
        a,b,c,f=box(1920,411,1948,425)
        picture.paste(flag.resize((c-a,f-b),Image.Resampling.LANCZOS),(a,b))
        if port:text('AIRBUS A330neo',(1909,428,1963,434))
    size=(2048*OUT,1024*OUT)
    original=template.resize(size,Image.Resampling.LANCZOS)
    colour=picture.resize(size,Image.Resampling.LANCZOS)
    # Use an explicit mask to keep the cabin windows dark, with a white keyline.
    for x1,y1,x2,y2 in [(457,380,874,408),(1499,387,1787,408),
                         (1303,387,1380,408),(253,873,540,894),
                         (1170,866,1590,894),(671,873,751,894)]:
        bounds=tuple(v*OUT for v in (x1,y1,x2,y2))
        local=original.crop(bounds).convert('L')
        glass=local.point(lambda n:255 if n<185 else 0)
        rim=glass.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(.6))
        colour.paste('white',bounds,rim)
    # Preserve attachment plates. Subdue the old thick metal band on the
    # leading edge and the diagram-like fairing outline on the paint kit.
    for x1,y1,x2,y2 in [(70,42,450,337),(1596,528,1976,823),
                         (802,430,1422,542),(620,917,1245,1024)]:
        bounds=tuple(v*OUT for v in (x1,y1,x2,y2))
        section=original.crop(bounds)
        fade=section.convert('L').point(lambda n:190 if 42<n<215 else 0)
        original.paste('white',bounds,fade)
    for x1,y1,x2,y2 in [(123,337,225,402),(1821,823,1923,888)]:
        bounds=tuple(v*OUT for v in (x1,y1,x2,y2))
        metal=original.crop(bounds).convert('L').point(lambda n:255 if n<226 else 0)
        colour.paste('white',bounds,metal)
    # Keep thin native lines, remove black outside UV islands to prevent mip seams.
    colour=ImageChops.multiply(colour,original)
    raw=np.array(colour)
    invalid=np.max(np.array(original),axis=2)<35
    for _ in range(6):
        for dim,step in ((0,1),(1,1),(0,-1),(1,-1)):
            iy,ix=np.nonzero(invalid & ~np.roll(invalid,step,axis=dim))
            raw[iy,ix]=raw[(iy-step*(1-dim))%size[1],(ix-step*dim)%size[0]]
            invalid[iy,ix]=False
    target=LIBRARY/'ex-a339-ceb.png'
    Image.fromarray(raw).save(target)
    print(target, size,sha256(target.read_bytes()).hexdigest())
if __name__=='__main__':
    paint()
