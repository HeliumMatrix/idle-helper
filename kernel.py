#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用配平内核：加载"游戏包"，产出规划/平衡/建议。

游戏包（packs/<key>.json）是唯一的游戏相关输入，格式见 docs/PACK_FORMAT.md。
本模块不 import 任何具体游戏，只依赖 planner.py。
"""
from __future__ import annotations

import json
import os

import planner

HERE = os.path.dirname(os.path.abspath(__file__))
PACK_DIR = os.path.join(HERE, 'packs')


# --------------------------------------------------------------------------
# 包加载
# --------------------------------------------------------------------------
def pack_path(key_or_path):
    if os.path.isfile(key_or_path):
        return key_or_path
    return os.path.join(PACK_DIR, key_or_path + '.json')


def load_pack(key_or_path):
    path = pack_path(key_or_path)
    with open(path, encoding='utf-8') as f:
        pack = json.load(f)
    pack.setdefault('items', {})
    pack.setdefault('buildings', {})
    pack.setdefault('units', [])
    pack['_path'] = path
    return pack


def list_packs():
    """列出可用游戏包；下划线开头的文件是模板/草稿，不参与加载。"""
    if not os.path.isdir(PACK_DIR):
        return []
    return sorted(f[:-5] for f in os.listdir(PACK_DIR)
                  if f.endswith('.json') and not f.startswith('_'))


# --------------------------------------------------------------------------
# 包 -> planner 需要的结构
# --------------------------------------------------------------------------
def build_tables(pack, prefer_default=True):
    """返回 (recipes, producers)。

    recipes: {unit_id: {'input','output','construction','power'}}
    producers: {资源: [unit_id, ...]}

    prefer_default: 同一资源同时有普通配方和 alternate 配方时，只保留普通配方，
    避免规划器误选"替代配方"（Satisfactory 的 alternate 不是默认解锁内容）。
    """
    recipes, producers = {}, {}
    for u in pack['units']:
        uid = u['id']
        recipes[uid] = {
            'input': dict(u.get('input') or {}),
            'output': dict(u.get('output') or {}),
            'construction': dict(u.get('construction') or {}),
            'power': u.get('power') or 0,
            'alternate': bool(u.get('alternate')),
            'proliferate_level': int(u.get('proliferate_level') or 0),
        }
        for res in recipes[uid]['output']:
            producers.setdefault(res, []).append(uid)
    if prefer_default:
        for res, uids in list(producers.items()):
            normal = [u for u in uids if not recipes[u]['alternate']]
            if normal:
                producers[res] = normal
    return recipes, producers


def item_name(pack, iid, lang='zh'):
    meta = pack['items'].get(iid) or {}
    return meta.get(lang) or meta.get('zh') or meta.get('en') or iid


def unit_label(pack, uid, lang='zh'):
    u = next((x for x in pack['units'] if x['id'] == uid), None)
    if not u:
        return uid
    return u.get('label_' + lang) or u.get('label') or uid


def resolve_item(pack, text, lang='zh'):
    """中文名 / 英文名 / id 都能认。"""
    text = (text or '').strip()
    if not text:
        return None
    if text in pack['items']:
        return text
    for iid, meta in pack['items'].items():
        if text in (meta.get(lang), meta.get('zh'), meta.get('en')):
            return iid
    low = text.lower()
    for iid, meta in pack['items'].items():
        for v in (meta.get(lang), meta.get('zh'), meta.get('en')):
            if v and v.lower() == low:
                return iid
    return None


def choose_unit(pack, res):
    """给资源挑一条产线：投入种类最少 > 产出最高。"""
    recipes, producers = build_tables(pack)
    cands = producers.get(res) or []
    if not cands:
        return None
    return min(cands, key=lambda u: (len(recipes[u]['input']),
                                     -recipes[u]['output'].get(res, 0), u))


# --------------------------------------------------------------------------
# 对外 API
# --------------------------------------------------------------------------
def parse_pairs(text):
    """解析 'unit_id:数量,...'（unit id 可能含冒号，从右切分）。"""
    out = {}
    for part in (text or '').replace('，', ',').split(','):
        if ':' not in part:
            continue
        k, v = part.rsplit(':', 1)
        key = k.strip()
        try:
            out[key] = out.get(key, 0.0) + float(v)
        except ValueError:
            continue
    return out


def find_modifier(pack, key):
    """按 key 找增益定义（增产剂/插件），没有返回 None。"""
    if not key:
        return None
    for m in pack.get('modifiers') or []:
        if m.get('key') == key:
            return m
    return None


def apply_modifier(recipes, modifier):
    """把增益应用到产线速率上。

    output: 产出倍率（生产力/增产剂生产模式，输入不变）
    speed : 速度倍率（输入输出同时放大）
    """
    if not modifier:
        return recipes
    m_out = float(modifier.get('output') or 1)
    m_speed = float(modifier.get('speed') or 1)
    if m_out == 1 and m_speed == 1:
        return recipes
    field = modifier.get('requires')
    level = int(modifier.get('level') or 1)
    scaled = {}
    for uid, r in recipes.items():
        r2 = dict(r)
        if not field or int(r.get(field) or 0) >= level:
            r2['input'] = {k: v * m_speed for k, v in r['input'].items()}
            r2['output'] = {k: v * m_out * m_speed for k, v in r['output'].items()}
        scaled[uid] = r2
    return scaled


def plan(pack, targets, have=None, best=True, modifier=None):
    """targets 可以用 id，也可以用中文/英文名（自动解析）。"""
    recipes, producers = build_tables(pack)
    mod = find_modifier(pack, modifier) if isinstance(modifier, str) else modifier
    recipes = apply_modifier(recipes, mod)
    resolved = {}
    for k, v in (targets or {}).items():
        rid = k
        if rid not in pack['items'] and rid not in producers:
            rid = resolve_item(pack, k) or k
        resolved[rid] = resolved.get(rid, 0) + v
    fn = planner.plan_best if best else planner.plan
    res = fn(recipes, producers, resolved, have=have)
    # 记下"实际参与计算"的配方表（增益后的速率），供渲染/桑基图使用
    res.scaled_recipes = recipes
    return recipes, producers, res


def balance(pack, counts):
    recipes, _ = build_tables(pack)
    return planner.balance_rows(recipes, counts)


def advice(pack, counts, levels=None, translate=None):
    import advice as advice_mod
    recipes, producers = build_tables(pack)
    goals = pack.get('goals') or {}
    return advice_mod.next_steps(
        recipes, producers, counts, levels, goals,
        label_bld=lambda u: unit_label(pack, u),
        label_res=lambda r: item_name(pack, r),
        translate=translate)


# --------------------------------------------------------------------------
# 命令行
# --------------------------------------------------------------------------
def plan_tree(pack, res):
    """把规划结果整理成可折叠的层级结构（供 GUI Treeview 用）。

    返回 [{'label': ..., 'children': [...]}]，按"目标 → 上游"递归。
    """
    recipes, _ = build_tables(pack)
    # 同一资源可能由多条产线共同生产：按座数加总，label 用座数最多的那条
    by_out = {}
    for uid, n in res.all_builds.items():
        for o in recipes[uid]['output']:
            prev = by_out.get(o)
            if prev:
                by_out[o] = (prev[0] if prev[1] >= n else uid, prev[1] + n)
            else:
                by_out[o] = (uid, n)

    def walk(rid, depth, seen):
        label = item_name(pack, rid)
        node = {'label': label, 'item': rid, 'children': []}
        if depth > 8 or rid in seen:
            return node
        hit = by_out.get(rid)
        if not hit:
            return node
        uid, n = hit
        node['label'] = '%s  ×%g 座 %s' % (label, n, unit_label(pack, uid))
        for inp in recipes[uid]['input']:
            node['children'].append(walk(inp, depth + 1, seen | {rid}))
        return node

    return [walk(t, 0, set()) for t in res.targets]


def format_plan(pack, res):
    """把规划结果渲染成文本行（CLI 与 GUI 共用）。"""
    recipes = getattr(res, 'scaled_recipes', None) or build_tables(pack)[0]
    lines = []
    tgt = ', '.join('%s +%g' % (item_name(pack, k), v) for k, v in sorted(res.targets.items()))
    lines.append('=== 目标：%s ===' % tgt)
    if not res.builds:
        lines.append('（无需新建）')
    for uid, n in sorted(res.all_builds.items(), key=lambda kv: -kv[1]):
        u = recipes[uid]
        lines.append('  %-38s ×%d' % (unit_label(pack, uid), n))
        lines.append('     每座产出 %s' % ', '.join('%g %s' % (v, item_name(pack, k))
                                              for k, v in u['output'].items()))
        if u['input']:
            lines.append('     每座投入 %s' % ', '.join('%g %s' % (v, item_name(pack, k))
                                                 for k, v in u['input'].items()))
    if res.materials:
        lines.append('建材：' + ', '.join('%g %s' % (v, item_name(pack, k))
                                        for k, v in sorted(res.materials.items())))
    if getattr(res, 'byproducts', None):
        lines.append('副产物（不计入供给，仅提示）：'
                     + ', '.join('%s +%g' % (item_name(pack, k), v)
                                 for k, v in sorted(res.byproducts.items())))
    return lines


def _print_plan(pack, res):
    for line in format_plan(pack, res):
        print(line)


def main(argv=None):
    import sys
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ('-h', '--help'):
        print('用法:')
        print('  python kernel.py packs                 列出可用游戏包')
        print('  python kernel.py <pack> items          列出物品（前 40 个）')
        print('  python kernel.py <pack> plan <物品> <数量> [现有]')
        print('  python kernel.py <pack> advice [现有]')
        return
    if argv[0] == 'packs':
        for k in list_packs():
            p = load_pack(k)
            print('%-14s %-16s %d 单元' % (k, p.get('title', ''), len(p['units'])))
        return
    pack = load_pack(argv[0])
    cmd = argv[1] if len(argv) > 1 else 'items'
    if cmd == 'items':
        for iid, meta in list(pack['items'].items())[:40]:
            print('  %-34s %s' % (iid, meta.get('zh')))
        print('……共 %d 个物品' % len(pack['items']))
        return
    if cmd == 'modifiers':
        for m in pack.get('modifiers') or []:
            print('  %-10s %s' % (m.get('key'), m.get('label_zh')))
        return
    if cmd == 'plan':
        args = list(argv[2:])
        if len(args) < 2:
            print('用法: plan <物品> <数量> [--modifier 增益] [--have U:数量,...]')
            return
        iid = resolve_item(pack, args[0])
        if not iid:
            print('认不出这个物品：%s' % args[0])
            return
        have, modifier, i = {}, None, 2
        while i < len(args):
            a = args[i]
            if a in ('--modifier', '-m') and i + 1 < len(args):
                modifier = args[i + 1]
                i += 2
            elif a in ('--have', '-H') and i + 1 < len(args):
                for part in args[i + 1].split(','):
                    if ':' in part:
                        k, v = part.rsplit(':', 1)
                        have[k.strip()] = float(v)
                i += 2
            else:
                i += 1
        recipes, producers, res = plan(pack, {iid: float(args[1])},
                                       have=have, modifier=modifier)
        if modifier:
            m = find_modifier(pack, modifier)
            print('增益：%s' % ((m or {}).get('label_zh') or modifier))
        _print_plan(pack, res)
        return
    if cmd == 'sankey':
        import sankey
        if len(argv) < 4:
            print('用法: sankey <物品> <数量> [输出.svg]')
            return
        iid = resolve_item(pack, argv[2])
        if not iid:
            print('认不出这个物品：%s' % argv[2])
            return
        _r, _p, res = plan(pack, {iid: float(argv[3])})
        out = argv[4] if len(argv) > 4 else (pack['key'] + '_sankey.svg')
        sankey.save(pack, res, out)
        print('已生成桑基图:', out)
        return
    if cmd == 'advice':
        counts, _ = parse_have(argv[2] if len(argv) > 2 else '')
        for s in advice(pack, counts):
            print(' ', s['text'])
        return
    print('未知命令:', cmd)


def parse_have(text):
    """兼容旧接口；unit id 可能含冒号，统一走 parse_pairs。"""
    return parse_pairs(text), {}


if __name__ == '__main__':
    main()
