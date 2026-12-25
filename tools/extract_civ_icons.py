#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 CivIdle 安装目录的 app.asar 里提取建筑/资源图标。

CivIdle 用 PIXI spritesheet：JS 里带每个图集的帧坐标，图集 PNG 在 asar 里。
本脚本解析帧表，按物品 id 匹配 Building_<id> / Tile_<id> / 同名帧，裁图存
icons/cividle/<item_id>.png。素材版权归各自权利人，仅用于非官方离线学习交流；
仓库/Release 的素材边界与免责声明见 DISCLAIMER.md。

用法:
    python tools/extract_civ_icons.py [--force]
"""
import argparse
import io
import json
import os
import re
import struct
import sys

from PIL import Image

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
MANIFEST = os.path.join(ICONS, 'sources.json')
CIV_DIRS = [
    r'D:\software\Games\Steam\steamapps\common\Cividle\resources\app.asar',
    r'C:\Program Files (x86)\Steam\steamapps\common\Cividle\resources\app.asar',
    r'C:\Program Files\Steam\steamapps\common\Cividle\resources\app.asar',
]
FRAME_RE = r'x:([0-9]+),y:([0-9]+),w:([0-9]+),h:([0-9]+)'


def read_asar(path):
    with open(path, 'rb') as f:
        data = f.read()
    _, size = struct.unpack('<II', data[:8])
    start = data.find(b'{"files"')
    obj, _ = json.JSONDecoder().raw_decode(data[start:].decode('utf-8', 'replace'))
    return data, obj, 8 + size


def walk(node, prefix=''):
    out = []
    for name, meta in (node.get('files') or {}).items():
        p = prefix + '/' + name
        if 'files' in meta:
            out += walk(meta, p)
        else:
            out.append((p, int(meta.get('size') or 0), int(meta.get('offset') or 0)))
    return out


def load_manifest():
    try:
        with open(MANIFEST, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_manifest(data):
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)


def parse_frames(js):
    """返回 {atlas_image: {frame_name: (x, y, w, h)}}"""
    metas = list(re.finditer(r'([A-Za-z0-9_$]+)=\{app:"spritesheet-templates"', js))
    out = {}
    last_end = 0
    for m in metas:
        seg = js[last_end:m.start()]
        last_end = m.end()
        img_m = re.search(r'image:"\./src/images/([^"]+)"', js[m.start():m.start() + 400])
        if not img_m:
            continue
        img = img_m.group(1)
        frames = {}
        bare = list(re.finditer(
            r'(?:^|[=,])\{(?:[A-Za-z0-9_$]+:\{frame:\{' + FRAME_RE + r'\}\},?)+\}', seg))
        jp = list(re.finditer(r"JSON\.parse\('(\{.*?\})'\)", seg, re.S))
        cands = [(mm.start(), mm.end(), 'bare') for mm in bare]
        cands += [(mm.start(), mm.end(), 'json') for mm in jp]
        cands.sort()
        if not cands:
            out[img] = frames
            continue
        start, end, kind = cands[-1]
        blob = seg[start:end]
        obj = {}
        if kind == 'json':
            blob = blob[len("JSON.parse('"):-2]
            try:
                obj = json.loads(blob)
            except ValueError:
                obj = {}
        else:
            for name, x, y, w, h in re.findall(
                    r'([A-Za-z0-9_$]+):\{frame:\{' + FRAME_RE + r'\}\}', blob):
                obj[name] = {'frame': {'x': int(x), 'y': int(y),
                                       'w': int(w), 'h': int(h)}}
        for name, meta in obj.items():
            fr = (meta or {}).get('frame') or {}
            if 'x' in fr:
                frames[name] = (int(fr['x']), int(fr['y']),
                                int(fr['w']), int(fr['h']))
        out[img] = frames
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()
    asar = next((p for p in CIV_DIRS if os.path.isfile(p)), None)
    if not asar:
        print('没找到 CivIdle 安装目录（app.asar）')
        return 0
    data, header, base = read_asar(asar)
    files = {p: (s, off) for p, s, off in walk(header)}
    js_path = next((p for p in files if p.endswith('.js') and
                    files[p][0] > 1000000), None)
    if not js_path:
        print('没找到 CivIdle 主 JS')
        return 0
    size, off = files[js_path]
    js = data[base + off: base + off + size].decode('utf-8', 'replace')
    frames_by_atlas = parse_frames(js)
    for img, fr in frames_by_atlas.items():
        print('%-28s %d 帧' % (img, len(fr)))
    # 打开图集
    atlases = {}
    for img in frames_by_atlas:
        entry = None
        stem = os.path.splitext(img)[0].lower()
        for p, (s, off) in files.items():
            bn = os.path.basename(p).lower()
            if bn == img.lower() or bn.startswith(stem + '-'):
                entry = (s, off)
                break
        if not entry:
            print('没找到图集文件:', img)
            continue
        try:
            atlases[img] = Image.open(io.BytesIO(
                data[base + entry[1]: base + entry[1] + entry[0]])).convert('RGBA')
        except Exception as e:
            print('打开图集失败', img, e)
    pack = kernel.load_pack('cividle')
    items = pack['items']
    manifest = load_manifest()
    out_dir = os.path.join(ICONS, 'cividle')
    os.makedirs(out_dir, exist_ok=True)
    made = 0
    for iid, meta in items.items():
        dst = os.path.join(out_dir, icon_name(iid) + '.png')
        src_kind = manifest.get('cividle', {}).get(iid, '')
        if os.path.isfile(dst) and not args.force and src_kind == 'cividle-atlas':
            continue
        en = (meta.get('en') or '').strip()
        names = []
        for base_name in (iid, en.replace(' ', ''), en.replace(' ', '_'), en):
            if not base_name:
                continue
            names += ['Building_' + base_name, 'Tile_' + base_name, base_name]
        hit = None
        for name in names:
            for img, fr in frames_by_atlas.items():
                if name in fr and img in atlases:
                    hit = (img, fr[name])
                    break
            if hit:
                break
        if not hit:
            continue
        img_name, (x, y, w, h) = hit
        try:
            atlas = atlases[img_name]
            crop = atlas.crop((x, y, x + w, y + h))
            side = max(crop.size)
            canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
            canvas.alpha_composite(crop, ((side - crop.width) // 2,
                                          (side - crop.height) // 2))
            canvas = canvas.resize((128, 128), Image.LANCZOS)
            canvas.save(dst)
        except Exception:
            continue
        manifest.setdefault('cividle', {})[iid] = 'cividle-atlas'
        made += 1
    save_manifest(manifest)
    print('\nCivIdle 提取图标：%d 张 -> icons/cividle/' % made)
    return 0


if __name__ == '__main__':
    sys.exit(main())
