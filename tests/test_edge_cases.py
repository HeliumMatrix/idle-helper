#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""算法边界测试：环、自环、副产物、小数产量、异常输入。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import kernel  # noqa: E402
import planner  # noqa: E402
import sankey  # noqa: E402
import shapez  # noqa: E402


def pack_of(units, items=None):
    return {
        'key': 'edge',
        'title': '边界',
        'items': items or {},
        'buildings': {u['building']: {'zh': u['building']} for u in units},
        'units': units,
    }


CYCLE = pack_of([
    {'id': 'A', 'building': 'A', 'label_zh': 'A',
     'input': {'B': 1}, 'output': {'A': 1}, 'construction': {}, 'power': 0},
    {'id': 'B', 'building': 'B', 'label_zh': 'B',
     'input': {'A': 1}, 'output': {'B': 1}, 'construction': {}, 'power': 0},
])

SELF_LOOP = pack_of([
    {'id': 'X', 'building': 'X', 'label_zh': 'X',
     'input': {'X': 1}, 'output': {'X': 2}, 'construction': {}, 'power': 0},
])

BYPRODUCT = pack_of([
    {'id': 'U', 'building': 'U', 'label_zh': 'U',
     'input': {'ore': 3}, 'output': {'A': 1, 'B': 2},
     'construction': {}, 'power': 0},
])

FRACTION = pack_of([
    {'id': 'F', 'building': 'F', 'label_zh': 'F',
     'input': {'ore': 1}, 'output': {'half': 0.5}, 'construction': {}, 'power': 0},
])

MULTI = pack_of([
    {'id': 'slow', 'building': 'slow', 'label_zh': '慢',
     'input': {'ore': 2}, 'output': {'Y': 1}, 'construction': {}, 'power': 0},
    {'id': 'fast', 'building': 'fast', 'label_zh': '快',
     'input': {'ore': 5}, 'output': {'Y': 3}, 'construction': {}, 'power': 0},
])


class TestCycles(unittest.TestCase):
    def test_cycle_no_hang(self):
        res = planner.plan(*_tables(CYCLE), {'A': 1})
        self.assertIsNotNone(res)

    def test_cycle_plan_best(self):
        res = planner.plan_best(*_tables(CYCLE), {'A': 1})
        self.assertIsNotNone(res)

    def test_self_loop(self):
        res = planner.plan(*_tables(SELF_LOOP), {'X': 1})
        self.assertLessEqual(sum(res.builds.values()), 4)

    def test_chain_lines_cycle_truncated(self):
        res = planner.plan(*_tables(CYCLE), {'A': 1})
        self.assertTrue(isinstance(res.chains, list))


def _tables(pack):
    recipes, producers = kernel.build_tables(pack)
    return recipes, producers


def unpack_units(pack):
    return pack['units']


class TestByproduct(unittest.TestCase):
    def test_byproduct_output(self):
        res = planner.plan(*_tables(BYPRODUCT), {'B': 4})
        self.assertEqual(res.builds['U'], 2)

    def test_byproduct_recorded(self):
        # 目标 B：每座 U 顺带产 A 1，建 2 座 -> 副产物 A +2
        res = planner.plan(*_tables(BYPRODUCT), {'B': 4})
        self.assertEqual(res.byproducts.get('A'), 2)

    def test_byproduct_not_counted_as_supply(self):
        # 目标 A 时，B 是副产物，不应减少 A 的座数需求
        res = planner.plan(*_tables(BYPRODUCT), {'A': 2})
        self.assertEqual(res.builds['U'], 2)
        self.assertEqual(res.byproducts.get('B'), 4)

    def test_byproduct_listed_in_text(self):
        pack = BYPRODUCT
        recipes, producers = kernel.build_tables(pack)
        res = planner.plan(recipes, producers, {'B': 4})
        text = chr(10).join(kernel.format_plan(pack, res))
        self.assertIn('副产物', text)
        self.assertIn('不计入供给', text)


