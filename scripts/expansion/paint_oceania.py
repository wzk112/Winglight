"""Paint and verify the Auckland and Melbourne fleet. Uses the Winglight 1.9 resource pack."""
import argparse
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from integrate import (ROOT, CAT, CORE, PAINT, MODELS, GEOMETRY, EXTRA, check_row,
                       check_assembly, csv_data, dump, load, require)
from oceania import FRAMES
from paint_b77_kernel import uv_map
from paint_b789_na import text
from paint_b789_oceania import prep
from paint_japan import describe, pixels, mesh_vertices
import paint_b38m as max8
import paint_b789_cn as dreamliner

PROVENANCE = 'ThirdParty/Expansion/oceania/NOTES.md'
WORK = ROOT/'.build/oceania'
ART = ROOT/'ThirdParty/Expansion'
WHITE, INK, RED, SILVER = '#f8fafb','#13171c','#e10920','#bdc4ca'
ORANGE, PURPLE, YELLOW = '#ff551a','#4d1685','#ffcd02'
REX = '#073880'
RESAMPLE = Image.Resampling.LANCZOS
N = 4096
LABELS = {
    'ANZ':('新西兰航空','Air New Zealand','大洋洲'),
    'QFA':('澳洲航空','Qantas','大洋洲'),
    'UAE':('阿联酋航空','Emirates','亚洲与中东'),
    'QLK':('澳航支线','QantasLink','大洋洲'),
    'RXA':('雷克斯航空','Rex Regional Express','大洋洲'),
    'JST':('捷星航空','Jetstar Airways','大洋洲'),
    'VOZ':('维珍澳洲航空','Virgin Australia','大洋洲'),
    'DHL':('敦豪快递','DHL Express','欧洲'),
    'FDX':('联邦快递','FedEx Express','美洲'),
    'TMN':('塔斯曼货运航空','Tasman Cargo Airlines · DHL','大洋洲'),
}
PLAN = [
    ('at76-pw127','ANZ','ZK-MVA','ATR 72-600 · 六叶桨'),
    ('dh8c-pw123','ANZ','ZK-NEA','Q300 · 四叶桨'),
    ('a388-trent900','QFA','VH-OQA','A380-800 · Trent 900'),
    ('a388-trent900','UAE','A6-EVA','A380-800 · Trent 900'),
    ('dh8d-pw150','QLK','VH-QOA','Q400 · 六叶桨'),
    ('sf34-ct7','RXA','VH-ZLA','Saab 340B · 四叶桨'),
    ('b763f-cf6','DHL','','767-300F · DHL 黄红涂装'),
    ('b763f-cf6','QFA','VH-EFR','767-300F · 澳航货运 · 历史涂装'),
    ('b763f-cf6','FDX','','767-300F · 联邦快递'),
    ('b763f-cf6','TMN','','767-300F · 塔斯曼货运 DHL 合作涂装'),
    ('a223-pw1500g','QLK','VH-X4B','A220-300 · 标准支线涂装'),
    ('b788-genx','JST','VH-VKA','787-8 · GEnx-1B'),
    ('b38m-leap-voz','VOZ','VH-8IA','737 MAX 8 · LEAP-1B'),
    ('e190-cf34','QLK','VH-UZD','E190 · Alliance 代飞涂装'),
    ('boeing','RXA','VH-REX','737-800 · 历史涂装'),
    ('a20n-pw','ANZ','ZK-NHA','A320neo · PW1100G'),
    ('a21n-pw-acf','ANZ','ZK-NNA','A321neo · PW1100G · ACF'),
]


def tinted(alpha,color):
    art = Image.new('RGBA',alpha.size,color)
    art.putalpha(alpha)
    return art.crop(alpha.getbbox())


