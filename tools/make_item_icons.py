#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成物品图标：icons/<pack>/<item_id>.png

来源优先级：
1. 已存在的图标（不覆盖，除非 --force）
2. DSP：从游戏 resources.assets 里按物品 id 提取 Sprite
3. 其余：按物品名生成分类色徽章（可加工/原料/其他三色）

用法:
    python tools/make_item_icons.py                # 补缺失（DSP 提取 + 徽章）
    python tools/make_item_icons.py --pack dsp --force
    python tools/make_item_icons.py --badges-only
    python tools/make_item_icons.py --shrink        # 把已有大图压到 128px
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import kernel  # noqa: E402

ICONS = os.path.join(ROOT, 'icons')
_RESERVED = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM%d' % i for i in range(1, 10)} | \
    {'LPT%d' % i for i in range(1, 10)}


def icon_name(item_id):
    item_id = str(item_id)
    return ('_' + item_id) if item_id.upper() in _RESERVED else item_id
ICONS = os.path.join(ROOT, 'icons')
MANIFEST = os.path.join(ICONS, 'sources.json')
FONTS = [r'C:\Windows\Fonts\msyhbd.ttc', r'C:\Windows\Fonts\msyh.ttc',
         r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\arial.ttf']
COLORS = {'craft': (59, 110, 165), 'raw': (47, 125, 79), 'other': (120, 112, 100)}


def font(size):
    for p in FONTS:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def label_for(meta):
    zh = (meta.get('zh') or '').strip()
    en = (meta.get('en') or '').strip()
    text = zh or en
    if not text:
        return '?'
    if any('\u4e00' <= ch <= '\u9fff' for ch in text):
        return text[:2]
    return text[:2].upper()


def color_for(item_id, meta, producers):
    if meta.get('icon') or item_id in producers:
        return COLORS['craft']
    if any(k in item_id.lower() for k in ('ore', 'ore_', 'raw', 'water', 'oil')):
        return COLORS['raw']
    return COLORS['other']


def load_manifest():
    try:
        with open(MANIFEST, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_manifest(data):
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)


def badge(item_id, meta, producers, path, size=128):
    text = label_for(meta)
    rgb = color_for(item_id, meta, producers)
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, size - 3, size - 3], radius=22,
                        fill=rgb + (255,), outline=(255, 255, 255, 60), width=2)
    # 自动选字号，保证文字不溢出
    fsize = min(size // 2, max(20, size // (len(text) + 1) * 2))
    f = font(fsize)
    for _ in range(12):
        box = d.textbbox((0, 0), text, font=f)
        if box[2] - box[0] <= size - 22 and box[3] - box[1] <= size - 22:
            break
        fsize -= 2
        f = font(max(10, fsize))
    box = d.textbbox((0, 0), text, font=f)
    x = (size - (box[2] - box[0])) // 2 - box[0]
    y = (size - (box[3] - box[1])) // 2 - box[1]
    d.text((x, y), text, font=f, fill=(255, 255, 255, 255))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)


def find_dsp_assets():
    roots = []
    for env_name in ('ProgramFiles(x86)', 'ProgramFiles'):
        roots.append(os.environ.get(env_name))
    roots += [r'D:\software\Games\Steam', r'C:\Program Files (x86)\Steam',
              r'C:\Program Files\Steam']
    for base in roots:
        if not base:
            continue
        p = os.path.join(base, 'steamapps', 'common', 'Dyson Sphere Program',
                         'DSPGAME_Data', 'resources.assets')
        if os.path.isfile(p):
            return p
    return None


def extract_dsp(force=False):
    """DSP 的 item sprite 名就是数字 id，直接对应 pack 里 172 个物品。"""
    assets = find_dsp_assets()
    if not assets:
        print('DSP 未安装或找不到 resources.assets，跳过提取')
        return 0
    pack = kernel.load_pack('dsp')
    want = set(pack['items'])
    out_dir = os.path.join(ICONS, 'dsp')
    os.makedirs(out_dir, exist_ok=True)
    try:
        import UnityPy
    except ImportError:
        print('未安装 UnityPy，跳过 DSP 提取（pip install UnityPy）')
        return 0
    env = UnityPy.load(assets)
    manifest = load_manifest()
    sprite_ids = set()
    saved = 0
    for obj in env.objects:
        if obj.type.name != 'Sprite':
            continue
        try:
            data = obj.read()
            name = getattr(data, 'm_Name', '') or ''
            if name not in want:
                continue
            sprite_ids.add(name)
            dst = os.path.join(out_dir, name + '.png')
            if os.path.isfile(dst) and not force:
                continue
            img = data.image
            if img is None:
                continue
            img = img.convert('RGBA')
            if max(img.size) > 160:
                img = img.resize((128, 128), Image.LANCZOS)
            img.save(dst)
            manifest.setdefault('dsp', {})[name] = 'dsp-sprite'
            saved += 1
        except Exception:
            continue
    for iid in want:
        if iid in sprite_ids:
            manifest.setdefault('dsp', {})[iid] = 'dsp-sprite'
        elif os.path.isfile(os.path.join(out_dir, iid + '.png')):
            manifest.setdefault('dsp', {}).setdefault(iid, 'badge')
    if manifest:
        save_manifest(manifest)
    print('DSP 提取：%d 张 -> icons/dsp/' % saved)
    return saved


def shrink_all(size=128):
    n = 0
    for key in kernel.list_packs():
        d = os.path.join(ICONS, key)
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if not fn.lower().endswith('.png'):
                continue
            p = os.path.join(d, fn)
            try:
                im = Image.open(p)
                if max(im.size) <= size:
                    continue
                im.convert('RGBA').resize((size, size), Image.LANCZOS).save(p)
                n += 1
            except Exception:
                continue
    print('压缩大图标：%d 张 -> %dpx' % (n, size))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pack', help='只处理某个包')
    ap.add_argument('--force', action='store_true', help='覆盖已有图标')
    ap.add_argument('--badges-only', action='store_true', help='不提取游戏资源，只生成徽章')
    ap.add_argument('--shrink', action='store_true', help='把已有大图标压到 128px')
    ap.add_argument('--no-dsp', action='store_true', help='跳过 DSP 提取')
    args = ap.parse_args()
    if args.shrink:
        shrink_all()
    if not args.no_dsp and not args.badges_only:
        extract_dsp(force=args.force)
    packs = [args.pack] if args.pack else kernel.list_packs()
    manifest = load_manifest()
    total = 0
    for key in packs:
        p = kernel.load_pack(key)
        items = p['items']
        _recipes, producers = kernel.build_tables(p)
        out_dir = os.path.join(ICONS, key)
        os.makedirs(out_dir, exist_ok=True)
        made = 0
        for iid, meta in items.items():
            dst = os.path.join(out_dir, icon_name(iid) + '.png')
            if os.path.isfile(dst) and not args.force:
                continue
            try:
                badge(iid, meta, producers, dst)
                manifest.setdefault(key, {})[iid] = 'badge'
                made += 1
            except Exception as e:
                print('  %s/%s 失败: %s' % (key, iid, e))
        total += made
        have = sum(1 for f in os.listdir(out_dir) if f.lower().endswith('.png'))
        print('%-14s 物品 %4d | 新增徽章 %3d | 现有图标 %4d'
              % (key, len(items), made, have))
    print('\n新增图标：%d，目录 icons/<pack>/' % total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
