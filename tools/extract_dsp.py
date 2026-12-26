# -*- coding: utf-8 -*-
"""DSP（戴森球计划）数据包：从 dsp-calc 的 Vanilla.json/Buildings.json 生成。

数据来源（MulanPSL-2.0 开源）：
    https://github.com/antian369/dsp-calc
文件放到 data/_dl/：
    dsp_vanilla.json   （recipes + items）
    dsp_buildings.json （建筑名与 itemId 对照）

已建模：机器速度与额定耗电取自 Vanilla.json items[].Speed / WorkEnergyPerTick（kW = ×60/1000）。
仍未建模：增产剂（Proliferator）未参与核心计划；建筑造价上游未提供，继续显示 — 而不是 0。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DL = os.path.join(ROOT, 'data', '_dl')
OUT = os.path.join(ROOT, 'packs', 'dsp.json')


# 各机器的制造速度（DSP 基础版）
MACHINE_SPEED = {
    2302: 1.0,   # 电弧熔炉
    2315: 2.0,   # 位面熔炉
    2319: 3.0,   # 负熵熔炉
    2303: 0.75,  # 制造台 Mk.I
    2304: 1.0,   # 制造台 Mk.II
    2305: 1.5,   # 制造台 Mk.III
    2318: 2.0,   # 重组式制造台
    2309: 1.0,   # 化工厂
    2317: 2.0,   # 量子化工厂
    2308: 1.0,   # 原油精炼厂
    2310: 1.0,   # 微型粒子对撞机
    2314: 1.0,   # 分馏塔
    2301: 1.0,   # 采矿机
    2316: 1.0,   # 大型采矿机
    2306: 1.0,   # 抽水站
    2307: 1.0,   # 原油萃取站
    2105: 1.0,   # 轨道采集器
    2208: 1.0,   # 射线接收站
    2901: 1.0,   # 矩阵研究站
    2902: 1.0,   # 自演化研究站
}


def load(name):
    with open(os.path.join(DL, name), 'rb') as f:
        return json.loads(f.read().decode('utf-8-sig'))


def main():
    vanilla = load('dsp_vanilla.json')
    buildings = load('dsp_buildings.json').get('buildings') or {}

    item_names = {}
    for it in vanilla.get('items') or []:
        item_names[int(it['ID'])] = it.get('Name') or str(it['ID'])
    bld_names = {}
    for name, meta in buildings.items():
        iid = meta.get('itemId')
        if iid:
            bld_names[int(iid)] = name
    # Buildings.json 没收录的加工方方块：按游戏内常识补名
    fallback = {
        2105: '轨道采集器',
        2207: '能量枢纽', 2208: '射线接收站', 2209: '能量枢纽',
        2301: '采矿机', 2306: '抽水站', 2307: '原油萃取站',
        2314: '分馏塔', 2316: '大型采矿机',
    }
    for fid, name in fallback.items():
        bld_names.setdefault(fid, name)

    # Building power/speed metadata: WorkEnergyPerTick is energy per 60Hz tick; ×60/1000 gives kW.
    item_meta = {}
    for it in vanilla.get('items') or []:
        item_meta[int(it['ID'])] = it

    items, units = {}, []
    for rec in vanilla.get('recipes') or []:
        t = float(rec.get('TimeSpend') or 0)
        if t <= 0:
            continue
        facs = rec.get('Factories') or []
        if not facs:
            continue
        ins = dict(zip([int(x) for x in rec.get('Items') or []],
                       [float(x) for x in rec.get('ItemCounts') or []]))
        outs = dict(zip([int(x) for x in rec.get('Results') or []],
                        [float(x) for x in rec.get('ResultCounts') or []]))
        if not outs:
            continue
        # DSP 时间单位是 tick，60 tick = 1 秒 -> 每分钟产量 = count * 3600 / TimeSpend * 机器速度
        for fac in facs:
            fac = int(fac)
            # 建筑 0/1 是沙盒/作弊用的"无中生有"配方（可以直接产任何物品），
            # 不能进正常产线图，否则规划器会直接"变"出成品
            if fac in (0, 1):
                continue
            meta = item_meta.get(fac, {})
            speed = float(meta.get('Speed') or MACHINE_SPEED.get(fac, 1.0))
            power_kw = round(float(meta.get('WorkEnergyPerTick') or 0.0) * 60.0 / 1000.0, 6)
            per_min = 3600.0 / t * speed
            ins_m = {str(k): round(v * per_min, 6) for k, v in ins.items()}
            outs_m = {str(k): round(v * per_min, 6) for k, v in outs.items()}
            for k in list(ins_m) + list(outs_m):
                kk = int(k)
                items.setdefault(k, {'zh': item_names.get(kk, k), 'en': None})
            units.append({
                'id': '%d::%d' % (fac, int(rec['ID'])),
                'building': str(fac),
                'label_zh': '%s－%s' % (bld_names.get(fac, str(fac)),
                                       rec.get('Name') or rec['ID']),
                'input': ins_m,
                'output': outs_m,
                'construction': {},
                # Rated equipment consumption (kW); core power = negative = consuming. Generators/grid losses are not modeled.
                'power': (-power_kw if power_kw > 0.0 else 0.0),
                'rated_power_kw': power_kw,
                'machine_speed': speed,
                # 可喷增产剂的等级：0 = 不能喷（采矿/无中生有配方）
                'proliferate_level': int(rec.get('Proliferator') or 0),
            })

    pack = {
        'key': 'dsp',
        'title': '戴森球计划 DSP',
        'title_en': 'DSP',
        'features': {'construction': False, 'power': True, 'map': False,
                     'rate_unit': '每分'},
        'notes': ['数据来自 dsp-calc 开源数据集（MulanPSL-2.0）；物品/建筑图标来自同一上游 icon/Vanilla 图标集',
                  '机器速度取自上游 items[].Speed：制造台 Mk.I 0.75 / Mk.II 1 / Mk.III 1.5 / 重组 3；'
                  '电弧 1 / 位面 2 / 负熵 3；化工 1 / 量子化工 2',
                  '电力已建模：仅计生产设备的额定耗电（WorkEnergyPerTick×60/1000 kW，自耗为负）；发电设备、电网与待机损耗未建模',
                  '建材造价上游未提供，继续显示 —；副产物为额定产能下的理论富余量，不计入供给'],
        'items': items,
        'buildings': {str(k): {'zh': v,
                              **({'power_kw': round(float(item_meta[int(k)].get('WorkEnergyPerTick') or 0.0) * 60.0 / 1000.0, 6)} if int(k) in item_meta and 'WorkEnergyPerTick' in item_meta[int(k)] else {}),
                              **({'speed': float(item_meta[int(k)].get('Speed'))} if int(k) in item_meta and item_meta[int(k)].get('Speed') is not None else {})}
                      for k, v in sorted(bld_names.items())},
        'units': units,
        'goals': {},
        # 增产剂：生产模式只加产出，速度模式输入输出同时放大
        'modifiers': [
            # level + requires：只对"可喷增产剂"的配方生效（采矿/无中生有 level=0）
            {'key': 'prod1', 'label_zh': '增产剂 I（生产 +12.5%）',
             'label_en': 'Proliferator I (+12.5% output)', 'output': 1.125,
             'requires': 'proliferate_level', 'level': 1,
             'note_zh': '增产剂喷涂成本未计；仅对可喷配方生效（采矿不可喷）',
             'note_en': 'Spray cost not modeled; only proliferable recipes'},

            {'key': 'prod2', 'label_zh': '增产剂 II（生产 +20%）',
             'label_en': 'Proliferator II (+20% output)', 'output': 1.2,
             'requires': 'proliferate_level', 'level': 2},
            {'key': 'prod3', 'label_zh': '增产剂 III（生产 +25%）',
             'label_en': 'Proliferator III (+25% output)', 'output': 1.25,
             'requires': 'proliferate_level', 'level': 3},
            {'key': 'speed3', 'label_zh': '增产剂 III（速度 +100%）',
             'label_en': 'Proliferator III (+100% speed)', 'speed': 2.0,
             'requires': 'proliferate_level', 'level': 3,
             'note_zh': '增产剂喷涂成本未计；仅对可喷配方生效（采矿不可喷）',
             'note_en': 'Spray cost not modeled; only proliferable recipes'},
        ],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(pack, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print('包已写:', OUT)
    print('物品 %d / 建筑 %d / 单元 %d'
          % (len(items), len(pack['buildings']), len(units)))


if __name__ == '__main__':
    main()
