# -*- coding: utf-8 -*-
"""生成程序图标 idle-app/icon.ico（需要 Pillow，仅构建时用，运行期不依赖）。"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 256
img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# 圆角深色底
d.rounded_rectangle([8, 8, SIZE - 8, SIZE - 8], radius=48, fill=(24, 32, 46, 255))

# 三根递增柱状图（顾问/规划意象）
bars = [(64, 168, 168, 200), (112, 120, 136, 200), (160, 72, 184, 200)]
for x0, y0, x1, y1 in bars:
    d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(240, 176, 64, 255))

# 底部基线 + 右侧齿轮状圆环（工业意象）
d.rounded_rectangle([56, 204, 200, 212], radius=4, fill=(120, 140, 170, 255))
d.ellipse([152, 128, 216, 192], outline=(96, 190, 160, 255), width=10)
d.ellipse([172, 148, 196, 172], fill=(96, 190, 160, 255))

out = os.path.join(HERE, 'icon.ico')
img.save(out, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print('icon ->', out)
