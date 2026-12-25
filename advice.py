#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""无脑模式：直接回答"现在最该做的几件事"。

不要求填目标、不要求选策略。输入当前存档状态，输出能马上动手的建议：
1. 先补当前缺口（会卡住整条产线）
2. 涨科技（科学类资源）
3. 涨经济（货币类资源；放置工业用电力缺口代替）

选产线直接复用 planner 的判断（最浅、建筑最少），不做"效率最高但链极深"的推荐。
"""
from __future__ import annotations

import collections

import planner

Counter = collections.Counter


def _cost_text(cost, n, label_res, T=None):
    T = T or (lambda s: s)
    items = sorted((k, v) for k, v in (cost or {}).items() if v)
    if not items:
        return T('无建材')
    return T('，').join('%g %s' % (v * n, label_res(k)) for k, v in items)


def _chain_line(recipes, producers, res, label_bld, label_res, T=None):
    """按规划器选出的链，给出"先建什么"。"""
    T = T or (lambda s: s)
    plan = planner.plan_best(recipes, producers, {res: 1}, have=None)
    if not plan.builds:
        return None
    builders = [b for b in plan.builds
                if res in (recipes.get(b, {}).get('output') or {})]
    if not builders:
        return None
    top = max(builders, key=lambda b: plan.builds[b])
    main_n = int(plan.builds[top])
    per = recipes[top]['output'][res]
    parts = [T('建 %d 座 %s（%s +%g/周期）')
             % (main_n, label_bld(top), label_res(res), per)]
    ups = sorted(((b, n) for b, n in plan.builds.items() if b != top),
                 key=lambda kv: -kv[1])[:2]
    if ups:
        parts.append(T('顺带 ') + T('、').join(T('%d 座 %s') % (int(n), label_bld(b))
                                               for b, n in ups))
    cost = recipes[top].get('construction') or recipes[top].get('input') or {}
    if cost:
        parts.append(T('要 ') + _cost_text(cost, main_n, label_res, T))
    return T('；').join(parts)


def _best_econ_line(recipes, prices, counts):
    """在玩家已有的产线里，按市场价找单座净赚最多的一条。"""
    rows = []
    for b, n in (counts or {}).items():
        r = recipes.get(b)
        if not r:
            continue
        rev = sum(q * prices.get(k, 0) for k, q in (r.get('output') or {}).items())
        cost = sum(q * prices.get(k, 0) for k, q in (r.get('input') or {}).items())
        net = rev - cost
        if net > 0:
            rows.append((net, b, rev, cost))
    rows.sort(reverse=True)
    return rows[0] if rows else None


def next_steps(recipes, producers, counts, levels=None, goals=None,
               label=None, label_bld=None, label_res=None, market=False,
               prices=None, limit=3, translate=None):
    """返回建议列表：[{'kind':..., 'text':...}]。

    label     : 把 id 变成中文名（默认原样）
    market    : True 表示该游戏资源可市场购买（放置工业），缺口只提示不建议硬补
    translate : 文案翻译函数（英文模式传 i18n.gt）
    """
    T = translate or (lambda s: s)
    fallback = label or (lambda x: x)
    label_bld = label_bld or fallback
    label_res = label_res or fallback
    goals = goals or {}
    src = Counter(levels or counts or {})
    if not src:
        return [{'kind': 'empty', 'text': T('还没有建筑数据：先导入存档。')}]

    out, seen = [], set()

    # ---- 1. 电力 / 缺口 ------------------------------------------------
    _prod, _cons, power = planner.balance(recipes, src)
    if power < 0:
        opts = planner.power_gap_options(recipes, -power)
        if opts:
            b, n, got = opts[0]
            out.append({'kind': 'power', 'text':
                        T('电力缺口 %+g → 建 %d 座 %s（补足 %+g）')
                        % (power, n, label_bld(b), got)})
            seen.add(b)

    if not market:
        for res, prod, cons, net, bad in planner.balance_rows(recipes, src):
            if not bad or len(out) >= 2:
                continue
            b = planner.choose_producer(recipes, producers, res)
            if not b or b in seen:
                continue
            per = recipes[b]['output'].get(res, 0)
            if not per:
                continue
            n = planner.ceil_div(-net, per)
            cost = recipes[b].get('construction') or recipes[b].get('input') or {}
            seen.add(b)
            out.append({'kind': 'gap', 'text':
                        T('补缺口：%s %+g/周期 → 建 %d 座 %s（需 %s）')
                        % (label_res(res), net, n, label_bld(b),
                           _cost_text(cost, n, label_res, T))})

    # ---- 2. 科技 -------------------------------------------------------
    tech = goals.get('tech')
    if tech and tech in producers:
        line = _chain_line(recipes, producers, tech, label_bld, label_res, T)
        if line:
            out.append({'kind': 'tech', 'text': T('涨科技：') + line})

    # ---- 3. 经济 -------------------------------------------------------
    econ = goals.get('econ')
    if econ and econ in producers:
        line = _chain_line(recipes, producers, econ, label_bld, label_res, T)
        if line:
            out.append({'kind': 'econ', 'text': T('涨经济：') + line})
    elif prices:
        best = _best_econ_line(recipes, prices, counts)
        if best:
            net, b, rev, cost = best
            out.append({'kind': 'econ', 'text':
                        T('涨经济：扩产 %s（+1 座约净赚 %s/周期，按市场价；原料可直接买）')
                        % (label_bld(b), format(int(round(net)), ','))})

    return out[:limit]
