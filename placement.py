#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CivIdle 地图选址（实验性）——从存档读六边形地块，给"建在哪"的建议。

坐标：存档里地块索引 idx 的编码是 (y << 16) | x，x/y 都在 [0, mapSize)。
距离：用 odd-r 偏移坐标转立方坐标算六边形距离（近似，够用于排序远近）。

这一版只做两件事，且都标"参考"：
1. 新建筑放哪：沉积类建筑必须有对应沉积；其余按"离它上游最近"打分。
2. 拆哪座：产出没有任何下游消费、又不是目标资源的建筑，列出来供人工判断。
"""
from __future__ import annotations

import collections


def decode_index(idx):
    """存档地块索引 -> (x, y)。"""
    i = int(idx)
    return i & 0xFFFF, i >> 16


def load_map(tiles):
    """把存档里的 tiles 字典转成 {(x, y): {'deposit': set, 'built': str|None, 'explored': bool}}"""
    out = {}
    for k, t in (tiles or {}).items():
        if not isinstance(t, dict):
            continue
        try:
            xy = decode_index(k)
        except (TypeError, ValueError):
            continue
        b = t.get('building') or {}
        out[xy] = {
            'deposit': set((t.get('deposit') or {}).keys()),
            'built': b.get('type'),
            'level': b.get('level'),
            'explored': bool(t.get('explored')),
        }
    return out


def _cube(x, y):
    """odd-r 偏移坐标 -> 立方坐标。"""
    q = x - (y - (y & 1)) // 2
    return q, y, -q - y


def hex_distance(a, b):
    aq, ar, as_ = _cube(*a)
    bq, br, bs = _cube(*b)
    return max(abs(aq - bq), abs(ar - br), abs(as_ - bs))


def _nearest(tiles, xy, predicate):
    best = None
    for pos, info in tiles.items():
        if pos == xy or not predicate(info):
            continue
        d = hex_distance(xy, pos)
        if best is None or d < best:
            best = d
    return best


def suggest_sites(tiles, recipes, building, limit=3, exclude=None):
    """给一座建筑挑候选地块。

    返回 [{'x':, 'y':, 'score':, 'reason': str}]，按分数降序。
    """
    r = recipes.get(building)
    if not r:
        return []
    need_deposit = set((r.get('deposit') or {}).keys())
    outputs = set(r.get('output', {}))
    inputs = set(r.get('input', {}))
    same_type = {pos for pos, info in tiles.items() if info.get('built') == building}
    input_makers = {pos for pos, info in tiles.items()
                    if info.get('built') and set(recipes.get(info['built'], {}).get('output', {})) & inputs}
    built_positions = [pos for pos, info in tiles.items() if info.get('built')]

    exclude = set(exclude or ())
    cands = []
    for pos, info in tiles.items():
        if info.get('built') or pos in exclude:
            continue
        if need_deposit:
            if not (info['deposit'] & need_deposit):
                continue
            if not info.get('explored'):
                # 未探索但有沉积：可以推荐，但扣分（要先探索）
                penalty = 15
            else:
                penalty = 0
            reason = '有 %s 沉积' % '/'.join(sorted(info['deposit'] & need_deposit))
        else:
            if not info.get('explored'):
                continue
            penalty = 0
            reason = '空地'

        score = 100 - penalty
        if input_makers:
            d = min((hex_distance(pos, p) for p in input_makers), default=None)
            if d is not None:
                score += max(0, 30 - d * 3)
                reason += '，距上游 %d 格' % d
        if same_type:
            d = min(hex_distance(pos, p) for p in same_type)
            if d == 1:
                score += 8
                reason += '，紧邻同类'
        if built_positions:
            near = sum(1 for p in built_positions if hex_distance(pos, p) <= 1)
            if near:
                score += min(near, 3) * 3
                reason += '，邻接 %d 座' % near
            d_any = min(hex_distance(pos, p) for p in built_positions)
            if d_any > 2:
                score -= (d_any - 2) * 4
                reason += '，离主干 %d 格' % d_any
        cands.append({'x': pos[0], 'y': pos[1], 'score': score, 'reason': reason})

    cands.sort(key=lambda c: (-c['score'], c['y'], c['x']))
    return cands[:limit]


def deposit_summary(tiles):
    """全图已探明的沉积统计（用于告诉用户"这张图有什么"）。"""
    cnt = collections.Counter()
    for info in tiles.values():
        for d in info['deposit']:
            cnt[d] += 1
    return cnt


def ascii_map(tiles, suggestions=None):
    """把地图画成字符网格：@ 已有建筑 / # 空地+沉积 / . 空地 / ? 未探索 / 数字=建议点。"""
    if not tiles:
        return []
    w = max(p[0] for p in tiles) + 1
    h = max(p[1] for p in tiles) + 1
    grid = [[' '] * w for _ in range(h)]
    for (x, y), info in tiles.items():
        if not (0 <= x < w and 0 <= y < h):
            continue
        if info.get('built'):
            ch = '@'
        elif not info.get('explored'):
            ch = ' '
        elif info['deposit']:
            ch = '#'
        else:
            ch = '.'
        grid[y][x] = ch
    for i, s in enumerate(suggestions or [], 1):
        x, y = s['x'], s['y']
        if 0 <= y < h and 0 <= x < w:
            grid[y][x] = str(i % 10)
    return [''.join(row).rstrip() for row in grid]


