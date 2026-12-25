#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""施工单 HUD —— 置顶小窗，显示"还差多少座"，按存档自动勾进度。

它只读存档、只显示，不向游戏发送任何输入，也不修改游戏。
"""
import collections
import time
import unicodedata

import tkinter as tk


def _pad(text, width):
    """按显示宽度补空格（中文占两列）。"""
    text = str(text)
    w = sum(2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1 for c in text)
    return text + ' ' * max(0, width - w)


class BuildHud(object):
    """一个无边框置顶小窗：标题栏可拖动，右上角关闭。"""

    def __init__(self, master, spec, save_path, plan, parser, baseline=None,
                 interval=4000, colors=None, pos=None):
        self.colors = colors or {
            'hud_bg': '#20242c', 'hud_bar': '#2f3540', 'hud_fg': '#e8e8e8',
            'hud_muted': '#8a93a3', 'hud_body': '#20242c',
        }
        self.spec = spec
        self.save_path = save_path
        self.plan = plan
        self.parser = parser
        self.baseline = collections.Counter(baseline or {})
        self.interval = max(1500, int(interval))
        self._after = None

        self.win = tk.Toplevel(master)
        self.win.overrideredirect(True)
        self.win.attributes('-topmost', True)
        try:
            self.win.attributes('-alpha', 0.93)
        except tk.TclError:
            pass
        self.win.geometry('+%d+%d' % (pos if pos else (120, 120)))
        col = self.colors
        self.win.configure(bg=col['hud_bg'])

        bar = tk.Frame(self.win, bg=col['hud_bar'], cursor='fleur')
        bar.pack(fill='x')
        self.bar = bar
        self.title_label = tk.Label(bar, text='施工单 · %s' % spec.title,
                                    bg=col['hud_bar'], fg=col['hud_fg'],
                                    font=('Microsoft YaHei UI', 9, 'bold'))
        self.title_label.pack(side='left', padx=8, pady=4)
        close = tk.Label(bar, text='×', bg=col['hud_bar'], fg=col['hud_muted'],
                         font=('Microsoft YaHei UI', 11), cursor='hand2')
        close.pack(side='right', padx=8)
        self.close_label = close
        close.bind('<Button-1>', lambda e: self.close())
        bar.bind('<Button-1>', self._start_move)
        bar.bind('<B1-Motion>', self._on_move)

        self.body = tk.Text(self.win, height=12, width=38, bg=col['hud_body'],
                            fg=col['hud_fg'], insertbackground=col['hud_fg'],
                            relief='flat', font=('Consolas', 9), padx=8, pady=6,
                            wrap='word')
        self.body.pack(fill='both', expand=True)
        self.status = tk.Label(self.win, text='', bg=col['hud_bg'], fg=col['hud_muted'],
                               font=('Microsoft YaHei UI', 8), anchor='w')
        self.status.pack(fill='x', padx=8, pady=(0, 4))

        self._drag = None
        self.refresh()

    def set_colors(self, colors):
        """主题切换时即时换色（不重建窗口）。"""
        self.colors = colors
        col = colors
        try:
            self.win.configure(bg=col['hud_bg'])
            self.bar.configure(bg=col['hud_bar'])
            self.title_label.configure(bg=col['hud_bar'], fg=col['hud_fg'])
            self.close_label.configure(bg=col['hud_bar'], fg=col['hud_muted'])
            self.body.configure(bg=col['hud_body'], fg=col['hud_fg'],
                                insertbackground=col['hud_fg'])
            self.status.configure(bg=col['hud_bg'], fg=col['hud_muted'])
        except Exception:
            pass

    # -- 拖动 -----------------------------------------------------------
    def _start_move(self, event):
        self._drag = (event.x_root - self.win.winfo_x(), event.y_root - self.win.winfo_y())

    def _on_move(self, event):
        if self._drag:
            self.win.geometry('+%d+%d' % (event.x_root - self._drag[0],
                                          event.y_root - self._drag[1]))

    def close(self):
        if self._after:
            try:
                self.win.after_cancel(self._after)
            except tk.TclError:
                pass
            self._after = None
        self.win.destroy()

    # -- 刷新 -----------------------------------------------------------
    def refresh(self):
        lines = []
        total_done = 0
        total_need = 0
        try:
            counts, _levels = self.parser(self.save_path)
        except Exception as e:
            counts = None
            lines.append('读取存档失败：%s' % e)

        if counts is not None:
            for b, n in sorted(self.plan.all_builds.items()):
                had = self.baseline.get(b, 0)
                now = counts.get(b, 0)
                done = max(0, now - had)
                n = int(n)
                total_need += n
                total_done += min(done, n)
                mark = '√' if done >= n else '·'
                name = self.spec.zh_build.get(b) or b
                lines.append('%s %s %d/%d' % (mark, _pad(name, 20), min(done, n), n))
            if total_need and total_done >= total_need:
                lines.insert(0, '全部完成，可以重新规划下一批。')
                lines.insert(1, '')
        self.body.configure(state='normal')
        self.body.delete('1.0', 'end')
        self.body.insert('end', '\n'.join(lines) if lines else '（还没有扩建计划）')
        self.body.configure(state='disabled')
        self.status.configure(
            text='进度 %d/%d 座 · 每 %d 秒刷新 · %s'
                 % (total_done, total_need, self.interval // 1000,
                    time.strftime('%H:%M:%S')))
        self._after = self.win.after(self.interval, self.refresh)