@lru_cache(None)
def logo(name):
    ref = ART/'paint_b789_oceania'
    if name=='ANZ':
        sheet = Image.open(ref/'ANZ2.png')
        # Suppress the pale outlines of a door over the original lettering.
        return tinted(sheet.crop((956,1704,1995,1795)).convert('L').point(lambda p:(130-p)*2.65),INK)
    if name=='fern':
        raw = prep(Image.open(ref/'ANZ2.png').convert('RGB'),'ANZ')[0]
        a = Image.fromarray(raw[16:395,2936:3580]).convert('L')
        d = ImageDraw.Draw(a)
        for rect in [(0,0,100,58),(530,184,643,223),(396,158,493,209)]:
            d.rectangle(rect,0)
        d.polygon([(246,378),(409,320),(594,275),(644,252),(644,379)],0)
        d.polygon([(577,0),(643,0),(643,11),(577,10)],0)
        return tinted(a.point(lambda p:min(255,p*1.14)),WHITE)
    if name=='koru':
        mask = Image.open(ref/'ANZ2.png').crop((3650,1238,3962,1540)).convert('L')
        d = ImageDraw.Draw(mask)
        d.polygon([(0,0),(151,0),(0,167)],0)
        d.polygon([(312,91),(312,302),(219,302)],0)
        return tinted(mask,WHITE)
    if name=='QFA':
        src = Image.open(ref/'QFA-100.png')
        return tinted(src.crop((1409,1714,1982,1779)).convert('L').point(lambda p:(112-p)*3.35),INK)
    if name=='roo':
        # Isolate the silver and white kangaroo inside the red tail.
        mask = Image.open(ref/'QFA-100.png').crop((3539,1276,3990,1642)).convert('RGB').getchannel('G')
        d = ImageDraw.Draw(mask)
        d.polygon([(0,0),(304,0),(0,219)],0)
        d.polygon([(451,0),(451,366),(299,366)],0)
        d.polygon([(0,329),(451,389),(451,400),(0,400)],0)
        d.rectangle((0,170,13,245),0)
        return tinted(mask,WHITE)
    if name=='UAE':
        src = Image.open(PAINT/'777-b7b3fcdb6924ef.png')
        a = np.array(src.crop((811,517,2990,813)).convert('RGB'),float)
        return tinted(Image.fromarray(np.clip((a[:,:,0]-a[:,:,2])*2.2,0,255).astype('uint8')),'#c19b48')
    if name=='VOZ':
        src = Image.open(PAINT/'boeing-VOZ.png')
        a = np.array(src.crop((1704,1617,2037,2048)).convert('RGB'),float)
        return tinted(Image.fromarray(np.clip((a[:,:,0]-a[:,:,1])*2.0,0,255).astype('uint8')),'#d70928')
    if name=='RXA':
        a = Image.new('RGBA',(980,450))
        d = ImageDraw.Draw(a)
        d.arc((45,25,935,590),194,340,fill=ORANGE,width=31)
        a.alpha_composite(text('REX',REX,'Arial Black').resize((825,280),RESAMPLE),(75,119))
        d.polygon([(622,429),(899,54),(978,54),(702,429)],ORANGE)
        return a.crop(a.getbbox())
    raise KeyError(name)


def curve(*points):
    t = np.linspace(0,1,48)[:,None]
    return ((1-t)**3*points[0]+3*t*(1-t)**2*points[1]+3*t**2*(1-t)*points[2]+t**3*points[3]).tolist()


