#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import shapez  # noqa: E402


class TestShapez(unittest.TestCase):
    def test_parse_full(self):
        layers = shapez.parse('CuCuCuCu')
        self.assertEqual(len(layers), 1)
        self.assertEqual(layers[0], ['Cu', 'Cu', 'Cu', 'Cu'])

    def test_parse_empty_quadrant(self):
        layers = shapez.parse('CuCu----')
        self.assertEqual(layers[0], ['Cu', 'Cu', '--', '--'])

    def test_parse_two_layers(self):
        layers = shapez.parse('CuCuCuCu:RuRuRuRu')
        self.assertEqual(len(layers), 2)

    def test_parse_four_layers(self):
        layers = shapez.parse('CuCuCuCu:RuRuRuRu:SgSgSgSg:WbWbWbWb')
        self.assertEqual(len(layers), 4)

    def test_parse_too_many_layers(self):
        code = ':'.join(['CuCuCuCu'] * 5)
        with self.assertRaises(shapez.ShapeError):
            shapez.parse(code)

    def test_parse_invalid(self):
        with self.assertRaises(shapez.ShapeError):
            shapez.parse('CuCu')

    def test_solve_uniform(self):
        ops = shapez.solve('CrCrCrCr')
        self.assertTrue(any('上色' in o for o in ops))
        self.assertTrue(any('红' in o for o in ops))

    def test_solve_uncolored(self):
        ops = shapez.solve('CuCuCuCu')
        self.assertTrue(any('取基础形状' in o for o in ops))
        self.assertFalse(any('上色' in o for o in ops))

    def test_solve_half(self):
        ops = shapez.solve('CrCr----')
        self.assertTrue(any('切割' in o for o in ops))

    def test_solve_two_half_colors(self):
        ops = shapez.solve('CrCrCgCg')   # 上红下绿
        text = chr(10).join(ops)
        self.assertIn('切割', text)
        self.assertIn('红', text)
        self.assertIn('绿', text)

    def test_solve_left_right(self):
        ops = shapez.solve('CrCgCgCr')   # 左红右绿（TL/BR 红，TR/BL 绿）
        text = chr(10).join(ops)
        self.assertIn('切割', text)
        self.assertIn('叠放', text)

    def test_solve_mixed_types(self):
        """混合形状/颜色象限：拆成拼块再叠放。"""
        ops = shapez.solve('CrSgCbWy')
        text = chr(10).join(ops)
        self.assertIn('切割', text)
        self.assertIn('叠放', text)
        self.assertIn('红', text)
        self.assertIn('绿', text)
        self.assertIn('蓝', text)
        self.assertIn('黄', text)

    def test_solve_single_quadrant(self):
        ops = shapez.solve('Cr------')
        text = chr(10).join(ops)
        self.assertEqual(text.count('切割'), 2)  # 先半切，再切四分之一
        self.assertIn('四分之一', text)

    def test_solve_diagonal_quadrants(self):
        ops = shapez.solve('Cr--Cg--')
        text = chr(10).join(ops)
        self.assertIn('叠放', text)

    def test_solve_four_layers(self):
        ops = shapez.solve('CrCrCrCr:CgCgCgCg:CbCbCbCb:CyCyCyCy')
        text = chr(10).join(ops)
        self.assertEqual(text.count('--- 第'), 4)
        self.assertEqual(text.count('叠放器'), 3)

    def test_solve_two_layers_mixed(self):
        ops = shapez.solve('CrSgRbWy:CuCuCuCu')
        text = chr(10).join(ops)
        self.assertEqual(text.count('--- 第'), 2)
        self.assertIn('把第2层叠到第1层上', text)

    def test_describe(self):
        rows = shapez.describe('CuCuCuCu')
        self.assertEqual(len(rows), 1)
        self.assertIn('圆', rows[0])


if __name__ == '__main__':
    unittest.main(verbosity=2)
