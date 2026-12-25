# 算法设计与已知限制

## 规划流程（planner.plan）

1. **目标清洗**：数值转 float、取 1e-6 精度（防 `5.0000001` 被 ceil 成 6 座）、丢掉 ≤0。
2. **依赖排序**：从目标沿配方逆向 DFS 后序，得到"叶子→根"的顺序；
   遇到环时断开（state=0 直接返回），不会死循环。
3. **需求传播**：按消费者在前的顺序遍历，对每个资源用 `choose_producer` 选一条产线，
   `ceil_div(需求, 单座产量)` 得座数，再扣掉 `have` 里的现有座数。
4. **建材**：所有新增建筑的 construction × 座数，扣库存 stock；可选展开建材自产线（最多 3 层）。
5. **链式明细**：给 GUI 用，最多 6 层，遇环截断。

## 选线规则（choose_producer）

**投入种类最少 > 单座产量最高 > id 字典序**（保证确定性）。
默认偏"浅"，避免一上来选到产量极高但上游极深的建筑。
`plan_best` 在此基础上做贪心局部搜索：对"有替代产线"的资源逐个试换，
按 `(新增建筑总数, 建材总量, 负电力)` 取最小。

## 不变量（tools/audit_plans.py 自动检查）

- 座数为非负整数，unit 必须在 recipes 里
- 目标产出（新建 + 现有抵扣）必须覆盖目标量
- 电力 = Σ(单座电力 × 座数)
- 建材非负
- 同一输入两次规划结果一致（确定性）

覆盖 7 个真实包、每包 ≤40 个目标 × 4 种数量，全量通过。

## 已知限制（不是 bug，是模型边界）

| 限制 | 影响 | 说明 |
|---|---|---|
| 副产物不计入供给 | 多产出配方只按目标产物算 | 例如同时产 A/B 的机器，只建来满足 A，多出的 B 不抵扣需求；结果里会显示「副产物（不计入供给）」 |
| 环状配方可能少算需求 | 仅影响教程/特殊配方 | 依赖排序断环后再算，环上的需求量可能偏小 |
| 现有建筑只按"选中的那条产线"抵扣 | have 用别的建筑名不生效 | 抵扣键 = 规划器选中的 unit id |
| plan_best 是单变量贪心 | 可能不是全局最优 | 每轮只换一个资源，不组合换线 |
| 桑基图按产量比例分摊连线 | 多产出配方的连线是近似 | 只用于看结构，不用于精确核算 |
| Shapez 求解只覆盖原版机制 | 仅支持原版 4 种形状、11 种颜色、每层 4 象限 | 单象限、混合象限、跨层不同形状类型均已支持（逐块切割、逐层叠放）；超过 4 层或非法象限码仍抛出 `ShapeError` |

## FOUNDRY 高炉为什么没建模（可行性评估）

游戏数据里高炉的字段（BuildableObjectTemplate）：

- `blastFurnace_speedModifier: 1`
- `blastFurnace_outputMultiplier: 4`
- `blastFurnace_baseHotAirConsumptionPerTick: 60`
- `blastFurnace_optimalRunningTemp: 2000` / `minRunningTemp: 1500`
- `blastFurnace_heatGainPerTick: 0.1` / `maxHeatLossPerTick: 0.1`
- `blastFurnace_speedPercentageAtMinRunningTemp: 0.5`
- `blastFurnace_towerModule_speedIncrease: 0.25` / `hotAirConsumptionPercentIncrease: 0.125`

但 `BlastFurnaceModeTemplate` 只有"一次投料/出料量"（如 640 矿石 → 5760 熔融金属），
**没有每批次耗时**；实际速率是炉温（随时间变化的动态量）与热风供给共同决定的。
要精确建模需要：热风产线速率 + 温度微分方程 + tick 换算，而热风产线本身又是一条完整产线。
结论：当前数据不足以给出可信的每周期速率，强行给数字会误导，故不建模；
字段与依据记录在此，未来若拿到热风炉实测速率可再接入。

## 本轮审计发现并修复

1. **层级树座数/单位取错**：同一资源由多条产线生产时，原实现只取第一条；
   改为按座数加总、label 用座数最多的产线。
2. **层级树枝叶显示 ×0**：原始资源没有目标量，原来显示 "聚合物板 ×0"；
   改为不显示数量。
3. **kernel.plan 不认中文名**：CLI/GUI 都认，API 不认，传中文名会静默返回 0 座；
   现在 targets 的 key 支持 id / 中文名 / 英文名。
4. **Shapez 双层措辞**：原来写"叠到下面"，实际叠放器是往上叠；已改正。
5. 补了 40 项边界测试：环、自环、副产物、小数产量、NaN/负数目标、
   超大数量、库存抵扣、空地图、导入工具脏数据等。

## 2026-12-25 接手复核（_shared）

- 复跑全部 7 个测试文件：修正前 `tests/test_more_edges.py` 失败 1 项（`test_two_layers_different_type`）、
  `tests/test_edge_cases.py` 失败 3 项（单象限/混合类型/三层仍按旧限制断言），其余 5 个文件通过。
- 根因是测试与文档未跟上 `shapez.py` 已升级的行为（README「Shapez 形状求解」与 `tests/test_shapez.py` 已按新行为编写），
  求解器本身输出正确：`CrCrCrCr:SuSuSuSu` 会分别取圆、方，并「把第2层叠到第1层上」。
  因此只更新过时断言与文档口径，不改变求解逻辑。
- 重建公开版后，在公开版副本里复跑全部测试，发现 `tests/test_planner.py` 有 3 项直接导入本地真实数据的测试因
  公开版不含 `data/` 而报 `FileNotFoundError`；已给这 3 项加 `skipUnless(REAL_DATA)`，本地有数据照常运行，
  公开版自动跳过，其余 110 项纯合成测试照常执行。
- `tools/check_packs.py`：8 个包全部 OK；`tools/audit_plans.py`：7 个真实包 + sample 全部通过；
  `kernel.py sample plan 齿轮 10` 正常。
- 修正后全量回归：7 个测试文件 113 项全部通过（本地含 3 项真实数据测试）；公开版副本 110 项通过、3 项按预期跳过。
