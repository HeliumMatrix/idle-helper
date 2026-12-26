# -*- coding: utf-8 -*-
"""Offscreen UI smoke matrix for the C++/Qt prototype (read-only, renders into a temp dir by default).

Usage:
    python tools/ui_smoke.py [--exe <fbc_qt.exe>] [--out <dir>] [--quick]
Checks exit code, PNG readability, non-trivial colour count and writes report.json. Screenshots are for human review.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exe', default=os.path.join(ROOT, 'cpp', 'build', 'mingw', 'fbc_qt.exe'))
    ap.add_argument('--out', default=os.path.join(tempfile.gettempdir(), 'fbc_ui_smoke'))
    ap.add_argument('--quick', action='store_true')
    args = ap.parse_args()
    exe, out = os.path.abspath(args.exe), os.path.abspath(args.out)
    if not os.path.exists(exe):
        print('missing executable:', exe, file=sys.stderr); return 2
    os.makedirs(out, exist_ok=True)
    cases = [
        ('main_dsp_100_light', ['--pack', 'dsp', '--theme', 'light', '--scale', '100', '--screenshot', 'main_dsp_100_light.png']),
        ('main_dsp_125_dark', ['--pack', 'dsp', '--theme', 'dark', '--scale', '125', '--screenshot', 'main_dsp_125_dark.png']),
        ('main_foundry_100_light', ['--pack', 'foundry', '--theme', 'light', '--scale', '100', '--screenshot', 'main_foundry_100_light.png']),
        ('main_mindustry_merged_100_light', ['--pack', 'mindustry-erekir', '--theme', 'light', '--scale', '100', '--screenshot', 'main_mindustry_merged_100_light.png']),
        ('flow_dsp_100_dark', ['--pack', 'dsp', '--view', 'sankey', '--theme', 'dark', '--scale', '100', '--screenshot', 'flow_dsp_100_dark.png']),
        ('book_dsp_grid_100_light', ['--pack', 'dsp', '--dialog-screenshot', 'book_dsp_grid_100_light.png', '--book-view', 'grid', '--theme', 'light', '--scale', '100']),
        ('book_foundry_list_125_dark', ['--pack', 'foundry', '--dialog-screenshot', 'book_foundry_list_125_dark.png', '--theme', 'dark', '--scale', '125']),
        ('prefs_appearance_100_light', ['--settings-screenshot', 'prefs_appearance_100_light.png', '--settings-tab', '0', '--theme', 'light', '--scale', '100']),
        ('prefs_shortcuts_100_light', ['--settings-screenshot', 'prefs_shortcuts_100_light.png', '--settings-tab', '1', '--theme', 'light', '--scale', '100']),
        ('prefs_about_100_light', ['--settings-screenshot', 'prefs_about_100_light.png', '--settings-tab', '2', '--theme', 'light', '--scale', '100']),
    ]
    if not args.quick:
        cases += [
            ('main_dsp_160_dark', ['--pack', 'dsp', '--theme', 'dark', '--scale', '160', '--screenshot', 'main_dsp_160_dark.png']),
            ('main_foundry_125_light', ['--pack', 'foundry', '--theme', 'light', '--scale', '125', '--screenshot', 'main_foundry_125_light.png']),
            ('flow_foundry_125_light', ['--pack', 'foundry', '--view', 'sankey', '--theme', 'light', '--scale', '125', '--screenshot', 'flow_foundry_125_light.png']),
            ('book_dsp_grid_125_dark', ['--pack', 'dsp', '--dialog-screenshot', 'book_dsp_grid_125_dark.png', '--book-view', 'grid', '--theme', 'dark', '--scale', '125']),
            ('prefs_shortcuts_125_dark', ['--settings-screenshot', 'prefs_shortcuts_125_dark.png', '--settings-tab', '1', '--theme', 'dark', '--scale', '125']),
            ('prefs_about_125_light', ['--settings-screenshot', 'prefs_about_125_light.png', '--settings-tab', '2', '--theme', 'light', '--scale', '125']),
        ]
    try:
        from PIL import Image
    except Exception as e:
        print('Pillow is required for image sanity checks:', e, file=sys.stderr); return 2
    env = dict(os.environ); env['QT_QPA_PLATFORM'] = 'offscreen'; env['PYTHONUTF8'] = '1'
    qt = r'D:/devtools/Qt/6.8.3/mingw_64/bin'; mingw = r'D:/devtools/Qt/Tools/mingw1310_64/bin'
    if os.path.isdir(qt): env['PATH'] = mingw + os.pathsep + qt + os.pathsep + env.get('PATH', '')
    report = []
    ok_all = True
    for name, extra in cases:
        png = os.path.join(out, name + '.png')
        if os.path.exists(png): os.remove(png)
        t = time.time()
        try:
            argv = [os.path.join(out, a) if a.lower().endswith('.png') else a for a in extra]
            cp = subprocess.run([exe] + argv, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
            code = cp.returncode; err = cp.stderr.decode('utf-8', 'replace').strip()[:300]
        except subprocess.TimeoutExpired:
            code, err = -999, 'timeout'
        row = {'case': name, 'exit': code, 'png': png, 'ok': False, 'error': err}
        if code == 0 and os.path.exists(png):
            try:
                im = Image.open(png).convert('RGB')
                cols = im.getcolors(maxcolors=2_000_000)
                ncolors = len(cols) if cols is not None else 2_000_000
                row.update({'width': im.width, 'height': im.height, 'colors': ncolors, 'bytes': os.path.getsize(png)})
                row['ok'] = im.width >= 300 and im.height >= 200 and ncolors >= 32
            except Exception as e:
                row['error'] = 'image: ' + str(e)
        row['seconds'] = round(time.time() - t, 2)
        ok_all = ok_all and row['ok']
        report.append(row)
        print('%-34s %s exit=%s %sx%s colors=%s' % (name, 'OK' if row['ok'] else 'FAIL', row['exit'], row.get('width', '-'), row.get('height', '-'), row.get('colors', '-')), flush=True)
    with open(os.path.join(out, 'report.json'), 'w', encoding='utf-8') as f:
        json.dump({'ok': ok_all, 'exe': exe, 'out': out, 'cases': report}, f, ensure_ascii=False, indent=1)
    print('UI_SMOKE', 'PASS' if ok_all else 'FAIL', 'cases=%d' % len(report), 'out=' + out)
    return 0 if ok_all else 1

if __name__ == '__main__':
    sys.exit(main())
