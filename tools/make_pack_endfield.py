#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build packs/endfield.json from data/_dl/endfield_recipes.json (Arknights: Endfield 1.7).

Data provenance chain (see NOTICE/README):
  rmxlinux/EndfieldData (TableCfg unpacked data, 1.7)
    -> OoWJZZoO/endfield-recipes (MIT build scripts; endfield_recipes.json, 2026-11-27 snapshot)
The recipe data is third-party fan data, not authored by this project. Keep attribution.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', '_dl', 'endfield_recipes.json')
OUT = os.path.join(ROOT, 'packs', 'endfield.json')


def round6(v):
    return round(float(v), 6)


def main():
    d = json.load(open(SRC, encoding='utf-8'))
    fac = {f['id']: f for f in d['facilities']}
    items = {}
    for it in d['items']:
        names = it.get('names') or {}
        items[it['id']] = {
            'zh': names.get('zh') or names.get('en') or it['id'],
            'en': names.get('en') or names.get('zh') or it['id'],
            'endfield_category': it.get('category'),
            'tier': it.get('tier'),
            'is_base_resource': bool(it.get('isBaseResource')),
        }
    units = []
    skipped_event = skipped_no_output = skipped_unknown = 0
    for r in d['recipes']:
        rid = r.get('id')
        fid = r.get('facilityId')
        if 'eventId' in (r.get('availability') or {}):
            skipped_event += 1
            continue
        outs = r.get('outputs') or []
        if not outs:
            skipped_no_output += 1
            continue
        t = float(r.get('craftingTime') or 0)
        if t <= 0 or fid not in fac or any((x['itemId'] not in items) for x in (r.get('inputs') or []) + outs):
            skipped_unknown += 1
            continue
        scale = 60.0 / t
        inp = {}
        for x in r.get('inputs') or []:
            inp[x['itemId']] = round6(inp.get(x['itemId'], 0.0) + x['amount'] * scale)
        out = {}
        for x in outs:
            out[x['itemId']] = round6(out.get(x['itemId'], 0.0) + x['amount'] * scale)
        f = fac[fid]
        fname = (f.get('names') or {}).get('zh') or fid
        out_names = ' + '.join(items[x['itemId']]['zh'] for x in outs)
        power = -float(f.get('powerConsumption') or 0)
        units.append({
            'id': rid,
            'building': fid,
            'label_zh': '%s－%s' % (fname, out_names),
            'input': inp,
            'output': out,
            'construction': {},
            'power': power,
            'recipe_id': rid,
            'facility_tier': f.get('tier'),
        })
    pack = {
        'key': 'endfield',
        'title': '终末地 Endfield',
        'title_en': 'Arknights: Endfield',
        'features': {'construction': False, 'power': True, 'map': False, 'rate_unit': '每分'},
        'data_version': d.get('gameVersion'),
        'notes': [
            '非官方同人配平数据：源 rmxlinux/EndfieldData 的 %s 版本 TableCfg 解包，经 OoWJZZoO/endfield-recipes 整理（快照 %s，data/_dl/endfield_recipes.json sha256 90ed9157…）' % (d.get('gameVersion'), d.get('extractedAt')),
            '原始 %d 条配方中保留 %d 条常驻物品配方；跳过活动限时 %d 条、无物品产出的纯发电配方 %d 条、无效 %d 条' % (len(d.get('recipes') or []), len(units), skipped_event, skipped_no_output, skipped_unknown),
            '速率 = 单次投入/产出 × 60 / craftingTime（每分钟）；建筑耗电取设施的 powerConsumption 并记为负值；未建模的建筑造价、科技解锁、气体环境与副产物供给抵扣暂未加入',
            '配方与物品名称版权归鹰角网络/GRYPHLINE 等权利人，仅用于非官方离线同人工具；来源与许可详见 DISCLAIMER.md 与 docs/ENDfield_DATA.md',
        ],
        'items': items,
        'buildings': {fid: {'zh': (f.get('names') or {}).get('zh') or fid, 'tier': f.get('tier'), 'power_consumption': f.get('powerConsumption')} for fid in sorted({u['building'] for u in units})},
        'units': units,
        'goals': {},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(pack, fh, ensure_ascii=False, indent=1)
    print('wrote', OUT)
    print('items=%d buildings=%d units=%d skipped(event=%d,powerOnly=%d,invalid=%d)' % (len(items), len(pack['buildings']), len(units), skipped_event, skipped_no_output, skipped_unknown))
    return 0


if __name__ == '__main__':
    sys.exit(main())
