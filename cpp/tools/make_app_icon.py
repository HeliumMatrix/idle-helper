# -*- coding: utf-8 -*-
"""Generate the programmatic app icon for the C++/Qt prototype (no external image AI needed).
Run: python cpp/tools/make_app_icon.py
Outputs: cpp/assets/app.png (512px), cpp/assets/app.ico (multi-size).
"""
from PIL import Image, ImageDraw, ImageFilter
import os, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets')

def lerp(a, b, t): return tuple(int(round(a[i] + (b[i]-a[i])*t)) for i in range(3))

def make(size=1024):
    S = size * 2  # supersample
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    # diagonal gradient rounded square
    grad = Image.new('RGBA', (S, S), (0,0,0,0))
    px = grad.load()
    c0, c1, c2 = (49, 46, 129), (79, 70, 229), (15, 118, 110)
    for y in range(S):
        for x in range(S):
            t = (x + y) / (2.0 * (S - 1))
            col = lerp(c0, c1, t / 0.55) if t < 0.55 else lerp(c1, c2, (t - 0.55) / 0.45)
            px[x, y] = col + (255,)
    mask = Image.new('L', (S, S), 0)
    md = ImageDraw.Draw(mask)
    rad = int(S * 0.225)
    md.rounded_rectangle([0, 0, S-1, S-1], radius=rad, fill=255)
    im.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(im, 'RGBA')
    # soft decorative rings
    for r, a in [(int(S*0.43), 28), (int(S*0.34), 20)]:
        d.ellipse([S//2-r, S//2-r, S//2+r, S//2+r], outline=(255,255,255,a), width=int(S*0.012))
    # subtle top-left highlight
    hl = Image.new('RGBA', (S,S), (0,0,0,0))
    hd = ImageDraw.Draw(hl)
    hd.ellipse([-S*0.35, -S*0.55, S*0.72, S*0.42], fill=(255,255,255,38))
    hl = hl.filter(ImageFilter.GaussianBlur(S*0.045))
    im.alpha_composite(Image.composite(hl, Image.new('RGBA',(S,S),(0,0,0,0)), mask))
    d = ImageDraw.Draw(im, 'RGBA')
    white = (255,255,255,250)
    w = int(S * 0.038)
    cx = S // 2
    # balance scale: stem, top jewel, beam, chains and pans
    d.rounded_rectangle([cx - w//2, int(S*0.245), cx + w//2, int(S*0.745)], radius=w//2, fill=white)
    d.rounded_rectangle([int(S*0.205), int(S*0.331), int(S*0.795), int(S*0.331)+w], radius=w//2, fill=white)
    r = int(S * 0.062)
    d.ellipse([cx-r, int(S*0.186)-r, cx+r, int(S*0.186)+r], fill=white)
    d.rounded_rectangle([int(S*0.37), int(S*0.735), int(S*0.63), int(S*0.735)+w], radius=w//2, fill=white)
    for side in (-1, 1):
        ex = cx + side * int(S * 0.255)
        top = int(S*0.35)
        pan_y = int(S*0.595)
        # chains
        d.line([(ex, top), (ex - int(S*0.10), pan_y)], fill=white, width=max(4,int(w*0.55)))
        d.line([(ex, top), (ex + int(S*0.10), pan_y)], fill=white, width=max(4,int(w*0.55)))
        # pan bowl
        d.pieslice([ex-int(S*0.115), pan_y-int(S*0.105), ex+int(S*0.115), pan_y+int(S*0.11)], 0, 180, fill=white)
        d.rounded_rectangle([ex-int(S*0.125), pan_y-int(S*0.025), ex+int(S*0.125), pan_y+int(S*0.025)], radius=int(S*0.025), fill=white)
    # accent highlight dots on beam ends
    for sx in (0.21, 0.79):
        rr=int(S*0.026)
        d.ellipse([int(S*sx)-rr,int(S*0.331)+w//2-rr,int(S*sx)+rr,int(S*0.331)+w//2+rr], fill=(165,243,252,255))
    return im.resize((size,size), Image.LANCZOS)

os.makedirs(OUT, exist_ok=True)
im = make(512)
im.save(os.path.join(OUT, 'app.png'))
im.save(os.path.join(OUT, 'app.ico'), sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])
print('wrote', os.path.join(OUT,'app.png'), os.path.join(OUT,'app.ico'))
