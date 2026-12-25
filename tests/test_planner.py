#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""planner.py 的单元测试：不依赖 GUI，直接 python tests/test_planner.py 即可。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import planner  # noqa: E402

# 真实游戏数据包随仓库提供；若在不含 data/ 的精简副本中运行，这三项依赖本地数据的测试自动跳过。
REAL_DATA = (os.path.isfile(os.path.join(ROOT, 'data', 'cividle_recipes.json'))
             and os.path.isfile(os.path.join(ROOT, 'data', 'industryidle_buildings.json')))


# 一个最小配方集：两条终点产品共享中间产物 Mid
SMALL = {
    'EndA': {'input': {'Mid': 1}, 'output': {'A': 1}},
    'EndB': {'input': {'Mid': 1}, 'output': {'B': 1}},
    'MidMaker': {'input': {'Base': 2}, 'output': {'Mid': 1}},
    'BaseMine': {'input': {}, 'output': {'Base': 1}},
}
SMALL_P = planner.build_producers(SMALL)


class TestPlanner(unittest.TestCase):
    def test_single_target(self):
        r = planner.plan(SMALL, SMALL_P, {'A': 2})
        self.assertEqual(r.builds['EndA'], 2)
        self.assertEqual(r.builds['MidMaker'], 2)
        self.assertEqual(r.builds['BaseMine'], 4)
        self.assertEqual(r.total_buildings, 8)

    def test_shared_intermediate_counted_once(self):
        r = planner.plan(SMALL, SMALL_P, {'A': 2, 'B': 2})
        # Mid 共需 4，只能建 4 座 MidMaker（v0.3 会算成 4+4=8）
        self.assertEqual(r.builds['MidMaker'], 4)
        self.assertEqual(r.builds['BaseMine'], 8)
        self.assertEqual(r.builds['EndA'], 2)
        self.assertEqual(r.builds['EndB'], 2)

    def test_existing_buildings_credit_upstream(self):
        r = planner.plan(SMALL, SMALL_P, {'A': 2}, have={'MidMaker': 5})
        self.assertEqual(r.builds['MidMaker'], 0)
        # 中间产物已被现有建筑覆盖，就不该再为它新建上游
        self.assertEqual(r.builds['BaseMine'], 0)

    def test_unproducible_warning(self):
        r = planner.plan(SMALL, SMALL_P, {'Unobtainium': 3})
        self.assertEqual(r.unproducible['Unobtainium'], 3)
        self.assertEqual(r.total_buildings, 0)

    def test_cycle_terminates(self):
        recipes = {
            'MakeA': {'input': {'B': 1}, 'output': {'A': 1}},
            'MakeB': {'input': {'A': 1}, 'output': {'B': 1}},
        }
        p = planner.build_producers(recipes)
        r = planner.plan(recipes, p, {'A': 1})
        self.assertEqual(r.builds['MakeA'], 1)
        self.assertLessEqual(r.total_buildings, 4)

    def test_materials_and_stock(self):
        recipes = dict(SMALL)
        recipes['EndA'] = {'input': {'Mid': 1}, 'output': {'A': 1},
                           'construction': {'Wood': 10}}
        p = planner.build_producers(recipes)
        r = planner.plan(recipes, p, {'A': 2})
        self.assertEqual(r.materials['Wood'], 20)
        r2 = planner.plan(recipes, p, {'A': 2}, stock={'Wood': 15})
        self.assertEqual(r2.materials['Wood'], 5)
        self.assertEqual(r2.stock_used['Wood'], 15)

    def test_expand_materials_builds_producer(self):
        recipes = dict(SMALL)
        recipes['EndA'] = {'input': {'Mid': 1}, 'output': {'A': 1},
                           'construction': {'Wood': 10}}
        recipes['WoodCutter'] = {'input': {}, 'output': {'Wood': 2}}
        p = planner.build_producers(recipes)
        r = planner.plan(recipes, p, {'A': 2}, expand_materials=True)
        self.assertEqual(r.extra_builds['WoodCutter'], 10)  # 20 木材 / 每座 2

    def test_float_outputs(self):
        recipes = {
            'Mill': {'input': {}, 'output': {'Steel': 1.5}},
        }
        p = planner.build_producers(recipes)
        r = planner.plan(recipes, p, {'Steel': 4})
        self.assertEqual(r.builds['Mill'], 3)  # 4/1.5 -> 3 座

    def test_balance_rows_sorted_by_net(self):
        rows = planner.balance_rows(SMALL, {'EndA': 1})
        nets = [x[3] for x in rows]
        self.assertEqual(nets, sorted(nets))
        self.assertTrue(any(x[4] for x in rows))

    def test_plan_best_avoids_deep_chain(self):
        # 默认会选输出高但链极深的 Deep（1 座产 80000，但要 50 座 Sandpit），
        # plan_best 应该换成 Library 式的小链。
        recipes = {
            'Deep': {'input': {'Chip': 50}, 'output': {'Sci': 80000}},
            'Chip': {'input': {'Sand': 2}, 'output': {'Chip': 1}},
            'SandMine': {'input': {}, 'output': {'Sand': 1}},
            'Library': {'input': {'Paper': 4}, 'output': {'Sci': 140}},
            'PaperMill': {'input': {'Wood': 2}, 'output': {'Paper': 1}},
            'WoodCamp': {'input': {}, 'output': {'Wood': 1}},
        }
        p = planner.build_producers(recipes)
        default = planner.plan(recipes, p, {'Sci': 5})
        best = planner.plan_best(recipes, p, {'Sci': 5})
        self.assertGreater(default.total_buildings, best.total_buildings)
        self.assertIn('Library', best.builds)
        self.assertNotIn('SandMine', best.builds)

    def test_plan_best_no_alternatives(self):
        recipes = {'Only': {'input': {}, 'output': {'X': 1}}}
        p = planner.build_producers(recipes)
        a = planner.plan(recipes, p, {'X': 3})
        b = planner.plan_best(recipes, p, {'X': 3})
        self.assertEqual(dict(a.builds), dict(b.builds))

    def test_next_actions_upstream_weight(self):
        # 1:1 链：1 电脑 -> 100 科学，所以电脑工厂的边际贡献应与终点相等
        recipes = {
            'Lab': {'input': {'Chip': 1}, 'output': {'Sci': 100}},
            'ChipFab': {'input': {'Sand': 2}, 'output': {'Chip': 1}},
            'SandMine': {'input': {}, 'output': {'Sand': 1}},
        }
        p = planner.build_producers(recipes)
        rows = dict((b, g) for b, g, c, e in
                    planner.next_actions(recipes, p, {'Sci': 5}))
        self.assertAlmostEqual(rows['Lab'], 100.0)
        self.assertAlmostEqual(rows['ChipFab'], 100.0)

    def test_plan_tracks_credits(self):
        r = planner.plan(SMALL, SMALL_P, {'A': 2}, have={'MidMaker': 5})
        self.assertEqual(r.credited['MidMaker'], 2)
        self.assertEqual(r.total_buildings, 2)   # 只剩 EndA 上游

    def test_power_gap_prefers_fuel_free(self):
        recipes = {
            'Wind': {'input': {}, 'output': {'Air': 1}, 'power': 5},
            'Solar': {'input': {}, 'output': {'Air': 1}, 'power': 10},
            'Coal': {'input': {'Coal': 1}, 'output': {'Air': 1}, 'power': 15},
        }
        opts = planner.power_gap_options(recipes, 18)
        names = [b for b, n, p in opts]
        self.assertNotIn('Coal', names)          # 有燃料投入，不推荐
        self.assertIn('Wind', names)
        # 座数升序：太阳能 2 座 应排在 风电 4 座 前
        self.assertEqual(names[0], 'Solar')
        self.assertEqual(opts[0][2], 20)         # 补足后至少覆盖缺口

    def test_power_gap_zero(self):
        self.assertEqual(planner.power_gap_options(SMALL, 0), [])

    def test_float_noise_does_not_add_building(self):
        # 5.0000001 实际就是 5，不该多算一座
        a = planner.plan(SMALL, SMALL_P, {'A': 2})
        b = planner.plan(SMALL, SMALL_P, {'A': 2.0000001})
        self.assertEqual(dict(a.builds), dict(b.builds))
        self.assertEqual(b.total_buildings, a.total_buildings)

    def test_tiny_target_dropped(self):
        r = planner.plan(SMALL, SMALL_P, {'A': 1e-9})
        self.assertEqual(r.total_buildings, 0)

    @unittest.skipUnless(REAL_DATA, '需要本地真实数据（精简副本可能不含 data/）')
    def test_real_cividle_data(self):
        import cividle_advisor as C
        r = planner.plan(C.RECIPES, C.PRODUCERS, {'Tool': 5})
        self.assertGreater(r.total_buildings, 0)
        self.assertEqual(r.unproducible.get('Tool', 0), 0)

    @unittest.skipUnless(REAL_DATA, '需要本地真实数据（精简副本可能不含 data/）')
    def test_real_industry_data(self):
        import industryidle_advisor as I
        r = planner.plan(I.B, I.PROD, {'Steel': 4})
        self.assertGreater(r.total_buildings, 0)
        self.assertLessEqual(r.power, 0)  # 炼钢耗电

    @unittest.skipUnless(REAL_DATA, '需要本地真实数据（精简副本可能不含 data/）')
    def test_civ_balance_three_values(self):
        """planner.balance 返回 3 值，civ 顾问的产消打印不能再按 2 值解包。"""
        import contextlib
        import io
        import cividle_advisor as C
        prod, cons, power = C.compute_balance({'LumberMill': 2})
        self.assertIn('Lumber', prod)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            C.cmd_balance({'LumberMill': 2})
        self.assertIn('产消平衡', buf.getvalue())


if __name__ == '__main__':
    unittest.main(verbosity=2)
