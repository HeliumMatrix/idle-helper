#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第二批边界测试：现有建筑抵扣、多目标、建议、选址、导入工具。"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import advice  # noqa: E402
import kernel  # noqa: E402
import placement  # noqa: E402
import shapez  # noqa: E402


class TestHaveCredit(unittest.TestCase):
    def setUp(self):
        self.pack = kernel.load_pack('sample')

    def test_credit_existing(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 10},
                                  have={'assembler::gear': 1})
        self.assertEqual(res.builds.get('assembler::gear'), 1)
        self.assertEqual(res.credited.get('assembler::gear'), 1)

    def test_more_have_than_needed(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 10},
                                  have={'assembler::gear': 99})
        self.assertEqual(sum(res.builds.values()), 0)

    def test_plan_accepts_chinese_name(self):
        _r, _p, res = kernel.plan(self.pack, {'齿轮': 10})
        self.assertEqual(res.targets.get('gear'), 10)
        self.assertGreaterEqual(res.total_buildings, 1)

    def test_plan_accepts_id_and_name_mixed(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 5, '板材': 5})
        self.assertIn('gear', res.targets)
        self.assertIn('plate', res.targets)

    def test_multiple_targets(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 5, 'plate': 10})
        self.assertIn('gear', res.targets)
        self.assertIn('plate', res.targets)
        self.assertGreaterEqual(res.total_buildings, 1)


class TestAdviceEdge(unittest.TestCase):
    def setUp(self):
        self.pack = kernel.load_pack('sample')
        self.recipes, self.producers = kernel.build_tables(self.pack)

    def test_empty_counts(self):
        out = advice.next_steps(self.recipes, self.producers, {})
        self.assertEqual(out[0]['kind'], 'empty')

    def test_market_without_prices(self):
        out = advice.next_steps(self.recipes, self.producers, {'assembler::gear': 1},
                                market=True, prices=None)
        self.assertIsInstance(out, list)

    def test_unknown_goals(self):
        out = advice.next_steps(self.recipes, self.producers, {'assembler::gear': 1},
                                goals={'tech': 'nonexistent'})
        self.assertIsInstance(out, list)

    def test_missing_goal_key(self):
        out = advice.next_steps(self.recipes, self.producers, {'assembler::gear': 1},
                                goals={})
        self.assertIsInstance(out, list)


class TestPlacementEdge(unittest.TestCase):
    def test_empty_map(self):
        self.assertEqual(placement.load_map({}), {})
        self.assertEqual(placement.deposit_summary({}), {})

    def test_empty_suggest(self):
        self.assertEqual(placement.suggest_sites({}, {}, 'x'), [])

    def test_ascii_empty(self):
        rows = placement.ascii_map({})
        self.assertEqual(rows, [])
        self.assertTrue(all(isinstance(r, str) for r in rows))


class TestShapezLayers(unittest.TestCase):
    def test_two_layers_same_type(self):
        text = chr(10).join(shapez.solve('CrCrCrCr:CuCuCuCu'))
        self.assertIn('叠', text)
        self.assertIn('叠到第1层上', text)

    def test_two_layers_different_type(self):
        # 现行求解器支持跨层混合形状类型：逐层求解后把第 2 层叠到第 1 层上。
        text = chr(10).join(shapez.solve('CrCrCrCr:SuSuSuSu'))
        self.assertIn('取基础形状 圆', text)
        self.assertIn('取基础形状 方', text)
        self.assertIn('把第2层叠到第1层上', text)


class TestImportTool(unittest.TestCase):
    def test_normalize_missing_output(self):
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        import import_pack
        errors, warns = [], []
        pack = import_pack.normalize({'key': 't', 'units': [
            {'id': 'a', 'input': {'x': 1}, 'output': {}}]}, errors, warns)
        self.assertTrue(errors)
        self.assertEqual(pack['units'], [])

    def test_normalize_string_numbers(self):
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        import import_pack
        errors, warns = [], []
        pack = import_pack.normalize({'key': 't', 'units': [
            {'id': 'a', 'input': {'x': '2'}, 'output': {'y': '1'}}]}, errors, warns)
        self.assertFalse(errors)
        self.assertEqual(pack['units'][0]['input']['x'], 2.0)

    def test_normalize_duplicate(self):
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        import import_pack
        errors, warns = [], []
        pack = import_pack.normalize({'key': 't', 'units': [
            {'id': 'a', 'output': {'y': 1}},
            {'id': 'a', 'output': {'y': 2}}]}, errors, warns)
        self.assertEqual(len(pack['units']), 1)
        self.assertTrue(warns)


if __name__ == '__main__':
    unittest.main(verbosity=2)
