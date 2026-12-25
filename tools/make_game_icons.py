# -*- coding: utf-8 -*-
"""生成游戏页签图标：优先从已安装游戏 exe 提取，缺失时生成自绘字母徽章。

产物：icons/games/<pack_key>.png（128px）
提取的官方图标版权归各游戏权利人；徽章由脚本自己绘制。随仓库/Release 提供自制徽章与来源说明，详见 DISCLAIMER.md。
"""
import argparse
import glob
import json
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'icons', 'games')
STEAM_ROOTS = [r'D:\software\Games\Steam',
               r'C:\Program Files (x86)\Steam',
               r'E:\SteamLibrary']

# pack key -> (Steam appid, 主程序名)
INSTALLED = {
    'foundry': (983870, 'foundry.exe'),
    'dsp': (1366540, 'DSPGAME.exe'),
    'cividle': (2181940, 'CivIdle.exe'),
    'industryidle': (1574000, 'Industry Idle.exe'),
}
# 没装游戏时用自绘徽章
BADGES = {
    'cividle': ('C', '#2563eb'),
    'industryidle': ('ID', '#0d9488'),
    'dsp': ('DSP', '#0ea5e9'),
    'foundry': ('FD', '#64748b'),
    'factorio': ('F', '#d97706'),
    'satisfactory': ('S', '#f97316'),
    'mindustry': ('M', '#dc2626'),
    'sample': ('SY', '#64748b'),
    'shapez': ('SZ', '#7c3aed'),
}


def find_installdir(appid):
    for steam in STEAM_ROOTS:
        acf = os.path.join(steam, 'steamapps', 'appmanifest_%d.acf' % appid)
        if os.path.isfile(acf):
            text = open(acf, encoding='utf-8', errors='replace').read()
            import re
            m = re.search(r'"installdir"\s+"([^"]+)"', text)
            if m:
                return os.path.join(steam, 'steamapps', 'common', m.group(1))
    return None


def extract_exe_icon(exe, out_png):
    cmd = (
        "Add-Type -AssemblyName System.Drawing; "
        "$i=[System.Drawing.Icon]::ExtractAssociatedIcon('%s'); "
        "if($i){$i.ToBitmap().Save('%s',[System.Drawing.Imaging.ImageFormat]::Png)}" % (exe, out_png)
    )
    try:
        subprocess.run(['powershell', '-NoProfile', '-Command', cmd], timeout=30,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        return False
    return os.path.isfile(out_png)


def to_size(path, size=128):
    """把提取的 exe 图标放到白色圆角底板上，浅色/透明图标也能看清。"""
    im = Image.open(path).convert('RGBA')
    inner = size - 16
    im = im.resize((inner, inner), Image.LANCZOS)
    tile = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle([1, 1, size - 2, size - 2], radius=20,
                        fill='white', outline='#c8c8c8', width=2)
    tile.alpha_composite(im, (8, 8))
    tile.save(path)
    return path


def contrast(path):
    from PIL import ImageStat
    im = Image.open(path).convert('L')
    return ImageStat.Stat(im).stddev[0]


def make_badge(text, color, out_png, size=128):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, size - 4, size - 4], radius=24, fill=color)
    font = None
    for cand in (r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\segoeuib.ttf'):
        if os.path.isfile(cand):
            try:
                font = ImageFont.truetype(cand, 54)
                break
            except OSError:
                pass
    d.text((size / 2, size / 2), text, anchor='mm',
           fill='white', font=font or ImageFont.load_default())
    im.save(out_png)
    return out_png


def find_grid(appid):
    """在 Steam userdata/*/config/grid 里找该游戏的库封面。"""
    pats = []
    for steam in STEAM_ROOTS:
        pats += glob.glob(os.path.join(steam, 'userdata', '*', 'config', 'grid',
                                       '%d*.jpg' % appid))
        pats += glob.glob(os.path.join(steam, 'userdata', '*', 'config', 'grid',
                                       '%d*.png' % appid))
    # 优先竖版 library 封面
    pats.sort(key=lambda p: (0 if 'library' in os.path.basename(p) else 1, len(p)))
    return pats[0] if pats else None


def import_grid():
    """把 Steam 库封面裁成方形，存到 icons/games/custom/,优先于自动生成的图标。"""
    custom = os.path.join(OUT, 'custom')
    os.makedirs(custom, exist_ok=True)
    done = []
    for key, (appid, _exe) in INSTALLED.items():
        src = find_grid(appid)
        if not src:
            continue
        im = Image.open(src).convert('RGB')
        side = min(im.width, im.height)
        im = im.crop(((im.width - side) // 2, (im.height - side) // 2,
                      (im.width + side) // 2, (im.height + side) // 2))
        im = im.resize((128, 128), Image.LANCZOS)
        dst = os.path.join(custom, key + '.png')
        im.save(dst)
        done.append((key, os.path.basename(src)))
    if not done:
        print('没有找到 Steam 库封面（userdata/*/config/grid）')
    for key, src in done:
        print('自定义图标: %-14s <- %s' % (key, src))
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--grid', action='store_true',
                    help='导入 Steam 库封面作为自定义图标（icons/games/custom/）')
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if args.grid:
        import_grid()
        return
    made = []
    for key, (appid, exe_name) in INSTALLED.items():
        d = find_installdir(appid)
        out = os.path.join(OUT, key + '.png')
        ok = False
        if d:
            exe = os.path.join(d, exe_name)
            if not os.path.isfile(exe):
                # 差不多名字的 exe 也接受
                cands = [f for f in os.listdir(d) if f.lower().endswith('.exe')] if os.path.isdir(d) else []
                exe = os.path.join(d, cands[0]) if cands else None
            if exe and os.path.isfile(exe):
                ok = extract_exe_icon(exe, out)
                if ok:
                    to_size(out)
                    # 近白/近黑、几乎没对比度的图标看不清，退回自绘徽章；
                    # Electron 游戏的 exe 图标常常是空白占位，直接换徽章
                    if contrast(out) < 30 or key in ('cividle', 'industryidle'):
                        ok = False
        if not ok and key in BADGES:
            text, color = BADGES[key]
            make_badge(text, color, out)
            ok = True
        made.append((key, 'exe' if ok and d else 'badge', out if ok else ''))
    for key, (text, color) in BADGES.items():
        out = os.path.join(OUT, key + '.png')
        if not os.path.isfile(out):
            make_badge(text, color, out)
            made.append((key, 'badge', out))
    print('图标目录:', OUT)
    for key, kind, path in made:
        print('  %-14s %-5s %s' % (key, kind, os.path.basename(path) if path else 'FAILED'))


if __name__ == '__main__':
    main()