class Side:
    """Shared nose station, elevation and independent reading order for each side."""
    def __init__(self, im,side,scale,origin,level):
        self.im,self.side,self.scale,self.origin,self.level = im,side,scale,origin,level
        self.draw = ImageDraw.Draw(im)

    def at(self,s,y):
        return round(self.origin+s*self.scale),round(self.level-y*self.scale)

    def shape(self,pts,color):
        self.draw.polygon([self.at(*p) for p in pts],fill=color)

    def line(self,pts,color,width=.012):
        self.draw.line([self.at(*p) for p in pts],color,max(1,round(width*self.scale)),joint='curve')

    def mark(self,art,s,y,w,h,read=True,angle=0):
        item = art.resize((round(w*self.scale),round(h*self.scale)),RESAMPLE)
        if self.side and read:
            item = ImageOps.mirror(item)
        if angle:
            item = item.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        x,v = self.at(s,y)
        self.im.paste(item,(x-item.width//2,v-item.height//2),item)

    def label(self,name,x,y,w,h,color=INK,font='Arial Bold',angle=0):
        self.mark(text(name,color,font),x,y,w,h,angle=angle)

    def hatch(self,x,y,w,h,color='#889097',radius=.1,pen=.017):
        self.draw.rounded_rectangle(self.at(x-w/2,y+h/2)+self.at(x+w/2,y-h/2),
                                    radius*self.scale,outline=color,width=max(1,round(self.scale*pen)))

    def door(self,s,y,w,h,col):
        self.hatch(s,y,w,h,col,.118,.021)
        self.hatch(s,y,w-.068,h-.068,'#c4c7cb',.092,.009)
        self.line([(s-w*.42,y-h*.5),(s+w*.42,y-h*.5)],'#59616b',.042)
        self.line([(s-.116,y+.046),(s+.125,y+.046)],'#5b656d',.037)
        self.line([(s-.12,y+.123),(s-.12,y+.214),(s-.059,y+.214)],'#bb3141',.017)
        self.draw.ellipse(self.at(s-.061,y+h*.31+.061)+self.at(s+.061,y+h*.31-.061),fill='#344353',outline=SILVER)


def qantas(b,key):
    # Transition at the aft pressure bulkhead. Two curves also carry the silver shadow.
    x,y,w,h,cx,cy,cw,ch = {
        'a388':(56.9,3.7,12.1,13.1,65.66,8.77,9.69,8.14),
        'b763f':(42.9,2.36,9.41,8.84,49.66,5.62,6.2,5.76),
        'a223':(30.40,1.64,6.29,6.27,35.03,4.40,4.37,3.89),
        'dh8d':(25.22,1.09,5.69,4.65,28.84,3.12,3.9,3.35),
        'e190':(28.08,1.44,6.51,5.62,32.65,3.74,4.15,3.40)
    }[key]
    edge = curve((x-w*1.27,-y*1.59),(x-.41*w,-y*1.18),(x-.18*w,-.73*y),(x,y))
    for offset,color in [(-.033*w,'#a8b1bb'),(0,RED)]:
        b.shape([(i+offset,j) for i,j in edge]+[(x-w*.15,y+.28*y),(x-w*.48,y+h+.3),
                  (x+w*2,y+h+.3),(x+w*2,-2*y)],color)
    b.mark(logo('roo'),cx,cy,cw,ch,False)
    b.shape(curve((cx-cw*.06,cy-ch*.45),(cx-cw*.35,cy-ch*.44),(x+.04*w,-.07*y),(x-.21*w,-.42*y))+
            curve((x-.21*w,-.42*y),(x+.12*w,.34*y),(cx-cw*.22,cy-ch*.48),(cx,cy-ch*.41)),WHITE)
    xpos,level,width,height = {
        'a388':(9.06,1.16,15.13,1.47),'b763f':(11.86,.68,10.2,1.14),
        'a223':(6.14,1.11,6.55,.66),'dh8d':(4.65,.91,5.65,.535),'e190':(6.23,1.14,6.14,.615)
    }[key]
    suffix = 'Freight' if key=='b763f' else ('Link' if key!='a388' else '')
    extra = width*(.58 if suffix=='Freight' else .35) if suffix else 0
    b.mark(logo('QFA'),xpos+width*.5+(extra if b.side else 0),level,width,height)
    if extra:
        b.label(suffix,xpos+extra*.5+(.0 if b.side else width+.08),level,extra-.08,height*1.01,INK,'Arial Italic')
    if key=='a388':
        b.label('Spirit of Australia',29.49,1.17,8.95,.70,INK,'Arial Italic')


def new_zealand(b,key):
    x,r,w,y,fin_x,fin_y,fin_size,title_x,title_y,title_w = {
        'at76':(18.64,1.38,5.42,.13,23.94,3.02,2.29,9.52,.934,6.85),
        'dh8c':(17.04,1.36,5.24,.08,22.51,2.96,2.20,8.0,.887,6.91),
        'a20n':(25.06,1.93,7.79,-.02,34.45,4.38,3.00,10.98,1.091,10.09),
        'a21n':(30.05,1.98,8.23,.03,40.63,4.48,3.28,11.73,1.14,11.12)
    }[key]
    b.shape([(x-w*.58,-r*1.53),(x+w*.37,r),(x+w*.22,r*1.14),(x+w*.22,fin_y+fin_size*1.12),
             (x+w*2.4,fin_y+fin_size*1.12),(x+w*2.4,-r*1.53)],INK)
    b.mark(logo('fern'),x+w*.55,y,w,r*2.15,False)
    b.mark(logo('koru'),fin_x,fin_y,fin_size,fin_size*.998,False)
    b.mark(logo('ANZ'),title_x,title_y,title_w,title_w*.076)


def rex(b,key):
    large = key=='boeing'
    x,y,w,h = (36.05,4.81,4.02,1.85) if large else (17.09,2.33,2.69,1.38)
    b.mark(logo('RXA'),x,y,w,h)
    if large:
        b.mark(logo('RXA'),10.58,.98,7.48,2.89)
        b.label('Regional Express',19.87,1.562,8.73,.618,REX,'Arial Bold Italic')
    else:
        b.mark(logo('RXA'),5.28,.56,2.74,1.235)
        b.label('Regional Express',9.19,.909,4.47,.313,REX,'Arial Bold Italic')
        edge = curve((0,-.53),(6,-1.15),(14.53,-1.06),(17.58,1.01))
        b.shape(edge+[(19.9,.75),(20,-1.7),(-1,-1.7)],REX)
        b.line(edge,ORANGE,.078)


def emirates(b):
    b.mark(logo('UAE'),24.1,.93,29.35,3.94)
    b.label('www.emirates.com',19.87,-1.78,10.7,.62,'#b2893b')
    # Broad waving flag stripes, with the red hoist wrapping the tail root.
    for offset,color in [(0,'#008141'),(2.96,WHITE),(5.79,'#101418')]:
        front = curve((50.12+offset,1.98),(67.81+offset,6.67),
                      (55.74+offset,10.62),(65.1+offset,17.1))
        b.shape(front+[(75,17.1),(75,1.93)],color)
    b.shape(curve((43.51,-3.64),(54.94,-2.44),(61.68,1.36),(65.89,7.45))+
            curve((65.89,7.45),(66.07,6.52),(68.42,5.11),(71.44,5.16))+
            [(72.79,-1.2),(54.32,-4.85)],'#d90f29')


def freight(b,code):
    if code=='QFA':
        qantas(b,'b763f')
    elif code=='FDX':
        b.shape([(40.18,2.24),(49.9,.09),(56,.49),(56,12),(39,12)],PURPLE)
        for x,y,w,h,colors in [(19.56,.64,14.14,3.15,(PURPLE,'#fd6012')),(50.04,5.78,5.09,1.34,(WHITE,'#fd6012'))]:
            direction = -1 if b.side else 1
            b.label('Fed',x-direction*w*.205,y,.604*w,h,colors[0],'Arial Black')
            b.label('Ex',x+direction*w*.298,y,.424*w,h,colors[1],'Arial Black')
        b.label('Express',23.6,-1.52,5.51,.65,PURPLE)
    else:
        col = '#d8072a'
        for x,y,w,h in [(20.11,.68,14.15,2.39),(49.86,6.02,5.16,1.24)]:
            b.label('DHL',x,y,w*.659,h,col,'Arial Bold Italic')
            for side in [-1,1]:
                for t in [-.38,-.21,-.04]:
                    b.line([(x+w*.343*side,y+h*t),(x+w*.5*side,y+h*t)],col,h*.086)
        for k in range(3):
            b.line([(0,-1.06-.16*k),(33,-1.06-.16*k),(44,-.38-.16*k),(56,1.52-.16*k)],col,.094)
        if code=='TMN':
            b.label('TASMAN CARGO AIRLINES',36.67,.752,9.44,.62,'#b50a28','Arial Bold Italic')
            b.label('Operated by Tasman Cargo Airlines',6.96,-.656,4.73,.186)
    b.door(5.71,.69,.887,1.99,'#75767b')
    if not b.side:
        b.hatch(9.34,.591,3.47,2.62,'#7e7971',.175,.032)
        for s in np.linspace(7.95,10.74,10):
            b.line([(s,1.925),(s+.112,1.925)],'#656363',.074)
        b.label('MAIN DECK CARGO',9.34,-.516,1.43,.117)
    else:
        for s in [13.29,38.08]:
            b.hatch(s,-1.49,3.42,1.59)
            for t in [-1,0,1]:
                b.hatch(s+t*.99,-1.31,.2,.085,radius=.015)


def details(prop):
    im = Image.new('RGB',(2048,2048),'#e5e8eb')
    draw = ImageDraw.Draw(im)
    # Metallic leading edge, inspection panels, slats, spoilers and flap breaks.
    def wing(x,y):
        return round(2048*(.02+.96*x)), round(2048*(.02+.585*y))
    def line(x0,y0,x1,y1,color='#949da8',width=2):
        draw.line([wing(x0,y0),wing(x1,y1)],color,width)
    draw.rectangle([wing(-.01,-.01),wing(1.01,.057)],fill='#b1bbc6')
    draw.rectangle([wing(.072,.158),wing(.954,.604)],fill='#c8cfd7')
    for t in [.056,.139,.165,.596,.727,.93]:
        line(.04,t,.994,t)
    for i,t in enumerate(np.linspace(.102,.977,16)):
        line(t,.06,t,.603,'#afb7c1',1)
        if i%2==0:
            line(t,.73,t,1)
            line(t,.604,t,.728)
            line(t,.001,t,.145)
        for v in (.24,.453):
            draw.rounded_rectangle([wing(t+.007,v),wing(t+.032,v+.025)],7,outline='#adb4be',width=2)
        for v in np.linspace(.15,.59,25):
            draw.point(wing(t+.002,v),fill='#7f8994')
    line(.156,.24,.71,.24,'#8b939b',3)
    line(.156,.24,.156,.533,'#8b939b',3)
    line(.156,.533,.71,.533,'#8b939b',3)
    for t in [.16,.27,.38,.49,.60,.71,.82]:
        draw.rectangle([wing(t,.63),wing(t+.098,.695)],outline='#949fa8',width=2)
    draw.rectangle((0,1360,2047,1684),fill='#171b21')
    for inner,outer in [(.868,.892),(.918,.956)]:
        draw.rectangle((round((.02+.96*inner)*2048),1360,round((.02+.96*outer)*2048),1684),fill='#eeede2')
    draw.rectangle((0,1685,2047,2047),fill=WHITE)
    for t in ([.117,.232,.366,.601,.713] if prop else [.116,.273,.311,.641,.864]):
        x = round(2048*t)
        draw.line((x,1685,x,2047),fill='#adb4bb',width=2)
        for y in range(1701,2040,9):
            draw.point((x+3,y),fill='#8995a1')
    draw.line((236,1860,478,1860),fill='#9caaba',width=2)
    draw.rounded_rectangle((322,1840,347,1851),radius=3,fill='#7b8188')
    draw.line((318,1865,318,1913),fill='#ce3a35',width=3)
    return im


def paint_frame(model,code,reg):
    key = model.split('-')[0]
    f = FRAMES.get(key)
    meta = load(MODELS/(model+'.json'))
    l,h = meta['length'],meta['finHeight']
    im = Image.new('RGB',(N,N),YELLOW if code in ('TMN','DHL') else WHITE)
    for side in [0,1]:
        b = Side(im,side,.98*N/l,.01*N,(.02+.5*side)*N+h*.98*N/l)
        if key=='b763f':
            freight(b,code)
        elif code in ('QFA','QLK'):
            qantas(b,key)
        elif code=='ANZ':
            new_zealand(b,key)
        elif code=='RXA':
            rex(b,key)
        else:
            emirates(b)
        if f:
            for start,stop,n,y,doors in f.decks:
                for s in doors:
                    wide = key=='at76' and s==3.95
                    b.door(s,y-.176,1.37 if wide else (.79 if f.prop else .98),
                           1.48 if f.prop else 2.025,'#858b92')
            if side and not f.prop:
                for frac in [.23,.716]:
                    b.hatch(l*frac,-f.width*.315,f.width*.478,f.width*.247)
            a,c,d,e,*_ = f.tail
            b.line([(a+(c-a)*.75,f.width*.505),(d+(e-d)*.71,h)],'#9fa2a9',.015)
            b.line([(f.body[3]*.65,f.width*.21),(f.body[3]*.82,-f.width*.42)],'#a4a9af')
        if reg:
            x,y,w = {'sf34':(12.79,-.163,1.29),'a223':(27.19,.984,1.61),'a388':(58,-1.37,2.65),
                     'dh8d':(22.23,-.27,1.55),'b763f':(38,-.36,2.06)}.get(key,(l*.866,.08,1.24))
            b.label(reg,x,y,w,w*.179,WHITE if code=='ANZ' else INK)
    return [im,'ex-b763-wings.png' if key=='b763f' else details(f.prop)]


def project(v,size,sides,base=None,seals=False):
    """Bake unclipped lettering into each existing assembly's native islands."""
    w,h = size
    xyz = uv_map(np.ascontiguousarray(v),w,h,bleed=6)
    out = np.full((h,w,3),248,'uint8') if base is None else base.copy()
    for offset in range(0,h,128):
        slab = out[offset:offset+128]
        x,y,z = xyz[offset:offset+128].transpose(2,0,1)
        for right,side in enumerate(sides):
            a = np.asarray(side)
            sel = (y>-90)&((x>0)==right)
            u = np.clip(np.rint((z[sel]+32)*dreamliner.PPM).astype(int),0,a.shape[1]-1)
            t = np.clip(np.rint((12-y[sel])*dreamliner.PPM).astype(int),0,a.shape[0]-1)
            color = a[t,u]
            if base is not None:
                ink = slab[sel]
                color = np.minimum(color.astype(float)*ink/242,255)
                if seals:
                    wnd = (ink.max(1)<166)&(y[sel]>.10)&(y[sel]<.86)
                    color[wnd] = ink[wnd]
            slab[sel] = color
    return Image.fromarray(out)


def max_paint(reg):
    im = Image.new('RGB',(N,N),WHITE)
    for right in (0,1):
        b = Side(im,right,max8.BODY_M,max8.BODY_LEFT_X,max8.BODY_Y+max8.DY*right)
        b.label('virgin australia',11.96,1.16,11.98,.91,'#666972','Arial')
        b.label(reg,29.16,1.01,1.62,.24)
        b.label('BOEING 737-8',27.92,-.394,1.68,.15)
        for s in [4.61 if right else 4.97,31.899]:
            b.door(s,.487,.798,1.84,'#787e82')
        for s in max8.EXITS:
            b.hatch(s,.347,.636,1.04)
        for s in max8.WINDOWS:
            for k,c in [(1,SILVER),(.86,'#384857'),(.69,'#202c3c')]:
                v = max8.WINDOW_H
                b.draw.rounded_rectangle(b.at(s-.147*k,v+.194*k)+b.at(s+.147*k,v-.194*k),8,fill=c)
        b.line([(.92,.32),(1.1,-1.3)],'#8f9399')
    # The port side uses the existing fin island.
    fin = Side(im,0,max8.FIN_M,max8.FIN_X-28.5*max8.FIN_M,max8.FIN_Y+9.05*max8.FIN_M)
    fin.mark(logo('VOZ'),36.56,5.34,4.94,6.78,False)
    max8.parts(im,None,'CXA')
    d = ImageDraw.Draw(im)
    d.rectangle((3195,1100,4040,2070),fill='#ce1230')
    d.rectangle((2495,1195,2570,1812),fill='#cc1631')
    # Rotate the script to follow the starboard fin on its own UV island.
    panel = Image.new('RGB',(2380,1696),WHITE)
    right = Side(panel,1,max8.FIN_M,max8.FIN_X-28.5*max8.FIN_M,max8.FIN_Y+9.05*max8.FIN_M-1080)
    art = logo('VOZ').rotate(-49,Image.Resampling.BICUBIC,expand=True)
    art = art.crop(art.getbbox())
    right.mark(art,36.72,5.34,7.54,4.72,True,53)
    im.paste(panel.resize((1523,672),RESAMPLE),(2450,2110))
    max8.paint_wings(im,'VOZ')
    return [im]


def legacy(model,reg):
    key = model.split('-')[0]
    if key=='b38m':
        return max_paint(reg)
    l = load(MODELS/(model+'.json'))['length']
    sides = []
    for side in (0,1):
        im = Image.new('RGB',(dreamliner.W,dreamliner.H),WHITE)
        b = Side(im,side,dreamliner.PPM,(32-l/2)*dreamliner.PPM,12*dreamliner.PPM)
        if key=='e190':
            qantas(b,key)
            for s in [4.68 if side else 5.15,27.98]:
                b.door(s,.384,.79,1.84,'#8a9198')
            b.hatch(15.39,.35,.67,1.16)
            b.label(reg,25.08,1.116,1.56,.245)
            b.label('Operated by Alliance Airlines',8.22,-.162,3.84,.138)
        elif key=='boeing':
            rex(b,key)
            for s in [4.88,31.92]:
                b.door(s,1.05,.78,1.84,'#818890')
            b.label(reg,29.16,1.57,1.51,.284)
            b.label('BOEING 737-800',26.45,.24,2.18,.177)
        elif key=='b788':
            b.draw.rectangle((0,0,im.width,im.height),'#bec1c5')
            b.shape(curve((7.49,-3.28),(35.51,-2.48),(41.79,-3.38),(45.44,3.01))+
                    [(44,11.99),(58,11.99),(58,-3.65)],ORANGE)
            b.label('Jetstar',15.82 if side else 13.50,.93,11.46,2.53,'#141518','Arial Black')
            b.label('All day, every day, low fares',13.24,-1.06,10.69,.52,ORANGE)
            b.label('Jet',50.84,4.96,5.58,3.11,INK,'Arial Black',50)
            for x,y,r,col in [(9.04 if side else 20.34,1.11,1.92,ORANGE),(53.48,8.87,1.83,'#bec1c5')]:
                angles = np.radians(np.arange(10)*36+76)
                radii = np.tile([1,.438],5)*r
                b.shape(zip(x+radii*np.cos(angles),y+radii*np.sin(angles)),col)
            b.label(reg,41.64,1.51,2.36,.438)
        else:
            new_zealand(b,key)
            b.label(reg,l*.876,.159,1.58,.28,WHITE)
        sides.append(np.asarray(im))
    m = mesh_vertices(model)
    def sample(slot,parts,size=(4096,2048),base=None,**opts):
        v = m[(m[:,14]==slot)&np.isin(m[:,15],parts)]
        return project(v,size,sides,base,**opts)
    if key=='a20n':
        kit = pixels(ART/'paint_a320neo/paintkit.png')
        skin = sample(10,[1,3],(4096,4096),kit,seals=True)
        return [skin,'ex-a20n-ANA-engine.png','ex-a20n-Static-Elements.png']
    if key=='a21n':
        skin = sample(10,[1,3])
        d = ImageDraw.Draw(skin)
        for origin in (1896,2496):
            d.rectangle([origin,1170,origin+542,1730],fill=INK)
        return [skin,'ex-a21n-pw.png','ex-a21n-wing.png']
    if key=='e190':
        return [sample(10,[1]),sample(11,[3],(1024,2048)),'ex-e190-JTA-cf34.png',
                Image.new('RGB',(1024,1024),RED),'ex-e190-wing.png','ex-e190-wing.png']
    if key=='boeing':
        return [sample(4,[1,3],(4096,4096))]
    if key=='b788':
        atlas = pixels(ART/'japan/787-8.png')
        dreamliner.load_kernel()(len(m)//3,m.ctypes.data,dreamliner.PPM,atlas.shape[0],
                                 atlas.ctypes.data,sides[0].ctypes.data,sides[1].ctypes.data)
        return [Image.fromarray(atlas),'787-8a761a7e2b430a.png','787-2a8774bd162d54.png']
    raise KeyError(key)


def create(model,code,reg,note):
    key = model.split('-')[0]
    ident = model+'-'+code
    title,english,region = LABELS[code]
    if key=='b763f' and code=='QFA':
        title,english = '澳航货运','Qantas Freight'
    if reg:
        english += ' ('+reg+')'
    assets = paint_frame(model,code,reg) if key in FRAMES or key=='b763f' else legacy(model,reg)
    sources = []
    previous = {s['file']:s for row in load(CAT) if row.get('provenance')!=PROVENANCE
                for s in row.get('sources',[])}
    for index,item in enumerate(assets):
        if isinstance(item,str):
            sources.append(previous[item])
        else:
            filename = f'oc-{ident}-{index}.png'
            if key in FRAMES and index==1:
                filename = 'oc-prop-details.png' if FRAMES[key].prop else 'oc-jet-details.png'
            path = PAINT/filename
            item.save(path)
            sources.append(describe(path,recipe='scripts/expansion/paint_oceania.py'))
    files = [s['file'] for s in sources]
    credit = 'Winglight · '+ {
        'ANZ':'sriemmanuel787 / FG-Liveries','UAE':'franck-vmd / Boeing-777-Flightgear',
        'QFA':'sriemmanuel787 / FG-Liveries','QLK':'sriemmanuel787 / FG-Liveries',
        'VOZ':'YV3399 / 737-800YV','JST':'IskenderWang / 787-family',
    }.get(code,'Oceania series')
    if key=='b763f':
        credit += ' · FGMEMBERS / 767-300'
    print(ident,files,flush=True)
    return dict(id=ident,aircraft=key,code=code,model=model,title=title,english=english,region=region,
                resolution=sources[0]['size'][0],textureSize=sources[0]['size'],texture=files[0],
                textures=files,engineTexture=None,special=False,note=note+' · 机场场景外观近似',
                credit=credit,sources=sources,provenance=PROVENANCE)


def install(rows):
    models = {r['model']:check_assembly(r['model']) for r in rows}
    for row in rows:
        check_row(row,models[row['model']])
    old = [r for r in load(CAT) if r.get('provenance')!=PROVENANCE]
    catalog = old+rows
    require(len(old)==355 and len(rows)==17,'Unexpected catalog size')
    require(len({r['id'].casefold() for r in catalog})==len(catalog),'Duplicate livery')
    profiles = load(CORE)
    known = {p['id'] for p in profiles}
    for model,meta in models.items():
        geometry = {k:meta[k] for k in GEOMETRY+EXTRA if k in meta}
        if model not in known:
            profiles.append(geometry)
        elif meta['aircraft'] in FRAMES or meta['aircraft']=='b763f' or model in ('a21n-pw-acf','b38m-leap-voz'):
            profiles[next(i for i,p in enumerate(profiles) if p['id']==model)] = geometry
    require({r.get('model',r['aircraft']) for r in catalog}=={p['id'] for p in profiles},'Missing assembly')
    dump(CORE,profiles)
    dump(CAT,catalog)
    dump(ROOT/'LIVERY_CATALOG.csv',csv_data(catalog))
    print(len(profiles),'assemblies',len(catalog),'liveries')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--install', action='store_true', help='Merge rebuilt paints into the runtime catalog')
    mode.add_argument('--from-runtime', action='store_true', help='Stage catalog rows without repainting')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True,parents=True)
    if args.from_runtime:
        rows = [r for r in load(CAT) if r.get('provenance') == PROVENANCE]
        require([r['id'] for r in rows] == [f'{model}-{code}' for model,code,_,_ in PLAN],
                'Runtime catalog differs from the Oceania fleet plan')
    else:
        rows = [create(*entry) for entry in PLAN]
    dump(WORK/'rows.json',rows)
    if args.install:
        install(rows)
