# -*- coding: utf-8 -*-
"""把任意来源的"配方书 JSON"校验并规范成标准游戏包。

用法：
    python tools/import_pack.py 输入.json [-o packs/<key>.json] [--check]

输入只要满足最小结构即可（见 packs/_template.json）：
{
  "key": "mygame",
  "title": "我的游戏",
  "items":  {"ore": {"zh": "矿石"}, "gear": {"zh": "齿轮"}},
  "units":  [{"id": "assembler::gear", "input": {"ore": 2},
              "output": {"gear": 1}, "building": "assembler"}]
}

校验内容：
- 必填字段；unit id 唯一；output 非空
- 数值统一成 float，去掉 0 与负数
- 缺名字的 id 自动补 id 本身
- 有投入但无产线的资源，按"原始资源"提示
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACKS = os.path.join(ROOT, 'packs')


def _pos_float_map(d):
    out = {}
    for k, v in (d or {}).items():
        try:
            fv = float(v)
        except (TypeError, ValueError):
            continue
        if fv > 0:
            out[str(k)] = fv
    return out


def normalize(data, errors, warnings):
    pack = dict(data)
    key = pack.get('key')
    if not key or not isinstance(key, str):
        errors.append('缺少 key（游戏包标识）')
        key = 'unnamed'
    if key.startswith('_'):
        errors.append('包名不能以下划线开头')
    pack['key'] = key
    pack.setdefault('title', key)

    items = pack.get('items') if isinstance(pack.get('items'), dict) else {}
    units = pack.get('units') if isinstance(pack.get('units'), list) else []
    if not isinstance(data.get('items'), dict):
        warnings.append('items 缺失或不是对象，将按 unit 自动补')

    seen = set()
    clean_units = []
    for i, u in enumerate(units):
        if not isinstance(u, dict):
            warnings.append('units[%d] 不是对象，已跳过' % i)
            continue
        uid = u.get('id')
        if not uid:
            errors.append('units[%d] 缺少 id' % i)
            continue
        uid = str(uid)
        if uid in seen:
            warnings.append('重复 unit id 已丢弃：%s' % uid)
            continue
        seen.add(uid)
        ins = _pos_float_map(u.get('input'))
        outs = _pos_float_map(u.get('output'))
        if not outs:
            errors.append('%s 没有有效产出' % uid)
            continue
        clean_units.append({
            'id': uid,
            'building': str(u.get('building') or uid),
            'label_zh': str(u.get('label_zh') or u.get('label') or uid),
            'input': ins,
            'output': outs,
            'construction': _pos_float_map(u.get('construction')),
            'power': float(u.get('power') or 0),
        })
    pack['units'] = clean_units

    # 名字补全：只保留有产出的资源和被引用的资源
    all_res = {r for u in clean_units for r in list(u['input']) + list(u['output'])}
    new_items = {}
    for r in sorted(all_res):
        meta = items.get(r) if isinstance(items.get(r), dict) else {}
        new_items[r] = {'zh': meta.get('zh') or r, 'en': meta.get('en') or r}
    pack['items'] = new_items

    produced = collections.Counter()
    for u in clean_units:
        for r in u['output']:
            produced[r] += 1
    raw = sorted({r for u in clean_units for r in u['input'] if r not in produced})
    if raw:
        warnings.append('这些资源没有产线，按原始资源处理：%s' % ', '.join(raw[:8]))

    if not pack.get('buildings'):
        pack['buildings'] = {u['building']: {'zh': u['building']} for u in clean_units}
    pack.setdefault('features', {'construction': True, 'power': True, 'map': False,
                                 'rate_unit': '每周期'})
    pack.setdefault('goals', {})
    return pack


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('-o', '--out')
    ap.add_argument('--check', action='store_true', help='只校验不写文件')
    args = ap.parse_args()

    with open(args.src, encoding='utf-8') as f:
        data = json.load(f)
    errors, warnings = [], []
    pack = normalize(data, errors, warnings)
    for w in warnings:
        print('警告:', w)
    for e in errors:
        print('错误:', e)
    if errors:
        return 1
    out = args.out or os.path.join(PACKS, pack['key'] + '.json')
    if not args.check:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(pack, f, ensure_ascii=False, indent=1)
        print('已写', out)
    print('物品 %d / 单元 %d' % (len(pack['items']), len(pack['units'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
