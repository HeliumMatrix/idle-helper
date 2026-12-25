# -*- coding: utf-8 -*-
"""Industry Idle (放置工业) 离线顾问 v1.1 - 只读/本地/不联网/不碰游戏进程与文件。
数据来源: 游戏 app.asar 内建筑表(只读抽取)。DLC 建筑已排除。
资源名使用游戏内部代码(如 Fe=铁, Lumb=木材, Steel=钢)。负 power 为耗电。
玩法完全由你手动执行, 本工具不自动化、不修改游戏。"""
import json, os, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import planner
import paths

DATA = paths.data_file('industryidle_buildings.json')
with open(DATA, encoding='utf-8') as _f:
    B = json.load(_f)['buildings']

PROD = planner.build_producers(B)


def chain(res, seen=None):
    if seen is None:
        seen = set()
    if res in seen:
        return {'cycle': True}
    seen = seen | {res}
    makers = []
    for b in PROD.get(res, []):
        r = B[b]
        makers.append({'building': b, 'input': r.get('input', {}),
                       'output': r.get('output', {}), 'power': r.get('power', 0)})
    return {'makers': makers}


def fmt_chain(c, indent=0):
    out = []
    pad = '  ' * indent
    for m in c.get('makers', []):
        ins = ', '.join('%gx %s' % (v, k) for k, v in m.get('input', {}).items())
        pw = ('  耗电%.1f' % (-m['power'])) if m['power'] < 0 else (('  发电%g' % m['power']) if m['power'] > 0 else '')
        out.append(pad + '- ' + m['building'] + '  <-  ' + (ins or '无投入(矿/采集类)') + pw)
        for k, v in m.get('input', {}).items():
            out.extend(fmt_chain(chain(k, set()), indent + 2))
    return out


def solve(targets, have=None, expand=False):
    """v1.1 统一求解入口, 返回 planner.PlanResult（含净电力）。"""
    return planner.plan_best(B, PROD, targets, have=have, expand_materials=expand)


def shopping(target, units, have=None):
    """兼容 v0.3 旧接口: 返回 (新增建筑, 新增净电力)。"""
    r = solve({target: units}, have=have)
    return collections.Counter(r.builds), r.power


def _parse_pairs(text):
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
            p = B.get(b, {}).get('power') or 0
            tag = '  耗电%.1f/座' % (-p) if p < 0 else ('  发电%g/座' % p if p > 0 else '')
            lines.append('  %-26s +%d 座%s' % (b, c, tag))
    lines.append('新增净电力: %+.1f (负值为耗电, 注意电力平衡)' % res.power)
    if res.power < 0:
        opts = planner.power_gap_options(B, -res.power)
        if opts:
            lines.append('补电参考(无燃料电厂优先): ' + '; '.join(
                '%s x%d (补足 %+g)' % (b, n, pw) for b, n, pw in opts))
    if res.unproducible:
        lines.append('无产线 / 需解锁, 无法通过扩建解决:')
        for k, v in sorted(res.unproducible.items()):
            lines.append('  %6g x %s' % (v, k))
    for w in res.warnings:
        lines.append('注意: ' + w)
    lines.append('提示: 游戏内实际速率受科技/政策加成影响; DLC 建筑未纳入分析。')
    return lines


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print('Industry Idle 离线顾问 v1.1 用法:')
        print('  python industryidle_advisor.py tree <资源代码>     查看生产线(含耗电)')
        print('  python industryidle_advisor.py plan <资源> <数量> [现有建筑]')
        print('  python industryidle_advisor.py plan <资源:数量,资源:数量> [现有建筑]   多目标')
        print('  python industryidle_advisor.py list               列出全部可分析产出')
        print('  python industryidle_advisor.py balance <建筑:数,...>  产消平衡(含净电力)')
        print('  python industryidle_advisor.py next <建筑:数,...> <资源>  单步最优建议')
        print('示例: python industryidle_advisor.py plan Steel:4,Lumb:6 SteelMill:2')
        return
    cmd = sys.argv[1]
    args = [a for a in sys.argv[2:] if not a.startswith('--')]
    if cmd == 'list':
        print('可分析产出(%d): %s' % (len(PROD), ', '.join(sorted(PROD))))
        return
    if cmd == 'tree':
        if len(args) < 1:
            print('用法: tree <资源>')
            return
        res = args[0]
        if res not in PROD:
            print('未知产出, 用 list 查看。')
            return
        print('=== %s 的生产链 ===' % res)
        for line in fmt_chain(chain(res)):
            print(line)
        return
    if cmd == 'plan':
        have = _parse_pairs(args[1]) if len(args) > 1 else {}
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
        if all(t not in PROD for t in targets):
            print('未知产出资源: ' + ', '.join(targets) + '  (用 list 查看)')
            return
        for line in _fmt_plan(solve(targets, have=have)):
            print(line)
        return
    if cmd == 'balance' and len(args) >= 1:
        cmd_balance(parse_counts(args[0]))
        return
    if cmd == 'import' and len(args) >= 1:
        cmd_import(args[0])
        return
    if cmd == 'next' and len(args) >= 2:
        cmd_next(parse_counts(args[0]), args[1])
        return
    print('未知命令: ' + cmd + '（-h 看用法）')