SERVICE_RESOURCES = {'Worker', 'Power'}


def idle_buildings(tiles, recipes, targets=None):
    """产出既没有下游、也不是目标/服务资源的建筑（建造类，不含采矿）。

    只陈述事实："这张图上没有建筑消费它的产出"，不代替玩家判断。
    """
    targets = set(targets or ())
    consumed = set()
    for info in tiles.values():
        b = info.get('built')
        if b:
            consumed |= set(recipes.get(b, {}).get('input', {}))
    out = []
    for pos, info in tiles.items():
        b = info.get('built')
        if not b or b not in recipes or recipes[b].get('deposit'):
            continue
        outs = set(recipes[b].get('output', {}))
        if not outs or (outs & (consumed | SERVICE_RESOURCES | targets)):
            continue
        out.append({'x': pos[0], 'y': pos[1], 'building': b,
                    'outputs': sorted(outs), 'level': info.get('level')})
    out.sort(key=lambda c: (c['level'] or 0, c['building']))
    return out


def tile_efficiency(tiles, recipes):
    """每格"基础产出当量"：sum(output) × 有效等级。只用于同类比较。"""
    rows = []
    for pos, info in tiles.items():
        b = info.get('built')
        if not b or b not in recipes:
            continue
        r = recipes[b]
        outs = r.get('output', {})
        lv = (info.get('level') or 0)
        eff = sum(outs.values()) * max(lv, 1)
        rows.append({'x': pos[0], 'y': pos[1], 'building': b, 'level': lv,
                     'eff': eff, 'outputs': sorted(outs)})
    rows.sort(key=lambda c: -c['eff'])
    return rows


def best_replacement(recipes, producers, deposit):
    """给一块"有沉积但建筑没用上"的地，给出能利用该沉积的建筑。"""
    cands = []
    for res in deposit:
        for b in producers.get(res, []):
            if set((recipes.get(b) or {}).get('deposit') or {}) & deposit:
                cands.append(b)
    cands = sorted(set(cands))
    return cands[0] if cands else None


def review_lines(tiles, recipes, producers, label=None, targets=None):
    """地块体检报告（CLI 和 GUI 共用）。label 用于把建筑 id 变成中文名。"""
    label = label or (lambda b: b)
    out = []
    built = sum(1 for i in tiles.values() if i['built'])
    free = sum(1 for i in tiles.values() if not i['built'] and i['explored'])
    out.append('=== 地块体检 ===')
    out.append('地块 %d，已建 %d，已探索空地 %d' % (len(tiles), built, free))
    out.append('')

    waste = wasted_deposit_tiles(tiles, recipes)
    out.append('【占着沉积没用上】%d 座' % len(waste))
    for w in waste:
        alt = best_replacement(recipes, producers, set(w['deposit']))
        out.append('  (%d, %d) %s 占着 %s%s'
                   % (w['x'], w['y'], label(w['building']), '/'.join(w['deposit']),
                      ('，可换成 %s' % label(alt)) if alt else ''))
    out.append('')

    idle = idle_buildings(tiles, recipes, targets)
    out.append('【产出没有下游】%d 座（这张图上没人消费它的产出）' % len(idle))
    for c in idle[:8]:
        out.append('  (%d, %d) %s 产出 %s 等级 %s'
                   % (c['x'], c['y'], label(c['building']),
                      '/'.join(c['outputs']), c['level']))
    out.append('')

    out.append('【每格产出当量 前 5】')
    for row in tile_efficiency(tiles, recipes)[:5]:
        out.append('  (%d, %d) %s 等级 %s 当量 %.1f'
                   % (row['x'], row['y'], label(row['building']),
                      row['level'], row['eff']))
    return out


def wasted_deposit_tiles(tiles, recipes, limit=8):
    """占着沉积地块却没用到该沉积的建筑 —— 这类"搬家"建议是可验证的硬结论。

    判定：地块有沉积 D，但建筑既不需要 D 作沉积（不是采矿类），也不把 D 当投入。
    """
    out = []
    for pos, info in tiles.items():
        b = info.get('built')
        if not b or not info['deposit']:
            continue
        r = recipes.get(b, {})
        need = set((r.get('deposit') or {}).keys())
        uses = set(r.get('input', {}))
        if info['deposit'] & (need | uses):
            continue
        out.append({'x': pos[0], 'y': pos[1], 'building': b,
                    'deposit': sorted(info['deposit']), 'level': info.get('level')})
    out.sort(key=lambda c: (c['level'] or 0, c['building']))
    return out[:limit]
