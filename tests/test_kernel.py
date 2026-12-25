#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kernel / sankey 的测试：只用合成示例包，不依赖任何真实游戏数据。"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import kernel  # noqa: E402
import sankey  # noqa: E402


class TestKernel(unittest.TestCase):
    def setUp(self):
        self.pack = kernel.load_pack('sample')

    def test_load_pack(self):
        self.assertEqual(self.pack['key'], 'sample')
        self.assertEqual(len(self.pack['units']), 4)

    def test_resolve_item_by_name_and_id(self):
        self.assertEqual(kernel.resolve_item(self.pack, '齿轮'), 'gear')
        self.assertEqual(kernel.resolve_item(self.pack, 'Gear'), 'gear')
        self.assertEqual(kernel.resolve_item(self.pack, 'gear'), 'gear')
        self.assertIsNone(kernel.resolve_item(self.pack, '不存在的东西'))

    def test_plan_chain(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 10})
        self.assertEqual(res.builds['assembler::gear'], 2)
        self.assertEqual(res.builds['smelter::plate'], 2)
        self.assertEqual(res.builds['mine::ore'], 2)
        self.assertEqual(res.materials.get('plate'), 70)

    def test_format_plan(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 10})
        text = '\n'.join(kernel.format_plan(self.pack, res))
        self.assertIn('齿轮', text)
        self.assertIn('装配机', text)

    def test_plan_tree(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 10})
        tree = kernel.plan_tree(self.pack, res)
        self.assertEqual(len(tree), 1)
        self.assertIn('齿轮', tree[0]['label'])
        self.assertTrue(tree[0]['children'])
        self.assertIn('板材', tree[0]['children'][0]['label'])

    def test_sankey_svg(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 10})
        svg = sankey.render_svg(self.pack, res)
        self.assertIn('<svg', svg)
        self.assertIn('</svg>', svg)
        self.assertIn('齿轮', svg)
        self.assertIn('板材', svg)

    def test_sankey_empty(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 10})
        res.builds.clear()
        res.extra_builds.clear()
        svg = sankey.render_svg(self.pack, res)
        self.assertIn('<svg', svg)

    def test_parse_pairs_with_colons(self):
        pairs = kernel.parse_pairs('assembler::gear:3, mine::ore:2')
        self.assertEqual(pairs['assembler::gear'], 3)
        self.assertEqual(pairs['mine::ore'], 2)

    def test_parse_pairs_merges_duplicates(self):
        pairs = kernel.parse_pairs('a:1,a:2')
        self.assertEqual(pairs['a'], 3)

    def test_parse_have_with_colons(self):
        counts, _ = kernel.parse_have('a::b:2,c:3')
        self.assertEqual(counts['a::b'], 2)
        self.assertEqual(counts['c'], 3)

    def test_parse_pairs_bad_values(self):
        pairs = kernel.parse_pairs('a:x,b:2')
        self.assertEqual(pairs, {'b': 2})

    def test_save_sankey(self):
        _r, _p, res = kernel.plan(self.pack, {'gear': 10})
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'x.svg')
            sankey.save(self.pack, res, path)
            self.assertTrue(os.path.getsize(path) > 200)


if __name__ == '__main__':
    unittest.main(verbosity=2)
