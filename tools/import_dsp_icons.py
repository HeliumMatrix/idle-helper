# -*- coding: utf-8 -*-
"""Import real DSP inventory / building icons from the pinned dsp-calc icon snapshot.

Upstream: https://github.com/antian369/dsp-calc (MulanPSL-2.0), commit ef52e2b8f596
Files: data/_dl/dsp_calc_icons/Vanilla/*.png (80x80 RGBA, copied verbatim from upstream icon/Vanilla)
Mapping: data/_dl/dsp_vanilla.json items[].IconName (game item/building id -> logical icon name)

Writes icons/dsp/<id>.png for every item, building and produced-unit building referenced by packs/dsp.json,
and updates icons/sources.json + docs/icon_provenance.json attribution for these entries.
"""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', '_dl', 'dsp_calc_icons', 'Vanilla')
VANILLA = os.path.join(ROOT, 'data', '_dl', 'dsp_vanilla.json')
PACK = os.path.join(ROOT, 'packs', 'dsp.json')
OUT = os.path.join(ROOT, 'icons', 'dsp')
SOURCE_TAG = 'dsp-calc-icon:Vanilla'

def main():
    pack = json.load(open(PACK, encoding='utf-8'))
    vanilla = json.load(open(VANILLA, encoding='utf-8-sig'))
    mapping = {}
    for it in vanilla.get('items') or []:
        name = it.get('IconName')
        if name:
            mapping[str(it['ID'])] = name
    # Every item, every building record, and every building actually used by a unit.
    wanted = {}
    for iid in list(pack['items']) + list(pack['buildings']) + [u['building'] for u in pack['units']]:
        wanted[iid] = mapping.get(iid)
    missing = [i for i, n in wanted.items() if not n or not os.path.exists(os.path.join(SRC, n + '.png'))]
    if missing:
        print('missing upstream icons for:', missing[:20], file=sys.stderr)
        return 1
    os.makedirs(OUT, exist_ok=True)
    for iid, name in sorted(wanted.items()):
        shutil.copyfile(os.path.join(SRC, name + '.png'), os.path.join(OUT, iid + '.png'))
    for meta_name in ('icons/sources.json', 'docs/icon_provenance.json'):
        p = os.path.join(ROOT, meta_name)
        if not os.path.exists(p):
            continue
        data = json.load(open(p, encoding='utf-8'))
        d = data.setdefault('dsp', {})
        for iid in sorted(wanted):
            d[iid] = SOURCE_TAG
        json.dump(data, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # provenance ledger (source name -> count) kept in step with the importer
    ledger_path = os.path.join(ROOT, 'docs', 'icon_provenance.json')
    ledger = json.load(open(ledger_path, encoding='utf-8'))
    ledger['dsp'] = {iid: SOURCE_TAG for iid in sorted(wanted)}
    json.dump(ledger, open(ledger_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DSP icons imported:', len(wanted), '(items %d, buildings %d)' % (len(pack['items']), len(pack['buildings'])))
    return 0

if __name__ == '__main__':
    sys.exit(main())