class TestFraction(unittest.TestCase):
    def test_fraction_rounds_up(self):
        res = planner.plan(*_tables(FRACTION), {'half': 1})
        self.assertEqual(res.builds['F'], 2)
        res = planner.plan(*_tables(FRACTION), {'half': 0.4})
        self.assertEqual(res.builds['F'], 1)


class TestMultiProducer(unittest.TestCase):
    def test_picks_higher_output_when_same_input_kinds(self):
        # 两条产线都只有 1 种投入 -> 比单座产量，快线胜出
        recipes, producers = _tables(MULTI)
        self.assertEqual(planner.choose_producer(recipes, producers, 'Y'), 'fast')

    def test_plan_best_can_switch(self):
        res = planner.plan_best(recipes := None, None, None) if False else None
        recipes, producers = _tables(MULTI)
        res = planner.plan_best(recipes, producers, {'Y': 100})
        self.assertIn(res.builds, [{'slow': 100}, {'fast': 34}])


class TestBadInput(unittest.TestCase):
    def test_empty_targets(self):
        recipes, producers = _tables(BYPRODUCT)
        res = planner.plan(recipes, producers, {})
        self.assertTrue(res.warnings)

    def test_nan_target(self):
        recipes, producers = _tables(BYPRODUCT)
        res = planner.plan(recipes, producers, {'A': float('nan')})
        self.assertEqual(sum(res.builds.values()), 0)

    def test_negative_target(self):
        recipes, producers = _tables(BYPRODUCT)
        res = planner.plan(recipes, producers, {'A': -5})
        self.assertEqual(sum(res.builds.values()), 0)

    def test_unknown_target(self):
        recipes, producers = _tables(BYPRODUCT)
        res = planner.plan(recipes, producers, {'nope': 1})
        self.assertEqual(res.unproducible['nope'], 1)

    def test_huge_target_fast(self):
        recipes, producers = _tables(FRACTION)
        res = planner.plan(recipes, producers, {'half': 1e9})
        self.assertEqual(res.builds['F'], 2000000000)

    def test_stock_covers_materials(self):
        pack = pack_of([{'id': 'C', 'building': 'C', 'label_zh': 'C',
                         'input': {}, 'output': {'Z': 1},
                         'construction': {'brick': 10}, 'power': 0}])
        recipes, producers = kernel.build_tables(pack)
        res = planner.plan(recipes, producers, {'Z': 2}, stock={'brick': 15})
        self.assertEqual(res.materials.get('brick'), 5)
        self.assertEqual(res.stock_used.get('brick'), 15)


class TestPlanTree(unittest.TestCase):
    def test_tree_counts(self):
        recipes, producers = _tables(MULTI)
        res = planner.plan(recipes, producers, {'Y': 10})
        tree = kernel.plan_tree(pack_of(unpack_units(MULTI)), res)
        self.assertEqual(len(tree), 1)
        self.assertIn('座', tree[0]['label'])
        self.assertNotIn('×0', tree[0]['label'])

    def test_tree_raw_leaf_has_no_zero(self):
        pack = BYPRODUCT
        recipes, producers = kernel.build_tables(pack)
        res = planner.plan(recipes, producers, {'B': 2})
        tree = kernel.plan_tree(pack, res)
        leaves = tree[0]['children']
        self.assertTrue(leaves)
        self.assertNotIn('×0', leaves[0]['label'])


