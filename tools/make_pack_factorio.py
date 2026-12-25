# -*- coding: utf-8 -*-
"""Factorio 原始配方数据 -> packs/factorio.json。

机器归属用配方 category 代替，速度按"常用中期档位"折算：
  装配类 -> 装配机 Mk2（0.75）
  冶炼类 -> 钢炉（2.0）
  化工/炼油/离心/火箭 -> 1.0
这样算出来的是"每台每分钟"的近似值，不是某一台机器的实测值。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'factorio_raw.json')
OUT = os.path.join(ROOT, 'packs', 'factorio.json')

CATEGORY_ZH = {
    'crafting': '装配',
    'smelting': '冶炼',
    'chemistry': '化工',
    'oil-processing': '炼油',
    'centrifuging': '离心',
    'rocket-building': '火箭',
    'advanced-crafting': '高级装配',
    'crafting-with-fluid': '流体装配',
    'pressing': '压制',
}

# 各配方类别对应的默认机器速度（Factorio 2.0 基础版）
CATEGORY_SPEED = {
    'crafting': 0.75,            # 装配机 Mk2
    'advanced-crafting': 0.75,
    'crafting-with-fluid': 0.75,
    'smelting': 2.0,             # 钢炉
    'chemistry': 1.0,            # 化工厂
    'oil-processing': 1.0,       # 炼油厂
    'centrifuging': 1.0,         # 离心机
    'rocket-building': 1.0,      # 火箭发射井
    'pressing': 1.0,
}


def pretty(name):
    return ' '.join(w.capitalize() for w in str(name).split('-'))


def main():
    raw = json.load(open(SRC, encoding='utf-8'))
    recipes = [r for r in raw['recipes'] if not r.get('hidden')]
    items, units = {}, []
    for r in recipes:
        cat = r['category']
        speed = CATEGORY_SPEED.get(cat, 1.0)
        rid = r['name']
        t = float(r.get('time') or 0.5)
        if t <= 0:
            continue
        per = 60.0 / t * speed
        ins = {i['name']: i['amount'] * per for i in r['ingredients']}
        outs = {i['name']: i['amount'] * per for i in r['results']}
        for k in list(ins) + list(outs):
            items.setdefault(k, {'en': pretty(k), 'zh': None})
        units.append({
            'id': '%s::%s' % (cat, rid),
            'building': cat,
            'label_zh': '%s－%s' % (CATEGORY_ZH.get(cat, cat), pretty(rid)),
            'input': {k: round(v, 4) for k, v in ins.items()},
            'output': {k: round(v, 4) for k, v in outs.items()},
            'construction': {},
            'power': 0,
            'speed': speed,
        })
    pack = {
        'key': 'factorio',
        'title': '异星工厂 Factorio',
        'title_en': 'Factorio',
        'features': {'construction': False, 'power': False, 'map': False, 'rate_unit': '每分'},
        'notes': ['数据来自官方 factorio-data 的 recipe.lua（英文名）',
                  '机器速度按常用档位折算：装配机Mk2=0.75、钢炉=2、化工厂/炼油厂/离心机=1',
                  '机器归属用配方类别代替，未区分具体机器',
                  '插件/信标通过界面「增益」下拉模拟（生产力 +40% / 速度插件 +80% / '
                  '信标按 2×速度插件3、传输效率 1.5 折算，未计额外耗电）'],
        'items': items,
        'buildings': {c: {'zh': CATEGORY_ZH.get(c, c)} for c in
                      {u['building'] for u in units}},
        'units': units,
        'goals': {},
        # 插件简化模型：生产力只加产出，速度插件同时放大输入输出
        'modifiers': [
            {'key': 'pm4', 'label_zh': '生产力插件 ×4（+40% 产出）',
             'label_en': 'Productivity modules x4 (+40% output)', 'output': 1.4,
             'note_zh': '插件额外耗电未计（本包不含电力数据）',
             'note_en': 'Module energy penalty not modeled (no power data)'},
            {'key': 'sm4', 'label_zh': '速度插件 ×4（+80% 速度）',
             'label_en': 'Speed modules x4 (+80% speed)', 'speed': 1.8,
             'note_zh': '插件额外耗电未计（本包不含电力数据）',
             'note_en': 'Module energy penalty not modeled (no power data)'},
            # 信标：每个信标 2 个速度插件 3，传输效率 1.5 -> +150% 速度/信标
            {'key': 'b1', 'label_zh': '信标 ×1（+150% 速度）',
             'label_en': '1 beacon (+150% speed)', 'speed': 2.5,
             'note_zh': '信标额外耗电未计（本包不含电力数据）',
             'note_en': 'Beacon energy penalty not modeled (no power data)'},
            {'key': 'b2', 'label_zh': '信标 ×2（+300% 速度）',
             'label_en': '2 beacons (+300% speed)', 'speed': 4.0,
             'note_zh': '信标额外耗电未计（本包不含电力数据）',
             'note_en': 'Beacon energy penalty not modeled (no power data)'},
            {'key': 'b4', 'label_zh': '信标 ×4（+600% 速度）',
             'label_en': '4 beacons (+600% speed)', 'speed': 7.0,
             'note_zh': '信标额外耗电未计（本包不含电力数据）',
             'note_en': 'Beacon energy penalty not modeled (no power data)'},
            {'key': 'b8', 'label_zh': '信标 ×8（+1200% 速度）',
             'label_en': '8 beacons (+1200% speed)', 'speed': 13.0,
             'note_zh': '信标额外耗电未计（本包不含电力数据）',
             'note_en': 'Beacon energy penalty not modeled (no power data)'},
            {'key': 'b4pm4', 'label_zh': '信标 ×4 + 生产力插件 ×4（+600% 速度 / +40% 产出）',
             'label_en': '4 beacons + 4 prod modules (+600% speed / +40% output)',
             'speed': 7.0, 'output': 1.4,
             'note_zh': '信标与插件的额外耗电未计（本包不含电力数据）',
             'note_en': 'Extra power from beacons/modules not modeled (no power data)'},
            {'key': 'b8pm4', 'label_zh': '信标 ×8 + 生产力插件 ×4（+1200% 速度 / +40% 产出）',
             'label_en': '8 beacons + 4 prod modules (+1200% speed / +40% output)',
             'speed': 13.0, 'output': 1.4,
             'note_zh': '信标与插件的额外耗电未计（本包不含电力数据）',
             'note_en': 'Extra power from beacons/modules not modeled (no power data)'},
        ],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(pack, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print('包已写:', OUT)
    print('物品 %d / 类别 %d / 配方单元 %d' % (len(items), len(pack['buildings']), len(units)))


if __name__ == '__main__':
    main()
