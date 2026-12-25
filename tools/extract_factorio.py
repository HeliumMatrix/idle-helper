# -*- coding: utf-8 -*-
"""解析 Factorio 官方 factorio-data 的 recipe.lua，输出 data/factorio_raw.json。

用法：
    python tools/extract_factorio.py [recipe.lua 路径]

原理：用 lupa 执行 Lua，提供 data:extend 桩函数，把配方表收集出来。
"""
import json
import os
import sys

import lupa

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_LUA = os.path.join(ROOT, 'data', '_dl', 'factorio_recipe.lua')
OUT = os.path.join(ROOT, 'data', 'factorio_raw.json')


def lua_to_py(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    if isinstance(v, (list, tuple)):
        return [lua_to_py(x) for x in v]
    try:
        keys = list(v.keys())
    except Exception:
        return str(v)
    out = {}
    for k in keys:
        out[str(k)] = lua_to_py(v[k])
    # 纯数字键 -> 列表（Lua 数组）
    if out and all(k.isdigit() for k in out):
        return [out[k] for k in sorted(out, key=int)]
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_LUA
    lua = lupa.LuaRuntime(unpack_returned_tuples=True)
    collected = []

    data = lua.table()
    def extend(_self, t):
        try:
            for item in t.values():
                collected.append(lua_to_py(item))
        except Exception:
            pass
    data.extend = extend
    lua.globals().data = data

    src = open(path, encoding='utf-8', errors='replace').read()
    lua.execute(src)
    print('收集条目:', len(collected))

    recipes = []
    for r in collected:
        if r.get('type') != 'recipe':
            continue
        ins = r.get('ingredients') or []
        res = r.get('results') or []
        # 1.x 兼容：result / result_count
        if not res and r.get('result'):
            res = [{'name': r['result'], 'amount': r.get('result_count', 1)}]
        if not res:
            continue
        recipes.append({
            'name': r.get('name'),
            'ingredients': [{'name': i.get('name'), 'amount': i.get('amount', 1)}
                            for i in ins if isinstance(i, dict) and i.get('name')],
            'results': [{'name': i.get('name'), 'amount': i.get('amount', 1)}
                        for i in res if isinstance(i, dict) and i.get('name')],
            'time': r.get('energy_required', 0.5),
            'category': r.get('category') or ((r.get('categories') or ['crafting'])
                                               if isinstance(r.get('categories'), list) else ['crafting'])[0],
            'hidden': bool(r.get('hidden')),
        })
    print('配方:', len(recipes))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({'source': path, 'recipes': recipes}, open(OUT, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('已写', OUT)
    for r in recipes[:3]:
        print(' ', r['name'], r['ingredients'], '->', r['results'], r['time'], 's')


if __name__ == '__main__':
    main()
