#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""advice.py 的单元测试：无脑模式给的建议要"能马上动手"。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import advice  # noqa: E402


RECIPES = {
    'Farm': {'input': {}, 'output': {'Food': 1}, 'construction': {'Wood': 1}},
    'House': {'input': {'Food': 1}, 'output': {'Worker': 2}},
    'Library': {'input': {'Paper': 4}, 'output': {'Science': 140}, 'construction': {'Brick': 1}},
    'PaperMill': {'input': {'Wood': 2}, 'output': {'Paper': 1}},
    'Mint': {'input': {'Gold': 3}, 'output': {'Coin': 1}, 'construction': {'Copper': 1}},
    'GoldMine': {'input': {}, 'output': {'Gold': 1}, 'deposit': {'Gold': True}},
}
P = advice.planner.build_producers(RECIPES)


class TestAdvice(unittest.TestCase):
    def test_empty(self):
        out = advice.next_steps(RECIPES, P, {})
        self.assertEqual(out[0]['kind'], 'empty')

    def test_gap_suggests_producer(self):
        counts = {'House': 2}            # 吃 2 食物，没有农场
        out = advice.next_steps(RECIPES, P, counts)
        gap = [s for s in out if s['kind'] == 'gap']
        self.assertTrue(gap)
        self.assertIn('Farm', gap[0]['text'])

    def test_tech_uses_shallow_chain(self):
        out = advice.next_steps(RECIPES, P, {'House': 1}, goals={'tech': 'Science'})
        tech = [s for s in out if s['kind'] == 'tech'][0]['text']
        # 应该推荐图书馆这条链，并带出上游造纸
        self.assertIn('Library', tech)
        self.assertIn('PaperMill', tech)

    def test_labels_applied(self):
        out = advice.next_steps(RECIPES, P, {'House': 1}, goals={'tech': 'Science'},
                                label=lambda c: {'Library': '图书馆', 'PaperMill': '造纸坊',
                                                 'Science': '科学'}.get(c, c))
        tech = [s for s in out if s['kind'] == 'tech'][0]['text']
        self.assertIn('图书馆', tech)
        self.assertIn('科学', tech)

    def test_market_mode_skips_gaps(self):
        counts = {'House': 2}
        out = advice.next_steps(RECIPES, P, counts, market=True)
        self.assertFalse([s for s in out if s['kind'] == 'gap'])

    def test_econ_uses_market_prices(self):
        recipes = {
            'Smelter': {'input': {'Ore': 1}, 'output': {'Bar': 2}},
            'Mine': {'input': {}, 'output': {'Ore': 1}},
            'Junk': {'input': {}, 'output': {'Rubbish': 1}},
        }
        p = advice.planner.build_producers(recipes)
        prices = {'Bar': 10.0, 'Ore': 1.0, 'Rubbish': 0.1}
        # Smelter 净赚 2*10-1 = 19；Junk 净赚 0.1
        out = advice.next_steps(recipes, p, {'Smelter': 2, 'Junk': 5},
                                prices=prices, market=True)
        econ = [s for s in out if s['kind'] == 'econ']
        self.assertTrue(econ)
        self.assertIn('Smelter', econ[0]['text'])
        self.assertIn('19', econ[0]['text'])

    def test_limit(self):
        out = advice.next_steps(RECIPES, P, {'House': 3},
                                goals={'tech': 'Science', 'econ': 'Coin'}, limit=2)
        self.assertLessEqual(len(out), 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
