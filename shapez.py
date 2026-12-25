# -*- coding: utf-8 -*-
"""Shapez 形状求解器（支持混合象限）。

形状码：每个象限两字符（形状+颜色），"--" 表示空；层与层用 ":" 分隔。
例：CuCuCuCu = 四个象限都是无色的圆；CrCrCrCr = 全红圆。

支持求解的目标：
- 单色整层（取基础形状 + 上色）
- 半层（切一半 + 丢弃另一半）
- 左右或上下两色（切割 + 分别上色 + 叠合）
- 多层（逐层求解后叠放，最多 4 层；各层形状类型可以不同）

支持任意混合：四象限可以是不同形状/颜色，求解器会把每层拆成
「整层 / 半层 / 四分之一块」分别制作，再用叠放器合并（不重叠的象限合并到同一层）。
多层形状（最多 4 层）逐层叠放成阶梯层。

操作原语：取形状、旋转、切割、上色、叠放。
"""
import re
import sys

TYPES = {'C': '圆', 'S': '方', 'R': '长条', 'W': '风车'}
COLORS = {'u': '无色', 'r': '红', 'g': '绿', 'b': '蓝', 'c': '青',
          'm': '品红', 'y': '黄', 'w': '白', 'k': '黑', 'p': '紫', 'o': '橙'}

TOKEN_RE = re.compile(r'^([CSRW])([urgbcmywkpo])$')


class ShapeError(ValueError):
    pass


def parse(code):
    """形状码 -> [[TL, TR, BR, BL], ...]，每个 token 是 'Cu' 或 '--'。"""
    if not code or not isinstance(code, str):
        raise ShapeError('形状码为空')
    layers = []
    for part in code.split(':'):
        toks = [part[i:i + 2] for i in range(0, len(part), 2)]
        if len(toks) != 4:
            raise ShapeError('每层必须有 4 个象限：%s' % part)
        norm = []
        for t in toks:
            if t == '--':
                norm.append('--')
                continue
            m = TOKEN_RE.match(t)
            if not m:
                raise ShapeError('无法识别的象限：%s' % t)
            norm.append(t)
        layers.append(norm)
    if len(layers) > 4:
        raise ShapeError('最多支持 4 层')
    return layers


def describe(code):
    layers = parse(code)
    rows = []
    for i, layer in enumerate(layers):
        types = {t[0] for t in layer if t != '--'}
        colors = {t[1] for t in layer if t != '--'}
        rows.append('第%d层：%d 个象限，形状 %s，颜色 %s'
                    % (i + 1, sum(1 for t in layer if t != '--'),
                       '/'.join(TYPES.get(t, t) for t in types) or '无',
                       '/'.join(COLORS.get(c, c) for c in colors) or '无'))
    return rows


def _half(layer, which):
    """取半层：left/right/top/bottom，返回 4 象限列表。"""
    tl, tr, br, bl = layer
    if which == 'top':
        return [tl, tr, '--', '--']
    if which == 'bottom':
        return ['--', '--', br, bl]
    if which == 'left':
        return [tl, '--', '--', bl]
    return ['--', tr, br, '--']


def _uniform(tokens):
    vals = [t for t in tokens if t != '--']
    return vals[0] if vals and len(set(vals)) == 1 else None


QUADRANTS = ('左上', '右上', '右下', '左下')
HALVES = (
    ({0, 3}, 'left'), ({1, 2}, 'right'),
    ({0, 1}, 'top'), ({2, 3}, 'bottom'),
)


def _piece_title(token, quads):
    typ, col = token[0], token[1]
    name = TYPES.get(typ, typ)
    color = COLORS.get(col, col)
    return '%s%s块（%s）' % (color if col != 'u' else '', name,
                           '、'.join(QUADRANTS[q] for q in sorted(quads)))


def _cut_half_ops(quads):
    """把整层切成指定半层所需的旋转与切割指令。"""
    for half, where in HALVES:
        if quads == half:
            if where == 'left':
                return ['切割，保留左半']
            if where == 'right':
                return ['切割，保留右半']
            if where == 'top':
                return ['顺时针旋转 90°（让上半变成左右方向）',
                        '切割，保留右半', '逆时针旋转 90° 复位']
            return ['顺时针旋转 90°（让下半变成左右方向）',
                    '切割，保留左半', '逆时针旋转 90° 复位']
    return []


def _quarter_ops(quads):
    q = next(iter(quads))
    ops = []
    if q in (0, 3):   # 左上 / 左下：先保留左半
        ops.append('切割，保留左半（含目标象限）')
    else:             # 右上 / 右下：先保留右半
        ops.append('切割，保留右半（含目标象限）')
    ops += ['旋转 90°（把目标象限转到可再切的位置）',
            '再切割一次，只保留目标象限（四分之一块）',
            '把这块转回标准方向']
    return ops


def split_piece(quads):
    """把一组象限拆成能直接切出的块：整层 / 半层 / 四分之一。"""
    quads = set(quads)
    if not quads:
        return []
    if len(quads) == 4:
        return [quads]
    if len(quads) == 3:
        # 三缺一：优先用一个半层 + 一个四分之一
        for half, _where in HALVES:
            if half <= quads:
                rest = quads - half
                return [half] + [{q} for q in sorted(rest)]
    for half, _where in HALVES:
        if half <= quads:
            rest = quads - half
            if rest:
                return [half] + [{q} for q in sorted(rest)]
            return [half]
    return [{q} for q in sorted(quads)]


def solve_layer(layer):
    """返回 (用到的形状类型集合, 操作列表)。支持混合形状/颜色象限。"""
    groups = {}
    for i, token in enumerate(layer):
        if token != '--':
            groups.setdefault(token, set()).add(i)
    if not groups:
        return set(), []
    pieces = []
    for token in sorted(groups):
        for quads in split_piece(groups[token]):
            pieces.append((token, quads))
    script = []
    for token, quads in pieces:
        typ, col = token[0], token[1]
        if len(pieces) > 1:
            script.append('--- 拼块：%s ---' % _piece_title(token, quads))
        script.append('取基础形状 %s' % TYPES.get(typ, typ))
        if col != 'u':
            script.append('上色 %s' % COLORS.get(col, col))
        if len(quads) < 4:
            script.extend(_quarter_ops(quads) if len(quads) == 1
                          else _cut_half_ops(quads))
    if len(pieces) > 1:
        script.append('把以上 %d 块依次叠放（叠放器：空着的象限会合并到同一层）'
                      '（叠放器）' % len(pieces))
    return {token[0] for token in groups}, script


def solve(code):
    """返回操作脚本（字符串列表）。支持 1~4 层、混合形状/颜色象限。"""
    layers = parse(code)
    script = []
    prev_layer = None
    for i, layer in enumerate(layers):
        _types, ops = solve_layer(layer)
        script.append('--- 第%d层 ---' % (i + 1))
        if not ops:
            script.append('（空层，跳过）')
            continue
        script.extend(ops)
        if prev_layer is not None:
            script.append('把第%d层叠到第%d层上面（叠放器）'
                          % (i + 1, prev_layer + 1))
        prev_layer = i
    return script


def main():
    if len(sys.argv) < 2:
        print('用法: python shapez.py <形状码>')
        print('例: python shapez.py CrCgCrCg')
        return 1
    code = sys.argv[1]
    try:
        for line in describe(code):
            print(line)
        print()
        for line in solve(code):
            print(line)
    except ShapeError as e:
        print('无法求解：%s' % e)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
