# -*- coding: utf-8 -*-
"""把 CivIdle / Industry Idle 的现有数据转成统一游戏包。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'data')
PACKS = os.path.join(ROOT, 'packs')


def load(name):
    with open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def make_cividle():
    recipes = load('cividle_recipes.json')['recipes']
    names = load('names_zh.json')['civ']
    zh_res = names.get('resources', {})
    zh_bld = names.get('buildings', {})

    items = {r: {'zh': zh_res.get(r), 'en': r} for r in recipes}
    for r in recipes.values():
        for k in list(r.get('output', {})) + list(r.get('input', {})) + list(r.get('construction', {})):
            items.setdefault(k, {'zh': zh_res.get(k), 'en': k})

    units = []
    for bid, r in recipes.items():
        units.append({
            'id': bid,
            'building': bid,
            'label_zh': zh_bld.get(bid) or bid,
            'input': dict(r.get('input') or {}),
            'output': dict(r.get('output') or {}),
            'construction': dict(r.get('construction') or {}),
            'power': 0,
            'deposit': list((r.get('deposit') or {}).keys()),
        })

    pack = {
        'key': 'cividle',
        'title': '放置文明 CivIdle',
        'title_en': 'CivIdle',
        'features': {'construction': True, 'power': False, 'map': True, 'rate_unit': '每周期'},
        'notes': ['建筑即产线；有地块沉积约束；产量 = 基础 ×（等级+电气化）× 容量'],
        'items': items,
        'buildings': {b: {'zh': zh_bld.get(b), 'size': [1, 1]} for b in recipes},
        'units': units,
        'goals': {'tech': 'Science', 'econ': 'Coin'},
    }
    out = os.path.join(PACKS, 'cividle.json')
    json.dump(pack, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('cividle: 物品 %d / 单元 %d -> %s' % (len(items), len(units), out))


def make_industryidle():
    buildings = load('industryidle_buildings.json')['buildings']
    names = load('names_zh.json')['ind']
    zh_res = names.get('resources', {})
    zh_bld = names.get('buildings', {})

    items = {'Power': {'zh': '电力', 'en': 'Power'}}
    for b, r in buildings.items():
        for k in list(r.get('output', {})) + list(r.get('input', {})):
            items.setdefault(k, {'zh': zh_res.get(k), 'en': k})

    units = []
    for bid, r in buildings.items():
        outs = dict(r.get('output') or {})
        pw = r.get('power') or 0
        # 既没有物品产出、也不是发电厂：属于总部/央行这类特殊建筑，
        # 效果（现金、贸易加成）不在本模型里，跳过以免污染产线图
        if not outs and pw <= 0:
            continue
        ins = dict(r.get('input') or {})
        # 把电力也建成资源：耗电建筑需要 Power 输入，发电建筑产出 Power，
        # 这样规划器会自动把发电厂纳入产线
        if pw < 0:
            ins['Power'] = ins.get('Power', 0) + (-pw)
        elif pw > 0:
            outs['Power'] = outs.get('Power', 0) + pw
        units.append({
            'id': bid,
            'building': bid,
            'label_zh': zh_bld.get(bid) or bid,
            'input': ins,
            'output': outs,
            'construction': {},
            'power': pw,
        })

    pack = {
        'key': 'industryidle',
        'title': '放置工业 Industry Idle',
        'title_en': 'Industry Idle',
        'features': {'construction': False, 'power': True, 'map': False, 'rate_unit': '每周期'},
        'notes': ['资源可用市场购买；耗电为负 power'],
        'items': items,
        'buildings': {b: {'zh': zh_bld.get(b), 'size': [1, 1]} for b in buildings},
        'units': units,
        'goals': {'tech': 'Sci', 'econ': None},
        '_notes_power': 'Power 作为资源参与规划：耗电建筑有 Power 输入，发电建筑有 Power 产出',
    }
    out = os.path.join(PACKS, 'industryidle.json')
    json.dump(pack, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print('industryidle: 物品 %d / 单元 %d -> %s' % (len(items), len(units), out))


if __name__ == '__main__':
    make_cividle()
    make_industryidle()
