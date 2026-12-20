"""Stage the eight 787 expansion paints. Pass --rebuild to bake all ten new atlases first."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / 'Sources/Winglight/Resources/Liveries'
SOURCES = ROOT / 'ThirdParty/Expansion'
WORK = ROOT / '.build/expansion/paint_b789'
WINGS = '787-8a761a7e2b430a.png'
GENX = '787-2a8774bd162d54.png'
TRENT = '787-fbd96e521e0516.png'
BLANK = '787-79f92d8e8c83d8.png'
BASE = 'https://raw.githubusercontent.com/IskenderWang/787-family/02626b5b659d89b9399943ee167bbb0b46f0c871/Models/'
LEGACY = 'https://raw.githubusercontent.com/sriemmanuel787/FG-Liveries/eae9eaf1d079afd4a558ad115209d25cf9346205/787%20%28legacy%29/Liveries-9/'
GEOFS = 'https://raw.githubusercontent.com/kolos26/GEOFS-LiverySelector/bd05e90779060883a28b467a577077628c8b355c/liveries/boeing_b787-9/'
INFO = {
    'AAL': ('美国航空', 'American Airlines', '美洲', 'N835AN', 'paint_b789', '机身重绘，垂尾和短舱沿用同系列图案'),
    'AMX': ('墨西哥航空', 'Aeroméxico', '美洲', 'XA-ADG', 'paint_b789_na', '传统蓝尾，2K 标志素材适配'),
    'CSH': ('上海航空', 'Shanghai Airlines', '中国', 'B-20D8', 'paint_b789_cn', '原生 UV 重绘，2K 标志素材适配'),
    'CSN': ('中国南方航空', 'China Southern Airlines', '中国', 'B-20D7', 'paint_b789_cn', '蓝羽涂装，2K 标志素材适配'),
    'QFA': ('澳洲航空 · 百年纪念', 'Qantas 100 Years', '大洋洲', 'VH-ZNJ', 'paint_b789_oceania', '百年纪念涂装，旧版 4K 图案重投影'),
    'ANZ': ('新西兰航空', 'Air New Zealand', '大洋洲', 'ZK-NZF', 'paint_b789_oceania', '黑白银蕨涂装，旧版 4K 图案重投影'),
    'WJA': ('西捷航空', 'WestJet', '美洲', 'C-GUDH', 'paint_b789_na', '英法双语涂装，2K 标志素材适配'),
    'KAL': ('大韩航空', 'Korean Air', '亚洲与中东', 'HL8515', 'paint_b78x_kal', '2024 年交付涂装，机身和短舱重绘'),
}
DONORS = {
    'AAL': ['787-da3c72e0b22274.png', '777-71bc36fbca6e3f.png'],
    'AMX': ['aeromexico.webp'],
    'CSH': ['shanghai.webp'],
    'CSN': ['China_Southern_787-9_Final.webp'],
    'QFA': ['QFA-100.png'],
    'ANZ': ['ANZ2.png'],
    'WJA': ['westjet.webp'],
    'KAL': ['330-7ffc2e39a0ede0.png', 'boeing-KAL.png'],
}
ENGINES = {'AAL':'787-fc969abcb34548.png', 'WJA':'ex-b789-WJA-engine.png',
           'KAL':'ex-b78x-KAL-engine.png', 'ANZ': TRENT}


def inventory():
    assets = {}
    for r in json.loads((LIB/'catalog.json').read_text()):
        if r['texture'].startswith('ex-'):
            continue
        if 'sources' in r:
            for s in r['sources']:
                assets[s['file']] = s
        elif 'source' in r:
            assets[r['texture']] = {**r['source'], 'file':r['texture']}
    return assets


def descriptor(path, url, **attrs):
    with Image.open(path) as im:
        size = list(im.size)
        im.verify()
    return dict(file=path.name,url=url,size=size,bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**attrs)


def entry(code, assets):
    title,en,region,reg,directory,comment = INFO[code]
    ac = 'b78x' if code=='KAL' else 'b789'
    engine = 'trent' if code=='ANZ' else 'genx'
    ident = ac+'-'+engine
    prefix = 'Trent 1000' if engine=='trent' else 'GEnx-1B'
    profile = json.loads((LIB.parent/'Models'/f'{ident}.json').read_text())
    assert profile['textureSlots'] == ['paint','wings.png','engine']
    fuselage = f'ex-{ac}-{code}.png'
    files = [fuselage, WINGS, ENGINES.get(code, GENX)]
    origin = descriptor(SOURCES/directory/'787-10.png',BASE+'787-10.png') if ac=='b78x' else assets[BLANK]
    sources = []
    for i,file in enumerate(files):
        src = origin if i==0 else assets[GENX if file.startswith('ex-') else file]
        obj = descriptor(LIB/file,src['url'])
        if file.startswith('ex-'):
            obj.update(adapted=True,sourceSHA256=src['sha256'])
        else:
            assert obj['sha256']==src['sha256'],file
        sources.append(obj)
    art = []
    credits = ['IskenderWang / 787-family contributors']
    for donor in DONORS[code]:
        if donor in assets:
            art.append(assets[donor])
        elif donor.endswith('.webp'):
            art.append(descriptor(SOURCES/directory/donor,GEOFS+donor))
            credits.append('kolos26 / GEOFS-LiverySelector')
        else:
            art.append(descriptor(SOURCES/directory/donor,LEGACY+donor))
            credits.append('sriemmanuel787 / Naviat')
    if code in ['AAL','KAL','WJA','CSN']:
        credits.append({'AAL':'franck-vmd / Boeing-777-Flightgear','KAL':'JMaverick16 / Airbus_A330 + YV3399 / 737-800YV',
                        'WJA':'Ivan Dmitriev','CSN':'TOMAIIM'}[code])
    return dict(id=ident+'-'+code, code=code, title=title, english=en+' ('+reg+')', region=region,
                aircraft=ac, model=ident, texture=fuselage, textures=files, engineTexture=None,
                resolution=sources[0]['size'][0], textureSize=sources[0]['size'], special=code=='QFA',
                note=f'{prefix} · 参考 {reg} · {comment}，局部细节近似',
                sources=sources,artworkSources=art,credit=' · '.join(credits),
                provenance=f'ThirdParty/Expansion/{directory}/NOTES.md')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild',action='store_true')
    args=parser.parse_args()
    WORK.mkdir(parents=True,exist_ok=True)
    if args.rebuild:
        for module in ('b789_aal','b789_cn','b789_na','b789_oceania','b78x_kal'):
            subprocess.run([sys.executable,str(Path(__file__).with_name(f'paint_{module}.py'))],cwd=ROOT,check=True)
    assets=inventory()
    rows=[entry(code,assets) for code in INFO]
    temp=WORK/'rows.tmp'
    temp.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+chr(10))
    temp.replace(WORK/'rows.json')
    for r in rows:
        print(r['id'],r['textureSize'],r['sources'][0]['sha256'])


if __name__=='__main__':
    main()
