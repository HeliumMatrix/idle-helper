#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""放置类顾问 v1.2 —— CivIdle(放置文明) / Industry Idle(放置工业) 离线顾问。

只读、本地、不联网、不碰游戏进程：数据来自内置配方表或游戏内导出的存档。
v1.2: 多目标规划、方案保存、中文名、建材库存、平衡表、单步建议、可打包为 exe。
"""
import collections
import datetime
import glob
import json
import math
import os
import re
import subprocess
import sys
import zlib

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # idle-helper 根目录
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# 兼容不含游戏数据的精简副本：这两个模块加载失败时跳过对应页签，而不是启动即崩溃
try:
    import cividle_advisor as CIV       # noqa: E402
except Exception:
    CIV = None
try:
    import industryidle_advisor as IND  # noqa: E402
except Exception:
    IND = None
import paths                        # noqa: E402
import advice                       # noqa: E402
import hud                          # noqa: E402
import i18n                         # noqa: E402
import kernel                       # noqa: E402
import placement                    # noqa: E402
import planner                      # noqa: E402
import sankey                       # noqa: E402

tr = i18n.tr
gt = i18n.gt

APP_TITLE = '配平计算器 v2.0 · 离线'  # 保留给旧引用；实际标题走 i18n
MONO = ('Consolas', 9)
UI_FONT = ('Microsoft YaHei UI', 9)

# ---- 主题（浅色 / 深色）----------------------------------------------------
LIGHT = {
    'bg': '#f0f0f0', 'fg': '#1a1a1a', 'panel': '#ffffff', 'text_bg': '#fbfbfb',
    'muted': '#777777', 'accent': '#4a6fa5', 'accent_fg': '#ffffff',
    'tab_idle': '#e8e8e8', 'tab_fg': '#333333', 'canvas_bg': '#ffffff',
    'head': '#1f4e8c', 'detail': '#777777', 'mat': '#b26a00', 'byp': '#7a4bb5',
    'tree_bg': '#ffffff', 'tree_fg': '#1a1a1a', 'warn': '#c0392b',
    'good': '#1e7b34', 'bad': '#c0392b',
    'hud_bg': '#f7f8fa', 'hud_bar': '#e8eaef', 'hud_fg': '#1a1a1a',
    'hud_muted': '#666666', 'hud_body': '#ffffff',
    'border': '#c8c8c8',
}
DARK = {
    'bg': '#2b2b2b', 'fg': '#e8e8e8', 'panel': '#333333', 'text_bg': '#1f1f1f',
    'muted': '#9a9a9a', 'accent': '#4a6fa5', 'accent_fg': '#ffffff',
    'tab_idle': '#3a3a3a', 'tab_fg': '#d0d0d0', 'canvas_bg': '#1f1f1f',
    'head': '#7fb1e0', 'detail': '#9a9a9a', 'mat': '#e0a458', 'byp': '#b48ee0',
    'tree_bg': '#2a2a2a', 'tree_fg': '#e8e8e8', 'warn': '#e06c5a',
    'good': '#4ade80', 'bad': '#f87171',
    'hud_bg': '#20242c', 'hud_bar': '#2f3540', 'hud_fg': '#e8e8e8',
    'hud_muted': '#8a93a3', 'hud_body': '#20242c',
    'border': '#3a3a3a',
}
_DARK = False


def set_dark(value):
    global _DARK
    _DARK = bool(value)


def is_dark():
    return _DARK


def C(key):
    return (DARK if _DARK else LIGHT).get(key, '#000000')
SEP = re.compile('[ \t\r\n()（）,，、]+')


# ---------------------------------------------------------------------------
# 中文名
# ---------------------------------------------------------------------------
_RESERVED_NAMES = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM%d' % i for i in range(1, 10)} | \
    {'LPT%d' % i for i in range(1, 10)}


def icon_file(pack_key, item_id):
    """icons/<pack>/<id>.png；Windows 保留设备名加下划线避免无法复制。"""
    stem = str(item_id or '')
    if stem.upper() in _RESERVED_NAMES:
        stem = '_' + stem
    return os.path.join(icons_root(), pack_key, stem + '.png')


def icons_root():
    """图标目录：源码运行时在仓库根，打包后在 exe 同级目录。"""
    if getattr(sys, 'frozen', False):
        return os.path.join(os.path.dirname(sys.executable), 'icons')
    return os.path.join(ROOT, 'icons')


def load_names():
    """names_zh.json 为主；CivIdle 官方简体语言包补全奇观等未收录条目。"""
    try:
        with open(paths.data_file('names_zh.json'), encoding='utf-8') as f:
            names = json.load(f)
    except (OSError, ValueError):
        names = {}
    try:
        with open(paths.data_file('cividle_zh_full.json'), encoding='utf-8') as f:
            full = json.load(f)
    except (OSError, ValueError):
        return names
    civ = names.setdefault('civ', {})
    for kind in ('buildings', 'resources'):
        table = civ.setdefault(kind, {})
        for k, v in full.items():
            table.setdefault(k, v)
    return names


NAMES = load_names()


def disp_width(text):
    """中文字符占两列的显示宽度。"""
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(ch) in ('W', 'F') else 1
               for ch in str(text))


def pad(text, width):
    """按显示宽度左对齐补空格（str.format 的宽度对中文不准）。"""
    text = str(text)
    return text + ' ' * max(0, width - disp_width(text))


def _alias_map(codes, zh):
    alias = {}
    for c in codes:
        alias[c] = c
        z = zh.get(c)
        if z:
            alias[z] = c
            alias['%s (%s)' % (z, c)] = c
    return alias


class GameSpec(object):
    def __init__(self, key, title, recipes, producers, names, has_construction, has_power,
                 title_en=None):
        self.key = key
        self.title = title
        self.title_en = title_en or title
        self.recipes = recipes
        self.producers = producers
        self.zh_build = names.get('buildings', {})
        self.zh_res = names.get('resources', {})
        self.has_construction = has_construction
        self.has_power = has_power
        self.res_alias = _alias_map(sorted(producers), self.zh_res)
        self.bld_alias = _alias_map(sorted(recipes), self.zh_build)

    def res_items(self):
        return sorted(('%s  %s' % (self.zh_res.get(c, ''), c)).strip() for c in self.producers)

    def res_label(self, code):
        z = self.zh_res.get(code)
        return '%s  %s' % (z, code) if z else code

    def bld_label(self, code):
        z = self.zh_build.get(code)
        return '%s  %s' % (z, code) if z else code

    def short_bld(self, code):
        return self.zh_build.get(code) or code

    def short_res(self, code):
        return self.zh_res.get(code) or code

    def resolve_res(self, text):
        t = (text or '').strip()
        if not t:
            return None
        if t in self.producers:
            return t
        if t in self.res_alias:
            return self.res_alias[t]
        for token in SEP.split(t):
            if token in self.producers:
                return token
            if token in self.res_alias:
                return self.res_alias[token]
        low = t.lower()
        for c in self.producers:
            if c.lower() == low:
                return c
        for k, v in self.res_alias.items():
            if k.lower() == low:
                return v
        return None

    def resolve_bld(self, text):
        t = (text or '').strip()
        if not t:
            return None
        if t in self.recipes:
            return t
        if t in self.bld_alias:
            return self.bld_alias[t]
        low = t.lower()
        for c in self.recipes:
            if c.lower() == low:
                return c
        for k, v in self.bld_alias.items():
            if k.lower() == low:
                return v
        return None


SPECS = {}
if CIV is not None:
    SPECS['civ'] = GameSpec('civ', '放置文明 CivIdle', CIV.RECIPES, CIV.PRODUCERS,
                            NAMES.get('civ', {}), True, False, title_en='CivIdle')
if IND is not None:
    SPECS['ind'] = GameSpec('ind', '放置工业 Industry Idle', IND.B, IND.PROD,
                            NAMES.get('ind', {}), False, True, title_en='Industry Idle')

# 策略 = 一组带权重的目标资源。权重是"每 +1 主目标时，次目标要加多少"。
# 只保留这两个游戏真实存在的方向：科技、经济（以及文化/信仰这类研究辅助资源）。
# 军事类在这两个游戏里只是可交易货物，不构成目标，别加。
STRATEGIES = {
    'civ': [
        ('自定义', []),
        ('科研优先', [('Science', 1.0), ('Culture', 0.35)]),
        ('经济优先', [('Coin', 1.0), ('Banknote', 0.6), ('Stock', 0.4)]),
        ('信仰文化', [('Faith', 1.0), ('Culture', 0.7)]),
        ('均衡发展', [('Science', 0.6), ('Coin', 0.6), ('Culture', 0.25)]),
    ],
    'ind': [
        ('自定义', []),
        ('科研优先', [('Sci', 1.0), ('Cul', 0.4)]),
    ],
}


def strategy_targets(spec, name, qty):
    """把策略展开成 {资源: 数量}，过滤该游戏没有产线的资源。"""
    for label, items in STRATEGIES.get(spec.key, []):
        if label == name:
            out = {}
            for res, weight in items:
                if res in spec.producers:
                    out[res] = max(1, int(round(qty * weight)))
            return out
    return {}


# 无脑模式：每个游戏只关心"科技"和"经济"两个方向
GOALS = {
    'civ': {'tech': 'Science', 'econ': 'Coin'},
    'ind': {'tech': 'Sci', 'econ': None},      # 放置工业的经济靠卖货，资源可市场购买
}

APPDATA = os.environ.get('APPDATA', '')
# CivIdle 把存档放在 CivIdleSaves（另有滚动备份 CivIdleLocal），
# cividle 是 Chromium 用户目录，真正的存档可能藏在 IndexedDB / Local Storage 里。
SAVE_DIRS = [os.path.join(APPDATA, 'CivIdleSaves'), os.path.join(APPDATA, 'CivIdleLocal')]
IND_DIR = os.path.join(APPDATA, 'IndustryIdle')      # 存档是根目录下的明文 JSON
CHROME_DIRS = [os.path.join(APPDATA, 'cividle')]      # 只在 IndexedDB/Local Storage 里找
AUTO_DIRS = SAVE_DIRS + [IND_DIR] + CHROME_DIRS


# ---------------------------------------------------------------------------
# 存档
# ---------------------------------------------------------------------------
def _find_zlib_hits(raw):
    """文件里是否藏着 zlib 压缩段（Chromium 的 .log/.ldb 会这样存）。"""
    zheads = (bytes([0x78, 0x9c]), bytes([0x78, 0x01]), bytes([0x78, 0xda]))
    pos = -1
    for head in zheads:
        i = raw.find(head)
        if i >= 0 and (pos < 0 or i < pos):
            pos = i
    if pos < 0:
        return False
    try:
        data = zlib.decompress(raw[pos:pos + 5 * 1024 * 1024])
    except zlib.error:
        return False
    return b'tiles' in data or b'buildings' in data


def looks_like_save(raw):
    """判断一段字节是否就是游戏存档：明文 JSON、raw-deflate、或 zlib。"""
    if b'"tiles"' in raw or b'"buildings"' in raw:
        return True
    for wbits in (-15, 15):
        try:
            data = zlib.decompress(raw, wbits) if wbits < 0 else zlib.decompress(raw)
        except zlib.error:
            continue
        if b'tiles' in data or b'buildings' in data:
            return True
    return False


def decode_save_bytes(raw):
    """把存档字节解成明文 JSON：明文 / raw deflate / zlib 三种都试。"""
    if raw[:1] == b'{':
        return raw
    for wbits in (-15, 15):
        try:
            data = zlib.decompress(raw, wbits) if wbits < 0 else zlib.decompress(raw)
        except zlib.error:
            continue
        if data[:1] == b'{':
            return data
    return None


def detect_game(path):
    """按内容判断存档属于哪个游戏，认不出来返回 None。"""
    try:
        with open(path, 'rb') as fh:
            raw = fh.read()
    except OSError:
        return None
    if not raw:
        return None
    data = decode_save_bytes(raw)
    if data:
        if b'"tiles"' in data:
            return 'civ'
        if b'"persisted"' in data and b'"buildings"' in data:
            return 'ind'
        return None
    if _find_zlib_hits(raw):
        return 'civ'
    return None


def scan_saves(game=None):
    r"""在游戏 AppData 里扫存档，按修改时间从新到旧返回。

    CivIdle: %APPDATA%\CivIdleSaves\<steamid>\CivIdle（raw deflate JSON），
             另有 CivIdleLocal 下的滚动备份 CivIdle_1..N。
    Industry Idle: %APPDATA%\IndustryIdle\IdlePinballBreakout（明文 JSON，只扫根目录）。
    Chromium 用户目录: 只在 IndexedDB / Local Storage / databases 里找，
             避免去翻几 MB 的 Cache。
    """
    candidates = []
    for base in SAVE_DIRS:
        if os.path.isdir(base):
            candidates.extend(glob.glob(os.path.join(base, '**', '*'), recursive=True))
    if os.path.isdir(IND_DIR):
        candidates.extend(glob.glob(os.path.join(IND_DIR, '*')))
    for base in CHROME_DIRS:
        for sub in ('IndexedDB', 'Local Storage', 'databases'):
            d = os.path.join(base, sub)
            if os.path.isdir(d):
                candidates.extend(glob.glob(os.path.join(d, '**', '*'), recursive=True))

    hits = []
    for f in candidates:
        try:
            if os.path.isdir(f) or os.path.getsize(f) > 16 * 1024 * 1024:
                continue
        except OSError:
            continue
        kind = detect_game(f)
        if kind and (game is None or kind == game):
            hits.append(f)
    hits.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return hits


def parse_cividle_save(path):
    tiles = load_civ_tiles(path)
    counts, levels = collections.Counter(), collections.Counter()
    for _k, t in tiles.items():
        b = (t or {}).get('building') if isinstance(t, dict) else None
        if not b:
            continue
        counts[b.get('type')] += 1
        # 游戏公式：产量 = 基础产量 × (等级 + 电气化 + 加成) × 容量
        lv = (b.get('level') or 0) + (b.get('electrification') or 0)
        levels[b.get('type')] += lv * (b.get('capacity') or 1)
    return counts, levels


def load_civ_save(path):
    with open(path, 'rb') as f:
        raw = f.read()
    try:
        js = zlib.decompress(raw, -15).decode('utf-8')
    except Exception:
        js = raw.decode('utf-8', 'replace')

    def revive(o):
        t = o.get('$type') if isinstance(o, dict) else None
        if t == 'Map':
            return dict(o['value'])
        if t == 'Set':
            return set(o['value'])
        return o

    return json.loads(js, object_hook=revive)


def load_civ_tiles(path):
    return load_civ_save(path).get('current', {}).get('tiles', {})


def parse_industryidle_save(path):
    """Industry Idle 存档：buildings 是 {"x,y": {type, level, ...}}。"""
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    buildings = data.get('buildings') or {}
    counts, levels = collections.Counter(), collections.Counter()
    items = buildings.items() if isinstance(buildings, dict) else enumerate(buildings)
    for _k, b in items:
        if not isinstance(b, dict):
            continue
        t = b.get('type')
        if not t:
            continue
        counts[t] += 1
        levels[t] += b.get('level') or 1
    return counts, levels


def parse_industryidle_prices(path):
    """读市场价：{资源: 单价}。"""
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    out = {}
    for k, v in (data.get('price') or {}).items():
        p = v.get('price') if isinstance(v, dict) else v
        try:
            out[k] = float(p)
        except (TypeError, ValueError):
            continue
    return out


def parse_pairs(text, resolver=None):
    """解析 'A:3,B:2' / 'A 3' / 多行文本 -> {代码: 数量}"""
    out = collections.Counter()
    body = (text or '').replace('，', ',')
    for line in body.splitlines():
        for part in line.split(','):
            part = part.strip()
            if not part:
                continue
            if ':' in part:
                k, v = part.rsplit(':', 1)
            elif '=' in part:
                k, v = part.split('=', 1)
            else:
                bits = part.split()
                if len(bits) < 2:
                    continue
                k, v = ' '.join(bits[:-1]), bits[-1]
            try:
                qty = float(v)
            except ValueError:
                continue
            if qty.is_integer():
                qty = int(qty)
            key = resolver(k.strip()) if resolver else k.strip()
            if key:
                out[key] += qty
    return out


def fmt_pairs(counter, resolve_label):
    return ', '.join('%s:%g' % (resolve_label(k), v) for k, v in sorted(counter.items()))


# ---------------------------------------------------------------------------
# 方案存取
# ---------------------------------------------------------------------------
class PresetStore(object):
    def __init__(self):
        self.path = os.path.join(paths.user_dir(), 'presets.json')
        self.data = {}
        self.load()

    def load(self):
        try:
            with open(self.path, encoding='utf-8') as f:
                self.data = json.load(f)
            if not isinstance(self.data, dict):
                self.data = {}
        except (OSError, ValueError):
            self.data = {}
        return self.data

    def save(self):
        try:
            with open(self.path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            return True
        except OSError as e:
            messagebox.showerror('保存方案', '写入失败：%s' % e)
            return False

    def names(self):
        return sorted(self.data)

    def put(self, name, payload):
        self.data[name] = payload
        return self.save()

    def drop(self, name):
        if name in self.data:
            del self.data[name]
            return self.save()
        return False


# ---------------------------------------------------------------------------
# 单个游戏的页签
# ---------------------------------------------------------------------------
class GameTab(ttk.Frame):
    def __init__(self, master, spec, app):
        super().__init__(master, padding=8)
        self.spec = spec
        self.app = app
        self.counts = collections.Counter()
        self.levels = collections.Counter()
        self.prices = {}
        self.save_path = tk.StringVar(value=gt('(未选择存档)'))
        self.target_var = tk.StringVar()
        self.qty_var = tk.StringVar(value='5')
        self.have_var = tk.StringVar()
        self.stock_var = tk.StringVar()
        self.expand_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value=gt('就绪'))
        self.targets = []
        self.last_result = None
        self._build_ui()

    # -- UI -------------------------------------------------------------
    def _build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill='x')
        ttk.Button(top, text=gt('选择存档'), command=self.pick, width=10).pack(side='left', padx=2)
        ttk.Button(top, text=gt('自动扫描'), command=self.scan, width=10).pack(side='left', padx=2)
        ttk.Button(top, text=gt('导入存档'), command=self.do_import, width=10).pack(side='left', padx=2)
        ttk.Button(top, text=gt('下一步做什么'), command=self.show_advice, width=14).pack(
            side='left', padx=(10, 2))
        ttk.Label(top, textvariable=self.save_path, foreground=C('muted')).pack(
            side='left', padx=8, fill='x', expand=True)

        body = ttk.Panedwindow(self, orient='horizontal')
        body.pack(fill='x', pady=(6, 4))

        left = ttk.Frame(body)
        right = ttk.Frame(body)
        body.add(left, weight=2)
        body.add(right, weight=3)

        ttk.Label(left, text=gt('建筑清单'), font=UI_FONT).pack(anchor='w')
        bf = ttk.Frame(left)
        bf.pack(fill='both', expand=True)
        self.build_tree = ttk.Treeview(bf, columns=('n', 'lv'), show='tree headings', height=10)
        self.build_tree.heading('#0', text=gt('建筑'))
        self.build_tree.heading('n', text=gt('数量'), anchor='e')
        self.build_tree.heading('lv', text=gt('合计等级'), anchor='e')
        self.build_tree.column('#0', width=190)
        self.build_tree.column('n', width=60, anchor='e')
        self.build_tree.column('lv', width=70, anchor='e')
        sb = ttk.Scrollbar(bf, orient='vertical', command=self.build_tree.yview)
        self.build_tree.configure(yscrollcommand=sb.set)
        self.build_tree.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')

        note = (gt('（每周期，未计倍率）') if self.spec.key == 'civ'
                else gt('（每周期 · 缺口通常靠市场购买）'))
        ttk.Label(right, text=gt('产消平衡') + note, font=UI_FONT).pack(anchor='w')
        balf = ttk.Frame(right)
        balf.pack(fill='both', expand=True)
        self.bal_tree = ttk.Treeview(balf, columns=('p', 'c', 'net'), show='tree headings',
                                     height=10)
        self.bal_tree.heading('#0', text=gt('资源'))
        self.bal_tree.heading('p', text=gt('产出'), anchor='e')
        self.bal_tree.heading('c', text=gt('消耗'), anchor='e')
        self.bal_tree.heading('net', text=gt('净额'), anchor='e')
        self.bal_tree.column('#0', width=190)
        for col in ('p', 'c', 'net'):
            self.bal_tree.column(col, width=70, anchor='e')
        self.bal_tree.tag_configure('bad', foreground=C('bad'))
        self.bal_tree.tag_configure('good', foreground=C('good'))
        sb2 = ttk.Scrollbar(balf, orient='vertical', command=self.bal_tree.yview)
        self.bal_tree.configure(yscrollcommand=sb2.set)
        self.bal_tree.pack(side='left', fill='both', expand=True)
        sb2.pack(side='right', fill='y')
        self.bal_tree.bind('<Double-1>', self._pick_from_balance)

        box = ttk.LabelFrame(self, text=gt('目标规划'))
        box.pack(fill='x', pady=(2, 4))
        box.columnconfigure(5, weight=1)

        ttk.Label(box, text=gt('目标资源')).grid(row=0, column=0, sticky='e', padx=(6, 2), pady=4)
        self.res_cmb = ttk.Combobox(box, textvariable=self.target_var, width=30,
                                    values=self.spec.res_items())
        self.res_cmb.grid(row=0, column=1, sticky='w')
        ttk.Label(box, text=gt('数量/周期')).grid(row=0, column=2, sticky='e', padx=(10, 2))
        ttk.Entry(box, textvariable=self.qty_var, width=8).grid(row=0, column=3)
        ttk.Button(box, text=gt('加入目标'), width=10, command=self.add_target).grid(
            row=0, column=4, padx=6)
        ttk.Label(box, text=gt('（双击右侧平衡表也可加入）'), foreground=C('muted')).grid(
            row=0, column=5, sticky='w')

        targets_frame = ttk.Frame(box)
        targets_frame.grid(row=1, column=0, columnspan=6, sticky='we', padx=4)
        self.tgt_list = tk.Listbox(targets_frame, height=3, activestyle='none',
                                   background=C('text_bg'), foreground=C('fg'),
                                   selectbackground=C('accent'),
                                   selectforeground=C('accent_fg'),
                                   highlightthickness=1,
                                   highlightbackground=C('border'))
        self.tgt_list.pack(side='left', fill='both', expand=True)
        btns = ttk.Frame(targets_frame)
        btns.pack(side='left', padx=4)
        ttk.Button(btns, text=gt('删除选中'), width=10,
                   command=self.remove_target).pack(fill='x', pady=1)
        ttk.Button(btns, text=gt('清空'), width=10, command=self.clear_targets).pack(fill='x', pady=1)

        io = ttk.Frame(box)
        io.grid(row=2, column=0, columnspan=6, sticky='we', padx=6, pady=4)
        io.columnconfigure(1, weight=1)
        io.columnconfigure(3, weight=1)
        ttk.Label(io, text=gt('现有建筑(按空闲计)')).grid(row=0, column=0, sticky='e')
        ttk.Entry(io, textvariable=self.have_var).grid(row=0, column=1, sticky='we', padx=(2, 10))
        ttk.Label(io, text=gt('现有建材')).grid(row=0, column=2, sticky='e')
        ttk.Entry(io, textvariable=self.stock_var).grid(row=0, column=3, sticky='we', padx=2)
        opts = ttk.Frame(box)
        opts.grid(row=3, column=0, columnspan=6, sticky='w', padx=6)
        ttk.Label(opts, text=gt('策略')).pack(side='left')
        self.strategy_var = tk.StringVar(value=gt('自定义'))
        self.strategy_cmb = ttk.Combobox(
            opts, textvariable=self.strategy_var, width=9, state='readonly',
            values=[gt(n) for n, _ in STRATEGIES.get(self.spec.key, [])])
        self.strategy_cmb.pack(side='left', padx=(2, 4))
        ttk.Button(opts, text=gt('按策略填目标'), command=self.apply_strategy).pack(
            side='left', padx=(0, 10))
        if self.spec.has_construction:
            ttk.Checkbutton(opts, text=gt('建材也纳入扩建链'),
                            variable=self.expand_var).pack(side='left')
        ttk.Button(opts, text=gt('生成扩建计划'), command=self.do_plan).pack(side='left', padx=6)
        ttk.Button(opts, text=gt('查看生产链'), command=self.do_tree).pack(side='left')
        ttk.Button(opts, text=gt('单步建议'), command=self.do_next).pack(side='left', padx=6)
        if self.spec.key == 'civ':
            ttk.Button(opts, text=gt('选址建议'), command=self.do_sites).pack(side='left')
            ttk.Button(opts, text=gt('地块体检'), command=self.do_review).pack(side='left', padx=(6, 0))
        ttk.Button(opts, text=gt('施工单'), command=self.open_hud).pack(side='left', padx=(6, 0))
        ttk.Label(opts, textvariable=self.status_var, foreground=C('muted')).pack(side='right')

        out = ttk.Frame(self)
        out.pack(fill='both', expand=True)
        self.result = tk.Text(out, height=10, wrap='word', font=MONO,
                              background=C('text_bg'), foreground=C('fg'),
                              insertbackground=C('fg'), relief='flat', padx=8, pady=6)
        self.result.insert('end', gt(
            '用法：\n'
            '  1) 导入存档（放置工业请手填「现有建筑」，如 SteelMill:2,IronMine:4）\n'
            '  2) 选目标资源 + 数量 →「加入目标」，可加多个\n'
            '  3) 点「生成扩建计划」看新增建筑与建材\n'))
        sbr = ttk.Scrollbar(out, orient='vertical', command=self.result.yview)
        self.result.configure(yscrollcommand=sbr.set)
        self.result.pack(side='left', fill='both', expand=True)
        sbr.pack(side='right', fill='y')

    # -- 目标列表 -------------------------------------------------------
    def add_target(self):
        code = self.spec.resolve_res(self.target_var.get())
        if not code:
            messagebox.showwarning(gt('目标资源'), gt('没有识别出这个资源，请从下拉列表里选。'))
            return
        try:
            qty = float(self.qty_var.get())
        except ValueError:
            messagebox.showwarning(gt('数量'), gt('数量需要是数字。'))
            return
        if qty <= 0:
            messagebox.showwarning(gt('数量'), gt('数量要大于 0。'))
            return
        for i, (c, q) in enumerate(self.targets):
            if c == code:
                self.targets[i] = (c, q + qty)
                break
        else:
            self.targets.append((code, qty))
        self.target_var.set(self.spec.res_label(code))
        self.refresh_targets()

    def remove_target(self):
        for i in reversed(list(self.tgt_list.curselection())):
            del self.targets[i]
        self.refresh_targets()

    def clear_targets(self):
        self.targets = []
        self.refresh_targets()

    def refresh_targets(self):
        self.tgt_list.delete(0, 'end')
        for c, q in self.targets:
            self.tgt_list.insert('end', gt('%s  +%g/周期') % (self.spec.res_label(c), q))

    def _pick_from_balance(self, _event):
        sel = self.bal_tree.selection()
        if not sel:
            return
        raw = self.bal_tree.item(sel[0], 'text')
        code = self.spec.resolve_res(raw)
        if code:
            self.target_var.set(self.spec.res_label(code))
            self.add_target()

    # -- 存档 -----------------------------------------------------------
    def pick(self):
        start = next((d for d in SAVE_DIRS if os.path.isdir(d)), None)
        p = filedialog.askopenfilename(
            title=gt('选择存档文件（游戏内导出的存档）'), initialdir=start,
            filetypes=[(gt('存档文件'), '*'), (gt('所有文件'), '*.*')])
        if p:
            self.save_path.set(p)

    def scan(self):
        hits = scan_saves(self.spec.key)
        if not hits:
            messagebox.showinfo(gt('自动扫描'),
                                gt('未在游戏 AppData 中找到存档。'
                                '请在游戏内使用「导出存档」功能后点「选择存档文件」。'))
            return
        names = [os.path.basename(h) for h in hits[:6]]
        if messagebox.askyesno(gt('自动扫描'), gt('找到 %d 个候选存档：\n%s\n\n用第一个导入？')
                               % (len(hits), '\n'.join(names))):
            self.save_path.set(hits[0])
            self.do_import()

    def do_import(self):
        p = self.save_path.get()
        if not p or p == gt('(未选择存档)'):
            messagebox.showwarning(gt('提示'), gt('请先选择存档文件。'))
            return
        try:
            if self.spec.key == 'civ':
                self.counts, self.levels = parse_cividle_save(p)
            else:
                self.counts, self.levels = parse_industryidle_save(p)
                self.prices = parse_industryidle_prices(p)
        except Exception as e:
            messagebox.showerror(gt('导入失败'), str(e))
            return
        self.refresh_builds()
        self.have_var.set(fmt_pairs(self.counts, lambda c: c))
        self.show_balance()
        self.show_advice()
        unknown = sorted(k for k in self.counts if k not in self.spec.recipes)
        msg = (gt('导入完成：%s（%d 种 / %d 座）')
               % (os.path.basename(p), len(self.counts), sum(self.counts.values())))
        if unknown:
            msg += gt('；%d 种未收录配方，未计入平衡（%s）') % (
                len(unknown), '、'.join(unknown[:3]) + ('…' if len(unknown) > 3 else ''))
        self.status(msg)

    def show_advice(self):
        src, _mode = self._counts_for_balance()
        if not src:
            messagebox.showinfo(gt('下一步'), gt('先导入存档，或手动填「现有建筑」。'))
            return
        steps = advice.next_steps(
            self.spec.recipes, self.spec.producers,
            self.counts, self.levels,
            GOALS.get(self.spec.key, {}),
            label_bld=self.spec.short_bld,
            label_res=self.spec.short_res,
            market=(self.spec.key == 'ind'),
            prices=self.prices if self.spec.key == 'ind' else None,
            translate=gt)
        L = [gt('=== 现在最该做的事 ==='), '']
        for i, s in enumerate(steps, 1):
            L.append('%d. %s' % (i, s['text']))
            L.append('')
        if not steps or all(s['kind'] == 'empty' for s in steps):
            L.append(gt('当前没有明显要补的东西，随便玩。'))
        L.append(gt('—— 按当前存档算的；想细调再用下面的「目标规划」，不需要就忽略。'))
        self.write(chr(10).join(L))
        self.status(gt('已按当前存档给出 %d 条建议') % len(steps))

    def auto_load(self):
        if self.counts:
            return
        hits = scan_saves(self.spec.key)
        if not hits:
            return
        self.save_path.set(hits[0])
        try:
            if self.spec.key == 'civ':
                self.counts, self.levels = parse_cividle_save(hits[0])
            else:
                self.counts, self.levels = parse_industryidle_save(hits[0])
                self.prices = parse_industryidle_prices(hits[0])
        except Exception:
            self.counts, self.levels = collections.Counter(), collections.Counter()
            return
        self.refresh_builds()
        self.have_var.set(fmt_pairs(self.counts, lambda c: c))
        self.show_balance()
        self.show_advice()

    def _icon(self, item_id, size=20):
        """GameTab 用的物品/建筑小图标（icons/<spec.key>/<id>.png）。"""
        if not item_id:
            return ''
        icon_dir = {'civ': 'cividle', 'ind': 'industryidle'}.get(
            self.spec.key, self.spec.key)
        path = icon_file(icon_dir, item_id)
        if not os.path.isfile(path):
            return ''
        if not hasattr(self, '_icon_cache'):
            self._icon_cache = {}
        img = self._icon_cache.get(path)
        if img is None:
            try:
                raw = tk.PhotoImage(file=path)
                factor = max(1, raw.width() // size)
                img = raw.subsample(factor, factor)
                self._icon_cache[path] = img
                self._icon_refs = getattr(self, '_icon_refs', [])
                self._icon_refs.append(img)
            except tk.TclError:
                return ''
        return img

    def refresh_builds(self):
        self.build_tree.delete(*self.build_tree.get_children())
        for name in sorted(self.counts, key=lambda k: (-self.counts[k], k)):
            self.build_tree.insert('', 'end', text=self.spec.bld_label(name),
                                   image=self._icon(name),
                                   values=('%d' % self.counts[name],
                                           '%d' % self.levels.get(name, 0)))

    # -- 平衡 -----------------------------------------------------------
    def _counts_for_balance(self):
        if self.spec.key == 'civ' and sum(self.levels.values()) > 0:
            return self.levels, gt('有效等级（等级+电气化，×容量）')
        return self.counts, gt('座数')

    def show_balance(self):
        src, mode = self._counts_for_balance()
        self.bal_tree.delete(*self.bal_tree.get_children())
        if not src:
            self.status(gt('还没有建筑数据'))
            return
        gaps = 0
        for res, p, c, net, bad in planner.balance_rows(self.spec.recipes, src):
            tag = 'bad' if bad else 'good'
            self.bal_tree.insert('', 'end', text=self.spec.res_label(res),
                                 image=self._icon(res),
                                 values=('%g' % p, '%g' % c, '%+g' % net), tags=(tag,))
            if bad:
                gaps += 1
        if gaps:
            self.status(gt('按%s估算 · 缺口 %d 项') % (mode, gaps))
        else:
            self.status(gt('按%s估算 · 没有缺口') % mode)

    def status(self, text):
        self.status_var.set(text)

    # -- 规划 -----------------------------------------------------------
    def _targets_map(self):
        t = collections.Counter()
        for c, q in self.targets:
            t[c] += q
        if not t and self.target_var.get().strip():
            code = self.spec.resolve_res(self.target_var.get())
            try:
                q = float(self.qty_var.get())
            except ValueError:
                q = 0
            if code and q > 0:
                t[code] = q
        return t

    def _build_plan(self, targets):
        have = parse_pairs(self.have_var.get(), self.spec.resolve_bld)
        stock = parse_pairs(self.stock_var.get(), self.spec.resolve_res)
        expand = bool(self.expand_var.get()) and self.spec.has_construction
        res = planner.plan_best(self.spec.recipes, self.spec.producers, targets,
                                have=have, stock=stock, expand_materials=expand)
        return res, have, stock

    def do_plan(self):
        targets = self._targets_map()
        if not targets:
            messagebox.showinfo(gt('目标规划'), gt('先选一个目标资源并填数量（点「加入目标」）。'))
            return
        res, have, stock = self._build_plan(targets)
        self.last_result = res
        text = self._render_plan(res, have, stock)
        missing = self._missing_deposits(res)
        if missing:
            text += (gt('\n注意：地图上还没有探明 %s 沉积，涉及 %d 座采矿建筑，'
                     '可能需要先探索或用「选址建议」确认。')
                     % ('、'.join(self.spec.res_label(m) for m in sorted(missing)),
                        sum(n for b, n in res.all_builds.items()
                            if set((self.spec.recipes.get(b) or {}).get('deposit') or {}) & missing)))
        self.write(text)
        self.status(gt('规划完成 · 新增 %d 座%s')
                    % (res.total_buildings, gt('，缺沉积') if missing else ''))

    def _missing_deposits(self, res):
        if self.spec.key != 'civ':
            return set()
        p = self.save_path.get()
        if not p or p == gt('(未选择存档)'):
            return set()
        try:
            tiles = placement.load_map(load_civ_tiles(p))
        except Exception:
            return set()
        have_dep = set()
        for info in tiles.values():
            have_dep |= info['deposit']
        need = set()
        for b in res.all_builds:
            need |= set((self.spec.recipes.get(b) or {}).get('deposit') or {})
        return need - have_dep

    def _render_plan(self, res, have, stock):
        L = []
        L.append(gt('=== 目标：%s ===') % ', '.join(
            gt('%s +%g/周期') % (self.spec.res_label(k), v) for k, v in sorted(res.targets.items())))
        L.append('')
        total = res.total_buildings
        if not total:
            L.append(gt('现有建筑已足够，无需新建。'))
        else:
            L.append(gt('新增建筑（%d 类 / %d 座）：') % (len(res.all_builds), total))
            for b, n in sorted(res.all_builds.items()):
                extra = gt('  （为产建材）') if b in res.extra_builds else ''
                p = self.spec.recipes.get(b, {}).get('power') or 0
                pw = ''
                if self.spec.has_power and p:
                    pw = (gt('   耗电 %.1f/座') % (-p)) if p < 0 else (gt('   发电 %g/座') % p)
                L.append('  ' + pad(self.spec.bld_label(b), 30) + '  +%-4d%s%s'
                         % (n, pw, extra))
        L.append('')
        if res.materials:
            tail = (gt('，共用掉 ') + fmt_pairs(res.stock_used, self.spec.res_label)
                    if res.stock_used else '')
            L.append(gt('建材需求（已扣库存%s）：') % tail)
            for k, v in sorted(res.materials.items()):
                L.append('  ' + pad(self.spec.res_label(k), 18) + '  %g' % v)
            L.append('')
        if self.spec.has_power:
            L.append(gt('新增净电力：%+.1f（负值为耗电）') % res.power)
            if res.power < 0:
                opts = planner.power_gap_options(self.spec.recipes, -res.power)
                if opts:
                    parts = [gt('%s ×%d（补足 %+g）')
                             % (self.spec.bld_label(b), n, pw) for b, n, pw in opts]
                    L.append(gt('补电参考（无燃料电厂优先）：') + '；'.join(parts))
            L.append('')
        if res.credited:
            L.append(gt('已按「现有建筑」抵扣：%s')
                     % '、'.join(gt('%s %d 座') % (self.spec.bld_label(b), n)
                                 for b, n in sorted(res.credited.items())))
            L.append(gt('注意：这假定被抵扣的建筑是空闲产能。'
                     '若它们正在为现有产线服务，请清空「现有建筑」再规划。'))
            L.append('')
        if res.unproducible:
            L.append(gt('无法通过扩建解决（无产线 / 需地块 / 需解锁）：'))
            for k, v in sorted(res.unproducible.items()):
                L.append('  ' + pad(self.spec.res_label(k), 18) + '  %g' % v)
            L.append('')
        if res.extra_builds:
            L.append(gt('建材产线：为造上面这些建材额外新增 %d 座（已计入清单）。')
                     % sum(res.extra_builds.values()))
            L.append('')
        if self.spec.key == 'civ':
            p = self.save_path.get()
            extra = []
            if p and p != gt('(未选择存档)'):
                try:
                    levels = CIV.levels_by_type(p) or {}
                except Exception:
                    levels = {}
                for b, n in sorted(res.all_builds.items(), key=lambda kv: -kv[1])[:3]:
                    if b in levels and levels[b]:
                        extra.extend(CIV.grow_lines(b, levels[b], int(n)))
            if extra:
                L.append(gt('新建 vs 升级（同一批产出，两条路）：'))
                L.extend(extra)
                L.append('')
        L.append(gt('注：未计伟人 / 奇观 / 科技倍率，实际速率请对照游戏内数据。'))
        return '\n'.join(L)

    def do_review(self):
        if self.spec.key != 'civ':
            messagebox.showinfo(gt('地块体检'), gt('目前只支持放置文明（地图来自存档）。'))
            return
        p = self.save_path.get()
        if not p or p == gt('(未选择存档)'):
            messagebox.showwarning(gt('地块体检'), gt('先导入或选择放置文明的存档。'))
            return
        try:
            tiles = placement.load_map(load_civ_tiles(p))
        except Exception as e:
            messagebox.showerror(gt('地块体检'), str(e))
            return
        lines = placement.review_lines(tiles, self.spec.recipes, self.spec.producers,
                                       label=self.spec.bld_label)
        self.write('\n'.join(lines))
        self.status(gt('地块体检完成'))

    def open_hud(self):
        if not self.last_result or not self.last_result.total_buildings:
            messagebox.showinfo(gt('施工单'), gt('先生成扩建计划，有计划才有清单。'))
            return
        p = self.save_path.get()
        if not p or p == gt('(未选择存档)'):
            messagebox.showwarning(gt('施工单'), gt('先导入存档：施工单要按存档算进度。'))
            return
        parser = parse_cividle_save if self.spec.key == 'civ' else parse_industryidle_save
        cols = self.app.hud_colors()
        self.hud_meta = {'save': p, 'plan': self.last_result,
                         'baseline': collections.Counter(self.counts),
                         'pos': (120, 120)}
        self.hud = hud.BuildHud(self.winfo_toplevel(), self.spec, p,
                                self.last_result, parser,
                                baseline=collections.Counter(self.counts),
                                colors=cols)
        self.status(gt('施工单已打开（置顶小窗，可拖动）'))

    def reopen_hud(self, meta):
        """主题/语言切换重建界面后，把之前的施工单窗口恢复出来。"""
        parser = parse_cividle_save if self.spec.key == 'civ' else parse_industryidle_save
        self.hud = hud.BuildHud(self.winfo_toplevel(), self.spec, meta.get('save'),
                                meta.get('plan'), parser,
                                baseline=collections.Counter(meta.get('baseline') or {}),
                                colors=self.app.hud_colors(),
                                pos=meta.get('pos'))
        self.hud_meta = dict(meta)

    def apply_strategy(self):
        name = self.strategy_var.get()
        # 英文模式下下拉里是译文，映射回 STRATEGIES 里的中文原键
        for raw, _items in STRATEGIES.get(self.spec.key, []):
            if gt(raw) == name:
                name = raw
                break
        try:
            qty = float(self.qty_var.get())
        except ValueError:
            qty = 5
        targets = strategy_targets(self.spec, name, qty)
        if not targets:
            messagebox.showinfo(gt('策略'), gt('这个游戏没有可用的该策略，或还没选策略。'))
            return
        self.targets = [(r, q) for r, q in targets.items()]
        self.refresh_targets()
        self.status(gt('策略「%s」：%s（基准 %g/周期）')
                    % (gt(name), '、'.join('%s+%g' % (self.spec.res_label(r), q)
                                      for r, q in targets.items()), qty))

    def do_sites(self):
        if self.spec.key != 'civ':
            messagebox.showinfo(gt('选址建议'), gt('目前只支持放置文明：地图数据来自存档。'))
            return
        p = self.save_path.get()
        if not p or p == gt('(未选择存档)'):
            messagebox.showwarning(gt('选址建议'), gt('先导入或选择放置文明的存档。'))
            return
        targets = self._targets_map()
        if not targets:
            messagebox.showinfo(gt('选址建议'), gt('先在「目标规划」里加目标（或按策略填目标）。'))
            return
        try:
            tiles = placement.load_map(load_civ_tiles(p))
        except Exception as e:
            messagebox.showerror(gt('选址失败'), str(e))
            return
        res, _have, _stock = self._build_plan(targets)
        self.last_result = res

        dep = placement.deposit_summary(tiles)
        free = sum(1 for i in tiles.values() if not i.get('built') and i.get('explored'))
        L = [gt('=== 选址建议（参考，地图 %d 格）===') % len(tiles),
             gt('已探索空地 %d 格 · 已探明沉积 %s')
             % (free, '、'.join('%s %d' % (self.spec.res_label(k), v)
                               for k, v in sorted(dep.items(), key=lambda kv: -kv[1])) or gt('无')),
             gt('图例：@ 已有建筑   # 空地+沉积   . 空地   空白=未探索   数字=建议位置'),
             '']
        all_suggestions = []
        used = set()
        for b, n in sorted(res.all_builds.items()):
            sites = placement.suggest_sites(tiles, self.spec.recipes, b, limit=3,
                                            exclude=used)
            used.update((s['x'], s['y']) for s in sites)
            L.append('— %s +%d —' % (self.spec.bld_label(b), n))
            if not sites:
                need = '/'.join(sorted((self.spec.recipes.get(b) or {}).get('deposit') or {}))
                if need:
                    L.append(gt('   已探索区域没有 %s 沉积，需要先探索新地块。') % need)
                else:
                    L.append(gt('   没有可用的已探索空地。'))
                L.append('')
                continue
            for i, site in enumerate(sites, 1):
                L.append('   %d. (%d, %d)  %s' % (i, site['x'], site['y'], site['reason']))
                all_suggestions.append(site)
            L.append('')
        waste = placement.wasted_deposit_tiles(tiles, self.spec.recipes)
        if waste:
            L.append(gt('— 占着沉积却没用到 —'))
            for w in waste:
                L.append(gt('   (%d, %d) %s 占着 %s，可考虑搬迁')
                         % (w['x'], w['y'], self.spec.bld_label(w['building']),
                            '/'.join(w['deposit'])))
            L.append('')
        if all_suggestions:
            L.append(gt('— 地图（数字对应上面的建议）—'))
            for line in placement.ascii_map(tiles, all_suggestions[:9]):
                L.append('   ' + line)
        self.write('\n'.join(L))
        self.status(gt('选址：%d 座建筑给出了 %d 个候选地块')
                    % (len(res.all_builds), len(all_suggestions)))

    def do_tree(self):
        code = self.spec.resolve_res(self.target_var.get())
        if not code:
            sel = self.tgt_list.curselection()
            if sel:
                code = self.targets[sel[0]][0]
        if not code:
            messagebox.showinfo(gt('生产链'), gt('先选一个目标资源。'))
            return
        adv = CIV if self.spec.key == 'civ' else IND
        lines = [gt('=== %s 的生产链 ===') % self.spec.res_label(code)]
        for line in adv.fmt_chain(adv.chain(code)):
            lines.append('  ' + line)
        self.write('\n'.join(lines))
        self.status(gt('生产链：%s') % code)

    def do_next(self):
        targets = self._targets_map()
        if not targets:
            code = self.spec.resolve_res(self.target_var.get())
            if not code:
                messagebox.showinfo(gt('单步建议'), gt('先选一个目标资源。'))
                return
            targets = collections.Counter({code: 1})
        rows = planner.next_actions(self.spec.recipes, self.spec.producers, targets, limit=8)
        L = [gt('=== 单步建议：每建 1 座对目标产出的边际贡献 ===')]
        if not rows:
            L.append(gt('没有可推荐的动作。'))
        for b, gain, cost, score in rows:
            p = self.spec.recipes.get(b, {}).get('power') or 0
            extra = ''
            if self.spec.has_power and p < 0:
                extra = gt('  耗电 %.1f') % (-p)
            elif self.spec.has_construction:
                extra = gt('  建材 %g') % cost
            L.append('  ' + pad(self.spec.bld_label(b), 30)
                     + gt('  目标 +%.2f/周期%s  效率 %.3f') % (gain, extra, score))
        L.append('')
        L.append(gt('注：效率 = 目标边际产出 / 成本，成本为建材总量或耗电；仅供参考。'))
        self.write('\n'.join(L))

    def write(self, text):
        self.result.delete('1.0', 'end')
        self.result.insert('end', text)

    # -- 方案 -----------------------------------------------------------
    def export_state(self):
        return {
            'save': self.save_path.get(),
            'targets': [[c, q] for c, q in self.targets],
            'have': self.have_var.get(),
            'stock': self.stock_var.get(),
            'expand': bool(self.expand_var.get()),
            'counts': dict(self.counts),
            'levels': dict(self.levels),
        }

    def import_state(self, st):
        self.save_path.set(st.get('save') or gt('(未选择存档)'))
        self.counts = collections.Counter(st.get('counts') or {})
        self.levels = collections.Counter(st.get('levels') or {})
        self.have_var.set(st.get('have', ''))
        self.stock_var.set(st.get('stock', ''))
        self.expand_var.set(bool(st.get('expand')))
        self.targets = [(c, q) for c, q in st.get('targets') or []]
        self.refresh_targets()
        self.refresh_builds()
        self.show_balance()

    # -- 报告 -----------------------------------------------------------
    def export_report(self, fp):
        text = self.result.get('1.0', 'end').strip()
        if fp.lower().endswith('.json'):
            data = {
                'time': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'game': self.spec.title,
                'save': self.save_path.get(),
                'buildings': {k: v for k, v in sorted(self.counts.items())},
                'levels': {k: v for k, v in sorted(self.levels.items())},
                'plan': self.last_result.as_dict() if self.last_result else None,
                'text': text,
            }
            with open(fp, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return
        fence = chr(96) * 3
        src, mode = self._counts_for_balance()
        with open(fp, 'w', encoding='utf-8') as f:
            f.write(gt('# 放置类顾问报告\n\n'))
            f.write(gt('- 时间：%s\n- 游戏：%s\n- 存档：%s\n\n')
                    % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                       self.spec.title, self.save_path.get()))
            f.write(gt('## 建筑清单\n\n| 建筑 | 数量 | 合计等级 |\n|---|---:|---:|\n'))
            for k, v in sorted(self.counts.items()):
                f.write('| %s | %d | %d |\n'
                        % (self.spec.bld_label(k), v, self.levels.get(k, 0)))
            f.write(gt('\n## 产消平衡\n\n| 资源 | 产出 | 消耗 | 净额 |\n|---|---:|---:|---:|\n'))
            if src:
                for res, p, c, net, _bad in planner.balance_rows(self.spec.recipes, src):
                    f.write('| %s | %g | %g | %+g |\n'
                            % (self.spec.res_label(res), p, c, net))
                f.write(gt('\n（按%s估算）\n') % mode)
            f.write(gt('\n## 规划结果\n\n'))
            f.write(fence + '\n' + text + '\n' + fence + '\n')


# ---------------------------------------------------------------------------
# 现有建筑表格编辑
# ---------------------------------------------------------------------------
class HaveDialog(tk.Toplevel):
    """用表格编辑「现有建筑」：建筑选择 + 数量，比一行文本好维护。"""

    def __init__(self, master, pack, entries, on_ok):
        super().__init__(master)
        self.pack_data = pack
        self.on_ok = on_ok
        self.entries = dict(entries or {})
        self.title(i18n.tr('have.title'))
        self.configure(bg=C('bg'))
        self.geometry('+%d+%d' % (master.winfo_rootx() + 120,
                                  master.winfo_rooty() + 100))
        self.transient(master.winfo_toplevel())

        bar = ttk.Frame(self)
        bar.pack(fill='x', padx=8, pady=6)
        self.unit_var = tk.StringVar()
        self.units = sorted(((u['id'], kernel.unit_label(pack, u['id']))
                             for u in pack['units']),
                            key=lambda x: (x[1] or ''))
        self.unit_cmb = ttk.Combobox(
            bar, textvariable=self.unit_var, width=34, state='readonly',
            values=['%s  %s' % (label, uid) for uid, label in self.units])
        self.unit_cmb.pack(side='left')
        self.count_var = tk.StringVar(value='1')
        ttk.Entry(bar, textvariable=self.count_var, width=6).pack(side='left', padx=4)
        ttk.Button(bar, text=i18n.tr('have.add'),
                   command=self._add).pack(side='left')

        body = ttk.Frame(self)
        body.pack(fill='both', expand=True, padx=8)
        self.tree = ttk.Treeview(body, columns=('n',), show='tree headings',
                                 height=10)
        self.tree.heading('#0', text=i18n.tr('have.unit'))
        self.tree.heading('n', text=i18n.tr('have.count'))
        self.tree.column('n', width=70, anchor='e')
        sb = ttk.Scrollbar(body, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')

        btns = ttk.Frame(self)
        btns.pack(fill='x', padx=8, pady=6)
        ttk.Button(btns, text=i18n.tr('have.del'),
                   command=self._remove).pack(side='left')
        ttk.Button(btns, text=i18n.tr('have.ok'),
                   command=self._ok).pack(side='right', padx=4)
        ttk.Button(btns, text=i18n.tr('have.cancel'),
                   command=self.destroy).pack(side='right')
        self._refresh()

    def _refresh(self):
        self.tree.delete(*self.tree.get_children())
        for uid, n in sorted(self.entries.items()):
            self.tree.insert('', 'end', iid=uid,
                             text=kernel.unit_label(self.pack_data, uid),
                             values=(n,))

    def _add(self):
        text = self.unit_var.get()
        if not text:
            return
        uid = text.split()[-1]
        try:
            n = int(self.count_var.get())
        except ValueError:
            n = 1
        if n <= 0:
            return
        self.entries[uid] = self.entries.get(uid, 0) + n
        self._refresh()

    def _remove(self):
        for iid in self.tree.selection():
            self.entries.pop(iid, None)
        self._refresh()

    def _ok(self):
        text = ','.join('%s:%d' % (uid, n) for uid, n in
                        sorted(self.entries.items()) if n > 0)
        self.on_ok(text)
        self.destroy()


# ---------------------------------------------------------------------------
# 配方书：带图标的物品选择器
# ---------------------------------------------------------------------------
class ItemBook(tk.Toplevel):
    """可搜索的物品列表：图标 + 名称 + id，双击或回车选中目标。"""

    def __init__(self, master, pack, icon_for, on_pick):
        super().__init__(master)
        self.pack_data = pack
        self.icon_for = icon_for
        self.on_pick = on_pick
        self.title(i18n.tr('book.title'))
        self.configure(bg=C('bg'))
        self.geometry('+%d+%d' % (master.winfo_rootx() + 80,
                                  master.winfo_rooty() + 60))
        self.transient(master.winfo_toplevel())

        top = ttk.Frame(self)
        top.pack(fill='x', padx=8, pady=6)
        ttk.Label(top, text=i18n.tr('book.search')).pack(side='left')
        self.q_var = tk.StringVar()
        ent = ttk.Entry(top, textvariable=self.q_var, width=30)
        ent.pack(side='left', padx=6)
        ent.bind('<KeyRelease>', lambda e: self._render())
        ttk.Label(top, text=i18n.tr('book.placeholder'),
                  foreground=C('muted')).pack(side='left', padx=4)
        self.count_var = tk.StringVar()
        ttk.Label(top, textvariable=self.count_var,
                  foreground=C('muted')).pack(side='right')

        body = ttk.Frame(self)
        body.pack(fill='both', expand=True, padx=8)
        self.tree = ttk.Treeview(body, columns=('name', 'id'),
                                 show='tree headings', height=18)
        self.tree.heading('#0', text='')
        self.tree.heading('name', text=i18n.tr('book.name'))
        self.tree.heading('id', text=i18n.tr('book.id'))
        self.tree.column('#0', width=34, anchor='center')
        self.tree.column('name', width=260)
        self.tree.column('id', width=220)
        sb = ttk.Scrollbar(body, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        self.tree.bind('<Double-1>', self._pick)
        self.tree.bind('<Return>', self._pick)
        self.tree.bind('<Escape>', lambda e: self.destroy())

        self.items = []
        for iid, meta in pack['items'].items():
            name = meta.get('zh') or meta.get('en') or iid
            name_en = meta.get('en') or ''
            self.items.append((iid, name, name_en))
        self.items.sort(key=lambda r: (r[1] or '', r[0]))
        self._render()
        ent.focus_set()

    def _render(self):
        q = (self.q_var.get() or '').strip().lower()
        self.tree.delete(*self.tree.get_children())
        shown = 0
        for iid, name, name_en in self.items:
            if q and q not in name.lower() and q not in iid.lower() \
                    and q not in (name_en or '').lower():
                continue
            try:
                img = self.icon_for(iid)
            except Exception:
                img = ''
            self.tree.insert('', 'end', iid=iid, image=img or '', text='',
                             values=(name, iid))
            shown += 1
            if shown >= 800:
                break
        self.count_var.set(i18n.tr('book.count') % shown)

    def _pick(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        self.on_pick(iid)
        self.destroy()


# ---------------------------------------------------------------------------
# 通用计算器（任意游戏包）
# ---------------------------------------------------------------------------
class PackTab(ttk.Frame):
    """加载一个 packs/<key>.json，不依赖任何具体游戏。"""

    def __init__(self, master, pack_key):
        super().__init__(master, padding=8)
        self.pack_data = None
        self.pack_key = pack_key
        self.target_var = tk.StringVar()
        self.qty_var = tk.StringVar(value='1')
        self.have_var = tk.StringVar()
        self._build_ui()
        self.load_pack(pack_key)

    def _build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill='x')
        self.info_var = tk.StringVar(value='')
        ttk.Label(top, textvariable=self.info_var, foreground=C('muted')).pack(side='left')

        mid = ttk.Frame(self)
        mid.pack(fill='x', pady=6)
        ttk.Label(mid, text=i18n.tr('pack.target')).pack(side='left')
        self.icon_label = tk.Label(mid, text='', width=3, anchor='center',
                                   bg=C('bg'), fg=C('fg'))
        self.icon_label.pack(side='left', padx=(4, 0))
        self.item_cmb = ttk.Combobox(mid, textvariable=self.target_var, width=36)
        self.item_cmb.pack(side='left', padx=4)
        self.item_cmb.bind('<<ComboboxSelected>>', lambda e: self._show_item_icon())
        self.item_cmb.bind('<KeyRelease>', self._filter_items)
        self.item_cmb.bind('<Control-Return>', lambda e: self.do_plan())
        ttk.Button(mid, text=i18n.tr('pack.book'),
                   command=self.open_item_book).pack(side='left', padx=(2, 0))
        ttk.Label(mid, text=i18n.tr('pack.qty')).pack(side='left')
        self.qty_entry = ttk.Entry(mid, textvariable=self.qty_var, width=8)
        self.qty_entry.pack(side='left', padx=4)
        self.qty_entry.bind('<Control-Return>', lambda e: self.do_plan())
        ttk.Label(mid, text=i18n.tr('pack.modifier')).pack(side='left')
        self.mod_var = tk.StringVar(value=i18n.tr('pack.modifier.none'))
        self.mod_cmb = ttk.Combobox(mid, textvariable=self.mod_var, width=26,
                                    state='readonly')
        self.mod_cmb.pack(side='left', padx=4)
        self.mod_cmb.bind('<<ComboboxSelected>>',
                          lambda e: self._update_mod_note())
        ttk.Button(mid, text=i18n.tr('pack.plan'),
                   command=self.do_plan).pack(side='left', padx=6)
        ttk.Button(mid, text=i18n.tr('pack.copy'),
                   command=self._copy_result).pack(side='left')
        ttk.Button(mid, text=i18n.tr('pack.clear'),
                   command=self._clear).pack(side='left', padx=(4, 0))

        self.mod_note_var = tk.StringVar(value='')
        ttk.Label(self, textvariable=self.mod_note_var, foreground=C('muted')).pack(
            anchor='w', padx=2)
        self.summary_var = tk.StringVar(value='')
        ttk.Label(self, textvariable=self.summary_var, foreground=C('head'),
                  font=UI_FONT).pack(anchor='w', padx=2, pady=(0, 2))

        io = ttk.Frame(self)
        io.pack(fill='x', pady=(0, 6))
        ttk.Label(io, text=i18n.tr('pack.have')).pack(side='left')
        ttk.Entry(io, textvariable=self.have_var).pack(side='left', fill='x', expand=True, padx=4)
        ttk.Button(io, text=i18n.tr('pack.have.edit'),
                   command=self._edit_have).pack(side='left')

        out_nb = ttk.Notebook(self)
        self.out_nb = out_nb
        out_nb.pack(fill='both', expand=True)
        text_frame = ttk.Frame(out_nb)
        tree_frame = ttk.Frame(out_nb)
        sankey_frame = ttk.Frame(out_nb)
        out_nb.add(text_frame, text=i18n.tr('pack.text'))
        out_nb.add(tree_frame, text=i18n.tr('pack.tree'))
        out_nb.add(sankey_frame, text=i18n.tr('pack.sankey.tab'))
        self.out = tk.Text(text_frame, wrap='word', font=MONO,
                           background=C('text_bg'), foreground=C('fg'),
                           insertbackground=C('fg'), relief='flat', padx=8, pady=6)
        sb = ttk.Scrollbar(text_frame, orient='vertical', command=self.out.yview)
        self.out.configure(yscrollcommand=sb.set)
        self.out.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        tree_bar = ttk.Frame(tree_frame)
        tree_bar.pack(fill='x')
        ttk.Button(tree_bar, text=i18n.tr('pack.expand'),
                   command=lambda: self._set_tree_open(True)).pack(side='right', padx=2)
        ttk.Button(tree_bar, text=i18n.tr('pack.collapse'),
                   command=lambda: self._set_tree_open(False)).pack(side='right')
        self.sort_var = tk.StringVar(value=i18n.tr('pack.sort.default'))
        sort_cmb = ttk.Combobox(
            tree_bar, textvariable=self.sort_var, width=10, state='readonly',
            values=[i18n.tr('pack.sort.default'), i18n.tr('pack.sort.name'),
                    i18n.tr('pack.sort.count')])
        sort_cmb.pack(side='right', padx=(0, 8))
        sort_cmb.bind('<<ComboboxSelected>>', lambda e: self._fill_tree())
        ttk.Label(tree_bar, text=i18n.tr('pack.sort')).pack(side='right')
        tree_body = ttk.Frame(tree_frame)
        tree_body.pack(fill='both', expand=True)
        self.tree = ttk.Treeview(tree_body, show='tree')
        self.tree.bind('<Button-3>', self._on_tree_menu)
        self.tree.bind('<<TreeviewSelect>>', self._on_tree_select)
        tsb = ttk.Scrollbar(tree_body, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=tsb.set)
        self.tree.pack(side='left', fill='both', expand=True)
        tsb.pack(side='right', fill='y')
        self.out.tag_configure('head', foreground=C('head'),
                               font=(UI_FONT[0], UI_FONT[1] + 2, 'bold'))
        self.out.tag_configure('detail', foreground=C('detail'))
        self.out.tag_configure('mat', foreground=C('mat'))
        self.out.tag_configure('byp', foreground=C('byp'))
        self.out.tag_configure('warn', foreground=C('warn'))
        self.out.bind('<Button-1>', self._on_text_click)
        self.out.bind('<Button-3>', self._on_text_menu)
        sk_bar = ttk.Frame(sankey_frame)
        sk_bar.pack(fill='x')
        ttk.Label(sk_bar, text=i18n.tr('pack.sankey.help'),
                  foreground=C('muted')).pack(side='left', padx=6)
        ttk.Button(sk_bar, text=i18n.tr('pack.export.svg'),
                   command=self.do_sankey).pack(side='right', padx=4, pady=2)
        ttk.Button(sk_bar, text=i18n.tr('pack.export.png'),
                   command=self.do_sankey_png).pack(side='right', pady=2)
        self.png_scale_var = tk.StringVar(value='2x')
        png_cmb = ttk.Combobox(sk_bar, textvariable=self.png_scale_var, width=4,
                               state='readonly', values=['1x', '2x', '4x'])
        png_cmb.pack(side='right', padx=4)
        sk_wrap = ttk.Frame(sankey_frame)
        sk_wrap.pack(fill='both', expand=True)
        self.sankey_canvas = tk.Canvas(sk_wrap, background=C('canvas_bg'),
                                       highlightthickness=0)
        sk_xsb = ttk.Scrollbar(sk_wrap, orient='horizontal',
                               command=self.sankey_canvas.xview)
        sk_ysb = ttk.Scrollbar(sk_wrap, orient='vertical',
                               command=self.sankey_canvas.yview)
        self.sankey_canvas.configure(xscrollcommand=sk_xsb.set,
                                     yscrollcommand=sk_ysb.set)
        sk_ysb.pack(side='right', fill='y')
        sk_xsb.pack(side='bottom', fill='x')
        self.sankey_canvas.pack(side='left', fill='both', expand=True)
        self.sankey_canvas.bind('<Configure>', lambda e: self._redraw_sankey())
        self.sankey_canvas.bind('<Button-1>', self._on_sankey_click)
        self.sankey_canvas.bind('<Motion>', self._on_sankey_motion)
        self.sankey_canvas.bind('<Leave>', lambda e: self._hide_tip())
        self.sankey_canvas.bind('<MouseWheel>', self._sankey_wheel)
        self.sankey_canvas.bind('<ButtonPress-2>',
                                lambda e: self.sankey_canvas.scan_mark(e.x, e.y))
        self.sankey_canvas.bind('<B2-Motion>',
                                lambda e: self.sankey_canvas.scan_dragto(e.x, e.y, gain=1))
        self.last_res = None
        self.sankey_pos = {}
        self._sankey_highlight = None
        self._tip_win = None
        self._tip_item = None
        self._clear()

    def _resolve_text_item(self, text):
        for token in re.split(r'[^\w\u4e00-\u9fff\-]+', text):
            token = token.strip('-_')
            if not token or len(token) < 2:
                continue
            iid = kernel.resolve_item(self.pack_data, token)
            if iid:
                return iid
        return None

    def _set_target_from_text(self, text):
        iid = self._resolve_text_item(text)
        if not iid:
            return False
        self.target_var.set('%s  %s' % (kernel.item_name(self.pack_data, iid), iid))
        self._show_item_icon()
        return True

    def _copy_text(self, text):
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
        except tk.TclError:
            pass

    def _add_have_from_text(self, text, silent=False):
        res = self.last_res
        pack = self.pack_data
        if not res or not pack:
            return False
        for uid in res.all_builds:
            label = kernel.unit_label(pack, uid)
            if label and label in text:
                m = re.search(r'×\s*(\d+)', text)
                n = int(m.group(1)) if m else 1
                cur = {k: int(v) for k, v in
                       kernel.parse_pairs(self.have_var.get()).items()}
                cur[uid] = cur.get(uid, 0) + n
                piece = '%s:%d' % (uid, cur[uid])
                self.have_var.set(','.join('%s:%d' % kv for kv in sorted(cur.items())))
                if not silent:
                    self.summary_var.set(i18n.tr('ctx.have.done') % piece)
                return True
        if not silent:
            self.summary_var.set(i18n.tr('ctx.no_item'))
        return False

    def _add_have_from_tree_selection(self):
        rows = list(self.tree.selection())
        if not rows:
            return
        added = []
        for row in rows:
            text = self.tree.item(row, 'text')
            before = (self.have_var.get() or '').strip()
            self._add_have_from_text(text, silent=True)
            after = (self.have_var.get() or '').strip()
            if after != before and after:
                added.append(after.split(',')[-1])
        if added:
            self.summary_var.set(i18n.tr('ctx.have.done') % ', '.join(added))
        else:
            self.summary_var.set(i18n.tr('ctx.no_item'))

    def _on_text_menu(self, event):
        if not self.pack_data:
            return
        try:
            line = self.out.index('@%d,%d' % (event.x, event.y)).split('.')[0]
        except tk.TclError:
            return
        text = self.out.get(line + '.0', line + '.end')
        menu = tk.Menu(self, tearoff=0, background=C('bg'), foreground=C('fg'),
                       activebackground=C('accent'),
                       activeforeground=C('accent_fg'))
        menu.add_command(label=i18n.tr('ctx.copy'),
                         command=lambda: self._copy_text(text))
        menu.add_command(label=i18n.tr('ctx.target'),
                         command=lambda: self._set_target_from_text(text)
                         or self.summary_var.set(i18n.tr('ctx.no_item')))
        menu.add_command(label=i18n.tr('ctx.have'),
                         command=lambda: self._add_have_from_text(text))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _on_tree_menu(self, event):
        row = self.tree.identify_row(event.y)
        if not row or not self.pack_data:
            return
        info = getattr(self, '_tree_map', {}).get(row)
        item, label = info if info else (None, self.tree.item(row, 'text'))
        menu = tk.Menu(self, tearoff=0, background=C('bg'), foreground=C('fg'),
                       activebackground=C('accent'),
                       activeforeground=C('accent_fg'))
        if item:
            menu.add_command(label=i18n.tr('ctx.target'),
                             command=lambda: self._set_target_from_text(item))
        menu.add_command(label=i18n.tr('ctx.copy'),
                         command=lambda: self._copy_text(label))
        menu.add_command(label=i18n.tr('ctx.have'),
                         command=self._add_have_from_tree_selection)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _on_text_click(self, event):
        """点击结果行里的资源名，直接把它设为目标物品。"""
        if not self.pack_data:
            return
        try:
            line = self.out.index('@%d,%d' % (event.x, event.y)).split('.')[0]
        except tk.TclError:
            return
        text = self.out.get(line + '.0', line + '.end')
        self._set_target_from_text(text)

    def status(self, text):
        """与 GameTab.status 对齐：把短消息显示在摘要行。"""
        self.summary_var.set(text)

    # -- 方案 / 报告 -----------------------------------------------------
    def export_state(self):
        return {'target': self.target_var.get(), 'qty': self.qty_var.get(),
                'have': self.have_var.get(), 'modifier': self.mod_var.get(),
                'sort': self.sort_var.get() if hasattr(self, 'sort_var') else '',
                'tab': self.out_nb.index('current') if hasattr(self, 'out_nb') else 0}

    def import_state(self, st):
        if st.get('target'):
            self.target_var.set(st['target'])
            self._show_item_icon()
        self.qty_var.set(st.get('qty') or '1')
        self.have_var.set(st.get('have') or '')
        mod = st.get('modifier')
        if mod and hasattr(self, 'mod_cmb'):
            vals = list(self.mod_cmb['values'])
            if mod in vals:
                self.mod_var.set(mod)
        if st.get('sort') and hasattr(self, 'sort_var'):
            self.sort_var.set(st['sort'])
            self._fill_tree()
        try:
            self.out_nb.select(int(st.get('tab') or 0))
        except tk.TclError:
            pass
        if self.target_var.get() and self.pack_data:
            self.do_plan()

    def export_report(self, fp):
        pack = self.pack_data or {}
        title = (pack.get('title_en') if i18n.get_lang() == 'en' else pack.get('title'))             or pack.get('key', '')
        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        text = self.out.get('1.0', 'end').strip()
        target = self.target_var.get()
        if fp.lower().endswith('.json'):
            data = {'time': now, 'game': title, 'target': target,
                    'qty': self.qty_var.get(), 'have': self.have_var.get(),
                    'plan': self.last_res.as_dict() if self.last_res else None,
                    'text': text}
            with open(fp, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return
        lines = ['# ' + i18n.tr('pack.report.title', title), '',
                 '- ' + i18n.tr('pack.report.time', now),
                 '- ' + i18n.tr('pack.report.target', target, self.qty_var.get())]
        if self.have_var.get().strip():
            lines.append('- ' + i18n.tr('pack.report.have', self.have_var.get()))
        lines += ['', i18n.tr('pack.report.plan'), '', text, '']
        with open(fp, 'w', encoding='utf-8') as f:
            f.write(chr(10).join(lines))

    def _copy_result(self):
        text = self.out.get('1.0', 'end').strip()
        if not text:
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.summary_var.set(i18n.tr('pack.copied'))
        except tk.TclError:
            pass

    def _set_tree_open(self, opened):
        def walk(item):
            for ch in self.tree.get_children(item):
                self.tree.item(ch, open=opened)
                walk(ch)
        walk('')

    def _filter_items(self, event=None):
        if not getattr(self, 'item_values', None):
            return
        if event is not None and event.keysym in ('Return', 'Up', 'Down',
                                                  'Left', 'Right', 'Escape'):
            return
        text = (self.target_var.get() or '').strip().lower()
        if not text:
            self.item_cmb.configure(values=self.item_values)
            return
        matched = [v for v in self.item_values if text in v.lower()]
        self.item_cmb.configure(values=matched or self.item_values)

    def _edit_have(self):
        entries = {k: int(v) for k, v in
                   kernel.parse_pairs(self.have_var.get()).items()}
        HaveDialog(self, self.pack_data, entries,
                   lambda text: self.have_var.set(text))

    def do_sankey_png(self):
        pack = self.pack_data
        if not pack:
            return
        text = self.target_var.get()
        iid = kernel.resolve_item(pack, text.split()[-1] if text else '')
        if not iid:
            messagebox.showwarning(i18n.tr('pack.sankey.err'),
                                   i18n.tr('pack.sankey.warn'))
            return
        try:
            qty = float(self.qty_var.get())
        except ValueError:
            qty = 1
        _r, _p, res = kernel.plan(pack, {iid: qty}, modifier=self._modifier_key())
        desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
        if not os.path.isdir(desktop):
            desktop = os.path.expanduser('~')
        out = os.path.join(desktop, '%s_%s_sankey.png'
                           % (pack['key'], kernel.item_name(pack, iid).replace(' ', '_')))
        try:
            scale = int((self.png_scale_var.get() or '2x').rstrip('x'))
            sankey.save_png(pack, res, out, scale=max(1, min(4, scale)))
        except Exception as e:
            messagebox.showerror(i18n.tr('pack.sankey.err'), str(e))
            return
        self.summary_var.set(i18n.tr('pack.sankey.png_saved', path=out))
        try:
            os.startfile(out)
        except OSError:
            pass

    @staticmethod
    def _node_count(node):
        import re as _re
        m = _re.search(r'×\s*(\d+)', node.get('label') or '')
        return int(m.group(1)) if m else 0

    def _fill_tree(self):
        """重建层级树（支持按名称/座数排序）。"""
        res = self.last_res
        pack = self.pack_data
        if not res or not pack:
            return
        self.tree.delete(*self.tree.get_children())
        self._tree_map = {}
        mode = getattr(self, 'sort_var', None)
        mode = mode.get() if mode is not None else ''

        def ordered(nodes):
            if mode == i18n.tr('pack.sort.name'):
                return sorted(nodes, key=lambda n: n.get('label') or '')
            if mode == i18n.tr('pack.sort.count'):
                return sorted(nodes, key=lambda n: -self._node_count(n))
            return list(nodes)

        def add(node, parent='', level=0):
            iid = self.tree.insert(parent, 'end', text=node['label'],
                                   open=(level < 1),
                                   image=self._icon_for(node.get('item')))
            self._tree_map[iid] = (node.get('item'), node['label'])
            for ch in ordered(node.get('children') or []):
                add(ch, iid, level + 1)

        for node in ordered(kernel.plan_tree(pack, res)):
            add(node)
        self._redraw_sankey()

    def _hide_tip(self):
        win = getattr(self, '_tip_win', None)
        if win is not None:
            try:
                win.destroy()
            except tk.TclError:
                pass
        self._tip_win = None
        self._tip_item = None

    def _on_sankey_motion(self, event):
        if not getattr(self, 'sankey_pos', None) or not self.pack_data:
            self._hide_tip()
            return
        x = self.sankey_canvas.canvasx(event.x)
        y = self.sankey_canvas.canvasy(event.y)
        hit = None
        for res, (rx, ry, rw, rh) in self.sankey_pos.items():
            if rx - 4 <= x <= rx + rw + 4 and ry - 4 <= y <= ry + rh + 4:
                hit = res
                break
        if hit is None:
            self._hide_tip()
            return
        if hit == getattr(self, '_tip_item', None) and self._tip_win is not None:
            return
        self._tip_item = hit
        self._show_tip(hit, event)

    def _show_tip(self, res, event):
        pack = self.pack_data
        recipes = getattr(self, '_recipes', None) or kernel.build_tables(pack)[0]
        producers = getattr(self, '_producers', None) or kernel.build_tables(pack)[1]
        res_obj = self.last_res
        lines = [kernel.item_name(pack, res)]
        out_lines = []
        for uid in producers.get(res, []):
            n = (res_obj.all_builds or {}).get(uid, 0) if res_obj else 0
            if n:
                out_lines.append('%s ×%d' % (kernel.unit_label(pack, uid), n))
        n_target = (res_obj.targets or {}).get(res, 0) if res_obj else 0
        if n_target:
            out_lines.insert(0, '目标 +%g' % n_target)
        lines.append(i18n.tr('tip.produce') + ('；'.join(out_lines) or i18n.tr('tip.none')))
        cons = []
        if res_obj:
            for uid, n in res_obj.all_builds.items():
                if res in (recipes.get(uid, {}).get('input') or {}):
                    cons.append('%s ×%d' % (kernel.unit_label(pack, uid), n))
        lines.append(i18n.tr('tip.consume') + ('；'.join(cons) or i18n.tr('tip.none')))
        self._hide_tip()
        self._tip_item = res
        win = tk.Toplevel(self)
        win.overrideredirect(True)
        win.attributes('-topmost', True)
        win.configure(bg=C('panel'))
        for i, text in enumerate(lines):
            tk.Label(win, text=text, bg=C('panel'), fg=C('fg'),
                     font=(UI_FONT[0], 9, 'bold' if i == 0 else 'normal'),
                     justify='left', anchor='w').pack(fill='x', padx=8,
                                                      pady=(4 if i == 0 else 0, 0))
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        tx = min(event.x_root + 14, sw - 360)
        ty = min(event.y_root + 12, sh - 140)
        win.geometry('+%d+%d' % (max(0, tx), max(0, ty)))
        self._tip_win = win

    def _on_tree_select(self, event=None):
        sel = self.tree.selection()
        info = getattr(self, '_tree_map', {}).get(sel[0]) if sel else None
        self._sankey_highlight = info[0] if info else None
        self._redraw_sankey()

    def _modifier_key(self):
        return (getattr(self, 'mod_map', None) or {}).get(self.mod_var.get())

    def _update_mod_note(self):
        """增益下拉旁边显示该增益的假设说明（如未计耗电/喷涂成本）。"""
        key = self._modifier_key()
        note = ''
        if key:
            for m in (self.pack_data or {}).get('modifiers') or []:
                if m.get('key') == key:
                    note = (m.get('note_en') if i18n.get_lang() == 'en'
                            else m.get('note_zh')) or ''
                    break
        if not note:
            self.mod_note_var.set('')
        else:
            self.mod_note_var.set(i18n.tr('pack.modifier.note', note=note))

    def _clear(self):
        self.summary_var.set('')
        self.out.delete('1.0', 'end')
        self.tree.delete(*self.tree.get_children())
        if getattr(self, 'sankey_canvas', None) is not None:
            self.sankey_canvas.delete('all')
        self.last_res = None
        if self.pack_data:
            notes = self.pack_data.get('notes') or []
            if notes:
                self.out.insert('end', i18n.tr('pack.notes')
                                + '；'.join(notes) + chr(10) + chr(10))
        self.out.insert('end', i18n.tr('pack.hint') + chr(10))

    def _sankey_wheel(self, event):
        c = self.sankey_canvas
        if event.state & 0x0004:      # Ctrl：以指针为中心缩放
            f = 1.15 if event.delta > 0 else 1 / 1.15
            x, y = c.canvasx(event.x), c.canvasy(event.y)
            c.scale('all', x, y, f, f)
            c.configure(scrollregion=c.bbox('all'))
        elif event.state & 0x0001:    # Shift：横向滚动
            c.xview_scroll(-1 if event.delta > 0 else 1, 'units')
        else:                          # 纵向滚动
            c.yview_scroll(-1 if event.delta > 0 else 1, 'units')

    def _redraw_sankey(self):
        self.sankey_pos = {}
        if not self.last_res or not self.pack_data:
            return
        try:
            self.sankey_pos = sankey.draw_canvas(
                self.sankey_canvas, self.pack_data, self.last_res,
                highlight=getattr(self, '_sankey_highlight', None),
                fg=C('fg')) or {}
        except Exception:
            self.sankey_pos = {}

    def _on_sankey_click(self, event):
        """点击桑基图节点：把目标物品切到该资源。"""
        if not self.sankey_pos or not self.pack_data:
            return
        x = self.sankey_canvas.canvasx(event.x)
        y = self.sankey_canvas.canvasy(event.y)
        for res, (rx, ry, rw, rh) in self.sankey_pos.items():
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                self.target_var.set('%s  %s' % (kernel.item_name(self.pack_data, res), res))
                self._show_item_icon()
                for row, (item, _label) in getattr(self, '_tree_map', {}).items():
                    if item == res:
                        self.tree.selection_set(row)
                        self.tree.see(row)
                        break
                return

    def load_pack(self, key):
        try:
            self.pack_data = kernel.load_pack(key)
        except Exception as e:
            messagebox.showerror(i18n.tr('pack.err.title'), str(e))
            return
        pack = self.pack_data
        items = sorted({r for u in pack['units'] for r in u['output']})
        values = ['%s  %s' % (kernel.item_name(pack, i), i) for i in items]
        self.item_values = values
        self.item_cmb.configure(values=values)
        if values:
            self.item_cmb.set(values[0])
        self.mod_map = {}
        mods = pack.get('modifiers') or []
        labels = [i18n.tr('pack.modifier.none')]
        self.mod_map[labels[0]] = None
        for m in mods:
            label = m.get('label_en') if i18n.get_lang() == 'en' else m.get('label_zh')
            label = label or m.get('key')
            labels.append(label)
            self.mod_map[label] = m.get('key')
        self.mod_cmb.configure(values=labels)
        self.mod_var.set(labels[0])
        self._update_mod_note()
        try:
            self._recipes, self._producers = kernel.build_tables(pack)
        except Exception:
            self._recipes, self._producers = {}, {}
        self._show_item_icon()
        self.info_var.set(i18n.tr('pack.info', title=pack.get('title', key),
                                  items=len(pack['items']), units=len(pack['units'])))
        self._clear()

    def open_item_book(self):
        """配方书：带图标的可搜索物品列表。"""
        if not self.pack_data:
            return
        ItemBook(self, self.pack_data, self._icon_for, self._pick_from_book)

    def _pick_from_book(self, iid):
        self.target_var.set('%s  %s'
                            % (kernel.item_name(self.pack_data, iid), iid))
        self._show_item_icon()

    def _show_item_icon(self):
        """选中物品时在左边显示图标（有 icons/<包>/<id>.png 才有）。"""
        pack = self.pack_data
        if not pack:
            return
        text = self.target_var.get() or ''
        iid = kernel.resolve_item(pack, text.split()[-1] if text else '')
        path = icon_file(self.pack_key, iid or '')
        if iid and os.path.isfile(path):
            try:
                img = tk.PhotoImage(file=path)
                factor = max(1, img.width() // 24)
                self._preview = img.subsample(factor)
                self.icon_label.configure(image=self._preview, text='')
                return
            except tk.TclError:
                pass
        self.icon_label.configure(image='', text='')

    def _icon_for(self, item_id):
        """有 icons/<pack>/<item>.png 就加载，没有返回空字符串。"""
        if not item_id:
            return ''
        path = icon_file(self.pack_key, item_id)
        if not os.path.isfile(path):
            return ''
        if not hasattr(self, '_icons'):
            self._icons = {}
        img = self._icons.get(path)
        if img is None:
            try:
                raw = tk.PhotoImage(file=path)
                factor = max(1, raw.width() // 20)
                img = raw.subsample(factor, factor)
                # 同时保留原图引用，避免被垃圾回收
                self._icons[path] = img
                self._icons[path + '#raw'] = raw
            except tk.TclError:
                return ''
        return img

    def do_sankey(self):
        import sankey
        pack = self.pack_data
        if not pack:
            return
        text = self.target_var.get()
        iid = kernel.resolve_item(pack, text.split()[-1] if text else '')
        if not iid:
            messagebox.showwarning(i18n.tr('pack.sankey.err'), i18n.tr('pack.sankey.warn'))
            return
        try:
            qty = float(self.qty_var.get())
        except ValueError:
            qty = 1
        _r, _p, res = kernel.plan(pack, {iid: qty}, modifier=self._modifier_key())
        desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
        if not os.path.isdir(desktop):
            desktop = os.path.expanduser('~')
        out = os.path.join(desktop, '%s_%s_sankey.svg'
                           % (pack['key'], kernel.item_name(pack, iid).replace(' ', '_')))
        try:
            sankey.save(pack, res, out)
        except OSError as e:
            messagebox.showerror(i18n.tr('pack.sankey.err'), str(e))
            return
        self.summary_var.set(i18n.tr('pack.sankey.saved', path=out))
        try:
            os.startfile(out)
        except OSError:
            pass

    def do_plan(self):
        pack = self.pack_data
        if not pack:
            return
        text = self.target_var.get()
        iid = kernel.resolve_item(pack, text.split()[-1] if text else '')
        if not iid:
            messagebox.showwarning(i18n.tr('pack.err.item'), i18n.tr('pack.item.warn'))
            return
        try:
            qty = float(self.qty_var.get())
        except ValueError:
            messagebox.showwarning(i18n.tr('pack.err.qty'), i18n.tr('pack.qty.warn'))
            return
        have = kernel.parse_pairs(self.have_var.get())
        try:
            _recipes, _producers, res = kernel.plan(pack, {iid: qty}, have=have,
                                                    modifier=self._modifier_key())
        except Exception as e:
            messagebox.showerror(i18n.tr('pack.fail'), str(e))
            return
        self.last_res = res
        self.out.delete('1.0', 'end')
        for line in kernel.format_plan(pack, res):
            s = line.strip()
            tag = ''
            if s.startswith('==='):
                tag = 'head'
            elif s.startswith('建材'):
                tag = 'mat'
            elif s.startswith('副产物'):
                tag = 'byp'
            elif s.startswith('每座'):
                tag = 'detail'
            self.out.insert('end', line + chr(10), tag)
        self._fill_tree()
        self.summary_var.set(i18n.tr(
            'pack.summary',
            builds=res.total_buildings,
            mats=len(res.materials),
            power=('%+.1f' % res.power)))
        self._redraw_sankey()



class TabBar(ttk.Frame):
    """可横向滚动的游戏选项卡；支持左右移动排序。"""

    def __init__(self, master, on_select, on_reorder=None):
        super().__init__(master)
        self.on_select = on_select
        self.on_reorder = on_reorder
        self.keys = []
        self.labels = {}
        self.current = None

        self.canvas = tk.Canvas(self, height=40, highlightthickness=0, background=C('bg'))
        self.inner = tk.Frame(self.canvas, background=C('bg'))
        self.canvas.create_window((0, 0), window=self.inner, anchor='nw')
        self.canvas.pack(side='left', fill='x', expand=True)
        self.inner.bind('<Configure>', lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<MouseWheel>', self._wheel)

        btns = ttk.Frame(self)
        btns.pack(side='right', padx=4)
        ttk.Button(btns, text='<', width=2,
                   command=lambda: self.canvas.xview_scroll(-2, 'units')).pack(side='left')
        ttk.Button(btns, text='>', width=2,
                   command=lambda: self.canvas.xview_scroll(2, 'units')).pack(
                       side='left', padx=(0, 8))
        ttk.Button(btns, text='←', width=2,
                   command=lambda: self.move(-1)).pack(side='left')
        ttk.Button(btns, text='→', width=2,
                   command=lambda: self.move(1)).pack(side='left')

    def _wheel(self, event):
        self.canvas.xview_scroll(-1 if event.delta > 0 else 1, 'units')

    def set_items(self, keys, labels, current, icons=None):
        self.keys = list(keys)
        self.labels = dict(labels)
        self.icons = dict(icons or {})
        self.current = current
        self._build()

    def _build(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.buttons = {}
        for k in self.keys:
            sel = (k == self.current)
            icon = self.icons.get(k)
            b = tk.Button(
                self.inner, text=self.labels.get(k, k),
                image=icon if icon else '', compound='left' if icon else 'none',
                relief='flat', bd=0,
                padx=10 if icon else 12, pady=4,
                background=C('accent') if sel else C('tab_idle'),
                foreground=C('accent_fg') if sel else C('tab_fg'),
                activebackground=C('accent'), activeforeground=C('accent_fg'))
            b.pack(side='left', padx=1, pady=2)
            b.bind('<ButtonPress-1>', lambda e, key=k: self._press(key, e))
            b.bind('<B1-Motion>', self._motion)
            b.bind('<ButtonRelease-1>', lambda e, key=k: self._release(key, e))
            self.buttons[k] = b

    # -- 拖拽排序 -------------------------------------------------------
    def _press(self, key, event):
        self._drag_key = key
        self._drag_x = event.x_root
        self._dragged = False

    def _motion(self, event):
        if getattr(self, '_drag_key', None) and \
                abs(event.x_root - getattr(self, '_drag_x', 0)) > 30:
            self._dragged = True

    def _release(self, key, event):
        dragged = getattr(self, '_dragged', False)
        self._drag_key = None
        if not dragged:
            self.on_select(key)
            return
        target = None
        for k, b in self.buttons.items():
            try:
                x1, w = b.winfo_rootx(), b.winfo_width()
            except Exception:
                continue
            if x1 <= event.x_root <= x1 + w:
                target = k
                break
        if target and target != key:
            i, j = self.keys.index(key), self.keys.index(target)
            self.keys[i], self.keys[j] = self.keys[j], self.keys[i]
            self._build()
            if self.on_reorder:
                self.on_reorder(self.keys)
        else:
            self.on_select(key)

    def select(self, key):
        if key != self.current:
            self.current = key
            self._build()
        self.scroll_to(key)

    def scroll_to(self, key):
        """把选中的页签滚进可见区域。"""
        b = getattr(self, 'buttons', {}).get(key)
        if not b:
            return
        self.inner.update_idletasks()
        total = max(1, self.inner.winfo_width())
        self.canvas.xview_moveto(max(0.0, (b.winfo_x() - 30) / total))

    def move(self, delta):
        if self.current not in self.keys:
            return
        i = self.keys.index(self.current)
        j = i + delta
        if 0 <= j < len(self.keys):
            self.keys[i], self.keys[j] = self.keys[j], self.keys[i]
            self._build()
            if self.on_reorder:
                self.on_reorder(self.keys)



# ---------------------------------------------------------------------------
# Shapez 形状求解
# ---------------------------------------------------------------------------
class ShapezTab(ttk.Frame):
    """Shapez 形状求解器：四等分拼接画板 + 两层叠放预览 + 加工步骤。"""

    TYPE_LABELS = (('C', 'shapez.type.C'), ('S', 'shapez.type.S'),
                   ('R', 'shapez.type.R'), ('W', 'shapez.type.W'))
    COLOR_ORDER = ('u', 'r', 'g', 'b', 'c', 'm', 'y', 'w', 'k', 'p', 'o')
    FILL = {'u': '#c9c9c9', 'r': '#d64545', 'g': '#4caf50', 'b': '#4a7dcf',
            'c': '#26b3c2', 'm': '#c94bc9', 'y': '#e6c229', 'w': '#f0f0f0',
            'k': '#3a3a3a', 'p': '#8e5bd6', 'o': '#e08a2e'}
    CELL = 92
    OFF = 1

    def __init__(self, master):
        super().__init__(master, padding=8)
        self.code_var = tk.StringVar(value='CrCgCgCr')
        self.layers = [['--', '--', '--', '--'] for _ in range(4)]
        self.brush_type = 'C'
        self.brush_color = 'r'
        self.active_layer = 0
        self._palette = {}
        self._hover = None
        self._drag = None
        self._build_ui()
        self._load_code('CrCgCgCr', sync_entry=False)
        self._redraw_all()

    # -- 界面 -----------------------------------------------------------
    def _build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill='x')
        ttk.Label(top, text=i18n.tr('shapez.code')).pack(side='left')
        ent = ttk.Entry(top, textvariable=self.code_var, width=34, font=MONO)
        ent.pack(side='left', padx=6)
        ent.bind('<KeyRelease>', lambda e: self._on_code_typed())
        ttk.Button(top, text=i18n.tr('shapez.solve'),
                   command=self.do_solve).pack(side='left')
        ttk.Button(top, text=i18n.tr('shapez.apply'),
                   command=lambda: self._load_code(self.code_var.get(), True)
                   ).pack(side='left', padx=4)
        for name, code in (('全红', 'CrCrCrCr'), ('上半', 'CuCu----'),
                           ('双层', 'CrCrCrCr:CuCuCuCu'),
                           ('四层', 'CrCrCrCr:CgCgCgCg:CbCbCbCb:CyCyCyCy')):
            ttk.Button(top, text=name, width=6,
                       command=lambda c=code: self._apply_preset(c)
                       ).pack(side='left', padx=2)

        main = ttk.Frame(self)
        main.pack(fill='both', expand=True, pady=6)
        # 左：画笔
        left = ttk.Frame(main)
        left.pack(side='left', fill='y', padx=(0, 10))
        ttk.Label(left, text=i18n.tr('shapez.shape'), font=UI_FONT).pack(anchor='w')
        grid = ttk.Frame(left)
        grid.pack(anchor='w', pady=(2, 8))
        for i, (typ, key) in enumerate(self.TYPE_LABELS):
            b = tk.Button(grid, text=i18n.tr(key), width=9, relief='flat',
                          bg=C('panel'), fg=C('fg'), bd=0, padx=4, pady=4,
                          command=lambda t=typ: self._set_brush(t, None))
            b.grid(row=i // 2, column=i % 2, padx=1, pady=1)
            self._palette['type:' + typ] = b
        ttk.Label(left, text=i18n.tr('shapez.color'), font=UI_FONT).pack(anchor='w')
        grid2 = ttk.Frame(left)
        grid2.pack(anchor='w', pady=(2, 6))
        for i, col in enumerate(self.COLOR_ORDER):
            b = tk.Button(grid2, text=i18n.tr('shapez.color.' + col), width=9,
                          relief='flat', bg=C('panel'), fg=C('fg'), bd=0,
                          padx=4, pady=3,
                          command=lambda c=col: self._set_brush(None, c))
            b.grid(row=i // 2, column=i % 2, padx=1, pady=1)
            self._palette['color:' + col] = b
        sw = ttk.Frame(left)
        sw.pack(anchor='w', pady=(2, 4))
        ttk.Label(sw, text=i18n.tr('shapez.current'),
                  foreground=C('muted')).pack(side='left')
        self.brush_cv = tk.Canvas(sw, width=46, height=46,
                                  background=C('panel'), highlightthickness=1,
                                  highlightbackground=C('border'))
        self.brush_cv.pack(side='left', padx=6)
        ttk.Button(left, text=i18n.tr('shapez.clear'),
                   command=self._clear_layer).pack(anchor='w', pady=(2, 2))
        ttk.Button(left, text=i18n.tr('shapez.clearall'),
                   command=self._clear_all).pack(anchor='w')

        # 中：四层画板（2x2）
        boards_box = ttk.Frame(main)
        boards_box.pack(side='left', fill='y', padx=6)
        self.boards = []
        for idx in range(4):
            cell = ttk.Frame(boards_box)
            cell.grid(row=idx // 2, column=idx % 2, padx=5, pady=3)
            ttk.Label(cell, text=i18n.tr('shapez.layer') % (idx + 1),
                      font=UI_FONT).pack()
            cv = tk.Canvas(cell, width=self.CELL * 2 + 2,
                           height=self.CELL * 2 + 2,
                           background=C('canvas_bg'), highlightthickness=0)
            cv.pack(pady=3)
            cv.bind('<Button-1>', lambda e, i=idx: self._paint(e, i, False, True))
            cv.bind('<Button-3>', lambda e, i=idx: self._paint(e, i, True, True))
            cv.bind('<B1-Motion>', lambda e, i=idx: self._paint(e, i, False, False))
            cv.bind('<B3-Motion>', lambda e, i=idx: self._paint(e, i, True, False))
            cv.bind('<Motion>', lambda e, i=idx: self._hover_move(e, i))
            cv.bind('<Leave>', lambda e: self._hover_leave())
            self.boards.append(cv)

        # 右：叠放预览（最多 4 层）
        stack = ttk.Frame(main)
        stack.pack(side='left', fill='y', padx=(10, 0))
        ttk.Label(stack, text=i18n.tr('shapez.stack'), font=UI_FONT).pack()
        gap_total = 3 * 10
        self.stack_cv = tk.Canvas(stack,
                                  width=self.CELL * 2 + 12 + gap_total,
                                  height=self.CELL * 2 + 12 + gap_total,
                                  background=C('canvas_bg'),
                                  highlightthickness=1,
                                  highlightbackground=C('border'))
        self.stack_cv.pack(pady=3)
        ttk.Label(main, text=i18n.tr('shapez.canvas.hint'),
                  foreground=C('muted')).pack(side='left', padx=8, anchor='n')

        box = ttk.Frame(self)
        box.pack(fill='both', expand=True, pady=(6, 0))
        self.out = tk.Text(box, wrap='word', font=MONO, background=C('text_bg'),
                           foreground=C('fg'), insertbackground=C('fg'),
                           relief='flat', padx=8, pady=6)
        sb = ttk.Scrollbar(box, orient='vertical', command=self.out.yview)
        self.out.configure(yscrollcommand=sb.set)
        self.out.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        self._refresh_palette()

    # -- 画笔 / 编码 -----------------------------------------------------
    def _set_brush(self, typ, color):
        if typ:
            self.brush_type = typ
        if color:
            self.brush_color = color
        self._refresh_palette()
        self._draw_brush()

    def _refresh_palette(self):
        for key, btn in self._palette.items():
            kind, val = key.split(':', 1)
            on = (val == self.brush_type if kind == 'type'
                  else val == self.brush_color)
            btn.configure(bg=C('accent') if on else C('panel'),
                          fg=C('accent_fg') if on else C('fg'))

    def _sync_code(self):
        # 只裁掉末尾空层；中间空层保留为 --------（8 个 '-'），否则层序会错位
        last = -1
        for i, layer in enumerate(self.layers):
            if not all(t == '--' for t in layer):
                last = i
        parts = [''.join(self.layers[i]) for i in range(last + 1)]
        code = ':'.join(parts) or '--' * 4
        self.code_var.set(code)
        return code

    def _load_code(self, code, sync_entry=False):
        import shapez
        try:
            layers = shapez.parse((code or '').strip())
        except shapez.ShapeError:
            return False
        self.layers = [list(l) for l in layers]
        while len(self.layers) < 4:
            self.layers.append(['--', '--', '--', '--'])
        if sync_entry:
            self.code_var.set((code or '').strip())
        self._redraw_all()
        return True

    def _on_code_typed(self):
        import shapez
        try:
            layers = shapez.parse((self.code_var.get() or '').strip())
        except shapez.ShapeError:
            return
        self.layers = [list(l) for l in layers]
        while len(self.layers) < 4:
            self.layers.append(['--', '--', '--', '--'])
        self._redraw_all()

    def _apply_preset(self, code):
        self.code_var.set(code)
        self._load_code(code, sync_entry=True)
        self.do_solve()

    # -- 四等分画板 -----------------------------------------------------
    def _qpos(self, idx):
        c = self.CELL
        order = ((0, 0), (1, 0), (1, 1), (0, 1))  # TL TR BR BL
        qx, qy = order[idx]
        return qx * c, qy * c

    def _paint(self, event, layer_idx, clear, press):
        off = self.OFF
        qx = (event.x - off) // self.CELL
        qy = (event.y - off) // self.CELL
        if qx not in (0, 1) or qy not in (0, 1):
            return
        order = {(0, 0): 0, (1, 0): 1, (1, 1): 2, (0, 1): 3}
        idx = order[(qx, qy)]
        if press:
            self.active_layer = layer_idx
            self._drag = (layer_idx, idx)
        token = '--' if clear else self.brush_type + self.brush_color
        if self.layers[layer_idx][idx] == token:
            return
        self.layers[layer_idx][idx] = token
        self._sync_code()
        self._redraw_all()
        self.do_solve()

    def _hover_move(self, event, layer_idx):
        off = self.OFF
        qx = (event.x - off) // self.CELL
        qy = (event.y - off) // self.CELL
        if qx not in (0, 1) or qy not in (0, 1):
            return
        order = {(0, 0): 0, (1, 0): 1, (1, 1): 2, (0, 1): 3}
        hover = (layer_idx, order[(qx, qy)])
        if hover != self._hover:
            self._hover = hover
            self._draw_board(layer_idx)

    def _hover_leave(self):
        if self._hover is not None:
            self._hover = None
            for i in range(4):
                self._draw_board(i)

    def _clear_layer(self):
        self.layers[self.active_layer] = ['--', '--', '--', '--']
        self._sync_code()
        self._redraw_all()
        self.do_solve()

    def _clear_all(self):
        self.layers = [['--', '--', '--', '--'] for _ in range(4)]
        self._sync_code()
        self._redraw_all()
        self.do_solve()

    # -- 绘制 -----------------------------------------------------------
    def _redraw_all(self):
        for i in range(4):
            self._draw_board(i)
        self._draw_stack()
        self._draw_brush()

    def _draw_brush(self):
        """画笔预览：按完整形状（不是四分之一）画在 46px 小画布上。"""
        cv = self.brush_cv
        if not cv.winfo_exists():
            return
        cv.delete('all')
        fill = self.FILL.get(self.brush_color, '#aaaaaa')
        edge = C('border')
        cx = cy = 23
        if self.brush_type == 'C':
            cv.create_oval(7, 7, 39, 39, fill=fill, outline=edge)
        elif self.brush_type == 'S':
            cv.create_rectangle(9, 9, 37, 37, fill=fill, outline=edge)
        elif self.brush_type == 'R':
            cv.create_rectangle(4, 15, 42, 31, fill=fill, outline=edge)
        else:
            for k in range(4):
                ang = math.radians(90 * k)
                p1 = (cx + 16 * math.cos(ang), cy + 16 * math.sin(ang))
                a2, a3 = ang + 2.2, ang + 2.9
                p2 = (cx + 6 * math.cos(a2), cy + 6 * math.sin(a2))
                p3 = (cx + 6 * math.cos(a3), cy + 6 * math.sin(a3))
                cv.create_polygon(p1[0], p1[1], p2[0], p2[1],
                                  p3[0], p3[1], fill=fill, outline=edge)

    def _draw_board(self, layer_idx):
        cv = self.boards[layer_idx]
        cv.delete('all')
        layer = self.layers[layer_idx]
        for idx, token in enumerate(layer):
            self._draw_token(cv, idx, token)
            if token == '--':
                self._draw_empty(cv, idx)
        c = self.CELL
        off = self.OFF
        cv.create_line(off + c, off, off + c, off + 2 * c,
                       fill=C('border'))
        cv.create_line(off, off + c, off + 2 * c, off + c,
                       fill=C('border'))
        if self._hover and self._hover[0] == layer_idx:
            hx, hy = self._qpos(self._hover[1])
            cv.create_rectangle(off + hx + 1, off + hy + 1,
                                off + hx + c - 1, off + hy + c - 1,
                                outline=C('accent'), width=2, dash=(4, 2))
        cv.create_rectangle(off, off, off + 2 * c, off + 2 * c,
                            outline=C('accent')
                            if layer_idx == self.active_layer else C('border'),
                            width=2 if layer_idx == self.active_layer else 1)

    def _draw_empty(self, cv, idx):
        c = self.CELL
        off = self.OFF
        x, y = self._qpos(idx)
        cv.create_line(off + x + c // 2 - 6, off + y + c // 2,
                       off + x + c // 2 + 6, off + y + c // 2,
                       fill=C('muted'), dash=(2, 3))
        cv.create_line(off + x + c // 2, off + y + c // 2 - 6,
                       off + x + c // 2, off + y + c // 2 + 6,
                       fill=C('muted'), dash=(2, 3))

    def _draw_token(self, cv, idx, token, ox=0, oy=0):
        """把 token 画成「四等分中的一份」：四份拼起来才是完整形状。"""
        c = self.CELL
        off = self.OFF
        x, y = self._qpos(idx)
        x0 = off + x + ox
        y0 = off + y + oy
        if token == '--':
            cv.create_rectangle(x0, y0, x0 + c, y0 + c,
                                fill=C('panel'), outline='')
            return
        typ, col = token[0], token[1]
        fill = self.FILL.get(col, '#aaaaaa')
        edge = C('border')
        cx, cy = off + c + ox, off + c + oy
        if typ == 'C':
            boxes = ((off + ox, off + oy, off + 2 * c + ox, off + 2 * c + oy),)
            starts = {0: 90, 1: 0, 2: 270, 3: 180}
            cv.create_arc(boxes[0][0], boxes[0][1], boxes[0][2], boxes[0][3],
                          start=starts[idx], extent=90, style='pieslice',
                          fill=fill, outline=edge)
        elif typ == 'S':
            cv.create_rectangle(x0, y0, x0 + c, y0 + c,
                                fill=fill, outline=edge)
        elif typ == 'R':
            band = c * 0.28
            y1, y2 = cy - band, cy + band
            top = max(y0, y1)
            bottom = min(y0 + c, y2)
            if bottom > top:
                cv.create_rectangle(x0, top, x0 + c, bottom,
                                    fill=fill, outline=edge)
        else:  # W 风车：每份一块叶片
            pts = {
                0: ((cx, cy), (cx - 0.66 * c, cy - 0.66 * c),
                    (cx - 0.10 * c, cy - 0.58 * c)),
                1: ((cx, cy), (cx + 0.66 * c, cy - 0.66 * c),
                    (cx + 0.10 * c, cy - 0.58 * c)),
                2: ((cx, cy), (cx + 0.66 * c, cy + 0.66 * c),
                    (cx + 0.10 * c, cy + 0.58 * c)),
                3: ((cx, cy), (cx - 0.66 * c, cy + 0.66 * c),
                    (cx - 0.10 * c, cy + 0.58 * c)),
            }[idx]
            poly = []
            for px, py in pts:
                poly.extend((px, py))
            cv.create_polygon(*poly, fill=fill, outline=edge)

    def _draw_stack(self):
        cv = self.stack_cv
        cv.delete('all')
        c = self.CELL
        pad = 6
        gap = 10
        used = [i for i, layer in enumerate(self.layers)
                if not all(t == '--' for t in layer)]
        # 自下而上画：第1层在右下，越上层越往左上，最上层带投影
        for depth, layer_idx in enumerate(used):
            off = pad + (len(used) - 1 - depth) * gap
            base_x = base_y = off
            layer = self.layers[layer_idx]
            if layer_idx == used[-1]:
                cv.create_rectangle(base_x + 3, base_y + 3,
                                    base_x + 2 * c + 3, base_y + 2 * c + 3,
                                    fill=C('border'), outline='')
            for idx, token in enumerate(layer):
                if token == '--':
                    continue
                self._draw_token_stack(cv, idx, token, base_x, base_y)
            cv.create_rectangle(base_x + 1, base_y + 1,
                                base_x + 2 * c + 1, base_y + 2 * c + 1,
                                outline=C('border'))
        if not used:
            cv.create_text(c // 2 + gap, c + gap, text=i18n.tr('shapez.emptyquad'),
                           fill=C('muted'), font=(UI_FONT[0], 10))

    def _draw_token_stack(self, cv, idx, token, ox, oy):
        c = self.CELL
        x, y = self._qpos(idx)
        x0 = ox + x
        y0 = oy + y
        typ, col = token[0], token[1]
        fill = self.FILL.get(col, '#aaaaaa')
        edge = C('border')
        cx, cy = ox + c, oy + c
        if typ == 'C':
            starts = {0: 90, 1: 0, 2: 270, 3: 180}
            cv.create_arc(ox, oy, ox + 2 * c, oy + 2 * c,
                          start=starts[idx], extent=90, style='pieslice',
                          fill=fill, outline=edge)
        elif typ == 'S':
            cv.create_rectangle(x0, y0, x0 + c, y0 + c,
                                fill=fill, outline=edge)
        elif typ == 'R':
            band = c * 0.28
            top = max(y0, cy - band)
            bottom = min(y0 + c, cy + band)
            if bottom > top:
                cv.create_rectangle(x0, top, x0 + c, bottom,
                                    fill=fill, outline=edge)
        else:
            pts = {
                0: ((cx, cy), (cx - 0.66 * c, cy - 0.66 * c),
                    (cx - 0.10 * c, cy - 0.58 * c)),
                1: ((cx, cy), (cx + 0.66 * c, cy - 0.66 * c),
                    (cx + 0.10 * c, cy - 0.58 * c)),
                2: ((cx, cy), (cx + 0.66 * c, cy + 0.66 * c),
                    (cx + 0.10 * c, cy + 0.58 * c)),
                3: ((cx, cy), (cx - 0.66 * c, cy + 0.66 * c),
                    (cx - 0.10 * c, cy + 0.58 * c)),
            }[idx]
            poly = []
            for px, py in pts:
                poly.extend((px, py))
            cv.create_polygon(*poly, fill=fill, outline=edge)

    # -- 求解 -----------------------------------------------------------
    def do_solve(self):
        import shapez
        code = (self.code_var.get() or '').strip()
        self.out.delete('1.0', 'end')
        try:
            lines = shapez.describe(code)
            lines.append('')
            lines.extend(shapez.solve(code))
        except shapez.ShapeError as e:
            lines = [i18n.tr('shapez.error', msg=str(e))]
        self.out.insert('end', chr(10).join(lines))

# ---------------------------------------------------------------------------
# 主窗口
# ---------------------------------------------------------------------------
class App(object):
    def __init__(self, root):
        self.root = root
        self.store = PresetStore()
        root.minsize(960, 640)

        self.ui_path = os.path.join(paths.user_dir(), 'ui.json')
        self.ui_conf = self._load_ui()
        i18n.set_lang(self.ui_conf.get('lang') or 'zh')
        set_dark(bool(self.ui_conf.get('dark')))

        self.style = ttk.Style()
        self._apply_style()

        try:
            geo = self.ui_conf.get('geometry') or '1180x780'
            root.geometry(geo)
            m = re.match(r'(\d+)x(\d+)\+(-?\d+)\+(-?\d+)', geo)
            if m:
                w, h, x, y = (int(v) for v in m.groups())
                sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
                x = max(0, min(x, sw - 200))
                y = max(0, min(y, sh - 200))
                w = max(960, min(w, sw))
                h = max(640, min(h, sh))
                root.geometry('%dx%d+%d+%d' % (w, h, x, y))
        except tk.TclError:
            root.geometry('1180x780')

        self.tabs = {}
        self.labels = {}
        self.order = []
        self.current_key = None
        self._mount()

    # -- 界面搭建（可重建，供切换语言用）---------------------------------
    def _apply_style(self):
        """按当前主题设置 ttk 样式（深色需要切到 clam 主题）。"""
        for theme in (('clam',) if is_dark() else ('vista', 'winnative', 'clam')):
            try:
                self.style.theme_use(theme)
                break
            except tk.TclError:
                continue
        try:
            self.style.configure('.', background=C('bg'), foreground=C('fg'))
            for name in ('TFrame', 'TLabel', 'TButton', 'TCheckbutton',
                         'TRadiobutton', 'TLabelframe', 'TLabelframe.Label',
                         'TNotebook'):
                self.style.configure(name, background=C('bg'), foreground=C('fg'))
            self.style.configure('TNotebook.Tab', background=C('tab_idle'),
                                 foreground=C('tab_fg'))
            self.style.map('TNotebook.Tab', background=[('selected', C('panel'))])
            self.style.configure('Treeview', font=UI_FONT, rowheight=24,
                                 background=C('tree_bg'),
                                 fieldbackground=C('tree_bg'),
                                 foreground=C('tree_fg'))
            self.style.configure('TEntry', fieldbackground=C('panel'),
                                 foreground=C('fg'))
            self.style.configure('TCombobox', fieldbackground=C('panel'),
                                 foreground=C('fg'))
            self.style.map('TEntry', fieldbackground=[
                ('disabled', C('panel')), ('readonly', C('panel')),
                ('!disabled', C('panel'))])
            self.style.map('TCombobox', fieldbackground=[
                ('readonly', C('panel')), ('!disabled', C('panel'))],
                foreground=[('readonly', C('fg')), ('!disabled', C('fg'))],
                background=[('readonly', C('panel'))])
            self.root.option_add('*TCombobox*Listbox.background', C('panel'))
            self.root.option_add('*TCombobox*Listbox.foreground', C('fg'))
            self.root.option_add('*TCombobox*Listbox.selectBackground', C('accent'))
            self.root.option_add('*TCombobox*Listbox.selectForeground', C('accent_fg'))
            self.style.configure('TLabel', font=UI_FONT)
            self.style.configure('TButton', font=UI_FONT)
        except tk.TclError:
            pass

    # -- 图标管理 -------------------------------------------------------
    def _refresh_tab_icons(self):
        self.game_icons = self._load_game_icons()
        self.tabbar.set_items(self.order, self.labels, self.current_key,
                              icons=self.game_icons)

    def _convert_icon(self, src, dst):
        """用 .NET 把任意图片裁成 128x128 PNG（不依赖 Pillow）。"""
        q = lambda p: p.replace("'", "''")
        cmd = (
            "Add-Type -AssemblyName System.Drawing; "
            "$img=[System.Drawing.Image]::FromFile('%s'); "
            "$s=128; $bmp=New-Object System.Drawing.Bitmap($s,$s); "
            "$g=[System.Drawing.Graphics]::FromImage($bmp); "
            "$g.InterpolationMode='HighQualityBicubic'; "
            "$side=[Math]::Min($img.Width,$img.Height); "
            "$sx=($img.Width-$side)/2; $sy=($img.Height-$side)/2; "
            "$src=New-Object System.Drawing.RectangleF([float]$sx,[float]$sy,"
            "[float]$side,[float]$side); "
            "$dst=New-Object System.Drawing.Rectangle(0,0,$s,$s); "
            "$g.DrawImage($img,$dst,$src,[System.Drawing.GraphicsUnit]::Pixel); "
            "$bmp.Save('%s',[System.Drawing.Imaging.ImageFormat]::Png); "
            "$g.Dispose(); $bmp.Dispose(); $img.Dispose()"
            % (q(src), q(dst))
        )
        try:
            subprocess.run(['powershell', '-NoProfile', '-Command', cmd],
                           timeout=30, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        except Exception:
            return False
        return os.path.isfile(dst)

    def open_icon_manager(self):
        old = getattr(self, '_icon_win', None)
        try:
            if old is not None and old.winfo_exists():
                old.deiconify()
                old.lift()
                old.focus_force()
                return
        except tk.TclError:
            pass
        win = tk.Toplevel(self.root)
        win.title(i18n.tr('icons.title'))
        win.configure(bg=C('bg'))
        win.geometry('+%d+%d' % (self.root.winfo_rootx() + 80,
                                 self.root.winfo_rooty() + 80))
        custom = os.path.join(icons_root(), 'games', 'custom')
        os.makedirs(custom, exist_ok=True)
        self._icon_win = win
        self._icon_sel = self.order[0] if self.order else None
        self._icon_markers = {}
        for key in self.order:
            row = ttk.Frame(win)
            row.pack(fill='x', padx=10, pady=2)
            marker = tk.Label(row, text='▶' if key == self._icon_sel else '',
                              width=2, bg=C('bg'), fg=C('head'))
            marker.pack(side='left')
            self._icon_markers[key] = marker
            img = self.game_icons.get(key)
            if img:
                tk.Label(row, image=img, bg=C('bg'), fg=C('fg')).pack(
                    side='left', padx=(0, 8))
            else:
                tk.Label(row, text='—', width=2, bg=C('bg'),
                         fg=C('muted')).pack(side='left', padx=(0, 8))
            ttk.Label(row, text=self.labels.get(key, key)).pack(
                side='left', fill='x', expand=True)
            ttk.Button(row, text=i18n.tr('icons.clear'),
                       command=lambda k=key: self._clear_icon(k, win)).pack(
                           side='right', padx=2)
            ttk.Button(row, text=i18n.tr('icons.pick'),
                       command=lambda k=key: self._pick_icon(k, win)).pack(
                           side='right', padx=2)
            for w in (row, marker):
                w.bind('<Button-1>', lambda e, k=key: self._select_icon_row(k))
        self._enable_file_drop(win, self._on_icon_files)
        ttk.Label(win, text=i18n.tr('icons.hint'),
                  foreground=C('muted')).pack(fill='x', padx=10, pady=(6, 2))
        ttk.Button(win, text=i18n.tr('icons.close'),
                   command=win.destroy).pack(pady=8)

    def _select_icon_row(self, key):
        self._icon_sel = key
        for k, marker in getattr(self, '_icon_markers', {}).items():
            try:
                marker.configure(text='▶' if k == key else '')
            except tk.TclError:
                pass

    def _on_icon_files(self, files):
        key = getattr(self, '_icon_sel', None)
        files = [f for f in (files or []) if os.path.isfile(f)]
        if not files or not key or key not in self.order:
            return
        start = self.order.index(key)
        applied = 0
        for i, f in enumerate(files):
            k = self.order[(start + i) % len(self.order)]
            dst = os.path.join(icons_root(), 'games', 'custom', k + '.png')
            if self._convert_icon(f, dst):
                applied += 1
        if not applied:
            messagebox.showwarning(i18n.tr('icons.title'),
                                   i18n.tr('icons.convert_fail'))
            return
        self._refresh_tab_icons()
        try:
            win = getattr(self, '_icon_win', None)
            if win is not None and win.winfo_exists():
                win.destroy()
        except tk.TclError:
            pass
        self.open_icon_manager()

    def _enable_file_drop(self, win, on_files):
        """用 Win32 WM_DROPFILES 实现文件拖入（无需第三方库）。"""
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            user32.GetParent.restype = wintypes.HWND
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.SetWindowLongPtrW.restype = ctypes.c_void_p
            user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int,
                                                 ctypes.c_void_p]
            user32.CallWindowProcW.restype = ctypes.c_longlong
            user32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND,
                                               wintypes.UINT, wintypes.WPARAM,
                                               wintypes.LPARAM]
            shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
            shell32.DragQueryFileW.restype = wintypes.UINT
            shell32.DragFinish.argtypes = [ctypes.c_void_p]
            WM_DROPFILES = 0x0233
            GWL_WNDPROC = -4
            hwnd = win.winfo_id()
            target = user32.GetParent(hwnd) or hwnd
            shell32.DragAcceptFiles(target, True)
            proc_type = ctypes.WINFUNCTYPE(ctypes.c_longlong, wintypes.HWND,
                                           wintypes.UINT, wintypes.WPARAM,
                                           wintypes.LPARAM)

            def proc(h, msg, wparam, lparam):
                if msg == WM_DROPFILES:
                    try:
                        n = shell32.DragQueryFileW(wparam, 0xFFFFFFFF, None, 0)
                        paths = []
                        for i in range(n):
                            buf = ctypes.create_unicode_buffer(1024)
                            shell32.DragQueryFileW(wparam, i, buf, 1024)
                            paths.append(buf.value)
                        shell32.DragFinish(wparam)
                        on_files(paths)
                    except Exception:
                        pass
                    return 0
                return user32.CallWindowProcW(ctypes.c_void_p(self._drop_old),
                                              h, msg, wparam, lparam)

            self._drop_proc = proc_type(proc)
            self._drop_old = user32.SetWindowLongPtrW(
                target, GWL_WNDPROC, ctypes.cast(self._drop_proc, ctypes.c_void_p))
            self._drop_hwnd = target
        except Exception:
            pass

    def _pick_icon(self, key, win):
        fp = filedialog.askopenfilename(
            title=i18n.tr('icons.pick'),
            filetypes=[('图片', '*.png *.jpg *.jpeg *.bmp *.gif'),
                       ('所有文件', '*.*')])
        if not fp:
            return
        dst = os.path.join(icons_root(), 'games', 'custom', key + '.png')
        if not self._convert_icon(fp, dst):
            messagebox.showwarning(i18n.tr('icons.title'),
                                   i18n.tr('icons.convert_fail'))
            return
        self._refresh_tab_icons()
        messagebox.showinfo(i18n.tr('icons.title'),
                            i18n.tr('icons.ok') % self.labels.get(key, key))
        win.destroy()
        self.open_icon_manager()

    def _clear_icon(self, key, win):
        path = os.path.join(icons_root(), 'games', 'custom', key + '.png')
        if os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass
            self._refresh_tab_icons()
            messagebox.showinfo(i18n.tr('icons.title'),
                                i18n.tr('icons.cleared') % self.labels.get(key, key))
            win.destroy()
            self.open_icon_manager()
        else:
            messagebox.showinfo(i18n.tr('icons.title'), i18n.tr('icons.no_custom'))

    def _on_close(self):
        try:
            self.ui_conf['geometry'] = self.root.geometry()
            self._save_ui()
        except Exception:
            pass
        self.root.destroy()

    def _build_menu(self):
        root = self.root
        mkw = {'tearoff': 0, 'background': C('bg'), 'foreground': C('fg'),
               'activebackground': C('accent'), 'activeforeground': C('accent_fg')}
        menubar = tk.Menu(root, tearoff=0, background=C('bg'),
                          foreground=C('fg'), activebackground=C('accent'),
                          activeforeground=C('accent_fg'))
        m_file = tk.Menu(menubar, **mkw)
        m_file.add_command(label=i18n.tr('menu.export'), command=self.export_report)
        m_file.add_separator()
        m_file.add_command(label=i18n.tr('menu.exit'), command=self._on_close)
        menubar.add_cascade(label=i18n.tr('menu.file'), menu=m_file)
        m_view = tk.Menu(menubar, **mkw)
        self.dark_var = tk.BooleanVar(value=is_dark())
        m_view.add_checkbutton(label=i18n.tr('menu.dark'), variable=self.dark_var,
                               command=self._toggle_dark)
        self.hud_theme_var = tk.StringVar(
            value=self.ui_conf.get('hud_theme') or 'auto')
        m_hud = tk.Menu(m_view, **mkw)
        for mode, key in (('auto', 'menu.hud.auto'), ('light', 'menu.hud.light'),
                          ('dark', 'menu.hud.dark')):
            m_hud.add_radiobutton(label=i18n.tr(key), value=mode,
                                  variable=self.hud_theme_var,
                                  command=lambda m=mode: self._set_hud_theme(m))
        m_view.add_cascade(label=i18n.tr('menu.hud'), menu=m_hud)
        m_view.add_separator()
        m_view.add_command(label=i18n.tr('menu.icons'),
                           command=self.open_icon_manager)
        self.sample_var = tk.BooleanVar(value=self._sample_visible())
        m_view.add_checkbutton(label=i18n.tr('menu.sample'),
                               variable=self.sample_var,
                               command=lambda: self._set_sample_visible(
                                   self.sample_var.get()))
        self.shapez_var = tk.BooleanVar(value=self._shapez_visible())
        m_view.add_checkbutton(label=i18n.tr('menu.shapez'),
                               variable=self.shapez_var,
                               command=lambda: self._set_shapez_visible(
                                   self.shapez_var.get()))
        menubar.add_cascade(label=i18n.tr('menu.view'), menu=m_view)
        m_help = tk.Menu(menubar, **mkw)
        m_help.add_command(label=i18n.tr('menu.tips'), command=self.tips)
        m_help.add_command(label=i18n.tr('menu.about'), command=self.about)
        menubar.add_cascade(label=i18n.tr('menu.help'), menu=m_help)
        root.config(menu=menubar)

    def _load_game_icons(self):
        """载入页签图标：icons/games/<key>.png（随仓库/Release 提供，或由 tools 本地生成）。"""
        icons = {}
        base = os.path.join(icons_root(), 'games')
        if not os.path.isdir(base):
            return icons
        for name in os.listdir(base):
            if not name.lower().endswith('.png'):
                continue
            key = name[:-4]
            try:
                raw = tk.PhotoImage(file=os.path.join(base, name))
                factor = max(1, raw.width() // 18)
                small = raw.subsample(factor, factor)
            except tk.TclError:
                continue
            icons[key] = small
            self._icon_refs.append(small)
            self._icon_refs.append(raw)
        # 用户自定义图标优先：icons/games/custom/<key>.png
        custom = os.path.join(base, 'custom')
        if os.path.isdir(custom):
            for name in os.listdir(custom):
                key = os.path.splitext(name)[0]
                if os.path.splitext(name)[1].lower() not in ('.png', '.gif'):
                    continue
                try:
                    raw = tk.PhotoImage(file=os.path.join(custom, name))
                    factor = max(1, raw.width() // 18)
                    small = raw.subsample(factor, factor)
                except tk.TclError:
                    continue
                icons[key] = small
                self._icon_refs.append(small)
                self._icon_refs.append(raw)
        # 页签 key 是 civ/ind，图标文件名是 cividle/industryidle
        if 'cividle' in icons and 'civ' not in icons:
            icons['civ'] = icons['cividle']
        if 'industryidle' in icons and 'ind' not in icons:
            icons['ind'] = icons['industryidle']
        return icons

    def hud_colors(self):
        """施工单配色：跟随主窗口 / 强制浅色 / 强制深色。"""
        mode = self.ui_conf.get('hud_theme') or 'auto'
        src = LIGHT if mode == 'light' else DARK if mode == 'dark' else (
            DARK if is_dark() else LIGHT)
        return {k: src[k] for k in ('hud_bg', 'hud_bar', 'hud_fg',
                                    'hud_muted', 'hud_body')}

    def _refresh_huds(self):
        """把当前 HUD 配色应用到已打开的施工单窗口。"""
        cols = self.hud_colors()
        for tab in getattr(self, 'tabs', {}).values():
            h = getattr(tab, 'hud', None)
            if h is not None:
                try:
                    h.set_colors(cols)
                except Exception:
                    pass

    def _set_hud_theme(self, mode):
        self.ui_conf['hud_theme'] = mode
        self._save_ui()
        self._refresh_huds()

    def _collect_huds(self):
        out = []
        for key, tab in getattr(self, 'tabs', {}).items():
            meta = getattr(tab, 'hud_meta', None)
            if meta and getattr(tab, 'hud', None) is not None:
                meta = dict(meta)
                try:
                    meta['pos'] = (tab.hud.win.winfo_x(), tab.hud.win.winfo_y())
                except Exception:
                    pass
                out.append((key, meta))
        return out

    def _restore_huds(self, saved):
        for key, meta in saved:
            tab = self.tabs.get(key)
            if tab is None:
                continue
            try:
                tab.reopen_hud(meta)
            except Exception:
                pass

    def _toggle_dark(self):
        keep = self.current_key
        saved_huds = self._collect_huds()
        set_dark(self.dark_var.get())
        self.ui_conf['dark'] = is_dark()
        self.ui_conf['selected'] = keep
        self._save_ui()
        self._apply_style()
        for w in self.root.winfo_children():
            w.destroy()
        self._mount()
        self.select_tab(keep if keep in self.tabs else self.order[0])
        self._restore_huds(saved_huds)

    def _sample_visible(self):
        """示例页签：默认只在没有任何真实数据包时显示（精简演示用）。"""
        val = self.ui_conf.get('show_sample')
        if val is not None:
            return bool(val)
        real = [k for k in kernel.list_packs() if k != 'sample']
        return not real

    def _shapez_visible(self):
        """形状求解器：只有示例包的演示版默认隐藏（它和配平无关）。"""
        val = self.ui_conf.get('show_shapez')
        if val is not None:
            return bool(val)
        real = [k for k in kernel.list_packs() if k != 'sample']
        return bool(real)

    def _set_shapez_visible(self, value):
        self.ui_conf['show_shapez'] = bool(value)
        self._save_ui()
        self._restart_ui()

    def _set_sample_visible(self, value):
        self.ui_conf['show_sample'] = bool(value)
        self._save_ui()
        self._restart_ui()

    def _restart_ui(self):
        keep = self.current_key
        saved_huds = self._collect_huds()
        for w in self.root.winfo_children():
            w.destroy()
        self._mount()
        self.select_tab(keep if keep in self.tabs else self.order[0])
        self._restore_huds(saved_huds)

    def _mount(self):
        root = self.root
        root.title(i18n.tr('app.title'))
        root.configure(bg=C('bg'))
        root.protocol('WM_DELETE_WINDOW', self._on_close)
        self._build_menu()
        self.tabbar = TabBar(root, on_select=self.select_tab, on_reorder=self._save_order)
        self.tabbar.pack(fill='x', padx=6, pady=(6, 0))
        self.body = ttk.Frame(root)
        self.body.pack(fill='both', expand=True)

        en = i18n.get_lang() == 'en'
        self.tabs, self.labels = {}, {}
        for key, spec in SPECS.items():
            self.tabs[key] = GameTab(self.body, spec, self)
            self.labels[key] = spec.title_en if en else spec.title
        # cividle/industryidle 已经有专门的页签（带存档/地图功能），
        # 这两个包只给 CLI 用，不再生成重复页签
        show_sample = self._sample_visible()
        for key in kernel.list_packs():
            if key in SPECS or key in ('cividle', 'industryidle'):
                continue
            if key == 'sample' and not show_sample:
                continue
            try:
                tab = PackTab(self.body, key)
            except Exception:
                continue
            self.tabs[key] = tab
            meta = tab.pack_data or {}
            self.labels[key] = (meta.get('title_en') or key.capitalize()
                                if en else meta.get('title', key))
        if self._shapez_visible():
            self.tabs['shapez'] = ShapezTab(self.body)
            self.labels['shapez'] = i18n.tr('tab.shapez')

        order = [k for k in (self.ui_conf.get('order') or []) if k in self.tabs]
        for k in self.tabs:
            if k not in order:
                order.append(k)
        self.order = order
        self._icon_refs = getattr(self, '_icon_refs', [])
        self.game_icons = self._load_game_icons()
        self.tabbar.set_items(self.order, self.labels, None, icons=self.game_icons)
        want = self.ui_conf.get('selected')
        self.select_tab(want if want in self.tabs else self.order[0])

        bar = ttk.Frame(root, padding=(8, 4))
        bar.pack(fill='x')
        ttk.Label(bar, text=i18n.tr('bar.preset'), font=UI_FONT).pack(side='left')
        self.preset_var = tk.StringVar()
        self.preset_cmb = ttk.Combobox(bar, textvariable=self.preset_var, width=20,
                                       values=self.store.names())
        self.preset_cmb.pack(side='left', padx=4)
        ttk.Button(bar, text=i18n.tr('bar.save'),
                   command=self.save_preset).pack(side='left', padx=2)
        ttk.Button(bar, text=i18n.tr('bar.load'),
                   command=self.load_preset).pack(side='left', padx=2)
        ttk.Button(bar, text=i18n.tr('bar.delete'),
                   command=self.drop_preset).pack(side='left', padx=2)
        ttk.Label(bar, text=i18n.tr('bar.tagline'),
                  foreground=C('muted')).pack(side='left', padx=(16, 0))
        self.lang_var = tk.StringVar(value=i18n.tr('lang.' + i18n.get_lang()))
        lang_cmb = ttk.Combobox(bar, textvariable=self.lang_var, width=8,
                                state='readonly',
                                values=[i18n.tr('lang.zh'), i18n.tr('lang.en')])
        lang_cmb.pack(side='right', padx=(4, 0))
        lang_cmb.bind('<<ComboboxSelected>>',
                      lambda e: self._set_lang(self.lang_var.get()))
        ttk.Label(bar, text=i18n.tr('bar.lang'),
                  foreground=C('muted')).pack(side='right')
        ttk.Button(bar, text=i18n.tr('bar.tips'),
                   command=self.tips).pack(side='right', padx=2)
        ttk.Button(bar, text=i18n.tr('bar.about'),
                   command=self.about).pack(side='right', padx=2)
        ttk.Button(bar, text=i18n.tr('bar.export'),
                   command=self.export_report).pack(side='right', padx=2)

    def _set_lang(self, label):
        code = 'en' if label == i18n.STRINGS['zh']['lang.en'] else 'zh'
        if code == i18n.get_lang():
            return
        keep = self.current_key
        saved_huds = self._collect_huds()
        i18n.set_lang(code)
        self.ui_conf['lang'] = code
        self.ui_conf['selected'] = keep
        self._save_ui()
        for w in self.root.winfo_children():
            w.destroy()
        self._mount()
        self.select_tab(keep if keep in self.tabs else self.order[0])
        self._restore_huds(saved_huds)

    def tips(self):
        messagebox.showinfo(i18n.tr('tips.title'), i18n.tr('tips.text'))

    # -- 页签 -----------------------------------------------------------
    def _load_ui(self):
        try:
            with open(self.ui_path, encoding='utf-8') as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_ui(self):
        try:
            data = dict(self.ui_conf)
            data.update({'order': self.order, 'selected': self.current_key,
                         'lang': i18n.get_lang()})
            with open(self.ui_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
        except OSError:
            pass

    def _save_order(self, keys):
        self.order = list(keys)
        self._save_ui()

    def select_tab(self, key):
        if key not in self.tabs:
            return
        for tab in self.tabs.values():
            if hasattr(tab, '_hide_tip'):
                try:
                    tab._hide_tip()
                except Exception:
                    pass
        self.current_key = key
        # 只显示当前页签：packed 的兄弟控件会纵向堆叠，必须先收起其它
        for k, t in self.tabs.items():
            if k == key:
                t.pack(fill='both', expand=True)
            else:
                t.pack_forget()
        self.tabbar.select(key)
        self._save_ui()
        if key in SPECS:
            try:
                self.tabs[key].auto_load()
            except Exception:
                pass

    def current(self):
        return self.tabs[self.current_key]

    # -- 方案 -----------------------------------------------------------
    def save_preset(self):
        tab = self.current()
        if not hasattr(tab, 'export_state'):
            messagebox.showinfo(i18n.tr('bar.save'), i18n.tr('preset.unsupported'))
            return
        name = simpledialog.askstring(i18n.tr('dlg.save.title'),
                                      i18n.tr('dlg.save.prompt'),
                                      initialvalue=self.preset_var.get(), parent=self.root)
        if not name or not name.strip():
            return
        name = name.strip()
        spec = getattr(tab, 'spec', None)
        game = spec.key if spec is not None else (tab.pack_data or {}).get('key', '')
        if self.store.put(name, {'game': game, 'state': tab.export_state()}):
            self.preset_var.set(name)
            self.preset_cmb.configure(values=self.store.names())
            tab.status('方案已保存：%s' % name)

    def load_preset(self):
        name = self.preset_var.get().strip()
        if not name:
            messagebox.showinfo(i18n.tr('dlg.load.title'), i18n.tr('dlg.load.hint'))
            return
        payload = self.store.data.get(name)
        if not payload:
            messagebox.showwarning(i18n.tr('dlg.load.title'),
                                   i18n.tr('dlg.load.missing', name=name))
            return
        key = payload.get('game', 'civ')
        tab = self.tabs.get(key)
        if not tab:
            messagebox.showwarning(i18n.tr('dlg.load.title'), i18n.tr('dlg.load.unknown'))
            return
        self.select_tab(key)
        tab.import_state(payload.get('state') or {})
        tab.status('已载入方案：%s' % name)

    def drop_preset(self):
        name = self.preset_var.get().strip()
        if not name:
            return
        if not messagebox.askyesno(i18n.tr('dlg.delete.title'),
                                   i18n.tr('dlg.delete.ask', name=name)):
            return
        self.store.drop(name)
        self.preset_var.set('')
        self.preset_cmb.configure(values=self.store.names())

    def export_report(self):
        tab = self.current()
        if not hasattr(tab, 'export_report'):
            messagebox.showinfo(i18n.tr('bar.export'), i18n.tr('export.unsupported'))
            return
        desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
        if not os.path.isdir(desktop):
            desktop = os.path.expanduser('~')
        default = os.path.join(desktop,
                               i18n.tr('report.name') % datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
        fp = filedialog.asksaveasfilename(
            title=i18n.tr('export.title'), initialfile=os.path.basename(default),
            initialdir=desktop, defaultextension='.md',
            filetypes=[('Markdown', '*.md'), ('JSON', '*.json'), ('Text', '*.txt')])
        if not fp:
            return
        try:
            tab.export_report(fp)
        except OSError as e:
            messagebox.showerror(i18n.tr('export.failed'), str(e))
            return
        tab.status(i18n.tr('export.saved') % os.path.basename(fp))
        if messagebox.askyesno(i18n.tr('export.title'), i18n.tr('export.open') % fp):
            try:
                os.startfile(os.path.dirname(fp))
            except OSError:
                pass

    def about(self):
        messagebox.showinfo(i18n.tr('about.title'), i18n.tr('about.text'))


# ---------------------------------------------------------------------------
def _selftest_log(msg):
    """把自检结果写文件：windowed exe 没有控制台，只能靠文件取证。"""
    try:
        path = os.environ.get('IDLE_SELFTEST_LOG') or os.path.join(
            paths.user_dir(), 'selftest.log')
        with open(path, 'a', encoding='utf-8') as f:
            f.write(msg + chr(10))
    except OSError:
        pass


def run_selftest():
    """--selftest：不开窗、不交互，验证界面能构建、规划能算，供打包后自检。"""
    try:
        return _run_selftest_inner()
    except Exception:
        import traceback
        _selftest_log('SELFTEST FAILED' + chr(10) + traceback.format_exc())
        return 2


class _MuteBox(object):
    """自检时替换 messagebox：绝不允许模态框把自检卡住。"""

    def showinfo(self, *a, **k):
        return 'ok'

    showwarning = showerror = showinfo

    def askyesno(self, *a, **k):
        return False


def _run_selftest_inner():
    global messagebox
    messagebox = _MuteBox()
    _selftest_log('selftest start, frozen=%s, base=%s'
                  % (paths.is_frozen(), paths.resource_base()))
    civ_hits = scan_saves('civ')
    ind_hits = scan_saves('ind')
    _selftest_log('scan: civ %d 个%s；ind %d 个%s'
                  % (len(civ_hits),
                     ('（最新 ' + os.path.basename(civ_hits[0]) + '）') if civ_hits else '',
                     len(ind_hits),
                     ('（最新 ' + os.path.basename(ind_hits[0]) + '）') if ind_hits else ''))
    root = tk.Tk()
    root.withdraw()
    app = App(root)
    parts = []
    tab = app.tabs.get('civ')
    if tab is not None and getattr(tab, 'spec', None) is not None:
        tab.counts = collections.Counter({'IronForge': 2, 'LumberMill': 1})
        tab.levels = collections.Counter({'IronForge': 5, 'LumberMill': 1})
        tab.have_var.set('IronForge:2')
        tab.refresh_builds()
        tab.show_balance()
        tab.targets = [('Tool', 5)]
        tab.refresh_targets()
        tab.target_var.set('Tool')
        tab.do_plan()
        assert tab.last_result is not None and tab.last_result.total_buildings > 0
        tab.do_tree()
        tab.do_next()
        parts.append('civ 新增 %d 座' % tab.last_result.total_buildings)
    ind = app.tabs.get('ind')
    if ind is not None and getattr(ind, 'spec', None) is not None:
        ind.have_var.set('SteelMill:2')
        ind.targets = [('Steel', 4)]
        ind.refresh_targets()
        ind.do_plan()
        assert ind.last_result is not None
        parts.append('ind 新增 %d 座' % ind.last_result.total_buildings)
    # 任何构建都应有的通用包页签（精简副本自检靠这个验证）
    sample = app.tabs.get('sample')
    if sample is not None and getattr(sample, 'pack_data', None):
        app.select_tab('sample')
        sample.target_var.set('齿轮  gear')
        sample.qty_var.set('10')
        sample.do_plan()
        assert sample.last_res is not None
        assert sample.last_res.total_buildings > 0
        parts.append('sample 新增 %d 座' % sample.last_res.total_buildings)
    shapez_tab = app.tabs.get('shapez')
    if shapez_tab is not None:
        shapez_tab.code_var.set('CrCgCgCr')
        shapez_tab.do_solve()
        parts.append('shapez ok')
    root.update_idletasks()
    if tab is not None:
        tab.import_state(tab.export_state())
    root.destroy()
    msg = '自检通过：' + '，'.join(parts) if parts else '自检未找到可验证的页签'
    _selftest_log(msg)
    print(msg)
    return 0


def main():
    if '--selftest' in sys.argv:
        return run_selftest()
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
