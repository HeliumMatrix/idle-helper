# -*- coding: utf-8 -*-
"""（可选）从 FOUNDRY 资源包提取物品图标，供界面显示。

依赖 UnityPy：pip install UnityPy
资源包很大（约 2.7 GB），首次运行会比较慢。

用法：
    python tools/extract_icons_foundry.py [输出目录]

产物：icons/foundry/<item_id>.png
界面（PackTab 的层级视图）会自动加载同名 PNG；没有就只显示文字。
注意：图标是游戏美术资源，不要提交到公开仓库（.gitignore 已排除）。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUNDLE = r'D:\software\Games\Steam\steamapps\common\FOUNDRY\foundry_Data\StreamingAssets\AssetBundles\foundry_main_bundle'
OUT = os.path.join(ROOT, 'icons', 'foundry')


def main():
    try:
        import UnityPy
    except ImportError:
        print('缺少 UnityPy：pip install UnityPy')
        return 1
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(out, exist_ok=True)
    pack = json.load(open(os.path.join(ROOT, 'packs', 'foundry.json'), encoding='utf-8'))
    # sprite 名是 icon_identifier，输出文件名用 item id
    def norm(s):
        s = (s or '').lower()
        for suf in ('_512', '_256', '_128', '_64'):
            if s.endswith(suf):
                s = s[:-len(suf)]
        if s.startswith('icon_'):
            s = s[5:]
        return s

    icon_to_item, wanted = {}, set()
    for iid, meta in pack['items'].items():
        icon = (meta or {}).get('icon')
        if icon:
            icon_to_item[norm(icon)] = iid
            wanted.add(norm(icon))
    print('目标图标数:', len(wanted))

    env = UnityPy.load(BUNDLE)
    saved = 0
    for obj in env.objects:
        if obj.type.name not in ('Sprite', 'Texture2D'):
            continue
        try:
            data = obj.read()
            name = norm(getattr(data, 'm_Name', '') or '')
        except Exception:
            continue
        if name not in wanted:
            continue
        try:
            img = data.image
            if img:
                img.save(os.path.join(out, icon_to_item[name] + '.png'))
                saved += 1
        except Exception:
            continue
    print('已提取图标:', saved, '->', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
