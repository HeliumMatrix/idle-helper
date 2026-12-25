# -*- coding: utf-8 -*-
"""提取脚本的公共设施：统一输出、名字美化、速率换算、包写出。"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
PACKS = os.path.join(ROOT, 'packs')


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save_json(path, obj, indent=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
    return path


def pretty(name):
    """iron-gear-wheel -> Iron Gear Wheel"""
    return ' '.join(w.capitalize() for w in str(name).split('-'))


def per_minute(amount, seconds):
    """每 N 秒产出 amount -> 每分钟产出。"""
    if not seconds:
        return 0.0
    return round(float(amount) * 60.0 / float(seconds), 4)


def emit_pack(pack, key=None):
    """写 packs/<key>.json 并打印摘要。"""
    key = key or pack['key']
    path = os.path.join(PACKS, key + '.json')
    save_json(path, pack)
    print('[%s] 物品 %d / 建筑 %d / 单元 %d -> %s'
          % (key, len(pack.get('items') or {}), len(pack.get('buildings') or {}),
             len(pack.get('units') or []), path))
    return path


def make_items(*resources):
    """快速构造 items 字典（中文名可传 dict）。"""
    out = {}
    for r in resources:
        if isinstance(r, dict):
            for k, v in r.items():
                out[k] = v if isinstance(v, dict) else {'zh': v}
        else:
            out[r] = {'zh': r}
    return out


def unit(uid, building, label, inputs, outputs, construction=None, power=0):
    return {
        'id': uid,
        'building': building,
        'label_zh': label,
        'input': dict(inputs or {}),
        'output': dict(outputs or {}),
        'construction': dict(construction or {}),
        'power': float(power or 0),
    }
