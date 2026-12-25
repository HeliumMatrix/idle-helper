#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一产能规划内核 v1.1 —— 纯计算，只用标准库，不依赖 GUI / 网络 / 游戏进程。

被 cividle_advisor.py、industryidle_advisor.py、idle-app/main.py 共用。

核心改进（相对 v0.3 的 shopping()）：
1. 多目标一次求解：多个目标共享的中间产物只计一次需求，不会重复计建筑。
2. 需求按依赖关系自顶向下传播，每个资源只选一条产线，循环依赖自动断开。
3. 现有建筑先抵扣，只对"净新增"的建筑传播上游需求（v0.3 会多算上游）。
4. 建材需求单独结算，可选递归展开"为产建材而新建的产线"。
5. 返回结构化结果，方便 GUI 渲染与单元测试。
"""
from __future__ import annotations

import collections
import math

Counter = collections.Counter


# --------------------------------------------------------------------------
# 小工具
# --------------------------------------------------------------------------
def ceil_div(amount, per):
    """向上取整的除法，兼容 float 配方（放置工业的产量是小数）。"""
    if not per or per <= 0:
        return 0
    if isinstance(amount, float) or isinstance(per, float):
        return int(math.ceil(amount / per - 1e-9))
    return -(-int(amount) // int(per))


def _output_of(recipes, building, res):
    return recipes[building].get('output', {}).get(res, 0)


def choose_producer(recipes, producers, res, forced=None):
    """给一个资源挑产线：投入种类最少 > 单座产量最高 > 名字字典序。

    forced 里指定了就用指定的那条（供 plan_best 做对比试算）。
    返回建筑名，没有产线则返回 None。
    """
    if forced and res in forced:
        return forced[res]
    cands = producers.get(res) or []
    if not cands:
        return None
    return min(cands, key=lambda b: (len(recipes[b].get('input', {})),
                                     -_output_of(recipes, b, res),
                                     b))


def _dependency_order(recipes, producers, roots, forced=None):
    """后序 DFS：返回 [叶子..., 根]，反转后即为"消费者在前"的顺序。"""
    order = []
    state = {}          # 0=访问中 1=完成

    def visit(res):
        st = state.get(res)
        if st == 1:
            return       # 已完成
        if st == 0:
            return       # 环，断开
        state[res] = 0
        b = choose_producer(recipes, producers, res, forced)
        if b:
            for inp in recipes[b].get('input', {}):
                visit(inp)
        state[res] = 1
        order.append(res)

    for r in sorted(roots):
        visit(r)
    return order


def _balance(recipes, counts):
    """counts: 建筑 -> 座数。返回 (产出, 消耗, 净电力)。"""
    prod, cons = Counter(), Counter()
    power = 0.0
    for b, n in counts.items():
        r = recipes.get(b)
        if not r:
            continue
        power += (r.get('power') or 0) * n
        for k, v in r.get('output', {}).items():
            prod[k] += v * n
        for k, v in r.get('input', {}).items():
            cons[k] += v * n
    return prod, cons, power


# --------------------------------------------------------------------------
# 结果容器
# --------------------------------------------------------------------------
class PlanResult(object):
    """一次规划的全部产出。"""

    def __init__(self):
        self.targets = Counter()        # 目标资源 -> 目标增量
        self.builds = Counter()         # 建筑 -> 新增座数（含为产目标而建）
        self.credited = Counter()       # 建筑 -> 被当作空闲产能抵扣掉的现有座数
        self.extra_builds = Counter()   # 建筑 -> 为生产建材而新增的座数
        self.materials = Counter()      # 建材 -> 需求数量（已扣库存后）
        self.materials_raw = Counter()  # 建材 -> 需求数量（未扣库存）
        self.stock_used = Counter()     # 建材 -> 用掉的现有库存
        self.unproducible = Counter()   # 无产线可扩建的资源 -> 缺口数量
        self.byproducts = Counter()     # 多产出配方顺带产出的资源（不计入供给）
        self.power = 0.0                # 新增净电力（负=耗电）
        self.warnings = []
        self.chains = []                # [(目标资源, [ (层级, 文本) ]), ...]

    @property
    def all_builds(self):
        total = Counter(self.builds)
        total.update(self.extra_builds)
        return total

    @property
    def total_buildings(self):
        return sum(self.all_builds.values())

    def as_dict(self):
        return {
            'targets': dict(self.targets),
            'builds': dict(self.builds),
            'credited': dict(self.credited),
            'extra_builds': dict(self.extra_builds),
            'materials': dict(self.materials),
            'materials_raw': dict(self.materials_raw),
            'stock_used': dict(self.stock_used),
            'unproducible': dict(self.unproducible),
            'byproducts': dict(self.byproducts),
            'power': self.power,
            'warnings': list(self.warnings),
            'total_buildings': self.total_buildings,
        }


def _solve_units(recipes, producers, targets, have=None, forced=None):
    """需求传播：每个资源选一条产线，算出要新增几座、抵扣几座。

    返回 (demand, builds, credited, unproducible, byproducts)。
    demand 是各资源的总需求量（供 next_actions 判瓶颈用）；
    byproducts 是多产出配方顺带产出的资源（只在显示里提示，不抵扣需求）。
    """
    demand = Counter(targets)
    available = Counter(have or {})
    builds, credited, unproducible = Counter(), Counter(), Counter()
    byproducts = Counter()
    order = _dependency_order(recipes, producers, targets.keys(), forced)
    for r in reversed(order):
        amount = demand.get(r, 0)
        if amount <= 0:
            continue
        b = choose_producer(recipes, producers, r, forced)
        if not b:
            unproducible[r] += amount
            continue
        per = _output_of(recipes, b, r)
        if not per or per <= 0:
            unproducible[r] += amount
            continue
        units = ceil_div(amount, per)
        credit = min(units, available.get(b, 0))
        if credit:
            available[b] -= credit
            credited[b] += credit
        new = units - credit
        if new <= 0:
            continue
        builds[b] += new
        for inp, q in recipes[b].get('input', {}).items():
            demand[inp] += q * new
        # 多产出配方：除目标外的产物记为副产物（不抵扣需求，只做提示）
        for out, per_out in recipes[b].get('output', {}).items():
            if out != r:
                byproducts[out] += per_out * new
    return demand, builds, credited, unproducible, byproducts


# --------------------------------------------------------------------------
# 主求解
# --------------------------------------------------------------------------
def plan(recipes, producers, targets, have=None, stock=None,
         expand_materials=False, max_material_depth=3, forced=None):
    """求解"要新增哪些建筑才能多产出 targets"。

    参数
    ----
    recipes    : {建筑: {'input': {资源: 数量}, 'output': {资源: 数量},
                        'construction': {建材: 数量}, 'power': float}}
    producers  : {资源: [建筑, ...]}，可由 build_producers(recipes) 生成
    targets    : {资源: 数量}，均为"每周期净增"目标
    have       : {建筑: 现有座数}，用于抵扣，可省略
    stock      : {建材: 现有库存}，用于抵扣建材需求，可省略
    expand_materials : 是否把"生产建材本身的产线"也纳入扩建清单
    max_material_depth : 建材链最多展开几层，防炸

    返回 PlanResult。
    """
    have = Counter(have or {})
    stock = Counter(stock or {})
    res = PlanResult()

    clean_targets = Counter()
    for k, v in (targets or {}).items():
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        # 收敛到 1e-6：避免 5.0000001 这类噪声被 ceil 成 6 座
        v = round(v, 6)
        if v > 0:
            clean_targets[k] += v
    res.targets = Counter(clean_targets)
    if not clean_targets:
        res.warnings.append('没有有效的目标资源与数量。')
        return res

    # ---- 1. 产出需求沿依赖链传播 -------------------------------------
    _demand, builds, credited, unproducible, byproducts = _solve_units(
        recipes, producers, clean_targets, have=have, forced=forced)
    res.builds = builds
    res.credited = credited
    res.unproducible = unproducible
    # 只保留真正有富余的副产物：减去本方案里其它建筑对它的消耗
    _prod, _cons, _pw = _balance(recipes, builds)
    res.byproducts = Counter({k: v for k, v in byproducts.items()
                              if v - _cons.get(k, 0) > 0})
    for k in res.byproducts:
        res.byproducts[k] = round(res.byproducts[k] - _cons.get(k, 0), 6)
    res.power = _balance(recipes, builds)[2]

    # ---- 2. 建材需求 ---------------------------------------------------
    raw = Counter()
    for b, n in builds.items():
        for k, v in recipes[b].get('construction', {}).items():
            raw[k] += v * n
    res.materials_raw = Counter(raw)

    net = Counter()
    for k, v in raw.items():
        use = min(v, stock.get(k, 0))
        if use:
            res.stock_used[k] += use
            stock[k] -= use
        if v - use > 0:
            net[k] = v - use
    res.materials = net

    # ---- 3. 可选的建材自产线展开 ---------------------------------------
    if expand_materials and net:
        remaining_stock = Counter(stock)
        frontier = Counter(net)
        extra = Counter()
        for _ in range(max(0, int(max_material_depth))):
            nxt = Counter()
            for k, amount in frontier.items():
                b = choose_producer(recipes, producers, k)
                if not b:
                    continue
                per = _output_of(recipes, b, k)
                if not per or per <= 0:
                    continue
                units = ceil_div(amount, per)
                credit = min(units, remaining_stock.get(b, 0))
                if credit:
                    remaining_stock[b] -= credit
                new = units - credit
                if new <= 0:
                    continue
                extra[b] += new
                for inp, q in recipes[b].get('input', {}).items():
                    nxt[inp] += q * new
            frontier = nxt
            if not frontier:
                break
        res.extra_builds = extra
        if extra:
            res.power = _balance(recipes, Counter(builds) + Counter(extra))[2]

    # ---- 4. 链式明细（给 GUI 用）---------------------------------------
    for t in sorted(clean_targets):
        res.chains.append((t, _chain_lines(recipes, producers, t,
                                           clean_targets[t], have, res)))
    return res


def _chain_lines(recipes, producers, target, amount, have, res):
    """生成"目标 -> 上游"的可读明细。"""
    lines = []
    seen = set()

    def walk(r, amt, level):
        if r in seen:
            lines.append(('  ' * level) + '... %s（环，已截断）' % r)
            return
        if level > 6:
            return
        b = choose_producer(recipes, producers, r)
        if not b:
            lines.append(('  ' * level) + '%s：无可建产线' % r)
            return
        seen.add(r)
        per = _output_of(recipes, b, r)
        units = ceil_div(amt, per) if per else 0
        new = res.builds.get(b, 0)
        credit = have.get(b, 0)
        lines.append(('  ' * level) + '%s  x%d 座（需 %d 座，现有 %d）'
                     % (b, new, units, credit))
        for inp, q in recipes[b].get('input', {}).items():
            lines.append(('  ' * (level + 1)) + '投入 %g x %s' % (q, inp))
            walk(inp, q * max(units, 1), level + 1)
        seen.discard(r)

    walk(target, amount, 0)
    return lines


def _plan_score(res):
    """越小越好：新增建筑总数 → 建材总量 → 净耗电（放置工业才有意义）。"""
    return (res.total_buildings, sum(res.materials_raw.values()), max(0.0, -res.power))


def plan_best(recipes, producers, targets, have=None, stock=None,
              expand_materials=False, passes=2, max_candidates=14):
    """在默认方案基础上，逐个试换"有替代产线"的资源，保留建筑更少的方案。

    动机：默认按"投入种类最少"选产线，容易选到产量极高但上游极深的建筑
    （例如 +5 科学直接上计算机实验室，结果要 250 座采砂场）。
    这里用贪心局部搜索换产线，目标函数是"新增建筑总数"。
    """
    best = plan(recipes, producers, targets, have=have, stock=stock,
                expand_materials=expand_materials)
    best_score = _plan_score(best)
    if best_score[0] == 0:
        return best

    closure = _dependency_order(recipes, producers, best.targets.keys())
    cands = [r for r in closure if len(producers.get(r) or []) > 1][:max_candidates]
    if not cands:
        return best

    for _ in range(max(1, int(passes))):
        improved = False
        for res in cands:
            for alt in producers.get(res, []):
                trial = plan(recipes, producers, targets, have=have, stock=stock,
                             expand_materials=expand_materials, forced={res: alt})
                score = _plan_score(trial)
                if score < best_score:
                    best, best_score = trial, score
                    improved = True
        if not improved:
            break
    return best


def build_producers(recipes):
    """{资源: [能产出它的建筑]}"""
    producers = collections.defaultdict(list)
    for b, r in recipes.items():
        for out in r.get('output', {}):
            producers[out].append(b)
    return producers


# --------------------------------------------------------------------------
# 平衡 / 单步建议
# --------------------------------------------------------------------------
def balance(recipes, counts):
    """返回 (每周期产出, 每周期消耗, 净电力)。"""
    return _balance(recipes, counts)


def balance_rows(recipes, counts):
    """资产负债风格的平衡表：[(资源, 产出, 消耗, 净额, 是否缺口)]，按净额升序。"""
    prod, cons, _ = _balance(recipes, counts)
    rows = []
    for k in set(prod) | set(cons):
        p, c = prod[k], cons[k]
        net = p - c
        rows.append((k, p, c, net, net < 0))
    rows.sort(key=lambda x: (x[3], x[0]))
    return rows


def next_actions(recipes, producers, targets, limit=6):
    """"下一步建什么"：按 目标净增当量 / 单座成本 排序的单步动作。

    成本口径：有建材算建材总量，没有（放置工业）就用耗电绝对值。
    返回 [(建筑, 目标净增当量, 成本, 效率分值)]，降序。

    权重口径：1 单位上游资源 = per/q 单位目标（per 是产线单座产量，
    q 是单次投入量）。1:1 链上，上游建筑和终点建筑的边际贡献应当相等。
    """
    targets = Counter(targets or {})
    if not targets:
        return []
    weights = Counter()          # 资源 -> 1 单位该资源折合多少目标产出
    for t in targets:
        weights[t] = max(weights[t], 1.0)
    for t in targets:
        b = choose_producer(recipes, producers, t)
        if not b:
            continue
        per = _output_of(recipes, b, t)
        if not per or per <= 0:
            continue
        for inp, q in recipes[b].get('input', {}).items():
            if q and inp not in targets:
                weights[inp] = max(weights[inp], float(per) / float(q))

    candidates = set()
    for r in weights:
        b = choose_producer(recipes, producers, r)
        if b:
            candidates.add(b)

    scores = []
    for b in candidates:
        r = recipes[b]
        cost = sum(r.get('construction', {}).values())
        if not cost:
            cost = abs(r.get('power') or 0) or 1
        gain = 0.0
        for k, v in r.get('output', {}).items():
            if k in weights:
                gain += v * weights[k]
        if gain <= 0:
            continue
        scores.append((b, gain, cost, gain / float(cost)))
    scores.sort(key=lambda x: (-x[3], x[0]))
    return scores[:limit]


def power_gap_options(recipes, gap, limit=3):
    """净电力缺口 gap（正数）该拿什么电厂补：优先无燃料投入的电厂。

    返回 [(建筑, 座数, 补足后发电量)]，按座数从少到多。
    """
    if gap <= 0:
        return []
    free = [b for b, r in recipes.items()
            if (r.get('power') or 0) > 0 and not r.get('input')]
    if not free:
        return []
    out = []
    for b in sorted(free, key=lambda b: (-recipes[b]['power'], b)):
        per = recipes[b]['power']
        out.append((b, ceil_div(gap, per), per * ceil_div(gap, per)))
    out.sort(key=lambda x: (x[1], -x[2]))
    return out[:limit]