def compute_balance(counts):
    return planner.balance(B, counts)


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


def cmd_balance(counts):
    prod, cons, pw = compute_balance(counts)
    print('=== 产消平衡 (每周期, 未计倍率) ===')
    print('净电力: %+.1f (负值为耗电)' % pw)
    bad = []
    for k, p, c, net, is_bad in planner.balance_rows(B, counts):
        if is_bad:
            bad.append((net, k))
        print('  %-12s 产 %8g 消 %8g 净 %+g%s' % (k, p, c, net, '  <-- 缺口' if is_bad else ''))
    if bad:
        print('瓶颈资源(由紧到松): ' + ', '.join('%s %+g' % (k, n) for n, k in bad))
        worst = bad[0][1]
        b = planner.choose_producer(B, PROD, worst)
        if b:
            r = B[b]
            print('最紧一环建议先扩: %s (每座 +%s %s/周期, 投入 %s, 耗电 %.1f)'
                  % (b, r['output'][worst], worst, r.get('input', {}) or '无投入(矿/采集)',
                     -r.get('power', 0)))
    else:
        print('没有缺口: 产能均衡或目标有待设定。')


def cmd_import(path):
    r"""读游戏存档（%APPDATA%\IndustryIdle\IdlePinballBreakout）并输出建筑与平衡。"""
    import json
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    buildings = data.get('buildings') or {}
    counts = collections.Counter()
    levels = collections.Counter()
    items = buildings.items() if isinstance(buildings, dict) else enumerate(buildings)
    for _k, b in items:
        if not isinstance(b, dict) or not b.get('type'):
            continue
        counts[b['type']] += 1
        levels[b['type']] += b.get('level') or 1
    print('=== 从存档导入: %s ===' % path)
    print('地图: %s | 建筑 %d 种 / %d 座' % (data.get('map'), len(counts), sum(counts.values())))
    for name, n in sorted(counts.items()):
        note = '' if name in B else '   (未收录配方)'
        print('  %-26s x%-3d 合计等级 %d%s' % (name, n, levels[name], note))
    print()
    cmd_balance(counts)


def cmd_next(counts, target):
    if target not in PROD:
        print('未知产出, 用 list 查看。')
        return
    rows = planner.next_actions(B, PROD, {target: 1}, limit=6)
    print('=== 现时最优: 目标 %s, 现有 %s ===' % (target, counts))
    print('按 (目标每周期增产 / 耗电) 排序的前 %d 个单步动作:' % len(rows))
    for b, gain, cost, score in rows:
        p = B[b].get('power', 0)
        print('  +1 %-24s 目标 +%0.2f/周期  耗电 %.1f  效率 %.3f' % (b, gain, p, score))
    print('提示: 未计科技政策倍率; DLC 建筑不在内。')


if __name__ == '__main__':
    main()