class TestModifiers(unittest.TestCase):
    def _pack(self):
        pack = pack_of([{'id': 'M', 'building': 'M', 'label_zh': 'M',
                         'input': {'ore': 1}, 'output': {'A': 2},
                         'construction': {}, 'power': 0}])
        pack['modifiers'] = [
            {'key': 'x2', 'output': 2},
            {'key': 'fast', 'speed': 2},
        ]
        return pack

    def test_output_modifier(self):
        pack = self._pack()
        _r, _p, base = kernel.plan(pack, {'A': 10})
        self.assertEqual(base.builds['M'], 5)
        _r, _p, boosted = kernel.plan(pack, {'A': 10}, modifier='x2')
        self.assertEqual(boosted.builds['M'], 3)  # 产出 4/座 -> ceil(10/4)=3

    def test_speed_modifier_scales_inputs(self):
        pack = self._pack()
        recipes, _ = kernel.build_tables(pack)
        scaled = kernel.apply_modifier(recipes, kernel.find_modifier(pack, 'fast'))
        self.assertEqual(scaled['M']['input']['ore'], 2)
        self.assertEqual(scaled['M']['output']['A'], 4)

    def test_unknown_modifier_ignored(self):
        pack = self._pack()
        _r, _p, res = kernel.plan(pack, {'A': 10}, modifier='nope')
        self.assertEqual(res.builds['M'], 5)

    def test_modifier_requires_level_whitelist(self):
        pack = self._pack()
        pack['units'][0]['proliferate_level'] = 0
        pack['units'].append({'id': 'N', 'building': 'N', 'label_zh': 'N',
                              'input': {'ore': 1}, 'output': {'B': 2},
                              'construction': {}, 'power': 0,
                              'proliferate_level': 3})
        pack['modifiers'] = [{'key': 'p3', 'output': 1.5,
                              'requires': 'proliferate_level', 'level': 3}]
        recipes, _ = kernel.build_tables(pack)
        scaled = kernel.apply_modifier(recipes, kernel.find_modifier(pack, 'p3'))
        self.assertEqual(scaled['M']['output']['A'], 2)      # level 0 不吃增益
        self.assertEqual(scaled['N']['output']['B'], 3)      # level 3 吃增益


class TestSankeyByproductNote(unittest.TestCase):
    def test_note_when_byproduct(self):
        pack = BYPRODUCT
        recipes, producers = kernel.build_tables(pack)
        res = planner.plan(recipes, producers, {'B': 4})
        note = sankey.byproduct_note(pack, res)
        self.assertIn('副产物', note)
        self.assertIn('A', note)

    def test_no_note_without_byproduct(self):
        pack = FRACTION
        recipes, producers = kernel.build_tables(pack)
        res = planner.plan(recipes, producers, {'half': 1})
        self.assertEqual(sankey.byproduct_note(pack, res), '')


class TestSankeyEdge(unittest.TestCase):
    def test_cycle_svg(self):
        pack = CYCLE
        recipes, producers = kernel.build_tables(pack)
        res = planner.plan(recipes, producers, {'A': 2})
        svg = sankey.render_svg(pack, res)
        self.assertIn('</svg>', svg)


class TestShapezEdge(unittest.TestCase):
    def test_single_quadrant(self):
        # 现行求解器支持切出四分之一块，不再把单象限输入当错误。
        ops = shapez.solve('Cr------')
        text = chr(10).join(ops)
        self.assertIn('红', text)
        self.assertIn('四分之一', text)

    def test_mixed_types(self):
        # 混合形状/颜色象限按拼块分别制作再叠放。
        text = chr(10).join(shapez.solve('CuSuCuCu'))
        self.assertIn('取基础形状 圆', text)
        self.assertIn('取基础形状 方', text)
        self.assertIn('叠放', text)

    def test_three_layers(self):
        # 支持 1~4 层；真正的越界仍然报错。
        self.assertEqual(len(shapez.parse('CuCuCuCu:CuCuCuCu:CuCuCuCu')), 3)
        with self.assertRaises(shapez.ShapeError):
            shapez.parse(':'.join(['CuCuCuCu'] * 5))

    def test_empty(self):
        with self.assertRaises(shapez.ShapeError):
            shapez.parse('')

    def test_lowercase(self):
        with self.assertRaises(shapez.ShapeError):
            shapez.parse('cucucucu')

    def test_bottom_half(self):
        ops = shapez.solve('----CuCu')
        self.assertTrue(any('切割' in o for o in ops))


if __name__ == '__main__':
    unittest.main(verbosity=2)
