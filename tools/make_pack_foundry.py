# -*- coding: utf-8 -*-
"""把 foundry_raw.json 转成通用游戏包 packs/foundry.json。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', 'foundry_raw.json')
OUT = os.path.join(ROOT, 'packs', 'foundry.json')


def main():
    raw = json.load(open(SRC, encoding='utf-8'))
    items = {k: {'zh': v.get('zh'), 'en': v.get('en'), 'icon': v.get('icon')}
             for k, v in raw['items'].items()}
    buildings = {}
    for bid, b in raw['buildings'].items():
        buildings[bid] = {'zh': b.get('name_zh'), 'size': b.get('size')}
    units = []
    for u in raw['units']:
        units.append({
            'id': u['id'],
            'building': u['building'],
            'label_zh': u['label_zh'],
            'input': {k: round(v, 4) for k, v in u['input'].items()},
            'output': {k: round(v, 4) for k, v in u['output'].items()},
            'construction': u.get('construction') or {},
            'power': u.get('power') or 0,
        })
    pack = {
        'key': 'foundry',
        'title': 'FOUNDRY 铸造',
        'title_en': 'FOUNDRY',
        'features': {'construction': True, 'power': False, 'map': False,
                     'rate_unit': '每分'},
        'notes': ['数据来自游戏自带 YAML + 官方中文语言包',
                  '速率 = 配方时间换算到每分钟 × 建筑档位速度（装配机 I/II/III = 1/1.5/2）',
                  '液体/气体输入已纳入（ElementTemplate）；高炉模式未纳入：'
                  '产出速率取决于热风与炉温，没有可直接换算的每周期速率'],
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
