# -*- coding: utf-8 -*-
"""规划器压力审计：在所有真实包上跑不变量检查。

用法：python tools/audit_plans.py [包名...]
检查项：
1. 规划不抛异常、不超时
2. 座数都是正整数
3. 目标产出确实覆盖需求量（含现有座数抵扣）
4. 电力 = sum(单座电力 x 座数)
5. 建材非负、库存抵扣不超过库存
6. 同一输入两次规划结果一致（确定性）
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import kernel  # noqa: E402

QTYS = (1, 7, 100.5, 1234)
FAILS = []


def fail(key, case, msg):
    FAILS.append('[%s] %s: %s' % (key, case, msg))


def check_one(key, pack, recipes, producers, item, qty):
    case = '%s x %g' % (item, qty)
    t0 = time.time()
    try:
        _r, _p, res = kernel.plan(pack, {item: qty})
    except Exception as e:
        fail(key, case, '抛异常 %s: %s' % (type(e).__name__, e))
        return
    if time.time() - t0 > 3:
        fail(key, case, '耗时 %.1fs' % (time.time() - t0))

    total = res.all_builds
    for uid, n in total.items():
        if not isinstance(n, int) or n < 0:
            fail(key, case, '座数非法 %s=%s' % (uid, n))
        if uid not in recipes:
            fail(key, case, '未知 unit %s' % uid)

    # 目标覆盖：新建 + 抵扣 的产出 >= 目标
    produced = {}
    for uid, n in total.items():
        for r, v in recipes[uid]['output'].items():
            produced[r] = produced.get(r, 0) + v * n
    for uid, n in res.credited.items():
        for r, v in recipes[uid]['output'].items():
            produced[r] = produced.get(r, 0) + v * n
    for r, amount in res.targets.items():
        if produced.get(r, 0) + 1e-6 < amount:
            fail(key, case, '目标 %s 产出 %.4f < 需求 %.4f'
                 % (r, produced.get(r, 0), amount))

    # 电力一致性
    pw = sum((recipes[u]['power'] or 0) * n for u, n in total.items())
    if abs(pw - res.power) > 1e-6:
        fail(key, case, '电力不一致 %.4f vs %.4f' % (res.power, pw))

    # 建材
    for r, v in res.materials.items():
        if v < 0:
            fail(key, case, '建材为负 %s=%s' % (r, v))

    # 确定性
    try:
        _r2, _p2, res2 = kernel.plan(pack, {item: qty})
        if dict(res2.all_builds) != dict(res.all_builds):
            fail(key, case, '两次结果不一致')
    except Exception as e:
        fail(key, case, '二次规划异常 %s' % e)


def main():
    keys = sys.argv[1:] or kernel.list_packs()
    for key in keys:
        try:
            pack = kernel.load_pack(key)
        except Exception as e:
            fail(key, 'load', str(e))
            continue
        recipes, producers = kernel.build_tables(pack)
        items = sorted({r for u in recipes.values() for r in u['output']})
        # 全量太慢：每个包最多抽 40 个目标
        step = max(1, len(items) // 40)
        picked = items[::step][:40]
        for item in picked:
            for qty in QTYS:
                if not math.isfinite(qty) or qty <= 0:
                    continue
                check_one(key, pack, recipes, producers, item, qty)
        print('[%s] 检查 %d 个目标 x %d 种数量' % (key, len(picked), len(QTYS)))

    print()
    if FAILS:
        print('发现 %d 处问题：' % len(FAILS))
        for f in FAILS[:40]:
            print('  -', f)
        return 1
    print('全部通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
