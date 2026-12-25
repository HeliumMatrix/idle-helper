#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一次规划结果画成桑基图（SVG，纯标准库）。

节点 = 资源；连线 = 某个产线把输入资源转换成输出资源，线宽按流量。
布局：从最终产品向左回溯，越靠左越上游。
"""
from __future__ import annotations

import collections
import html
import os

import kernel

COL_W = 210
NODE_W = 14
GAP = 10
PAD = 30
MIN_H = 4


def build_flows(pack, res):
    recipes = getattr(res, 'scaled_recipes', None) or kernel.build_tables(pack)[0]
    links = []
    for uid, n in res.all_builds.items():
        u = recipes.get(uid)
        if not u:
            continue
        outs = u['output']
        total_out = sum(outs.values()) or 1
        for o, ov in outs.items():
            share = ov / total_out
            for i, iv in u['input'].items():
                flow = iv * n * share
                if flow > 0:
                    links.append({'src': i, 'dst': o, 'flow': flow, 'unit': uid})
    return links


def _layers(links, targets):
    """资源分层：目标层 0，上游按最短路递增（BFS，环不会把层数刷爆）。"""
    depth = {t: 0 for t in targets}
    by_dst = collections.defaultdict(list)
    for l in links:
        by_dst[l['dst']].append(l['src'])
    queue = list(targets)
    while queue:
        cur = queue.pop(0)
        for src in by_dst.get(cur, ()):
            if src not in depth:
                depth[src] = depth[cur] + 1
                queue.append(src)
    return depth


def byproduct_note(pack, res):
    """副产物提示：桑基图里只做标注，不画连线（因为不计入供给）。"""
    bp = getattr(res, 'byproducts', None) or {}
    if not bp:
        return ''
    parts = ['%s +%g' % (kernel.item_name(pack, k), v) for k, v in sorted(bp.items())]
    return '副产物（不计入供给）：' + '，'.join(parts)


def render_svg(pack, res, width=1200):
    links = build_flows(pack, res)
    if not links:
        return '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="80"><text x="20" y="40">没有可画的流程</text></svg>'

    depth = _layers(links, set(res.targets))
    max_depth = max(depth.values()) if depth else 0
    # 节点流量：取流入/流出较大者
    flow = collections.Counter()
    for l in links:
        flow[l['src']] += l['flow']
        flow[l['dst']] += l['flow']
    nodes = sorted(depth, key=lambda r: (depth[r], -flow[r], r))
    by_layer = collections.defaultdict(list)
    for r in nodes:
        by_layer[depth[r]].append(r)

    # 布局：每层节点高度一致，整层垂直居中
    node_h = 30
    layer_total = max(len(by_layer[d]) * (node_h + GAP) - GAP for d in by_layer)
    height = layer_total + PAD * 2
    pos = {}
    for layer, rs in by_layer.items():
        block = len(rs) * (node_h + GAP) - GAP
        y = PAD + (layer_total - block) / 2
        for r in rs:
            pos[(layer, r)] = (PAD + (max_depth - layer) * COL_W, y, node_h)
            y += node_h + GAP
    width = max(width, PAD * 2 + (max_depth + 1) * COL_W)

    total_flow = sum(flow.values()) or 1
    scale = max(0.6, (height - 2 * PAD) / max(len(nodes), 1) / 40)

    def node_y(layer, r):
        _x, y, h = pos[(layer, r)]
        return y, h

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
           'font-family="Microsoft YaHei UI, sans-serif">' % (width, height),
           '<rect width="100%%" height="100%%" fill="#ffffff"/>']
    # 连线（先画，压在节点下）
    for l in links:
        s = depth.get(l['src'])
        d = depth.get(l['dst'])
        if s is None or d is None:
            continue
        sx, sy, sh = pos[(s, l['src'])]
        dx, dy, dh = pos[(d, l['dst'])]
        sw = max(1.0, min(sh, 30) * (l['flow'] / max(flow[l['src']], 1e-9)))
        dw = max(1.0, min(dh, 30) * (l['flow'] / max(flow[l['dst']], 1e-9)))
        x1, x2 = sx + NODE_W, dx
        c1, c2 = x1 + (x2 - x1) * 0.45, x2 - (x2 - x1) * 0.45
        svg.append(
            '<path d="M%g,%g C%g,%g %g,%g %g,%g L%g,%g C%g,%g %g,%g %g,%g Z" '
            'fill="#7aa7d9" fill-opacity="0.35"/>'
            % (x1, sy + sh / 2, c1, sy + sh / 2, c2, dy + dh / 2, x2, dy + dh / 2,
               x2, dy + dh / 2 + dw, c2, dy + dh / 2 + dw, c1, sy + sh / 2 + sw,
               x1, sy + sh / 2 + sw))
    # 节点
    for (layer, r), (x, y, h) in pos.items():
        color = '#3b6ea5' if layer == 0 else '#6b8fb5'
        svg.append('<rect x="%g" y="%g" width="%d" height="%g" rx="3" fill="%s"/>'
                   % (x, y, NODE_W, h, color))
        label = kernel.item_name(pack, r)
        svg.append('<text x="%g" y="%g" font-size="12" fill="#222">%s</text>'
                   % (x + NODE_W + 6, y + h / 2 + 4, html.escape(str(label))))
        svg.append('<text x="%g" y="%g" font-size="10" fill="#777">%g/周期</text>'
                   % (x + NODE_W + 6, y + h / 2 + 18, round(flow[r], 2)))
    note = byproduct_note(pack, res)
    if note:
        svg.append('<text x="20" y="%g" font-size="12" fill="#a05a2c">%s</text>'
                   % (height - 12, html.escape(note)))
        height += 24
        svg[0] = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
                  'font-family="Microsoft YaHei UI, sans-serif">' % (width, height))
    svg.append('</svg>')
    return chr(10).join(svg)


def save(pack, res, path):
    svg = render_svg(pack, res)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(svg)
    return path



def draw_canvas(canvas, pack, res, width=None, height=None, highlight=None,
                fg='#222222'):
    """把桑基图画到 tkinter Canvas 上（GUI 内嵌用）。节点多时靠滚动查看。"""
    canvas.delete('all')
    try:
        view_w = width or canvas.winfo_width()
        view_h = height or canvas.winfo_height()
    except Exception:
        view_w, view_h = 900, 500
    if view_w < 600 or view_h < 300:
        view_w, view_h = max(view_w, 900), max(view_h, 500)

    links = build_flows(pack, res)
    if not links:
        canvas.create_text(view_w / 2, view_h / 2,
                           text='没有可画的流程（目标可能是原始资源）', fill='#888')
        canvas.configure(scrollregion=(0, 0, view_w, view_h))
        return

    depth = _layers(links, set(res.targets))
    max_depth = max(depth.values()) if depth else 0
    flow = collections.Counter()
    for l in links:
        flow[l['src']] += l['flow']
        flow[l['dst']] += l['flow']
    by_layer = collections.defaultdict(list)
    for r in sorted(depth, key=lambda r: (depth[r], -flow[r], r)):
        by_layer[depth[r]].append(r)

    node_w = 12
    col_w = 190
    gap = 10
    max_nodes = max(len(v) for v in by_layer.values())
    width = max(view_w, 40 + (max_depth + 1) * col_w)
    height = max(view_h, 40 + max_nodes * (24 + gap))
    node_h = 24
    pos = {}
    for layer, rs in by_layer.items():
        block = len(rs) * (node_h + gap) - gap
        y = 20 + max(0, (height - 40 - block) / 2)
        x = 20 + (max_depth - layer) * col_w
        for r in rs:
            pos[r] = (x, y, node_h)
            y += node_h + gap

    for l in links:
        if l['src'] not in pos or l['dst'] not in pos:
            continue
        sx, sy, sh = pos[l['src']]
        dx, dy, dh = pos[l['dst']]
        w = max(1, min(18, 3 + 15 * l['flow'] / max(flow[l['src']], flow[l['dst']], 1e-9)))
        canvas.create_line(sx + node_w, sy + sh / 2, dx, dy + dh / 2,
                           width=w, fill='#9db8d8', smooth=True)
    for r, (x, y, h) in pos.items():
        hot = (highlight is not None and r == highlight)
        canvas.create_rectangle(x, y, x + node_w, y + h,
                                fill='#e07b39' if hot else '#4a6fa5',
                                outline='#c25e1c' if hot else '',
                                width=2 if hot else 0)
        canvas.create_text(x + node_w + 5, y + h / 2,
                           text='%s  %g' % (kernel.item_name(pack, r), round(flow[r], 2)),
                           anchor='w', fill=fg, font=('Microsoft YaHei UI', 9))
    note = byproduct_note(pack, res)
    if note:
        canvas.create_text(20, height - 14, text=note, anchor='w',
                           fill='#a05a2c', font=('Microsoft YaHei UI', 9))
        height += 24
        canvas.configure(scrollregion=(0, 0, width, height))
    else:
        canvas.configure(scrollregion=(0, 0, width, height))
    return {r: (x, y, node_w, h) for r, (x, y, h) in pos.items()}


def find_browser():
    """找 Edge/Chrome 的 exe（用于把 SVG 渲染成 PNG）。"""
    import shutil
    pf = os.environ.get('ProgramFiles', r'C:\Program Files')
    pf86 = os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')
    local = os.environ.get('LOCALAPPDATA', '')
    cands = [
        os.path.join(pf86, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
        os.path.join(pf, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
        os.path.join(pf, 'Google', 'Chrome', 'Application', 'chrome.exe'),
        os.path.join(pf86, 'Google', 'Chrome', 'Application', 'chrome.exe'),
        os.path.join(local, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
        os.path.join(local, 'Google', 'Chrome', 'Application', 'chrome.exe'),
    ]
    for p in cands:
        if os.path.isfile(p):
            return p
    for name in ('msedge', 'chrome'):
        p = shutil.which(name)
        if p:
            return p
    return None


def save_png(pack, res, path, scale=2):
    """把桑基图渲染成 PNG：写临时 SVG，用 Edge 无头模式截图。"""
    import re as _re
    import subprocess
    import tempfile
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    browser = find_browser()
    if not browser:
        raise RuntimeError('找不到 Edge/Chrome，无法导出 PNG')
    svg = render_svg(pack, res)
    m = _re.search(r'width="(\d+)" height="(\d+)"', svg)
    w, h = (int(m.group(1)), int(m.group(2))) if m else (1200, 700)
    # 放大：直接改 SVG 尺寸，避免截图时内容只占左上角
    svg = svg.replace(
        'width="%d" height="%d"' % (w, h),
        'width="%d" height="%d" viewBox="0 0 %d %d"'
        % (w * scale, h * scale, w, h), 1)
    tmp_dir = tempfile.mkdtemp(prefix='bc_png_')
    svg_path = os.path.join(tmp_dir, 'chart.svg')
    with open(svg_path, 'w', encoding='utf-8') as f:
        f.write(svg)
    url = 'file:///' + svg_path.replace('\\', '/')
    cmd = [browser, '--headless=new', '--disable-gpu', '--hide-scrollbars',
           '--user-data-dir=' + os.path.join(tmp_dir, 'profile'),
           '--window-size=%d,%d' % (w * scale, h * scale),
           '--force-device-scale-factor=1',
           '--screenshot=' + path, url]
    subprocess.run(cmd, timeout=90, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    if not os.path.isfile(path):
        raise RuntimeError('浏览器渲染失败，未生成 PNG')
    return path
