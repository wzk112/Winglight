#!/usr/bin/env python3
"""Build the offline aircraft index from the final GLBs and Winglight Metal PNGs.

.venv/bin/python scripts/expansion/gallery.py [--output outputs/Expansion]
    [--metal .build/expansion/metal] [--catalog outputs/Expansion/expansion.json]

Output contains relative links only. No HTTP server, CDN or live model viewer
is involved. The four flight views come from CatalogAudit. Parked GLBs also use a Blender preview.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import struct

from PIL import Image, ImageChops, ImageFilter


ROOT = Path(__file__).resolve().parents[2]
VIEWS = ('left', 'right', 'nose', 'tail')
PLANES = {
    'at76': 'ATR 72-600', 'dh8c': 'Dash 8-300 (Q300)', 'dh8d': 'Dash 8 Q400',
    'sf34': 'Saab 340B', 'a223': 'A220-300', 'a388': 'A380-800', 'b763f': '767-300F',
    'boeing': '737-800', 'b788': '787-8',
    'a20n': 'A320neo', 'a321': 'A321-200', 'a21n': 'A321neo',
    'a332': 'A330-200', 'a339': 'A330-900', 'a359': 'A350-900', 'a35k': 'A350-1000',
    'b38m': '737 MAX 8', 'b744': '747-400', 'b748': '747-8i',
    'b77w': '777-300ER', 'b789': '787-9', 'b78x': '787-10', 'e190': 'E190',
}
ENGINES = {
    'at76-pw127': 'PW127', 'dh8c-pw123': 'PW123', 'dh8d-pw150': 'PW150', 'sf34-ct7': 'CT7',
    'a223-pw1500g': 'PW1500G', 'a388-trent900': 'Trent 900', 'b763f-cf6': 'CF6-80C2',
    'boeing': 'CFM56-7B', 'b788-genx': 'GEnx-1B',
    'a20n-pw': 'PW1100G', 'a20n-leap': 'LEAP-1A', 'a21n-pw': 'PW1100G',
    'a21n-leap': 'LEAP-1A', 'a321-cfm': 'CFM56-5B', 'a321-iae': 'V2500',
    'a332-rr': 'Trent 700', 'a332-pw': 'PW4000', 'a332-ge': 'CF6-80E1',
    'a339-rr': 'Trent 7000', 'a359-xwb': 'Trent XWB', 'a35k-xwb': 'Trent XWB-97',
    'b38m-leap': 'LEAP-1B', 'b744-cf6': 'CF6-80C2B1F', 'b744-pw': 'PW4056',
    'b748-genx': 'GEnx-2B', 'b77w-ge90': 'GE90-115B', 'b789-genx': 'GEnx-1B',
    'b789-trent': 'Trent 1000', 'b78x-genx': 'GEnx-1B', 'b78x-trent': 'Trent 1000',
    'e190-cf34': 'CF34-10E',
}
VARIANTS = {
    'a21n-pw-acf': 'ACF 舱门布局', 'a21n-leap-acf': 'ACF 舱门布局', 'a321-cfm-sl': '鲨鳍小翼',
    'a321-cfm': '翼尖围栏',
}
ALIASES = {
    'QLK': '澳航支线 QantasLink', 'RXA': 'Rex', 'VOZ': '维珍澳大利亚',
    'CCA': '国航', 'CES': '东航', 'CHH': '海航', 'CSN': '南航', 'CXA': '厦航',
    'DAL': '达美', 'JAL': '日航', 'BAW': '英航', 'UAL': '美联航', 'QFA': '澳航',
    'CPA': '国泰', 'ANA': '全日空', 'AAL': '美航', 'ANZ': '纽航', 'ALK': '斯航',
    'CSH': '上航', 'APJ': '乐桃', 'KAL': '大韩', 'JTA': '日越航',
}
DOCS = [
    ('README.md', '使用说明'), ('Docs/EXPANSION_RIGHTS.md', '许可与限制'),
    ('Docs/EXPANSION_FLEETS.md', '机队核对'), ('Docs/SOURCES.md', '素材来源'),
    ('Legal/docs/EXPANSION_RIGHTS.md', '许可与限制'),
    ('Legal/ThirdParty/Expansion/oceania/NOTES.md', '机队与来源'),
    ('Validation/', '检查记录'), ('expansion.json', '涂装数据'),
]


def read_glb(path, row):
    """Only inspect the JSON chunk, without allocating the mesh and atlas buffers."""
    with path.open('rb') as f:
        magic, version, length, size, tag = struct.unpack('<4sIII4s', f.read(20))
        if (magic, version, length, tag) != (b'glTF', 2, path.stat().st_size, b'JSON') or not 0 < size <= 4 << 20:
            raise ValueError(f'Invalid GLB header: {path}')
        doc = json.loads(f.read(size))
    details = doc['asset']['extras']
    for key in ('id', 'model', 'code', 'aircraft'):
        if details[key] != row[key]:
            raise ValueError(f'Catalog / GLB {key} mismatch: {path}')
    if bool(details.get('fictional')) != bool(row.get('fictional')):
        raise ValueError(f'Concept-livery flag differs: {path}')
    return dict(length=f"{details['lengthM']:.2f}", span=f"{details['spanM']:.2f}",
                parked=bool(details.get('gearTriangles')), fans=details['fans'], tris=f"{details['triangles']:,}",
                size=f'{length / 1e6:.1f} MB', images=len(doc['images']))


def preview(source, destination, thumbnail):
    """Trim only blank studio margins, preserving every row with visible detail.

    The studio uses a smooth gradient. Find vertical bounds at colour edges
    independently on each view. Keep the full width, no masks or retouching.
    """
    with Image.open(source) as src:
        if src.format != 'PNG':
            raise ValueError(f'Expected a Metal audit PNG: {source}')
        frame = src.convert('RGB')
    w, h = frame.size
    if min(w, h) < 160:
        raise ValueError(f'Preview too small: {source}')
    edge = frame.filter(ImageFilter.FIND_EDGES)
    r, g, b = edge.split()
    bounds = ImageChops.lighter(ImageChops.lighter(r, g), b).crop(
        (3, 3, w - 3, h - 3)).point([0] * 13 + [255] * 243).getbbox()
    if not bounds or bounds[2] - bounds[0] < w * .25:
        raise ValueError(f'No aircraft outline: {source}')
    y0, y1 = bounds[1] + 3, bounds[3] + 3
    height = min(h, max(round(w * .385), round(y1 - y0 + w * .086)))
    top = max(0, min(h - height, (y0 + y1 - height) // 2))
    image = frame.crop((0, top, w, top + height))
    image.save(destination, format='PNG', compress_level=3)
    if thumbnail:
        image.thumbnail((1000, 1000), Image.Resampling.LANCZOS)
        image.save(thumbnail, format='JPEG', quality=95, subsampling=0)


def build(root, metal, catalog):
    source = json.loads(catalog.read_text(encoding='utf-8'))
    if not source or len({r['id'].lower() for r in source}) != len(source):
        raise ValueError('A non-empty catalog with unique IDs is required.')
    audit = metal / 'audit.json'
    audited = {i['id']: i for i in json.loads(audit.read_text())} if audit.is_file() else {}
    entries = []
    for row in source:
        ident, aircraft, code = row['id'], row['aircraft'], row['code']
        if not re.fullmatch('[A-Za-z0-9_-]+', ident):
            raise ValueError(f'Unexpected file identifier: {ident}')
        if ident in audited:
            a = audited[ident]
            if a.get('error') or a['model'] != row['model'] or a['renderedViews'] < 4:
                raise ValueError(f'Invalid Metal audit: {a}')
        details = read_glb(root / 'GLB' / (ident + '.glb'), row)
        for view in VIEWS:
            path = metal / f'{ident}-{view}.png'
            if not path.is_file():
                raise FileNotFoundError(path)
        maker = {'a': 'Airbus', 'b': 'Boeing', 'e': 'Embraer', 's': 'Saab', 'd': 'De Havilland'}[aircraft[0]]
        if aircraft == 'at76':
            maker = 'ATR'
        model = row['model']
        engine = ENGINES.get(model)
        if not engine:
            # Airframe and livery variants retain the parent engine family.
            engine = next((v for k, v in ENGINES.items() if model.startswith(k + '-')), None)
        if not engine:
            raise ValueError(f'Unknown assembly: {model}')
        if model == 'a20n-pw' and row['note'].startswith('PW1127G'):
            engine = 'PW1127G'
        other = '737-8 7M8' if aircraft == 'b38m' else 'A330neo' if aircraft == 'a339' else ''
        concept = bool(row.get('fictional'))
        title = re.sub(r'\s*(?:·\s*概念涂装|（概念涂装）)$', '', row['title'])
        entries.append(dict(**details, id=ident, title=title, english=row['english'], model=model,
                            code=code, aircraft=aircraft, plane=PLANES[aircraft], maker=maker,
                            engine=engine, concept=concept, note=row['note'],
                            variant=VARIANTS.get(model, ''),
                            paint=' × '.join(map(str, row['textureSize'])),
                            aliases=' '.join((ALIASES.get(code, ''), other, '概念涂装' if concept else ''))))
    preview_dir = root / 'Preview'
    preview_dir.mkdir(exist_ok=True)
    for d in entries:
        if d['parked']:
            with Image.open(preview_dir / f"{d['id']}-parked.png") as image:
                image.thumbnail((1000, 1000), Image.Resampling.LANCZOS)
                image.convert('RGB').save(preview_dir / f"{d['id']}.jpg", quality=95, subsampling=0)
        for view in VIEWS:
            name = f"{d['id']}-{view}.png"
            dest = preview_dir / name
            thumbnail = preview_dir / f"{d['id']}.jpg" if view == 'left' and not d['parked'] else None
            preview(metal / name, dest, thumbnail)

    counts = Counter(d['aircraft'] for d in entries)
    options = ''.join(f'<option value="{key}">{text} · {counts[key]}</option>'
                      for key, text in PLANES.items() if counts[key])
    docs = ''.join(f'<a href="{url}" target="_blank" rel="noopener">{label}</a>'
                   for url, label in DOCS if (root / url).exists())
    unique = len({r['title'] for r in entries})
    concepts = sum(d['concept'] for d in entries)
    stats = f'{len(counts)} 款机型　{unique} 个品牌　{len(entries)} 份模型'
    if concepts:
        stats += f'<span class="concepts">（含 {concepts} 款概念涂装）</span>'
    data = json.dumps(entries, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    page = (PAGE.replace('@@STATS@@', stats).replace('@@OPTIONS@@', options)
            .replace('@@DOCS@@', docs).replace('@@DATA@@', data))
    parked = sum(d['parked'] for d in entries)
    page = (page.replace('@@GUIDE@@', 'Blender 导入与许可' if parked else 'UE5 导入与许可')
            .replace('@@VIEWS@@', '点开图片可查看 Blender 停机预览和 Winglight 的四个飞行视角。'
                     if parked else '点击图片查看 Winglight 四向渲染。')
            .replace('@@BLENDER@@', BLENDER_HELP if parked else '')
            .replace('@@RENDER@@', '停机图来自 Blender，飞行图来自 Winglight 的 Metal 渲染。'
                     if parked else '预览图来自 Winglight 的 Metal 渲染。'))
    (root / 'index.html').write_text(page, encoding='utf-8')
    print(f'{root}/index.html • {len(entries)} GLB • {4 * len(entries) + parked} rendered views')


BLENDER_HELP = """
   <li>在 Blender 中选择「文件 → 导入 → glTF 2.0」，选取 GLB。移动 Parked 根节点即可整机定位。
   轮胎接地面为 Z = 0，机头朝 −Y。起落架为静态独立网格。</li>
