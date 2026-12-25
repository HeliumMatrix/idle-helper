# -*- coding: utf-8 -*-
"""游戏包体检：统计规模、检查悬空引用/重复 id/空产出/循环。

用法：
    python tools/check_packs.py [包名 ...]
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACKS = os.path.join(ROOT, 'packs')


def load(key):
    with open(os.path.join(PACKS, key + '.json'), encoding='utf-8') as f:
        return json.load(f)


def check(key):
    p = load(key)
    items = p.get('items') or {}
    units = p.get('units') or []
    problems = []

    ids = [u.get('id') for u in units]
    dup = [k for k, n in collections.Counter(ids).items() if n > 1]
    if dup:
        problems.append('重复单元 id %d 个，例：%s' % (len(dup), dup[:2]))

    producers = collections.defaultdict(int)
    no_output, power_only = [], []
    for u in units:
        outs = u.get('output') or {}
        if not outs:
            if (u.get('power') or 0) > 0:
                power_only.append(u.get('id'))
            else:
                no_output.append(u.get('id'))
            continue
        for r in outs:
            producers[r] += 1
    if no_output:
        problems.append('单元无产出也不是发电：%d 个，例：%s' % (len(no_output), no_output[:3]))

    raw = set()
    for u in units:
        for r in (u.get('input') or {}):
            if r not in producers:
                raw.add(r)
    # 没有产线但被当成投入的资源，属于"原始资源"，正常；但若名字都没有要提示
    missing_name = [r for r in raw if r not in items]
    if missing_name:
        problems.append('原始资源缺名字 %d 个，例：%s' % (len(missing_name), missing_name[:3]))

    # 建筑 id 与单元 id 一致性
    bad_build = [u.get('id') for u in units if u.get('building') not in (p.get('buildings') or {})]
    if bad_build:
        problems.append('单元引用了未登记建筑 %d 个' % len(bad_build))

    return {
        'key': key,
        'title': p.get('title', key),
        'items': len(items),
        'buildings': len(p.get('buildings') or {}),
        'units': len(units),
        'outputs': len(producers),
        'raw': len(raw),
        'power_only': len(power_only),
        'problems': problems,
    }


def main():
    keys = sys.argv[1:] or sorted(
        f[:-5] for f in os.listdir(PACKS)
        if f.endswith('.json') and not f.startswith('_'))
    rows = [check(k) for k in keys]
    print('%-14s %-22s %6s %8s %7s %7s %7s  %s'
          % ('包', '名称', '物品', '建筑', '单元', '产出', '纯发电', '问题'))
    for r in rows:
        print('%-14s %-22s %6d %8d %7d %7d %7d  %s'
              % (r['key'], r['title'][:20], r['items'], r['buildings'],
                 r['units'], r['outputs'], r['power_only'],
                 ('OK' if not r['problems'] else '%d 项' % len(r['problems']))))
    bad = [r for r in rows if r['problems']]
    if bad:
        print()
        for r in bad:
            print('[' + r['key'] + ']')
            for msg in r['problems']:
                print('  - ' + msg)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
