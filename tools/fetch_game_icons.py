#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Steam 公开 CDN 抓取游戏封面，裁成方形图标，存到 icons/games/custom/。

用途为页签图标。游戏封面/商标版权归各自权利人所有，仅用于非官方离线学习交流；
仓库/Release 的素材边界与免责声明见 DISCLAIMER.md。

用法:
    python tools/fetch_game_icons.py                # 抓缺失的
    python tools/fetch_game_icons.py --force        # 全部重新抓
    python tools/fetch_game_icons.py --keys factorio,satisfactory
"""
import argparse
import os
import sys
import urllib.request

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'icons', 'games', 'custom')

# Steam appid（公开商店信息）
APPIDS = {
    'cividle': 2181940,
    'industryidle': 1574000,
    'dsp': 1366540,
    'foundry': 983870,
    'factorio': 427520,
    'satisfactory': 526870,
    'mindustry': 1127400,
    'shapez': 1318690,
}

# 优先竖版 library 封面（分辨率高），其次横版 header
HOSTS = [
    'https://cdn.cloudflare.steamstatic.com/steam/apps',
    'https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps',
]
KINDS = ['library_600x900.jpg', 'header.jpg', 'capsule_616x353.jpg']

UA = {'User-Agent': 'Mozilla/5.0 (balancer-icon-fetch)'}


def download(appid, timeout=25):
    """按优先级尝试下载一张封面，返回 (bytes, url) 或 (None, None)。"""
    for kind in KINDS:
        for host in HOSTS:
            url = '%s/%d/%s' % (host, appid, kind)
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    data = resp.read()
                if len(data) > 1000:
                    return data, url
            except Exception:
                continue
    return None, None


def to_icon(data, path, size=128):
    """中心裁方形 + 缩放到 128，PNG 落盘。"""
    import io
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    side = min(im.width, im.height)
    x = (im.width - side) // 2
    # 竖版封面的标题/主视觉通常偏上，方形裁剪稍微上移
    y = int((im.height - side) * 0.12)
    im = im.crop((x, y, x + side, y + side)).resize((size, size), Image.LANCZOS)
    im.save(path)
    return im.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keys', help='只抓这些 key，逗号分隔')
    ap.add_argument('--force', action='store_true', help='已有也重抓')
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    keys = APPIDS
    if args.keys:
        keys = {k: APPIDS[k] for k in args.keys.split(',') if k in APPIDS}
    ok = 0
    for key, appid in keys.items():
        dst = os.path.join(OUT, key + '.png')
        if os.path.isfile(dst) and not args.force:
            print('%-14s 已存在，跳过' % key)
            continue
        data, url = download(appid)
        if not data:
            print('%-14s 下载失败（网络或 CDN 不可达）' % key)
            continue
        try:
            to_icon(data, dst)
        except Exception as e:
            print('%-14s 处理失败: %s' % (key, e))
            continue
        ok += 1
        print('%-14s OK  <- %s' % (key, url.split('/')[-2] + '/' + url.split('/')[-1]))
    print('\n完成：%d 张图标 -> icons/games/custom/' % ok)
    return 0


if __name__ == '__main__':
    sys.exit(main())
