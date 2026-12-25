# -*- coding: utf-8 -*-
"""SatisfactoryTools 数据 -> packs/satisfactory.json。

数据源：https://raw.githubusercontent.com/greeny/SatisfactoryTools/master/data/data.json
（items / recipes / buildings，recipe 带 producedIn、time、ingredients、products）
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', '_dl', 'satisfactory_data.json')
OUT = os.path.join(ROOT, 'packs', 'satisfactory.json')


def main():
    d = json.load(open(SRC, encoding='utf-8'))
    items_raw = d.get('items') or {}
    bld_raw = d.get('buildings') or {}
    recipes = d.get('recipes') or {}

    items = {}
    for iid, it in items_raw.items():
        items[iid] = {'en': it.get('name') or iid, 'zh': None,
                      'icon': it.get('slug')}

    buildings = {}
    for bid, b in bld_raw.items():
        meta = b.get('metadata') or {}
        buildings[bid] = {
            'en': b.get('name') or bid,
            'size': b.get('size'),
            'power': meta.get('powerConsumption'),
            'speed': meta.get('manufacturingSpeed'),
        }

    units = []
    for rid, r in recipes.items():
        ins = {x['item']: x['amount'] for x in (r.get('ingredients') or [])
               if x.get('item')}
        outs = {x['item']: x['amount'] for x in (r.get('products') or [])
                if x.get('item')}
        t = r.get('time') or 0
        hosts = r.get('producedIn') or []
        if not outs or not hosts or not t:
            continue
        per = 60.0 / float(t)
        for bid in hosts:
            bmeta = buildings.get(bid) or {}
            speed = bmeta.get('speed') or 1
            units.append({
                'id': '%s::%s' % (bid, rid),
                'building': bid,
                'label_zh': '%s－%s' % (bmeta.get('en') or bid, r.get('name') or rid),
                'input': {k: round(v * per, 4) for k, v in ins.items()},
                'output': {k: round(v * per * (speed or 1), 4) for k, v in outs.items()},
                'construction': {},
                'power': -(bmeta.get('power') or 0),
                'recipe': rid,
                'alternate': bool(r.get('alternate')),
            })

    pack = {
        'key': 'satisfactory',
        'title': 'Satisfactory 幸福工厂',
        'title_en': 'Satisfactory',
        'features': {'construction': False, 'power': True, 'map': False, 'rate_unit': '每分'},
        'notes': ['数据来自 SatisfactoryTools data.json（英文名，缺中文）',
                  '速率已乘建筑 manufacturingSpeed；alternate 配方已保留',
                  '建筑建造材料未收录'],
        'items': items,
        'buildings': buildings,
        'units': units,
        'goals': {},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(pack, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print('包已写:', OUT)
    print('物品 %d / 建筑 %d / 单元 %d' % (len(items), len(buildings), len(units)))


if __name__ == '__main__':
    main()
