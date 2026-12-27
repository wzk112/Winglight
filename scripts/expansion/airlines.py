#!/usr/bin/env python3
"""Build the two-way airline index in docs/AIRLINES.md from the runtime catalog."""
from collections import defaultdict
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLANES = dict(zip(
    'airbus a20n a321 a21n a332 a333 a339 a359 a35k boeing b38m b744 b748 b763 b77w b788 b789 b78x e190 at76 dh8c dh8d sf34 a223 a388 b763f'.split(),
    ['A320-200', 'A320neo', 'A321-200', 'A321neo', 'A330-200', 'A330-300', 'A330-900',
     'A350-900', 'A350-1000', '737-800', '737 MAX 8', '747-400', '747-8i', '767-300ER', '777-300ER',
     '787-8', '787-9', '787-10', 'E190', 'ATR 72-600', 'Dash 8-300', 'Dash 8 Q400', 'Saab 340B',
     'A220-300', 'A380-800', '767-300F']))
REGIONS = ['中国', '亚洲与中东', '欧洲', '美洲', '大洋洲', '非洲']


def label(rows):
    count = f' ×{len(rows)}' if len(rows) > 1 else ''
    row = rows[0]
    if row.get('fictional'):
        return count + '（概念涂装）'
    if all('历史涂装' in r['note'] for r in rows):
        return count + ('（Comair 历史涂装）' if row['code'] == 'BAW' else '（历史涂装）')
    return count + {
        ('CCA', 'a359'): '（星空联盟）', ('QFA', 'b789'): '（百年纪念）',
        ('CXA', 'b789'): '（投影适配）'
    }.get((row['code'], row['aircraft']), '')


def main():
    catalog = json.loads((ROOT / 'Sources/Winglight/Resources/Liveries/catalog.json').read_text())
    brands = defaultdict(lambda: defaultdict(list))
    codes = defaultdict(set)
    regions = {}
    for row in catalog:
        code = row['code']
        if code == 'BOE':
            continue
        if code.startswith('CCA-'):
            code = 'CCA'
        if code == 'VT-AXA':
            code = 'AXB'
        name = '中国国际航空' if code == 'CCA' else row['title'].split(' · ')[0]
        region = '欧洲' if code == 'BAW' else row['region']
        assert regions.setdefault(name, region) == region
        brands[name][row['aircraft']].append(row)
        codes[name].add(code)
    groups = {reg: sorted((n for n in brands if regions[n] == reg), key=lambda n: min(codes[n]))
              for reg in REGIONS}
    counts = {n: sum(map(len, bytype.values())) for n, bytype in brands.items()}
    assert sum(map(len, groups.values())) == len(brands)
    assert {k for bytype in brands.values() for k in bytype} == set(PLANES)
    assert sum(counts.values()) + 1 == len(catalog)
    pairs = sum(map(len, brands.values()))
    out = ['# Winglight 1.9.0 · 航司与机型对照表', '',
           f'Mac 版共收录 **{len(brands)} 个航司品牌、{len(PLANES)} 种机型、{pairs} 个航司机型组合**。'
           f'{sum(counts.values())} 款航司涂装加上 1 款波音 787-8 原厂涂装，共 {len(catalog)} 款。', '',
           '机型或航司后的 × 数字表示同一组合的涂装数量，未标数字的为 1 款。表中含历史和适配涂装。'
           '日本越洋航空 E190 为概念涂装。实机依据见 [新增组合核对表](EXPANSION_FLEETS.md)。', '',
           ' · '.join(f'[{reg}](#{reg})' for reg in REGIONS + ['按机型查航司']), '']
    for reg, names in groups.items():
        out.extend([f'## {reg}', '',
                    f'{len(names)} 个品牌 · {sum(len(brands[n]) for n in names)} 个组合 · '
                    f'{sum(counts[n] for n in names)} 款涂装', '',
                    '| 航司 | 目录代码 | 机型 | 涂装数 |', '|---|---|---|---:|'])
        for name in names:
            types = '、'.join(title + label(brands[name][k]) for k, title in PLANES.items()
                             if k in brands[name])
            out.append(f'| {name} | {" / ".join(sorted(codes[name]))} | {types} | {counts[name]} |')
        out.append('')
    out.extend(['## 按机型查航司', ''])
    for key, title in PLANES.items():
        names = [n for n in brands if key in brands[n]]
        out.extend([f'### {title}', '',
                    f'{len(names)} 个品牌 · {sum(len(brands[n][key]) for n in names)} 款航司涂装',
                    '', '| 地区 | 航司 |', '|---|---|'])
        for reg, local in groups.items():
            matches = [n + label(brands[n][key]) for n in local if key in brands[n]]
            if matches:
                out.append(f'| {reg} | {"、".join(matches)} |')
        out.append('')
    out.extend(['## 统计口径', '',
                '按应用内中文品牌归并。国航牡丹系列计入中国国际航空，南非 Comair 的历史涂装归入英国航空。'
                '同品牌的不同代码合并展示，地区沿用应用目录的分类。', '',
                '本表由 [生成脚本](../scripts/expansion/airlines.py) 根据 [应用目录](../Sources/Winglight/Resources/Liveries/catalog.json) 生成。'
                '另见 [逐款 CSV](../LIVERY_CATALOG.csv)。', ''])
    (ROOT / 'docs/AIRLINES.md').write_text('\n'.join(out))


if __name__ == '__main__':
    main()
