#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""placement.py 的单元测试。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import placement  # noqa: E402


def P(x, y):
    return (y << 16) | x


RECIPES = {
    'Quarry': {'deposit': {'Stone': True}, 'output': {'Stone': 1}},
    'Furnace': {'input': {'Stone': 2}, 'output': {'Brick': 1}, 'construction': {'Stone': 1}},
    'Idle': {'input': {}, 'output': {'Toy': 1}},
    'Wall': {'input': {'Brick': 1}, 'output': {'Wall': 1}},
}


class TestPlacement(unittest.TestCase):
    def test_decode_roundtrip(self):
        for x, y in ((0, 0), (3, 7), (44, 44), (16, 0)):
            self.assertEqual(placement.decode_index(P(x, y)), (x, y))

    def test_load_map_reads_fields(self):
        raw = {
            str(P(1, 2)): {'tile': P(1, 2), 'deposit': {'Stone': True},
                           'explored': True, 'building': {'type': 'Quarry', 'level': 4}},
            str(P(5, 6)): {'tile': P(5, 6), 'deposit': {}, 'explored': True},
        }
        tiles = placement.load_map(raw)
        self.assertEqual(tiles[(1, 2)]['built'], 'Quarry')
        self.assertEqual(tiles[(1, 2)]['deposit'], {'Stone'})
        self.assertIsNone(tiles[(5, 6)]['built'])

    def test_wasted_deposit(self):
        tiles = {
            (0, 0): {'built': 'Furnace', 'deposit': {'Stone'}, 'level': 2, 'explored': True},
            (1, 0): {'built': 'Quarry', 'deposit': {'Stone'}, 'level': 1, 'explored': True},
        }
        waste = placement.wasted_deposit_tiles(tiles, RECIPES)
        # Furnace 把 Stone 当投入、Quarry 把 Stone 当沉积，两者都不算浪费
        self.assertEqual(waste, [])

    def test_wasted_deposit_real_case(self):
        tiles = {
            (0, 0): {'built': 'Idle', 'deposit': {'Stone'}, 'level': 1, 'explored': True},
        }
        waste = placement.wasted_deposit_tiles(tiles, RECIPES)
        self.assertEqual(len(waste), 1)
        self.assertEqual(waste[0]['building'], 'Idle')

    def test_idle_buildings(self):
        tiles = {
            (0, 0): {'built': 'Furnace', 'deposit': set(), 'level': 1, 'explored': True},
            (1, 0): {'built': 'Wall', 'deposit': set(), 'level': 1, 'explored': True},
            (2, 0): {'built': 'Idle', 'deposit': set(), 'level': 2, 'explored': True},
        }
        # Furnace 的 Brick 被 Wall 消费，Wall 的 Wall 没人要，Idle 也没人要
        idle = placement.idle_buildings(tiles, RECIPES)
        self.assertEqual(sorted(c['building'] for c in idle), ['Idle', 'Wall'])

    def test_suggest_sites_requires_deposit(self):
        tiles = {
            (0, 0): {'built': None, 'deposit': set(), 'level': None, 'explored': True},
            (1, 0): {'built': None, 'deposit': {'Stone'}, 'level': None, 'explored': True},
        }
        sites = placement.suggest_sites(tiles, RECIPES, 'Quarry', limit=3)
        self.assertEqual(len(sites), 1)
        self.assertEqual((sites[0]['x'], sites[0]['y']), (1, 0))

    def test_hex_distance(self):
        self.assertEqual(placement.hex_distance((0, 0), (0, 0)), 0)
        self.assertEqual(placement.hex_distance((0, 0), (1, 0)), 1)
        self.assertEqual(placement.hex_distance((0, 0), (2, 0)), 2)

    def test_ascii_map_marks(self):
        tiles = {
            (0, 0): {'built': 'Quarry', 'deposit': {'Stone'}, 'level': 1, 'explored': True},
            (1, 0): {'built': None, 'deposit': {'Stone'}, 'level': None, 'explored': True},
            (2, 0): {'built': None, 'deposit': set(), 'level': None, 'explored': True},
        }
        rows = placement.ascii_map(tiles, [{'x': 2, 'y': 0}])
        self.assertEqual(rows[0][0], '@')
        self.assertEqual(rows[0][1], '#')
        self.assertEqual(rows[0][2], '1')


if __name__ == '__main__':
    unittest.main(verbosity=2)
