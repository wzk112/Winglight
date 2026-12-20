"""Bake the seven airline schemes into the 777-300ER's original nine UV sets.

Run .venv/bin/python scripts/expansion/paint_b77w.py [--preview] [ANA ...].
No live downloads: sources, photo references and adaptation notes are under
ThirdParty/Expansion/paint_b77w/. The shared mesh and stock atlases are read-only.
"""
import argparse
from pathlib import Path
import json
import hashlib
import importlib
import re
import shutil

import numpy as np
from PIL import Image, ImageDraw

from paint_b77_kernel import uv_map, apply, preview, CACHE

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT/'Sources/Winglight/Resources'
LIB = RES/'Liveries'
SRC = ROOT/'ThirdParty/Expansion/paint_b77w'
MODEL = 'b77w-ge90'
WHITE = 'https://raw.githubusercontent.com/franck-vmd/Boeing-777-Flightgear/821f2d9cf77cf3953c1b28df46a32740c77c73d4/777-VMD/Models/Liveries-300ER/'
BLANK = {10:'AFR1blanc.png',12:'AFR4blanc.png',15:'AFR5blanc.png',18:'AFR8LAT.png'}
NAMES={
    'ANA': ('jp','全日空','All Nippon Airways','亚洲与中东','JA795A','ana'),
    'JAL': ('jp','日本航空','Japan Airlines','亚洲与中东','JA735J','jaltsurumaru'),
    'KAL': ('ka','大韩航空','Korean Air','亚洲与中东','HL8210','Korean'),
    'CSN': ('cn','中国南方航空','China Southern Airlines','中国','B-2009','chinasouthern'),
    'CES': ('cn','中国东方航空','China Eastern Airlines','中国','B-2025','chinaeastern'),
    'CCA': ('cn','中国国际航空','Air China','中国','B-2087','CA77W-01'),
    'ANZ': ('ka','新西兰航空','Air New Zealand','大洋洲','ZK-OKS','newzealand'),
}

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def png(im,path):
    tmp=path.with_suffix('.partial')
    im.save(tmp,format='PNG',compress_level=5)
    if path.is_file() and digest(tmp)==digest(path):
        tmp.unlink()
    else:
        tmp.replace(path)

def stock():
    ref = next(r for r in json.loads((LIB/'catalog.json').read_text()) if r['id']=='b77w-ge90-AFR')
    files=[LIB/f for f in ref['textures']]
    for tid,name in BLANK.items():
        files[tid-10] = SRC/name
    return files,ref['sources']

def original(files,tid):
    with Image.open(files[tid-10]) as src:
        img=src.convert('RGB')
    if tid==10:
        # The nominally blank VMD paint still contains F-GSPF, nose gear
        # identifiers and Boeing 777-300 titles. Remove before applying decals.
        draw=ImageDraw.Draw(img)
        for box in ((80,333,867,375),(80,834,868,889),(496,1715,575,1773),
                    (496,1801,575,1860),(1990,2047,2330,2136),(1980,2550,2320,2665)):
            draw.rectangle(box,fill=(255,255,255))
    if tid==14:
        # The VMD cargo-bay wall Fuselage.003 intersects the lower port
        # skin. Its dark equipment UV projection leaks out just aft of L4.
        # Restore only this object's islands on the new derived artwork.
        data=np.array(img)
        region=np.load(CACHE/'bay.npy',mmap_mode='r')
        data[region]=255
        img=Image.fromarray(data)
    return img

def bay_mask(v,meta):
    start=0
    for obj in meta['objects']:
        end=start+obj['triangles']*3
        if obj['name']=='Fuselage.003':
            points=uv_map(v[start:end],4096,4096,bleed=7)
            np.save(CACHE/'bay.npy',points[:,:,1]>-90)
            return
        start=end
    raise ValueError('Missing port cargo-bay wall in 777 mesh')

def islands(v,meta,tid):
    # Large exterior shells take precedence over duplicate inner door UVs.
    start=0
    parts=[]
    for obj in meta['objects']:
        end=start+obj['triangles']*3
        face=v[start:end]
        start=end
        if int(face[0,14])!=tid: continue
        name=obj['name']
        if tid==10 and (name=='Fuselage' or name in ('ApuD','ApuD.001','ApuG','ApuG.001','entry8r','Fuselage.006','Fuselage.004','Fuselage.005','LFdoor','RFdoor','LRdoor','RRdoor')):
            parts.append(face)
        if tid in (12,13) and (name=='Fuselageraccord' or re.fullmatch(r'entry[1-5][lr](?:\.001)?',name)):
            parts.append(face)
        if tid==14 and name in ('Fuselage.002','Fuselage.003','entry5r','entry6r','entry7r'):
            parts.append(face)
        if tid==15 and name in ('Tail','Rudder','LRudder'):
            parts.append(face)
        if tid==18 and int(face[0,15])==4:
            parts.append(face)
    assert start==len(v)
    return np.concatenate(parts,axis=0)

