# -*- coding: utf-8 -*-
"""从 FOUNDRY 的 StreamingAssets/Templates 提取配方数据，生成顾问用的数据包。

模板是游戏自带的 YAML：CraftingRecipe / ItemTemplate / BuildableObjectTemplate。
名字从 gettext .mo 取（zh-CN 优先，缺了用 en）。
"""
import gettext
import json
import os
import re
import sys

import yaml

GAME = r'D:\software\Games\Steam\steamapps\common\FOUNDRY\foundry_Data\StreamingAssets'
TPL = os.path.join(GAME, 'Templates')
LOCALE = os.path.join(GAME, 'locale')
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'data', 'foundry_raw.json')


def load_mo(path):
    try:
        t = gettext.GNUTranslations(open(path, 'rb'))
        return {k: v for k, v in t._catalog.items() if isinstance(k, str) and isinstance(v, str)}
    except Exception as e:
        print('!! 读不了', path, e)
        return {}


def key_of(tpl, ident, suffix='NAME'):
    # locale 键会把 id 开头的下划线去掉：_base_x -> BASE_X
    clean = ident.upper().lstrip('_').replace('-', '_')
    return ('%s_%s_%s' % (tpl, clean, suffix))


def name_from(zh, en, tpl, ident):
    """名字优先级：同 id 的物品名 > 建筑 NAMEOVERRIDE > 建筑 NAME。"""
    for t in (('ITEMTEMPLATE', 'NAME'), (tpl, 'NAMEOVERRIDE'), (tpl, 'NAME')):
        k = key_of(t[0], ident, t[1])
        if k in zh and zh[k]:
            return zh[k], (en.get(k) or '')
    return None, None


def res_name_from(zh, en, ident):
    """资源名：物品 / 元素（液体气体）/ 液体模板。"""
    for tpl in ('ITEMTEMPLATE', 'ELEMENTTEMPLATE', 'LIQUIDTEMPLATE'):
        k = key_of(tpl, ident, 'NAME')
        if k in zh and zh[k]:
            return zh[k], (en.get(k) or '')
    return None, None


def load_dir(kind):
    d = os.path.join(TPL, kind)
    out = {}
    if not os.path.isdir(d):
        return out
    for fn in os.listdir(d):
        if not fn.endswith('.yaml'):
            continue
        try:
            doc = yaml.safe_load(open(os.path.join(d, fn), encoding='utf-8'))
        except Exception as e:
            print('!! YAML 失败', fn, e)
            continue
        if not isinstance(doc, dict) or kind not in doc:
            continue
        for ident, body in doc[kind].items():
            if isinstance(body, dict):
                out[ident] = body
    return out


