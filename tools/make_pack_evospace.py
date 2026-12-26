#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build experimental packs/evospace.json from MIT data in doubleaxe/daxfb-calculator.

Source snapshot: data/_dl/evospace_data.json (parsed community export of Evospace).
Rate modeling follows upstream data/evospace/calculator/calculator.ts:
  per second = count * unitMul * 1.5^tierDiff * 20 / Ticks
  per minute = count * unitMul * 1.5^tierDiff * 1200 / Ticks
Only player production recipes are included; building blueprints (Constructor/Deconstructor)
and resource-only conversions are excluded. This is an English-only provisional pack.
"""
import json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', '_dl', 'evospace_data.json')
OUT = os.path.join(ROOT, 'packs', 'evospace.json')
SKIP_DICTS = {'DeconstructorBaseRecipeDictionary', 'ConstructorBaseRecipeDictionary'}

def main():
    d = json.load(open(SRC, encoding='utf-8'))
    raw_items = {x['Name']: x for x in d['Items']}
    # production recipes = real item inputs AND real item outputs; exclude build/deconstruct blueprints
    selected = []
    skipped_build = skipped_util = 0
    for dic in d['Recipes']:
        dn = dic['Name']
        if dn in SKIP_DICTS:
            skipped_build += len(dic.get('Recipes', [])); continue
        for r in dic.get('Recipes', []):
            if r.get('Input') and r.get('Output'):
                selected.append((dn, r))
            else:
                skipped_util += 1
    used_dicts = sorted({dn for dn, _ in selected})
    machines = collections.defaultdict(list)
    for it in d['Items']:
        rec = it.get('Recipe') or {}
        dn = rec.get('RecipeDictionary')
        if dn in used_dicts:
            machines[dn].append((rec.get('Tier') or 0, it['Name'], it.get('Label') or it['Name']))
    used_item_ids = sorted({x['Name'] for _, r in selected for x in r['Input'] + r['Output']})
    items = {}
    for iid in used_item_ids:
        it = raw_items[iid]; label = it.get('Label') or iid
        # No official/community zh names used here: keep English as explicit untranslated fallback (hasZh=false because no CJK).
        items[iid] = {'zh': label, 'en': label, 'evospace_tag': it.get('Tag'), 'evospace_class': it.get('Class'), 'unit_mul': it.get('UnitMul', 1)}
    units = []
    for dn in used_dicts:
        ms = sorted(machines[dn])
        start_tier = min(t for t, _, _ in ms)
        recs = [r for nm, r in selected if nm == dn]
        for tier, machine_id, machine_label in ms:
            diff = max(0, tier - start_tier)
            speed = 1.5 ** diff
            for r in recs:
                ticks = float(r.get('Ticks') or 0)
                if ticks <= 0: continue
                factor = 1200.0 * speed / ticks  # per minute
                def amounts(ll):
                    out = {}
                    for io in ll:
                        iid = io['Name']; mul = float((raw_items.get(iid) or {}).get('UnitMul') or 1)
                        out[iid] = round(out.get(iid, 0.0) + float(io.get('Count', 0)) * mul * factor, 6)
                    return out
                inp, out = amounts(r['Input']), amounts(r['Output'])
                out_names = ' + '.join((raw_items.get(x['Name'], {}).get('Label') or x['Name']) for x in r['Output'])
                units.append({
                    'id': machine_id + '::' + r['Name'], 'building': machine_id,
                    'label_zh': machine_label + ' – ' + r['Name'], 'label_en': machine_label + ' – ' + r['Name'],
                    'input': inp, 'output': out, 'construction': {}, 'power': 0.0,
                    'machine_tier': tier, 'tier_diff': diff, 'speed_factor': speed,
                    'recipe_name': r['Name'], 'recipe_dictionary': dn, 'ticks': ticks,
                    'resource_input_ignored': r.get('ResourceInput'),
                })
    pack = {
        'key': 'evospace', 'title': 'Evospace', 'title_en': 'Evospace', 'data_version': 'community parsed dataset · version19',
        'features': {'construction': False, 'power': False, 'map': False, 'rate_unit': '每分'},
        'notes': [
            '实验性数据包：来源 doubleaxe/daxfb-calculator（MIT）的 data/evospace/parsed/data.json（社区解析 version19），原始快照 data/_dl/evospace_data.json。',
            '原始54个配方字典/714项中：剔除 Constructor/Deconstructor 建筑蓝图 %d 条与无物品投入或产出的资源转换 %d 条；保留 %d 条生产配方、%d 个物料物品、%d 台机器，并按机器档位展开为 %d 个产线单元。' % (skipped_build, skipped_util, len(selected), len(items), sum(len(machines[x]) for x in used_dicts), len(units)),
            '产速按上游 calculator.ts：count*unitMul*1.5^(machineTier-startTier)*20/Ticks 每秒（×60 得到每分）。机器档位作为不同可选建筑单元；蓝图标为每种机器档位，当前无图标。',
            '仅英文 Label，无可靠官方中文译名：中文列保留英文原文并明确标为未汉化，不做机翻；界面以英文显示。电力/热/动能、建筑造价、科技解锁、流体容量与部分 ResourceInput/ResourceOutput 均未建模；这是实验性配平参考，不等于完整游戏模拟。',
        ],
        'items': items, 'buildings': {m[1]: {'zh': m[2], 'en': m[2], 'tier': m[0]} for ms in machines.values() for m in ms}, 'units': units, 'goals': {},
    }
    with open(OUT, 'w', encoding='utf-8') as f: json.dump(pack, f, ensure_ascii=False, indent=1)
    print('wrote', OUT); print('items=%d machines=%d baseRecipes=%d units=%d skippedBuild=%d skippedUtility=%d' % (len(items), len(pack['buildings']), len(selected), len(units), skipped_build, skipped_util))

if __name__ == '__main__': main()
