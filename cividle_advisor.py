#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CivIdle (放置文明) 离线顾问 v1.1 - 只读/本地/不联网/不碰游戏进程与文件。
数据来源: 游戏 app.asar 内自带配方表(CivIdle 1.5.0)的只读抽取。
玩法完全由你手动执行, 本工具不做任何自动化、不修改游戏。"""
import json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import planner
import paths

DATA = paths.data_file('cividle_recipes.json')

with open(DATA, encoding='utf-8') as _f:
    RECIPES = json.load(_f)['recipes']

PRODUCERS = planner.build_producers(RECIPES)


def chain(res, seen=None):
    if seen is None:
        seen = set()
    if res in seen:
        return {'cycle': True}
    seen = seen | {res}
    makers = []
    for b in PRODUCERS.get(res, []):
        r = RECIPES[b]
        if r.get('deposit'):
            makers.append({'building': b, 'type': 'deposit(需要地块上对应资源)', 'construction': r.get('construction', {})})
            continue
        subs = {}
        for inp, n in r.get('input', {}).items():
            subs[inp] = {'per': n, 'sub': chain(inp, seen)}
        makers.append({'building': b, 'input': subs, 'construction': r.get('construction', {})})
    return {'makers': makers}


def fmt_chain(c, indent=0):
    out = []
    pad = '  ' * indent
    for m in c.get('makers', []):
        if 'type' in m:
            out.append(pad + '- ' + m['building'] + ' ' + m['type'])
        else:
            ins = ', '.join(str(v['per']) + 'x ' + k for k, v in m.get('input', {}).items())
            out.append(pad + '- ' + m['building'] + '  <-  ' + (ins or '无投入'))
        cons = m.get('construction')
        if cons:
            out.append(pad + '    建造成本: ' + ', '.join(str(v) + 'x ' + k for k, v in cons.items()))
        for k, v in m.get('input', {}).items():
            out.extend(fmt_chain({'makers': v['sub'].get('makers', [])}, indent + 2))
    return out


# ---------------------------------------------------------------------------
# 升级 / 新建的成本（公式来自游戏 bundle 的 lu()）
#   lu(building) = construction × 10 × 1.5^level
#   新建 = 从 0 级起 = construction × 10
# ---------------------------------------------------------------------------
LEVEL_FACTOR = 1.5
BUILD_MULTIPLIER = 10


def _cost_base(building):
    r = RECIPES.get(building) or {}
    base = r.get('construction') or r.get('input') or {}
    return {k: float(v) for k, v in base.items()}


def build_cost(building):
    """新建一座（0 -> 1 级）的材料成本。"""
    return {k: v * BUILD_MULTIPLIER for k, v in _cost_base(building).items()}


def upgrade_cost(building, level):
    """从 level 升到 level+1 的材料成本。"""
    factor = BUILD_MULTIPLIER * (LEVEL_FACTOR ** int(level))
    return {k: v * factor for k, v in _cost_base(building).items()}


def compare_growth(building, levels, need=1):
    """要再加 need 点"基础产出"，比较新建与升级现有建筑。

    levels: 该建筑现有各座的等级列表（每 +1 级 = +1 份基础产出）。
    返回 dict：new_builds 明细、upgrades 明细、结论。
    """
    need = max(1, int(need))
    new_each = build_cost(building)
    ups = []
    for lv in sorted(levels):
        c = upgrade_cost(building, lv)
        ups.append({'from': lv, 'cost': c, 'total': sum(c.values())})
    ups.sort(key=lambda u: u['total'])
    new_total = {k: v * need for k, v in new_each.items()}
    cheaper = 'new'
    if ups:
        cheapest_up = ups[0]['total']
        if cheapest_up < sum(new_each.values()):
            cheaper = 'upgrade'
    return {
        'building': building,
        'need': need,
        'new_each': new_each,
        'new_total': new_total,
        'upgrades': ups,
        'cheaper': cheaper,
    }


def fmt_cost(cost):
    return ', '.join('%g %s' % (v, k) for k, v in sorted(cost.items())) or '无'


def grow_lines(building, levels, need):
    """"再加 need 份产出"的两条路：新建 vs 升级现有。"""
    if not _cost_base(building):
        return []          # 没有建造/投入成本数据（奇观、总部等），不参与比较
    r = compare_growth(building, levels, need)
    L = ['  %s +%d：新建 %d 座 = %s（另占 %d 格）'
         % (building, r['need'], r['need'], fmt_cost(r['new_total']),
            r['need'])]
    if r['upgrades']:
        u = r['upgrades'][0]
        L.append('  %s +%d：升级现有（等级 %s）最便宜的一档 %d→%d = %s（不占地）'
                 % (building, r['need'],
                    '/'.join(str(int(x)) for x in sorted(levels)[:6]),
                    int(u['from']), int(u['from']) + 1, fmt_cost(u['cost'])))
        L.append('  → 只要还有空地，优先新建更省材料；地块紧张时按等级从低到高升级')
    return L


def solve(targets, have=None, stock=None, expand=False):
    """v1.1 统一求解入口, 返回 planner.PlanResult。"""
    return planner.plan_best(RECIPES, PRODUCERS, targets, have=have, stock=stock,
                             expand_materials=expand)


def shopping(target, units, have=None):
    """兼容 v0.3 的旧接口: 返回 (新增建筑, 建材需求)。"""
    r = solve({target: units}, have=have)
    return collections.Counter(r.builds), collections.Counter(r.materials)


# ---------------------------------------------------------------------------
# 命令行
# ---------------------------------------------------------------------------
def _parse_pairs(text):
    """'Tool:5,Steel:3' -> {'Tool': 5, 'Steel': 3}"""
    out = {}
    for part in (text or '').split(','):
        part = part.strip()
        if not part:
            continue
        if ':' in part:
            k, v = part.rsplit(':', 1)
        elif '=' in part:
            k, v = part.rsplit('=', 1)
        else:
            continue
        try:
            out[k.strip()] = float(v) if '.' in v else int(v)
        except ValueError:
            continue
    return out


def _fmt_plan(res):
    lines = []
    tgt = ', '.join('%s +%g/周期' % (k, v) for k, v in sorted(res.targets.items()))
    lines.append('=== 目标: %s ===' % tgt)
    if res.total_buildings == 0:
        lines.append('现有建筑已足够, 无需新建。')
    else:
        lines.append('需要新增建筑:')
        for b, c in sorted(res.all_builds.items()):
            tag = '  (为产建材)' if b in res.extra_builds else ''
            lines.append('  %-28s +%d 座%s' % (b, c, tag))
    if res.materials:
        lines.append('建材总需求(已扣库存):')
        for k, v in sorted(res.materials.items()):
            lines.append('  %6g x %s' % (v, k))
    if res.unproducible:
        lines.append('无产线 / 需地块, 无法通过扩建解决:')
        for k, v in sorted(res.unproducible.items()):
            lines.append('  %6g x %s' % (v, k))
    for w in res.warnings:
        lines.append('注意: ' + w)
    lines.append('提示: 未计伟人/奇观/科技倍率, 请对照游戏内数据校正。')
    return lines


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print('CivIdle 离线顾问 v1.1 用法:')
        print('  python cividle_advisor.py tree <资源英文名>      查看生产链')
        print('  python cividle_advisor.py plan <资源> <数量> [现有建筑] [--stock 建材:数量] [--expand]')
        print('  python cividle_advisor.py plan <资源:数量,资源:数量> [现有建筑]   多目标一次求解')
        print('  python cividle_advisor.py list                   列出全部可分析资源')
        print('  python cividle_advisor.py balance <建筑:数,...>   产消平衡')
        print('  python cividle_advisor.py next <建筑:数,...> <资源>  单步最优建议')
        print('  python cividle_advisor.py import <存档路径>       解析游戏内导出的存档')
        print('  python cividle_advisor.py review                 地块体检（占沉积、无下游、每格产出）')
        print('  python cividle_advisor.py grow <建筑> <数量>      新建 vs 升级的成本对比')
        print('示例: python cividle_advisor.py plan Tool:5,Steel:3 LumberMill:2 --stock Wood:40')
        return
    cmd = sys.argv[1]
    args = [a for a in sys.argv[2:] if not a.startswith('--')]
    flags = [a for a in sys.argv[2:] if a.startswith('--')]
    stock_text = ''
    if '--stock' in sys.argv:
        i = sys.argv.index('--stock')
        if i + 1 < len(sys.argv):
            stock_text = sys.argv[i + 1]
            if args and args[-1] == stock_text:
                args.pop()
    expand = '--expand' in flags

    if cmd == 'list':
        print('可分析资源(%d): %s' % (len(PRODUCERS), ', '.join(sorted(PRODUCERS))))
        return
    if cmd == 'tree':
        if len(args) < 1:
            print('用法: tree <资源>')
            return
        res = args[0]
        if res not in PRODUCERS:
            print('该资源没有解析到的生产线, 试试 list 里列出的。')
            return
        print('=== ' + res + ' 的生产链 ===')
        for line in fmt_chain(chain(res)):
            print(line)
        return
    if cmd == 'plan':
        have = _parse_pairs(args[1]) if len(args) > 1 else {}
        stock = _parse_pairs(stock_text)
        if len(args) >= 1 and ':' in args[0]:
            targets = _parse_pairs(args[0])
        elif len(args) >= 2:
            try:
                targets = {args[0]: int(float(args[1]))}
            except ValueError:
                print('数量需要是数字')
                return
        else:
            print('用法: plan <资源> <数量> [现有建筑] 或 plan <资源:数量,...>')
            return
        unknown = [t for t in targets if t not in PRODUCERS]
        if unknown and len(unknown) == len(targets):
            print('未知产出资源: ' + ', '.join(unknown) + '  (用 list 查看)')
            return
        for line in _fmt_plan(solve(targets, have=have, stock=stock, expand=expand)):
            print(line)
        return
    if cmd == 'balance' and len(args) >= 1:
        cmd_balance(parse_counts(args[0]))
        return
    if cmd == 'next' and len(args) >= 2:
        cmd_next(parse_counts(args[0]), args[1])
        return
    if cmd == 'import' and len(args) >= 1:
        cmd_import(args[0])
        return
    if cmd == 'grow' and len(args) >= 2:
        cmd_grow(args[0], int(float(args[1])))
        return
    if cmd == 'review':
        cmd_review()
        return
    print('未知命令: ' + cmd + '（-h 看用法）')


# ---------------------------------------------------------------------------
# 平衡 / 建议 / 存档
# ---------------------------------------------------------------------------
def compute_balance(counts):
    return planner.balance(RECIPES, counts)


def parse_counts(text):
    counts = {}
    for part in (text or '').split(','):
        if ':' in part:
            k, v = part.rsplit(':', 1)
            try:
                counts[k.strip()] = int(float(v))
            except ValueError:
                pass
    return counts


def _print_balance(counts, title):
    prod, cons, _pw = compute_balance(counts)
    print('=== 产消平衡 %s (每周期, 未计倍率) ===' % title)
    bad = []
    for k, p, c, net, is_bad in planner.balance_rows(RECIPES, counts):
        if is_bad:
            bad.append((net, k))
        print('  %-20s 产 %8g 消 %8g 净 %+g%s' % (k, p, c, net, '  <-- 缺口' if is_bad else ''))
    if bad:
        print('瓶颈资源(由紧到松): ' + ', '.join('%s %+g' % (k, n) for n, k in bad))
        worst = bad[0][1]
        b = planner.choose_producer(RECIPES, PRODUCERS, worst)
        if b:
            r = RECIPES[b]
            print('最紧一环建议先扩: %s (每座 +%s %s/周期, 投入 %s)'
                  % (b, r['output'][worst], worst, r.get('input', {}) or '无投入'))
    else:
        print('没有缺口: 产能均衡或目标有待设定。')


def cmd_balance(counts):
    _print_balance(counts, '(按座数)')


def cmd_next(counts, target):
    if target not in PRODUCERS:
        print('未知产出, 用 list 查看。')
        return
    rows = planner.next_actions(RECIPES, PRODUCERS, {target: 1}, limit=6)
    print('=== 现时最优: 目标 %s, 现有 %s ===' % (target, counts))
    print('按 (目标每周期增产 / 建筑成本) 排序的前 %d 个单步动作:' % len(rows))
    for b, gain, cost, score in rows:
        print('  +1 %-24s 目标 +%0.2f/周期  成本 %g  效率 %.3f' % (b, gain, cost, score))
    print('提示: 未计伟人奇观科技倍率与时代成本变化, 结合 plan 命令看细节。')


def _import_counts(path):
    import zlib
    def revive(o):
        t = o.get('$type') if isinstance(o, dict) else None
        if t == 'Map':
            return dict(o['value'])
        if t == 'Set':
            return set(o['value'])
        return o
    with open(path, 'rb') as f:
        raw = f.read()
    js = zlib.decompress(raw, -15).decode('utf-8')
    save = json.loads(js, object_hook=revive)
    tiles = save.get('current', {}).get('tiles', {})
    counts, levels = collections.Counter(), collections.Counter()
    for k, t in tiles.items():
        b = (t or {}).get('building') if isinstance(t, dict) else None
        if not b:
            continue
        counts[b.get('type')] += 1
        lv = (b.get('level') or 0) + (b.get('electrification') or 0)
        levels[b.get('type')] += lv * (b.get('capacity') or 1)
    return counts, levels, len(tiles)


def cmd_review():
    """地块体检：占地没用上的沉积、产出没下游的建筑、每格产出排行。"""
    import placement
    p = newest_save()
    if not p:
        print('没找到存档：先玩一次游戏或手动指定存档。')
        return
    levels = levels_by_type(p)
    save = None
    import zlib
    def revive(o):
        t = o.get('$type') if isinstance(o, dict) else None
        if t == 'Map':
            return dict(o['value'])
        if t == 'Set':
            return set(o['value'])
        return o
    with open(p, 'rb') as f:
        raw = f.read()
    try:
        js = zlib.decompress(raw, -15).decode('utf-8')
    except Exception:
        js = raw.decode('utf-8', 'replace')
    save = json.loads(js, object_hook=revive)
    tiles = placement.load_map(save.get('current', {}).get('tiles', {}))
    print('存档：%s' % p)
    for line in placement.review_lines(tiles, RECIPES, PRODUCERS):
        print(line)


def levels_by_type(path):
    """从存档读每类建筑各自的等级列表：{建筑: [等级, ...]}"""
    import zlib
    def revive(o):
        t = o.get('$type') if isinstance(o, dict) else None
        if t == 'Map':
            return dict(o['value'])
        if t == 'Set':
            return set(o['value'])
        return o
    with open(path, 'rb') as f:
        raw = f.read()
    try:
        js = zlib.decompress(raw, -15).decode('utf-8')
    except Exception:
        js = raw.decode('utf-8', 'replace')
    save = json.loads(js, object_hook=revive)
    out = collections.defaultdict(list)
    for t in (save.get('current', {}).get('tiles') or {}).values():
        b = (t or {}).get('building') if isinstance(t, dict) else None
        if not b or not b.get('type'):
            continue
        out[b['type']].append(int(b.get('level') or 0))
    return out


def newest_save():
    """找最新的 CivIdle 存档（按修改时间）。"""
    import glob as _glob
    base = os.path.join(os.environ.get('APPDATA', ''), 'CivIdleSaves')
    cands = [p for p in _glob.glob(os.path.join(base, '**', '*'), recursive=True)
             if os.path.isfile(p)]
    cands.sort(key=os.path.getmtime, reverse=True)
    return cands[0] if cands else None


def cmd_grow(building, need):
    """grow <建筑> <数量>：新建 vs 升级现有建筑的建造成本对比。"""
    if building not in RECIPES:
        print('未知建筑，用 import 后的结果或 list 查看。')
        return
    p = newest_save()
    levels = levels_by_type(p).get(building, []) if p else []
    print('=== %s 再加 %d 份产出 ===' % (building, need))
    if not levels:
        print('（没找到该建筑或没找到存档，按等级 1/2/3 演示）')
        levels = [1, 2, 3]
    else:
        print('存档：%s，现有 %d 座，等级 %s'
              % (os.path.basename(p), len(levels),
                 '/'.join(str(x) for x in sorted(levels))))
    for line in grow_lines(building, levels, need):
        print(line)


def cmd_import(path):
    """import <存档路径>：从存档统计建筑座数与合计等级。"""
    counts, levels, ntiles = _import_counts(path)
    print('=== 从存档导入: %s ===' % path)
    print('瓦片数: %d | 有建筑的瓦片: %d' % (ntiles, sum(counts.values())))
    for name, n in sorted(counts.items()):
        print('  %-28s x%d (合计等级 %d)' % (name, n, levels[name]))
    _print_balance(counts, '(按座数)')
    _print_balance(levels, '(按合计等级, 线性近似)')
    print('提示: 把上面的 建筑:数 串粘给 next 命令即可得到现时最优单步建议。')


if __name__ == '__main__':
    main()