# -*- coding: utf-8 -*-
"""从 Mindustry 开源仓库的 Blocks.java 提取加工方块配方 -> packs/mindustry.json。

数据源（GPLv3 开源项目）：
    https://raw.githubusercontent.com/Anuken/Mindustry/master/core/src/mindustry/content/Blocks.java

解析方式：扫描 new Xxx("id"){{ ... }}; 块，块里带 craftTime 与 outputItem 的
就当成一条"建筑×配方"。速率：Mindustry 的 craftTime 单位是 tick，60 tick = 1 秒。
液体输入（consumeLiquid）暂未纳入。
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', '_dl', 'mindustry_blocks.java')
OUT = os.path.join(ROOT, 'packs', 'mindustry.json')

BLOCK_RE = re.compile(r'new\s+(\w+)\("([\w-]+)"\)\{\{(.*?)\}\};', re.S)
CRAFT_TIME = re.compile(r'craftTime\s*=\s*([\d.]+)f?')
OUTPUT = re.compile(r'outputItem\s*=\s*new\s+ItemStack\(Items\.(\w+),\s*([\d.]+)\)')
CONSUME_ONE = re.compile(r'consumeItem\(Items\.(\w+),\s*([\d.]+)\)')
CONSUME_MANY = re.compile(r'consumeItems\s*\(with\(([^)]*)\)\)')
REQ = re.compile(r'requirements\(Category\.(\w+),\s*with\(([^)]*)\)\)')
POWER = re.compile(r'consumePower\(([\d.]+)f?\)')
LIQUID = re.compile(r'consumeLiquid\(Liquids\.(\w+),\s*([\d.]+)f?\)')
PAIR = re.compile(r'Items\.(\w+),\s*([\d.]+)')

# Blocks.java 用注释把「crafting」与「crafting - erekir」分开；这里列出会进入配方包的 Erekir 建筑 id（bid），其余默认 Serpulo。
# 注意正则捕获的 cls 是 Java 类名（GenericCrafter/HeatCrafter 等），不是唯一建筑，必须用 bid 判断。
EREKIR_BUILDINGS = {
    'silicon-arc-furnace', 'oxidation-chamber', 'carbide-crucible', 'slag-centrifuge',
    'surge-crucible', 'phase-synthesizer', 'heat-reactor',
}


def pairs(text):
    return {m.group(1): float(m.group(2)) for m in PAIR.finditer(text or '')}


def pretty(name):
    return ' '.join(w.capitalize() for w in str(name).split('-'))


def main():
    src = open(SRC, encoding='utf-8', errors='replace').read()
    units, items = [], {}
    for m in BLOCK_RE.finditer(src):
        cls, bid, body = m.group(1), m.group(2), m.group(3)
        ct = CRAFT_TIME.search(body)
        out = OUTPUT.search(body)
        if not ct or not out:
            continue
        ticks = float(ct.group(1))
        if ticks <= 0:
            continue
        per_sec = 60.0 / ticks
        outs = {out.group(1): float(out.group(2))}
        ins = {}
        for mm in CONSUME_ONE.finditer(body):
            ins[mm.group(1)] = float(mm.group(2))
        for mm in CONSUME_MANY.finditer(body):
            for k, v in pairs(mm.group(1)).items():
                ins[k] = ins.get(k, 0) + v
        # 液体输入：consumeLiquid 的速率是"每秒"，换算成每分钟
        for mm in LIQUID.finditer(body):
            name = 'liquid-' + mm.group(1)
            ins[name] = ins.get(name, 0) + float(mm.group(2)) * 60
        req = REQ.search(body)
        cost = pairs(req.group(2)) if req else {}
        pw = POWER.search(body)
        for k in list(ins) + list(outs) + list(cost):
            items.setdefault(k, {'en': pretty(k), 'zh': None})
        units.append({
            'id': '%s::%s' % (bid, cls),
            'building': bid,
            'label_zh': pretty(bid),
            'input': {k: round(v * per_sec, 4) for k, v in ins.items()},
            'output': {k: round(v * per_sec, 4) for k, v in outs.items()},
            'construction': cost,
            'power': -float(pw.group(1)) if pw else 0,
            'rate_per_min': per_sec * 60,
            'planet': 'erekir' if bid in EREKIR_BUILDINGS else 'serpulo',
        })
    pack = {
        'key': 'mindustry',
        'title': 'Mindustry 像素工厂',
        'title_en': 'Mindustry',
        'features': {'construction': True, 'power': True, 'map': False, 'rate_unit': '每分'},
        'notes': ['数据来自开源仓库 Blocks.java（GPLv3），英文名',
                  '速率按 60 tick = 1 秒换算',
                  '液体输入按每秒速率 ×60 计入（液体名以 liquid- 开头）',
                  '按 Blocks.java 的 crafting / crafting - erekir 分组标注 planet：serpulo 或 erekir，两星球不再混算'],
        'items': items,
        'buildings': {u['building']: {'zh': u['label_zh']} for u in units},
        'units': units,
        'goals': {},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(pack, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print('包已写:', OUT)
    print('物品 %d / 建筑 %d / 单元 %d' % (len(items), len(pack['buildings']), len(units)))
    for u in units[:4]:
        print('  %-26s in=%s out=%s' % (u['label_zh'], u['input'], u['output']))


if __name__ == '__main__':
    main()