"""


PAGE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Winglight · 航司与机型</title>
<style>
:root{--paper:#f8f9fa;--page:#fff;--ink:#182b3b;--muted:#516470;--rule:#d7dfe4;--blue:#075f92;--wash:#e8f1f6;--amber:#975100;--cream:#fff1d8;--mono:ui-monospace,"SF Mono",Consolas,monospace}
@media(prefers-color-scheme:dark){
 :root{--paper:#10171d;--page:#1a242d;--ink:#ebf0f4;--muted:#a8bdc9;--rule:#394550;--blue:#8dceff;--wash:#1f384a;--amber:#ffd598;--cream:#483524}
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
body:has(dialog[open]){overflow:hidden}
h1,h2,p,figure,dl,dd{margin:0}
a{color:var(--blue);text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:3px}
button,select,input{appearance:none;-webkit-appearance:none;color:inherit;background:none;border:0;border-radius:0;padding:0;font:inherit}
button,select,summary{cursor:pointer}
button:focus-visible,select:focus-visible,input:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid var(--blue);outline-offset:3px}
[hidden]{display:none!important}
main{max-width:1500px;padding:0 clamp(16px,4vw,64px) 56px;margin:auto}
.line,.head,.tools,.identity,.actions,nav,footer,.views,.fbar,.tabs,.details,.name{display:flex;align-items:center;gap:12px}
.line,.head,.identity,.actions,.views,.fbar{justify-content:space-between}
.head{padding:23px 0;border-bottom:1px solid var(--rule)}
.wordmark{font-size:21px;font-weight:650;letter-spacing:-.04em;display:flex;align-items:center;gap:10px;line-height:1}
.logo{background:#112c41;border-radius:10px;width:36px;height:36px}
.head button,.light{background:var(--page);border:1px solid var(--rule);padding:8px 14px;border-radius:8px;font-weight:500;font-size:14px}
.head button:hover,.light:hover,.icon:hover,.tabs button:hover{background:var(--wash);color:var(--blue)}
h1{font-size:clamp(28px,2.5vw,38px);font-weight:630;letter-spacing:-.035em;margin-bottom:5px;line-height:1.3}
.line{align-items:flex-end;flex-wrap:wrap;margin:32px 0 20px}
.muted,.eng,.meta,.caption,dt{color:var(--muted);font-size:14px}
.tools{flex:1;justify-content:flex-end;min-width:min(410px,100%)}
.tools label{position:relative;display:block;flex:1;max-width:320px}
.tools .dropdown{flex:0 1 180px}
.tools svg{position:absolute;top:50%;transform:translateY(-50%);pointer-events:none;color:var(--muted)}
.glass{left:14px}
.down{right:11px}
input,select{display:block;width:100%;height:45px;font-size:15px;background:var(--page);border:1px solid var(--rule);border-radius:9px}
input{padding:0 12px 0 41px}
input::placeholder{color:var(--muted)}
select{padding:0 27px 0 14px}
.alert{font-size:13px;line-height:1.6;color:var(--muted);margin:0 0 17px}
.alert strong{color:var(--amber);font-weight:550}
.guidebtn{color:var(--blue);font-weight:500}
.guidebtn:hover{text-decoration:underline}
#list{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px}
.entry{background:var(--page);border-radius:13px;overflow:hidden;box-shadow:0 1px 2px #0b28400a,0 0 0 1px var(--rule);display:flex;flex-direction:column}
.preview{position:relative;display:block;width:100%;background:#aab6c2;overflow:hidden;aspect-ratio:2.48}
.preview.parked{aspect-ratio:1250/680}
.preview:focus-visible{outline-offset:-4px}
.preview img{width:100%;height:100%;display:block;object-fit:cover}
.expand{position:absolute;right:11px;bottom:10px;width:28px;height:28px;display:grid;place-items:center;background:#172839c7;color:white;border-radius:50%}
.preview:hover .expand{background:#0a405f}
.info{display:flex;flex-direction:column;gap:12px;padding:18px 19px 13px;flex:1}
.identity{align-items:flex-start}
.name{gap:8px;flex-wrap:wrap}
h2{font-size:19px;line-height:1.35;letter-spacing:-.02em;font-weight:620;overflow-wrap:anywhere}
.badge{font-size:12px;padding:2px 7px;line-height:1.45;border-radius:5px;color:var(--amber);background:var(--cream);font-weight:550}
.eng{font-size:13px;line-height:1.4;margin-top:4px;overflow-wrap:anywhere}
.code{font:600 14px/1.4 var(--mono);color:var(--muted);letter-spacing:.06em}
.concepts{white-space:nowrap}
.details{gap:9px;flex-wrap:wrap;font-variant-numeric:tabular-nums}
.model{font-weight:600}
.details .muted{font-size:13px;border-left:1px solid var(--rule);line-height:1.15;padding-left:10px}
.actions{margin-top:auto;border-top:1px solid var(--rule);padding-top:10px;gap:6px;font-size:13px;color:var(--muted)}
.meta{font-size:13px}
.get{display:inline-flex;align-items:center;justify-content:center;gap:6px;font-weight:560;min-height:30px;white-space:nowrap}
#noResults{padding:65px 0;text-align:center}
#noResults p{margin-bottom:18px}
#matching{margin-bottom:16px;color:var(--blue)}
footer{flex-wrap:wrap;justify-content:space-between;padding-top:24px;margin-top:28px;border-top:1px solid var(--rule);font-size:13px;color:var(--muted)}
nav{flex-wrap:wrap;gap:10px 20px}
dialog{border:none;border-radius:16px;color:var(--ink);background:var(--page);width:min(93vw,1080px);max-width:100%;max-height:93dvh;padding:0;box-shadow:0 24px 85px #04132659;overscroll-behavior:contain}
dialog::backdrop{background:#091727ab;backdrop-filter:blur(6px)}
#instructions{width:min(92vw,720px)}
.dialogpad{padding:20px 24px}
.views{align-items:flex-start}
.icon{display:grid;place-items:center;min-width:36px;height:36px;border:1px solid var(--rule);border-radius:50%}
.tabs{flex-wrap:wrap;gap:4px;margin-top:16px}
.tabs button{font-size:14px;padding:8px 15px;color:var(--muted);border-radius:7px}
.tabs button[aria-pressed=true]{background:var(--ink);color:var(--paper)}
#viewer{background:var(--paper);display:grid;gap:2px;justify-items:center}
#viewer a{position:relative;display:block;cursor:zoom-in;max-width:100%}
#viewer img{display:block;max-width:100%;max-height:48dvh;margin:auto;width:auto;height:auto}
#viewer.compare img{max-height:25dvh}
#viewer a:focus-visible{outline-offset:-4px}
#viewer.compare a::after{content:attr(data-side);position:absolute;left:10px;bottom:7px;color:white;background:#0b253cbf;padding:2px 7px;border-radius:5px;font-size:12px}
.attributes{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px 18px;align-items:start;margin:0 0 14px}
dt{font-size:12px;margin-bottom:3px}
dd{font-weight:550;font-size:15px;font-variant-numeric:tabular-nums}
#note{font-size:13px;line-height:1.5;color:var(--muted)}
.fbar{border-top:1px solid var(--rule);margin-top:14px;padding-top:12px;flex-wrap:wrap}
.file{font:13px var(--mono);color:var(--muted);overflow-wrap:anywhere}
#instructions ol{padding-left:24px;line-height:1.65}
#instructions li{margin:10px 0}
#instructions p{border-radius:10px;background:var(--cream);color:var(--amber);padding:14px 16px;margin:18px 0}
#instructions nav{border-top:1px solid var(--rule);padding-top:18px;font-size:14px}
@media(min-width:1000px) and (max-height:820px){
 .dialogpad{padding:14px 20px}.tabs{margin-top:9px}.tabs button{padding:6px 13px}
 #viewer.compare img{max-height:23dvh}
}
@media(max-width:1020px){
 #list{grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
 .attributes{grid-template-columns:repeat(3,minmax(0,1fr))}
}
@media(max-width:890px){
 .tools{flex-basis:100%;justify-content:start}.tools label{max-width:none}
}
@media(max-width:650px){
 #list{grid-template-columns:minmax(0,1fr)}
 .head{padding:14px 0}.head button{font-size:13px;padding:8px 10px}
 .wordmark{font-size:19px;gap:7px}.logo{width:32px;height:32px}
 .line{margin:21px 0 15px;gap:16px}.line .muted{font-size:13px}
 .tools{flex-wrap:wrap;gap:8px}.tools label{min-width:100%}
 .alert{margin-bottom:16px}
 .info{padding:15px 16px 10px;gap:10px}.get{min-height:40px}
 .actions{padding-top:5px}
 .dialogpad{padding:16px}.tabs{gap:3px}
 .tabs button{padding:9px;font-size:13px}
 .attributes{gap:12px 9px}.attributes dd{font-size:13px}.attributes dt{font-size:11px}
 input,select{font-size:16px}
 .views h2{font-size:17px}#viewer img{width:100%}
}
@media(max-width:375px){
 .dialogpad{padding:12px}.tabs button{padding:8px 6px}
 .attributes{grid-template-columns:repeat(2,minmax(0,1fr))}
 .meta,.line .muted{font-size:12px}.actions{gap:3px}
}
@media(pointer:coarse){
 .icon{height:44px;min-width:44px}.tabs button,.get{min-height:44px}
}
</style>
</head>
<body>
<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0" style="position:absolute" aria-hidden="true">
<defs>
<symbol id="download" viewBox="0 0 24 24"><path d="M12 3v12m-5-5 5 5 5-5M4 15v4c0 1 .6 2 2 2h12c1.4 0 2-1 2-2v-4"/></symbol>
<symbol id="x" viewBox="0 0 24 24"><path d="m6 6 12 12M6 18 18 6"/></symbol>
<symbol id="zoom" viewBox="0 0 24 24"><path d="M14 5h5v5M10 19H5v-5M19 5l-6 6m-2 2-6 6"/></symbol>
</defs>
</svg>
<main>
<header class="head">
 <div class="wordmark">
 <svg class="logo" viewBox="0 0 40 40" aria-hidden="true">
  <path fill="#b3e7f8" d="M20 4Q22 5 22 12v3l12 9v2l-12-4-1 8 4 4v1l-5-1-5 1v-1l4-4-1-8-12 4v-2l12-9v-3q0-7 2-8"/>
  <circle cx="6" cy="25" r="1.6" fill="#ff6f62"/><circle cx="34" cy="25" r="1.6" fill="#61e3b6"/>
 </svg>Winglight</div>
 <button class="guidebtn" type="button">@@GUIDE@@</button>
</header>
<div class="line">
 <div><h1>航司与机型</h1><p class="muted">@@STATS@@</p></div>
 <div class="tools" role="search">
 <label><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true" class="glass"><circle cx="10.4" cy="10.4" r="7.2"/><path d="m16 16 5.1 5.1"/></svg>
 <input id="search" type="search" aria-label="搜索航司、代码或机型" placeholder="搜索航司、代码或机型"></label>
 <label class="dropdown"><select id="aircraft" aria-label="筛选机型"><option value="">全部机型</option>@@OPTIONS@@</select>
 <svg width="15" height="15" aria-hidden="true" class="down" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8"><path d="m4 7 6 6 6-6"/></svg></label>
 </div>
</div>
<p class="alert">@@VIEWS@@<strong>模型包含 GPL 素材，可能与 Epic 许可条款冲突。</strong> <button class="guidebtn" type="button">使用前查看限制</button></p>
<noscript>请在浏览器中启用 JavaScript 以查看预览，或直接打开 GLB 文件夹。</noscript>
<p id="matching" class="muted" role="status" hidden></p>
<section id="list" aria-label="机型与涂装"></section>
<div id="noResults" hidden><p>没有找到匹配的航司或机型。</p><button id="reset" type="button" class="light">清除筛选</button></div>
<footer><span>Winglight · glTF 2.0 / GLB</span><nav aria-label="随附资料">@@DOCS@@</nav></footer>
</main>

<template id="card">
 <article class="entry">
  <button class="preview" type="button">
   <img loading="lazy" decoding="async" alt="">
   <span class="expand"><svg width="18" height="18" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><use href="#zoom"/></svg></span>
  </button>
  <div class="info">
   <div class="identity">
    <div><div class="name"><h2></h2><span class="badge" hidden>概念涂装</span></div><p class="eng"></p></div>
    <span class="code"></span>
   </div>
   <div class="details"><span class="model"></span><span class="muted"></span></div>
   <div class="actions"><span class="meta"></span><a class="get" download>
    <svg width="17" height="17" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><use href="#download"/></svg>下载 GLB
   </a></div>
  </div>
 </article>
</template>
<dialog id="detail" aria-labelledby="name">
 <div class="dialogpad">
  <div class="views">
   <div><div class="name"><h2 id="name"></h2><span class="badge" hidden>概念涂装</span></div><p class="eng"></p></div>
   <button class="icon" id="close" type="button" aria-label="关闭预览"><svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><use href="#x"/></svg></button>
  </div>
  <div class="tabs" role="group" aria-label="查看角度">
   <button data-view="parked" hidden>停机</button>
   <button data-view="left">左侧</button><button data-view="right">右侧</button>
   <button data-view="nose">左前</button><button data-view="tail">右后</button>
   <button data-view="compare">两侧对比</button>
  </div>
 </div>
 <div id="viewer" aria-live="polite"></div>
 <div class="dialogpad">
  <dl class="attributes"></dl>
  <p id="note"></p>
  <div class="fbar"><span class="file"></span>
   <a class="get" download><svg width="17" height="17" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><use href="#download"/></svg><span></span></a>
  </div>
 </div>
</dialog>
<dialog id="instructions" aria-labelledby="help">
 <div class="dialogpad">
  <div class="views">
   <h2 id="help">@@GUIDE@@</h2>
   <button class="icon" type="button" aria-label="关闭说明"><svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><use href="#x"/></svg></button>
  </div>
  <p>Epic 将 GPL 列为不兼容许可。将这些模型与 Unreal Engine 结合使用可能违反许可条款。请在导入前核实相关授权，必要时取得独立许可。模型、涂装和航司标识的权利分别归相应权利人。</p>
  <ol>@@BLENDER@@
   <li>确认授权后，在 UE5 选择 <b>File → Import Into Level</b>，从 GLB 文件夹选取一份模型，指定独立的内容目录。</li>
   <li>使用 Interchange 导入静态网格、材质和纹理。保留原始法线，关闭合并网格以保留各个风扇的轴心。可用选项随引擎版本变化。</li>
   <li>导入缩放保持为 1。GLB 使用米，UE 默认使用厘米。用详情里的机长和翼展核对导入结果。</li>
  </ol>
  <div class="muted">@@RENDER@@GLB 是带内嵌贴图的静态外观模型，灯光、天气和风扇动画由应用提供。不同机型的预览比例各自适配画面。</div>
  <nav aria-label="许可及随附资料" style="margin-top:18px">@@DOCS@@</nav>
 </div>
</dialog>
<script>
"use strict";
const rows=@@DATA@@;
const $=selector=>document.querySelector(selector);
const entries=[];
const norm=v=>v.normalize("NFKC").toLowerCase().replace(/[\s.·_-]+/g,"");
const detail=$("#detail"),viewer=$("#viewer"),guide=$("#instructions");
const allViews=[...detail.querySelectorAll("[data-view]")];
let selected=null;
function setView(name) {
  for (const btn of allViews) btn.setAttribute("aria-pressed",String(name===btn.dataset.view));
  viewer.replaceChildren();
  viewer.classList.toggle("compare",name==="compare");
  for (const key of (name==="compare"?["left","right"]:[name])){
    const a=document.createElement("a"),im=document.createElement("img");
    a.href="Preview/"+selected.id+"-"+key+".png";
    a.target="_blank";a.rel="noopener";
    a.dataset.side=allViews.find(b=>b.dataset.view===key).textContent;
    im.src=a.href; im.alt=selected.title+" "+selected.plane+" "+a.dataset.side;
    a.setAttribute("aria-label","查看原始尺寸 · "+im.alt);
    a.append(im);viewer.append(a);
  }
}
function openView(d){
  selected=d;
  $("#name").textContent=d.title+" · "+d.plane;
  $("#detail .badge").hidden=!d.concept;
  $("#detail .eng").textContent=[d.english,d.code,d.variant].filter(Boolean).join("　/　");
  $("#note").textContent=d.note;
  $("#detail .file").textContent=d.id+".glb";
  $("#detail .get").href="GLB/"+d.id+".glb";
  $("#detail .get span").textContent="下载 GLB · "+d.size;
  const specs=[["模型机长",d.length+" m"],["模型翼展",d.span+" m"],["发动机",d.fans+" × "+d.engine],["三角面",d.tris],["主贴图",d.paint],["内嵌图片",d.images+" 张"]];
  const dl=$("#detail .attributes");dl.replaceChildren();
  for(const [label,value] of specs){
    const group=document.createElement("div"),term=document.createElement("dt"),text=document.createElement("dd");
    term.textContent=label;text.textContent=value;
    group.append(term,text);dl.append(group);
  }
  $('[data-view="parked"]').hidden=!d.parked;
  setView(d.parked?"parked":"left");
  detail.showModal();detail.scrollTop=0;
}
for(const d of rows){
  const card=$("#card").content.firstElementChild.cloneNode(true);
  const el=s=>card.querySelector(s);
  el(".preview").classList.toggle("parked",d.parked);
  el("img").src="Preview/"+d.id+".jpg";
  el(".preview").setAttribute("aria-label","查看 "+d.title+" "+d.plane+" 多角度预览");
  el(".preview").addEventListener("click",()=>openView(d));
  el("h2").textContent=d.title;
  el(".eng").textContent=d.english;
  el(".code").textContent=d.code;
  el(".badge").hidden=!d.concept;
  el(".model").textContent=d.plane;
  el(".details .muted").textContent=d.fans+" × "+d.engine;
  el(".meta").textContent=d.paint+" px  ·  "+d.size.replace(" ","\u00a0");
  el(".get").href="GLB/"+d.id+".glb";
  el(".get").setAttribute("aria-label","下载 "+d.title+" "+d.plane+" GLB");
  $("#list").append(card);
  const airframe=d.maker==="Boeing"?"B"+d.plane:d.plane;
  entries.push({card,aircraft:d.aircraft,index:[d.id,d.aircraft,d.maker,d.plane,d.title,d.english,d.code,d.engine,d.aliases,d.variant,d.note,airframe].map(norm)});
}
function filter(){
  const type=$("#aircraft").value, tokens=$("#search").value.trim().split(/\s+/).map(norm);
  let count=0;
  for(const e of entries){
    e.card.hidden=!!(type&&type!==e.aircraft)||!tokens.every(t=>e.index.some(field=>field.includes(t)));
    if(!e.card.hidden) count++;
  }
  $("#matching").hidden=count===entries.length||!count;
  $("#matching").textContent="匹配 "+count+" 份模型";
  $("#noResults").hidden=!!count;
}
$("#search").addEventListener("input",filter);
$("#aircraft").addEventListener("change",filter);
$("#reset").addEventListener("click",()=>{$("#search").value="";$("#aircraft").value="";filter();$("#search").focus()});
for(const btn of allViews)btn.addEventListener("click",()=>setView(btn.dataset.view));
$("#close").addEventListener("click",()=>detail.close());
for(const btn of document.querySelectorAll(".guidebtn"))btn.addEventListener("click",()=>guide.showModal());
guide.querySelector("button").addEventListener("click",()=>guide.close());
for(const modal of [detail,guide]) modal.addEventListener("click",e=>{
  if(e.target!==modal)return;
  const r=modal.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)modal.close();
});
filter();
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'outputs/Expansion')
    parser.add_argument('--metal', type=Path, default=ROOT / '.build/expansion/metal')
    parser.add_argument('--catalog', type=Path)
    args = parser.parse_args()
    build(args.output, args.metal, args.catalog or args.output / 'expansion.json')


if __name__ == '__main__':
    main()
