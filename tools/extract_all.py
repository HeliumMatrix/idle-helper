# -*- coding: utf-8 -*-
"""一键重建所有游戏包。

每个游戏一个步骤；源数据不存在时自动跳过并给出提示，
方便换机器后按提示补齐数据。

用法：
    python tools/extract_all.py           # 全部
    python tools/extract_all.py factorio  # 只跑指定游戏
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'data')
DL = os.path.join(DATA, '_dl')

STEPS = [
    # (名字, 需要的源文件, 要跑的脚本)
    ('foundry', None, ['extract_foundry.py', 'make_pack_foundry.py']),
    ('satisfactory', os.path.join(DL, 'satisfactory_data.json'), ['make_pack_satisfactory.py']),
    ('factorio', os.path.join(DL, 'factorio_recipe.lua'), ['extract_factorio.py', 'make_pack_factorio.py']),
    ('mindustry', os.path.join(DL, 'mindustry_blocks.java'), ['extract_mindustry.py']),
    ('dsp', os.path.join(DL, 'dsp_vanilla.json'), ['extract_dsp.py']),
    ('cividle+industryidle', os.path.join(DATA, 'cividle_recipes.json'),
     ['make_packs_legacy.py']),
    ('sample', os.path.join(ROOT, 'packs', '_template.json'), []),
]


def run_script(name):
    path = os.path.join(HERE, name)
    print('  ->', name)
    r = subprocess.run([sys.executable, path], cwd=ROOT)
    if r.returncode != 0:
        print('  !! %s 失败（退出码 %d）' % (name, r.returncode))
        return False
    return True


def main():
    only = sys.argv[1:] or None
    ok, skipped, failed = 0, 0, 0
    for name, need, scripts in STEPS:
        if only and not any(k in name for k in only):
            continue
        print('==', name)
        if need and not os.path.exists(need):
            print('  跳过：缺少 %s' % os.path.relpath(need, ROOT))
            skipped += 1
            continue
        if not scripts:
            print('  跳过：示例包无需生成')
            skipped += 1
            continue
        good = True
        for s in scripts:
            if not run_script(s):
                good = False
                break
        ok += good
        failed += (not good)
    print('完成：成功 %d / 跳过 %d / 失败 %d' % (ok, skipped, failed))
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
