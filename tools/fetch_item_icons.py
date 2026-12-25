#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从公开资料站抓取物品原版图标（本地个人使用）。

来源：
- Factorio / Satisfactory / FOUNDRY：各自的 MediaWiki（api.php 批量查 File: 再下载）
- Mindustry：官方 GitHub 仓库的 sprites/items/*.png
- 其余（DSP/CivIdle/Industry Idle）：没有公开图标库，保留本地生成徽章

只覆盖来源清单里标记为 badge 的图标（--force 可全部重抓）。
图标版权归各游戏权利人，仅用于非官方离线页签/配方书显示；仓库/Release 的素材边界见 DISCLAIMER.md。

用法：
    python tools/fetch_item_icons.py
    python tools/fetch_item_icons.py --pack factorio --force
"""
import argparse
import io
import json
import os
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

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
UA = {'User-Agent': 'Mozilla/5.0 (balancer-icon-fetch)'}
WIKIS = {
    'factorio': 'wiki.factorio.com',
    'satisfactory': 'satisfactory.wiki.gg',
    'foundry': 'foundry.wiki.gg',
}


def load_manifest():
    try:
        with open(MANIFEST, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_manifest(data):
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def api_query(host, titles):
    q = urllib.parse.quote('|'.join(titles))
    url = ('https://%s/api.php?action=query&titles=%s&prop=imageinfo'
           '&iiprop=url&format=json&redirects=1' % (host, q))
    try:
        return json.loads(http_get(url).decode('utf-8'))
    except Exception:
        return None


def candidates(iid, meta):
    en = (meta.get('en') or '').strip()
    raw = []
    if en:
        raw += [en, en.replace(' ', '_'), en.replace('™', '').replace(' ', '_')]
    raw.append(iid)
    raw.append(iid.replace('_', ' '))
    raw.append(iid.replace('-', ' '))
    out = []
    for n in raw:
        n = n.strip()
        if not n:
            continue
        for v in (n, n[:1].upper() + n[1:]):
            for sep in ('_', ' '):
                t = v.replace(' ', sep)
                t += '.png'
                if t not in out:
                    out.append(t)
    return out


def wiki_lookup(host, items, force_sources=('badge',)):
    """批量查 File: 是否存在，返回 {iid: url}。"""
    wants = {}
    all_titles = []
    for iid, meta in items.items():
        cands = candidates(iid, meta)
        wants[iid] = cands
        all_titles += ['File:' + c for c in cands]
    found = {}
    for i in range(0, len(all_titles), 40):
        res = api_query(host, all_titles[i:i + 40])
        if not res:
            continue
        q = res.get('query') or {}
        mapping = {}
        for key in ('normalized', 'redirects'):
            for m in q.get(key) or []:
                mapping.setdefault(m.get('from', ''), m.get('to', ''))
        existing = {}
        for page in (q.get('pages') or {}).values():
            info = page.get('imageinfo') or []
            if info:
                existing[page.get('title', '')] = info[0].get('url')
        for iid, cands in wants.items():
            if iid in found:
                continue
            for c in cands:
                t = 'File:' + c
                real = mapping.get(t, t)
                if real in existing:
                    found[iid] = existing[real]
                    break
    return found


def wiki_search_file(host, query):
    """用 MediaWiki 搜索命名空间 6（File）找图标文件。"""
    q = urllib.parse.quote(query)
    url = ('https://%s/api.php?action=query&list=search&srsearch=%s'
           '&srnamespace=6&srlimit=3&format=json' % (host, q))
    try:
        data = json.loads(http_get(url).decode('utf-8'))
    except Exception:
        return None
    hits = ((data.get('query') or {}).get('search') or [])
    for hit in hits:
        title = hit.get('title', '')
        if not title.lower().endswith('.png'):
            continue
        return title
    return None


def wiki_imageinfo(host, title):
    q = urllib.parse.quote(title)
    url = ('https://%s/api.php?action=query&titles=%s&prop=imageinfo'
           '&iiprop=url&format=json&redirects=1' % (host, q))
    try:
        data = json.loads(http_get(url).decode('utf-8'))
    except Exception:
        return None
    for page in ((data.get('query') or {}).get('pages') or {}).values():
        info = page.get('imageinfo') or []
        if info:
            return info[0].get('url')
    return None


def save_image(data, dst, size=128):
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    if max(im.size) > size:
        im.thumbnail((size, size), Image.LANCZOS)
        # 方形居中
        canvas = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        canvas.alpha_composite(im, ((size - im.width) // 2,
                                    (size - im.height) // 2))
        im = canvas
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst)


def download_many(pairs, manifest, pack):
    """pairs: [(iid, url, source_tag)]"""
    ok = 0

    def one(row):
        iid, url, tag = row
        dst = os.path.join(ICONS, pack, icon_name(iid) + '.png')
        try:
            save_image(http_get(url), dst)
            return iid, tag
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(one, pairs):
            if res:
                iid, tag = res
                manifest.setdefault(pack, {})[iid] = tag
                ok += 1
    return ok


def gh_file_b64(path):
    """用 GitHub contents API 取文件（base64），避免 raw 域名被重置。"""
    url = ('https://api.github.com/repos/Anuken/Mindustry/contents/' +
           path + '?ref=master')
    body = http_get(url)
    info = json.loads(body.decode('utf-8'))
    import base64
    return base64.b64decode(info['content'])


def fetch_mindustry(manifest, force=False):
    """Mindustry 官方仓库 sprites/items/item-<id>.png"""
    try:
        body = http_get('https://api.github.com/repos/Anuken/Mindustry/'
                        'contents/core/assets-raw/sprites/items')
        names = [x['name'] for x in json.loads(body.decode('utf-8'))]
    except Exception as e:
        print('mindustry: GitHub 列表失败', e)
        return 0
    pack = kernel.load_pack('mindustry')
    pairs = []
    for iid in pack['items']:
        if not force and manifest.get('mindustry', {}).get(iid, 'badge') != 'badge':
            continue
        import re as _re
        def kebab(s):
            s = _re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', s)
            return s.lower()
        slug = iid.lower()
        cand = [slug + '.png', kebab(iid) + '.png']
        if slug.startswith('liquid-'):
            cand.append(slug.replace('liquid-', '') + '.png')
            cand.append(slug.replace('liquid-', 'item-') + '.png')
        cand += ['item-' + c for c in cand]
        hit = next((n for n in cand if n in names), None)
        if not hit:
            continue
        pairs.append((iid, hit))
    ok = 0
    for iid, hit in pairs:
        dst = os.path.join(ICONS, 'mindustry', icon_name(iid) + '.png')
        try:
            save_image(gh_file_b64('core/assets-raw/sprites/items/' + hit), dst)
            manifest.setdefault('mindustry', {})[iid] = 'github:mindustry'
            ok += 1
        except Exception:
            continue
    print('mindustry: %d 张（GitHub 原版）' % ok)
    return ok


def fetch_pack(pack_key, host, manifest, force=False):
    pack = kernel.load_pack(pack_key)
    items = pack['items']
    todo = {}
    for iid, meta in items.items():
        src = manifest.get(pack_key, {}).get(iid, '')
        if force or src in ('', 'badge'):
            todo[iid] = meta
    if not todo:
        print('%-12s 没有需要抓取的图标' % pack_key)
        return 0
    found = wiki_lookup(host, todo)
    # 兜底：按名称搜索 File 命名空间
    for iid, meta in todo.items():
        if iid in found:
            continue
        en = (meta.get('en') or '').strip() or iid
        title = wiki_search_file(host, en + ' icon png')
        if not title:
            title = wiki_search_file(host, en + '.png')
        if not title:
            continue
        url = wiki_imageinfo(host, title)
        if url:
            found[iid] = url
    pairs = [(iid, url, 'wiki:' + host) for iid, url in found.items()]
    ok = download_many(pairs, manifest, pack_key)
    print('%-12s 需要 %3d | 维基找到 %3d | 下载成功 %3d'
          % (pack_key, len(todo), len(found), ok))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pack', help='只处理某个包')
    ap.add_argument('--force', action='store_true', help='全部重抓（含已有非徽章）')
    args = ap.parse_args()
    manifest = load_manifest()
    total = 0
    packs = [args.pack] if args.pack else list(WIKIS) + ['mindustry']
    for key in packs:
        if key in WIKIS:
            total += fetch_pack(key, WIKIS[key], manifest, force=args.force)
        elif key == 'mindustry':
            total += fetch_mindustry(manifest, force=args.force)
    save_manifest(manifest)
    print('\n抓到原版图标：%d 张' % total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
