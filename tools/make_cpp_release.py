#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a self-contained Windows x64 portable release of the C++/Qt prototype."""
import argparse, hashlib, io, os, shutil, subprocess, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QT_BIN = r'D:\devtools\Qt\6.8.3\mingw_64\bin'
QT_PLUGINS = r'D:\devtools\Qt\6.8.3\mingw_64\plugins'
MINGW_BIN = r'D:\devtools\Qt\Tools\mingw1310_64\bin'
BUILD_EXE = os.path.join(ROOT, 'cpp', 'build', 'mingw', 'fbc_qt.exe')
CSC = r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
SFX_MARKER = b'<<<FBC-CPP-ZIP-V1>>>'

def copy_dir(src, dst):
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '_*', '.git*'))

def build(version, out_root):
    if not os.path.isfile(BUILD_EXE): raise SystemExit('missing build exe: ' + BUILD_EXE)
    pkg = 'factory-balancing-calculator-' + version + '-cpp-prototype-win64'
    stage = os.path.join(out_root, pkg)
    if os.path.isdir(stage): shutil.rmtree(stage)
    os.makedirs(stage, exist_ok=True)
    exe_name = '配平计算器.exe'
    shutil.copy2(BUILD_EXE, os.path.join(stage, exe_name))
    for d in ['packs', 'icons', 'knowledge']:
        copy_dir(os.path.join(ROOT, d), os.path.join(stage, d))
    os.makedirs(os.path.join(stage, 'cpp'), exist_ok=True)
    copy_dir(os.path.join(ROOT, 'cpp', 'assets'), os.path.join(stage, 'cpp', 'assets'))
    copy_dir(os.path.join(ROOT, 'docs'), os.path.join(stage, 'docs'))
    copy_dir(os.path.join(ROOT, 'cpp', 'docs'), os.path.join(stage, 'cpp', 'docs'))
    for f in ['README.md', 'DISCLAIMER.md', 'LICENSE', 'CHANGELOG.md']:
        src = os.path.join(ROOT, f)
        if os.path.isfile(src): shutil.copy2(src, os.path.join(stage, f))
    if os.path.isfile(os.path.join(ROOT, 'cpp', 'README.md')):
        shutil.copy2(os.path.join(ROOT, 'cpp', 'README.md'), os.path.join(stage, 'cpp', 'README.md'))
    lines = [
        '配平计算器 · C++ / Qt6 原生原型 ' + version + '（Windows x64）', '',
        '本目录是自包含便携版：解压后直接双击「配平计算器.exe」即可，无需安装 Qt、Python 或 MSVC 运行库。',
        '首次启动默认浅色主题、100% 缩放；设置（右上角或 Ctrl+,）可调浅色/夜间与 80%–160% 缩放。',
        '支持页签：FOUNDRY、Satisfactory、Factorio、终末地 Endfield、Evospace（实验性/英文未汉化）、CivIdle、Industry Idle、Mindustry 塞普罗/埃里克尔、DSP、示例。',
        '快捷键：Ctrl+F 配方搜索，Alt+1…9/0 切换游戏，Ctrl+, 设置，Ctrl+Shift+C 复制方案摘要，Ctrl+Shift+R 恢复本页默认。',
        '', '重要说明：',
        '· 本项目是个人非官方离线同人工具，不读取游戏进程/存档；游戏数据、名称、图标版权归各自权利人。',
        '· 终末地 Endfield 数据为社区非官方整理（rmxlinux/EndfieldData 1.7 → OoWJZZoO/endfield-recipes），来源/建模范围/限制见 docs/ENDFIELD_DATA.md。',
        '· Evospace 为实验性/英文未汉化数据包：只建模离散物品生产与机器档位产速；暂未建模电力/热/动能、建筑造价、科技等，详见 docs/EVOSPACE_DATA.md。',
        '· Factorio 官方 Wiki 中文名仅 66/194；未收录可靠中文的物品保留原文并标未汉化，不做自动机翻。',
        '· 完整来源、许可、免责声明与更新记录见 README.md、DISCLAIMER.md、docs/。', ''
    ]
    with open(os.path.join(stage, '运行说明.txt'), 'w', encoding='utf-8-sig', newline='\r\n') as fh: fh.write('\n'.join(lines))
    windeploy = os.path.join(QT_BIN, 'windeployqt.exe')
    cmd = [windeploy, '--release', '--compiler-runtime', '--no-opengl-sw', '--no-system-d3d-compiler', os.path.join(stage, exe_name)]
    env = os.environ.copy(); env['PATH'] = MINGW_BIN + ';' + QT_BIN + ';' + env.get('PATH', '')
    print('deploying Qt runtime...'); subprocess.run(cmd, check=True, env=env)
    os.makedirs(os.path.join(stage, 'platforms'), exist_ok=True)
    for dll in ['qoffscreen.dll', 'qminimal.dll']:
        src = os.path.join(QT_PLUGINS, 'platforms', dll)
        if os.path.isfile(src): shutil.copy2(src, os.path.join(stage, 'platforms', dll))
    for dll in ['libgcc_s_seh-1.dll', 'libstdc++-6.dll', 'libwinpthread-1.dll']:
        src = os.path.join(MINGW_BIN, dll)
        if os.path.isfile(src): shutil.copy2(src, os.path.join(stage, dll))
    zip_path = os.path.join(out_root, pkg + '.zip')
    if os.path.exists(zip_path): os.remove(zip_path)
    print('zipping...')
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for base, dirs, files in os.walk(stage):
            dirs.sort(); files.sort()
            for name in files:
                full = os.path.join(base, name); rel = os.path.relpath(full, out_root)
                z.write(full, rel.replace(os.sep, '/'))
    sha = hashlib.sha256(open(zip_path, 'rb').read()).hexdigest()
    # Traditional self-extracting portable exe: compile own C# stub, append marker + inner zip (contents at archive root).
    sfx_path = os.path.join(out_root, pkg + '-sfx.exe')
    if not os.path.isfile(CSC): raise SystemExit('missing .NET Framework csc.exe: ' + CSC)
    launcher_src = os.path.join(ROOT, 'tools', 'sfx_launcher', 'LauncherCpp.cs')
    stub = os.path.join(out_root, 'fbc_sfx_stub.tmp.exe')
    csc_cmd = [CSC, '/nologo', '/optimize+', '/target:winexe', '/win32icon:' + os.path.join(ROOT, 'cpp', 'assets', 'app.ico'), '/reference:System.Windows.Forms.dll', '/reference:System.IO.Compression.dll', '/reference:System.IO.Compression.FileSystem.dll', '/out:' + stub, launcher_src]
    print('compiling SFX stub...'); subprocess.run(csc_cmd, check=True)
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for base, dirs, files in os.walk(stage):
            dirs.sort(); files.sort()
            for name in files:
                full = os.path.join(base, name); rel = os.path.relpath(full, stage)
                z.write(full, rel.replace(os.sep, '/'))
    with open(sfx_path, 'wb') as fh:
        fh.write(open(stub, 'rb').read()); fh.write(SFX_MARKER); fh.write(payload.getvalue())
    os.remove(stub)
    sha_sfx = hashlib.sha256(open(sfx_path, 'rb').read()).hexdigest()
    sums = os.path.join(out_root, 'SHA256SUMS.txt')
    with open(sums, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(sha + '  ' + pkg + '.zip\n'); fh.write(sha_sfx + '  ' + pkg + '-sfx.exe\n')
    total_files = sum(len(fs) for _, _, fs in os.walk(stage))
    total_bytes = sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(stage) for f in fs)
    print('stage:', stage); print('files:', total_files, 'uncompressed MB:', round(total_bytes/1048576, 1)); print('zip:', zip_path, 'MB:', round(os.path.getsize(zip_path)/1048576, 2)); print('sha256:', sha); print('sfx:', sfx_path, 'MB:', round(os.path.getsize(sfx_path)/1048576, 2)); print('sfx sha256:', sha_sfx); print('sums:', sums)
    return stage, zip_path, sums

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--version', default='v0.36.0'); ap.add_argument('--out', default=os.path.join(os.path.dirname(ROOT), '_local', 'factory-balancing-calculator', 'release-cpp'))
    args = ap.parse_args(); os.makedirs(args.out, exist_ok=True); build(args.version, args.out)
