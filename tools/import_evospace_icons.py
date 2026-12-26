#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract Evospace item/machine icons from the MIT repository's parsed 32px sprite atlas."""
import json, os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATLAS = os.path.join(ROOT, 'data', '_dl', 'evospace_images.png')
MAP = os.path.join(ROOT, 'data', '_dl', 'evospace_images.json')
RAW = os.path.join(ROOT, 'data', '_dl', 'evospace_data.json')
PACK = os.path.join(ROOT, 'packs', 'evospace.json')

def main():
    im = Image.open(ATLAS).convert('RGBA'); mapping = json.load(open(MAP, encoding='utf-8'))
    pack = json.load(open(PACK, encoding='utf-8')); raw = json.load(open(RAW, encoding='utf-8'))
    raw_items = {x['Name']: x for x in raw['Items']}
    out = os.path.join(ROOT, 'icons', 'evospace'); os.makedirs(out, exist_ok=True)
    maxcol = max(row for col, row in mapping.values()) + 1
    cellw, cellh = im.width // 10, im.height // maxcol
    if cellw != 32 or cellh != 32: print('unexpected atlas cell', cellw, cellh, im.size, maxcol)
    count = 0; missing = []
    ids = sorted(set(pack['items']) | set(pack['buildings']))
    for iid in ids:
        key = (raw_items.get(iid) or {}).get('Image')
        if key not in mapping: missing.append(iid); continue
        col, row = mapping[key]
        tile = im.crop((col * cellw, row * cellh, (col + 1) * cellw, (row + 1) * cellh))
        # Pixel-art source is 32px; integer nearest-neighbor upscale keeps crisp edges before Qt scales to logical sizes / HiDPI.
        tile.resize((128, 128), Image.Resampling.NEAREST).save(os.path.join(out, iid + '.png')); count += 1
    # Tab artwork: a representative assembler machine icon from the same atlas.
    game_key = 'T_Assembler'
    if game_key not in mapping:
        cand = (raw_items.get(next(iter(pack['buildings']))) or {}).get('Image'); game_key = cand
    if game_key in mapping:
        col, row = mapping[game_key]; tile = im.crop((col * cellw, row * cellh, (col + 1) * cellw, (row + 1) * cellh))
        os.makedirs(os.path.join(ROOT, 'icons', 'games'), exist_ok=True); tile.resize((128, 128), Image.Resampling.NEAREST).save(os.path.join(ROOT, 'icons', 'games', 'evospace.png'))
    print('atlas', im.size, 'cell', cellw, 'icons written', count, '/', len(ids), 'missing', missing[:5], 'game key', game_key)
    print('sample machine keys', [(k, raw_items[k].get('Label'), raw_items[k].get('Image')) for k in list(pack['buildings'])[:6]])

if __name__ == '__main__': main()