def main():
    zh = load_mo(os.path.join(LOCALE, 'zh-CN', 'LC_MESSAGES', 'foundry_templates-zh-CN.mo'))
    en = load_mo(os.path.join(LOCALE, 'en', 'LC_MESSAGES', 'foundry_templates-en.mo'))
    print('locale: zh %d / en %d' % (len(zh), len(en)))

    recipes = load_dir('CraftingRecipe')
    items = load_dir('ItemTemplate')
    builds = load_dir('BuildableObjectTemplate')
    elements = load_dir('ElementTemplate')
    liquids = load_dir('LiquidTemplate')
    print('模板: 配方 %d / 物品 %d / 建筑 %d' % (len(recipes), len(items), len(builds)))

    # 建筑构造材料：模板里若有 identifier+amount 的列表就当成建造料
    def guess_cost(body):
        for k, v in body.items():
            if not isinstance(v, list) or not v:
                continue
            if all(isinstance(x, dict) and 'identifier' in x and 'amount' in x for x in v):
                if any(w in k.lower() for w in ('cost', 'build', 'ingredient')):
                    return {x['identifier']: x['amount'] for x in v}
        return {}

    # 建筑：名字 + 可接配方的标签
    bmeta = {}
    for bid, b in builds.items():
        zh_name, en_name = name_from(zh, en, 'BUILDABLEOBJECTTEMPLATE', bid)
        tags = b.get('producer_recipeType_tags') or []
        try:
            speed = float(b.get('producer_recipeTimeModifier_str') or 1)
        except (TypeError, ValueError):
            speed = 1.0
        bmeta[bid] = {
            'name_zh': zh_name or b.get('nameOverride') or bid,
            'name_en': en_name or '',
            'type': b.get('type'),
            'tags': tags,
            'size': [b.get('size', {}).get('x'), b.get('size', {}).get('y')],
            'power_type': b.get('powerSubType'),
            'cost': guess_cost(b),
            'speed': speed if speed > 0 else 1.0,
        }

    # 配方自带英文名（_base_xf_plates_t3 这类内部 id 在物品表里没有名字）
    recipe_name = {rid: (r.get('name') or '') for rid, r in recipes.items()}

    # 配方 -> 单元（建筑×配方）
    units = []
    no_build = []
    for rid, r in recipes.items():
        ins = {x['identifier']: x.get('amount', 1) for x in (r.get('input_data') or [])
               if isinstance(x, dict) and x.get('identifier')}
        outs = {x['identifier']: x.get('amount', 1) for x in (r.get('output_data') or [])
                if isinstance(x, dict) and x.get('identifier')}
        # 元素（液体/气体）输入输出：字段是 amount_str，和物品一样按单次配方计
        for src, dst in ((r.get('inputElemental_data'), ins),
                         (r.get('outputElemental_data'), outs)):
            for x in (src or []):
                if not isinstance(x, dict) or not x.get('identifier'):
                    continue
                try:
                    amt = float(x.get('amount_str') or x.get('amount') or 0)
                except (TypeError, ValueError):
                    continue
                if amt:
                    dst[x['identifier']] = amt
        if not outs:
            continue
        t = float(r.get('timeMs') or 0)
        if t <= 0:
            continue
        tags = set(r.get('tags') or [])
        hosts = [bid for bid, m in bmeta.items() if m['type'] == 'Producer'
                 and tags and tags & set(m['tags'])]
        if not hosts:
            no_build.append(rid)
            continue
        item_zh, _ = name_from(zh, en, 'ITEMTEMPLATE', rid)
        if not item_zh:
            item_zh = recipe_name.get(rid) or rid
        for bid in hosts:
            # 机器档位：producer_recipeTimeModifier_str 就是速度倍率（I=1 / II=1.5 / III=2 …）
            speed = bmeta[bid].get('speed') or 1.0
            per = 60000.0 / t * speed
            units.append({
                'id': '%s::%s' % (bid, rid),
                'building': bid,
                'recipe': rid,
                'label_zh': '%s－%s' % (bmeta[bid]['name_zh'], item_zh or rid),
                'input': {k: v * per for k, v in ins.items()},
                'output': {k: v * per for k, v in outs.items()},
                'construction': dict(bmeta[bid].get('cost') or {}),
                'power': 0,
                'rate_per_min': per,
                'speed': speed,
            })

    # 名字表覆盖物品 + 元素/液体 + 配方产物（有些配方产物只有配方名）
    all_ids = set(items) | set(elements) | set(liquids)
    for u in units:
        all_ids.update(u['input'])
        all_ids.update(u['output'])
    item_names = {}
    for iid in all_ids:
        zh_name, en_name = res_name_from(zh, en, iid)
        if not zh_name and iid in recipes:
            zh_name = recipe_name.get(iid) or None
        body = items.get(iid) or {}
        item_names[iid] = {'zh': zh_name or iid, 'en': en_name or '',
                           'icon': body.get('icon_identifier') or ''}

    out = {
        'source': 'FOUNDRY StreamingAssets/Templates (YAML) + locale .mo',
        'buildings': bmeta,
        'items': item_names,
        'units': units,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('单元 %d 个（建筑×配方）；无匹配建筑的配方 %d 个' % (len(units), len(no_build)))
    print('已写', OUT)
    for u in units[:3]:
        print('  %-50s in=%s out=%s' % (u['label_zh'][:40], u['input'], u['output']))
    print('无匹配样例:', no_build[:5])


if __name__ == '__main__':
    main()
