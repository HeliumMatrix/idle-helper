# -*- coding: utf-8 -*-
"""可选工具：组装不含真实数据/图标的精简副本（代码 + 文档 + 合成示例包）。
注意：当前 GitHub 仓库与 Release 统一发布完整版；本脚本仅用于按需裁剪出精简副本。

用法：
    python tools/make_public_release.py [-o 输出目录]

产物：
    dist-public/配平计算器-公开版/    （目录，可直接 git 提交或打包）
    dist-public/配平计算器-公开版.zip
"""
import argparse
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# 顶层文件/目录
FILES = [
    'README.md', 'DISCLAIMER.md', 'LICENSE', 'CHANGELOG.md', 'requirements-tools.txt', '.gitignore',
    'planner.py', 'kernel.py', 'advice.py', 'placement.py', 'hud.py',
    'sankey.py', 'shapez.py', 'i18n.py', 'paths.py',
    'cividle_advisor.py', 'industryidle_advisor.py',
]
DIRS = {
    'idle-app': ['main.py', 'README.md', 'build_exe.ps1', 'make_icon.py', 'icon.ico'],
    'docs': None,          # 全部
    'tests': None,
    'tools': None,
    '.github': None,       # CI 工作流
}
PACKS_ALLOW = {'sample.json', '_template.json'}

# 禁止出现在公开版里的内容
FORBIDDEN_PATTERNS = [
    ('packs', {'cividle.json', 'industryidle.json', 'foundry.json',
               'factorio.json', 'mindustry.json', 'satisfactory.json'}),
    ('data', None),        # data 目录整个不许有
    ('icons', None),
]


def verify(out_dir):
    problems = []
    for name, banned in FORBIDDEN_PATTERNS:
        path = os.path.join(out_dir, name)
        if name == 'packs':
            if not os.path.isdir(path):
                continue
            for f in os.listdir(path):
                if f in banned:
                    problems.append('packs/%s 不应出现在公开版' % f)
        elif os.path.exists(path):
            problems.append('%s/ 不应出现在公开版' % name)
    return problems


def assemble(out_dir):
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    for name in FILES:
        src = os.path.join(ROOT, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(out_dir, name))
    ignore = shutil.ignore_patterns('__pycache__', '*.pyc', '_*', '.*')
    for name, allow in DIRS.items():
        src_dir = os.path.join(ROOT, name)
        dst_dir = os.path.join(out_dir, name)
        if not os.path.isdir(src_dir):
            continue
        if allow:
            os.makedirs(dst_dir, exist_ok=True)
            for f in os.listdir(src_dir):
                src = os.path.join(src_dir, f)
                if os.path.isfile(src) and f in allow:
                    shutil.copy2(src, os.path.join(dst_dir, f))
        else:
            shutil.copytree(src_dir, dst_dir, ignore=ignore)
    # 包：只留 sample 与模板
    packs_src = os.path.join(ROOT, 'packs')
    packs_dst = os.path.join(out_dir, 'packs')
    os.makedirs(packs_dst, exist_ok=True)
    for f in os.listdir(packs_src):
        if f in PACKS_ALLOW:
            shutil.copy2(os.path.join(packs_src, f), os.path.join(packs_dst, f))
    return out_dir


def zip_dir(src_dir, zip_path):
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, _dirs, files in os.walk(src_dir):
            for f in files:
                full = os.path.join(base, f)
                rel = os.path.relpath(full, src_dir)
                z.write(full, os.path.join(os.path.basename(src_dir), rel))
    return zip_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--out', default=os.path.join(ROOT, 'dist-public'))
    args = ap.parse_args()
    out_dir = os.path.join(args.out, '配平计算器-公开版')
    assemble(out_dir)
    problems = verify(out_dir)
    if problems:
        print('公开版检查失败：')
        for p in problems:
            print('  -', p)
        return 1
    # 数量统计
    total = sum(len(files) for _b, _d, files in os.walk(out_dir))
    zip_path = zip_dir(out_dir, os.path.join(args.out, '配平计算器-公开版.zip'))
    print('公开版目录:', out_dir)
    print('文件数:', total)
    print('压缩包:', zip_path, '%.1f KB' % (os.path.getsize(zip_path) / 1024))
    print('检查通过：不含真实数据包、data/、icons/')
    return 0


if __name__ == '__main__':
    sys.exit(main())