def maps(v,meta,tid):
    geom=islands(v,meta,tid)
    h=hashlib.sha256(geom.tobytes()+Path(__file__).with_name('paint_b77_kernel.py').read_bytes()).hexdigest()[:12]
    path=CACHE/f'{tid}-{h}.npy'
    if not path.is_file():
        xyz=uv_map(geom,4096,4096,bleed=6)
        np.save(path,xyz)
    xyz=np.load(path,mmap_mode='c')
    if tid==14:
        # The same cargo-wall island is shared between four positions.
        # Use the outer port aft section where it reaches the visible skin.
        y,x=np.mgrid[3:226,1920:2280]
        region=xyz[3:226,1920:2280]
        visible=(region[:,:,1]>-90)
        region[:,:,0][visible]=-2.5
        region[:,:,1][visible]=(-.70-(y[visible]-9)/98.2)
        region[:,:,2][visible]=18.216-(x[visible]-2078)/97.6
    return xyz

def motor_logo():
    # Separate from the fuselage coordinates: four small emblems on the GE90s.
    with Image.open(SRC/'Korean.webp') as f:
        im=f.convert('RGB').crop((284,3252,403,3371))
    r,g,b=np.moveaxis(np.asarray(im,dtype=np.float32),-1,0)
    a=np.clip((np.abs(r-b)-8)/65,0,1)
    out=Image.new('RGB',im.size,'white')
    out.paste(im,(0,0),Image.fromarray(np.uint8(255*a)))
    return out

def entry(code,v,meta,files,sources,art_sources):
    mod,zh,en,region,reg,name=NAMES[code]
    painter=importlib.import_module('paint_b77_'+mod).paint
    sides=[painter(code,side) for side in ('left','right')]
    assert all(im.mode=='RGB' and im.size==(8000,2000) for im in sides)
    new=[];details=[]
    # Leave bare-metal and common stock textures byte-identical when there
    # is no livery marking on the corresponding sheet.
    targets={10,12,13,14,15}
    if code=='KAL': targets.add(18)
    for i,file in enumerate(files):
        tid=i+10
        if tid in targets:
            output=LIB/f'ex-b77w-{code}-{tid}.png'
            artwork=sides
            if tid==18: artwork=[motor_logo()]
            if code=='CSN' and tid==15: artwork=[painter(code,side,fin=True) for side in ('left','right')]
            im=apply(maps(v,meta,tid),original(files,tid),artwork,engine=(tid==18))
            png(im,output)
        elif tid in BLANK:
            output=LIB/f'ex-b77w-blank-{tid}.png'
            if not output.exists() or digest(output)!=digest(file):
                shutil.copyfile(file,output)
        else:
            new.append(file.name);details.append(sources[i]);continue
        new.append(output.name)
        url=WHITE+file.name if tid in BLANK else sources[i]['url']
        details.append(dict(file=output.name,url=url,size=[4096,4096],sha256=digest(output),
                            bytes=output.stat().st_size,sourceSHA256=digest(file),
                            adapted=tid in targets))
    art=[name+'.webp']
    if code=='ANA': art.append('jaltsurumaru.webp')
    origin=[]
    for k in art:
        f=art_sources[k]
        assert digest(SRC/k)==f['sha256']
        origin.append({'file':k,'url':f['url'],'sha256':f['sha256'],
                       'credit':f['rows'][0].get('credits') or 'No individual credit listed'})
    note='GE90-115B · '+reg+' 外观参考 · 原生 UV 重绘，局部标识与实机有差异'
    if code=='KAL': note+=' · 经典涂装'
    return dict(id=MODEL+'-'+code,aircraft='b77w',model=MODEL,code=code,title=zh,english=en+' ('+reg+')',
                region=region,texture=new[0],textures=new,engineTexture=None,resolution=4096,textureSize=[4096,4096],
                special=False,fictional=False,note=note,sources=details,artworkSources=origin,
                metadataURL=WHITE+'AFR2blanc.xml',
                credit='franck-vmd & FlightGear 777 contributors / GEOFS-LiverySelector: '+', '.join(x['credit'] for x in origin))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview',action='store_true',help='Also render both sides from generated atlases')
    parser.add_argument('codes',nargs='*')
    args=parser.parse_args()
    files,stock_sources=stock()
    sources=json.loads((SRC/'sources.json').read_text())
    mesh=RES/'Models'/(MODEL+'.mesh')
    meta=json.loads(mesh.with_suffix('.json').read_text())
    assert digest(mesh)==meta['sha256']
    v=np.fromfile(mesh,dtype='<f4').reshape(-1,16)
    bay_mask(v,meta)
    rows={}
    stage=CACHE/'rows.json'
    if args.codes and stage.exists():
        rows={r['code']:r for r in json.loads(stage.read_text())}
    for code in args.codes or NAMES:
        print('Bake',code,flush=True)
        row=entry(code,v,meta,files,stock_sources,sources)
        rows[code]=row
        if args.preview:
            for view in (-1,1):
                result=preview(v,[LIB/f for f in row['textures']],view=view,w=3900)
                result.save(CACHE/f'{code}-{view}.jpg',quality=96,subsampling=0)
    tmp=stage.with_suffix('.tmp')
    tmp.write_text(json.dumps([rows[c] for c in NAMES if c in rows],indent=2,ensure_ascii=False)+'\n')
    tmp.replace(stage)
    print(f'{len(rows)} schemes ready at {stage}')

if __name__=='__main__':main()
