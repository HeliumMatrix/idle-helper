# -*- coding: utf-8 -*-
"""全窗口对比度审计：tk/ttk/Text 标签/Tree 标签/Canvas 文字，浅色+深色。

用法：python tools/contrast_audit.py
输出每个控件的前景/背景对比度低于 3:1 的项；0 项即通过。
"""
import collections, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, 'idle-app')]
import tkinter as tk
from tkinter import ttk
import main as M


def to_rgb(w, color):
    try:
        r, g, b = w.winfo_rgb(color)
        return (r // 256, g // 256, b // 256)
    except Exception:
        return (255, 255, 255)


def lum(rgbv):
    def f(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in rgbv)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(w, fg, bg):
    l1, l2 = lum(to_rgb(w, fg)), lum(to_rgb(w, bg))
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def bg_of(w):
    p = w
    while p is not None:
        for getter in ('background',):
            try:
                v = p.cget(getter)
                if v:
                    return str(v)
            except Exception:
                pass
        try:
            v = ttk.Style().lookup(p.winfo_class(), 'background')
            if v:
                return v
        except Exception:
            pass
        p = p.master
    return 'SystemWindow'


SKIP = {'Menu', 'Toplevel', 'Tk'}


def audit_window(win, tag, issues):
    def walk(w):
        cls = w.winfo_class()
        if cls not in SKIP:
            if cls == 'Label':
                try:
                    if not str(w.cget('text')):
                        for ch in w.winfo_children():
                            walk(ch)
                        return
                except Exception:
                    pass
            fg = bg = None
            try:
                fg = w.cget('foreground')
            except Exception:
                try:
                    style = w.cget('style') or cls
                    fg = ttk.Style().lookup(style, 'foreground')
                except Exception:
                    fg = None
            if fg:
                try:
                    bg = w.cget('background')
                except Exception:
                    bg = ''
                if not bg:
                    bg = bg_of(w)
                try:
                    r = ratio(w, str(fg), str(bg))
                    if r < 3.0:
                        issues.append((tag, cls, str(w)[-46:],
                                       str(fg), str(bg), round(r, 2)))
                except Exception:
                    pass
            # Text 标签
            if isinstance(w, tk.Text):
                base = str(w.cget('background'))
                for tg in w.tag_names():
                    try:
                        tf = w.tag_cget(tg, 'foreground')
                        tb = w.tag_cget(tg, 'background') or base
                    except Exception:
                        continue
                    if tf:
                        r = ratio(w, tf, tb)
                        if r < 3.0:
                            issues.append((tag, 'TextTag:' + tg, '',
                                           tf, tb, round(r, 2)))
            # Treeview 标签
            if isinstance(w, ttk.Treeview):
                try:
                    names = w.tk.call(str(w), 'tag', 'names')
                except Exception:
                    names = ()
                base = ttk.Style().lookup('Treeview', 'background') or 'SystemWindow'
                for tg in names:
                    try:
                        tf = w.tag_configure(tg, 'foreground')
                        tb = w.tag_configure(tg, 'background') or base
                    except Exception:
                        continue
                    if tf:
                        r = ratio(w, tf, tb)
                        if r < 3.0:
                            issues.append((tag, 'TreeTag:' + tg, '',
                                           tf, tb, round(r, 2)))
            # Canvas 文字
            if isinstance(w, tk.Canvas):
                base = str(w.cget('background'))
                for i in w.find_all():
                    if w.type(i) == 'text':
                        fill = w.itemcget(i, 'fill')
                        if fill:
                            r = ratio(w, fill, base)
                            if r < 3.0:
                                issues.append((tag, 'CanvasText',
                                               w.itemcget(i, 'text')[:24],
                                               fill, base, round(r, 2)))
        for ch in w.winfo_children():
            walk(ch)
    walk(win)


def all_tops(wid):
    out = []
    for ch in wid.winfo_children():
        if isinstance(ch, tk.Toplevel):
            out.append(ch)
        out += all_tops(ch)
    return out


for dark in (False, True):
    root = tk.Tk()
    app = M.App(root)
    app.dark_var.set(dark)
    app._toggle_dark()
    app._set_lang('中文')
    app.select_tab('foundry')
    tab = app.tabs['foundry']
    tab.target_var.set('小型操作员机器人  _base_admin_bot_i')
    tab.qty_var.set('3')
    tab.do_plan()
    tab.out_nb.select(2)
    app.select_tab('civ')
    civ = app.tabs['civ']
    app.select_tab('shapez')
    app.tabs['shapez'].do_solve()
    app.open_icon_manager()
    app.select_tab('foundry')
    app.tabs['foundry']._edit_have()
    hits = M.scan_saves('civ')
    if hits:
        civ.save_path.set(hits[0])
        civ.last_result = type('R', (), {'all_builds': {'IronForge': 1},
                                         'total_buildings': 1})()
        civ.counts = collections.Counter()
        civ.open_hud()
    root.update()
    time.sleep(0.2)
    issues = []
    for t in all_tops(root) + [root]:
        audit_window(t, 'dark' if dark else 'light', issues)
    seen = set()
    uniq = []
    for row in issues:
        k = (row[1], row[3], row[4])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(row)
    print(('深色' if dark else '浅色') + ' 低对比度项:', len(uniq))
    for row in uniq:
        print('  %-6s %-14s %-26s fg=%-10s bg=%-10s %.2f' % row)
    root.destroy()
