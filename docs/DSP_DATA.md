# DSP 数据与图标说明（2026-12-26 更新）

## 上游与许可

- 数据与图标均来自开源项目 [antian369/dsp-calc](https://github.com/antian369/dsp-calc)（MulanPSL-2.0，快照 commit `ef52e2b8f59603fba78eaa2cf451da2c4aec4da5`）。
- 原始数据快照：`data/_dl/dsp_vanilla.json`、`data/_dl/dsp_buildings.json`；图标快照：`data/_dl/dsp_calc_icons/Vanilla/`（80×80 RGBA，原样复制）与 `Vanilla.json` 图集坐标。
- 游戏画面/物品美术版权归《戴森球计划》开发商 Youthcat Studio 所有；本项目仅作非官方本地工具的识别展示。用户已知情并接受此展示用途。

## 图标

- `tools/import_dsp_icons.py` 用 `data/_dl/dsp_vanilla.json` 的 `items[].IconName` 映射，把 `packs/dsp.json` 引用的全部物品与建筑图标写入 `icons/dsp/<id>.png`。
- 覆盖：172 个物品 + 35 个建筑记录（并集 172 个 id 文件，含制造台/熔炉/研究站/化工厂等 22 种产线机器）。替换了原先 88 个纯白线稿 sprite 与 84 个文字徽章，运行时不再需要给 DSP 叠加程序生成底色。
- `icons/sources.json` 与 `docs/icon_provenance.json` 的 DSP 条目统一标记 `dsp-calc-icon:Vanilla`。

## 本次修正的数值口径

- `tools/extract_dsp.py` 现在从 `Vanilla.json items[]` 读取机器 `Speed` 与 `WorkEnergyPerTick`：
  - 每分钟产出 = `count × Speed × 3600 / TimeSpend`。制造台 Mk.I/II/III = 0.75/1/1.5，重组式制造台 = 3，研究站 1/自演化 3；旧包把重组式制造台与研究站硬编码为 2/1，现已按上游原始字段纠正（148 个 unit 的速率随之更新）。
  - 额定耗电 kW = `WorkEnergyPerTick × 60 / 1000`，作为负值记入 `units[].power`。例：电弧/位面/负熵熔炉 360/1440/2880 kW；制造台 Mk.I/II/III/重组 270/540/1080/2700 kW；化工厂/量子化工厂 720/2160 kW；研究站/自演化 480/1920 kW。
  - `features.power = true`：KPI 与摘要现在给出净耗电（负值）。
- 仍未建模（诚实标注）：发电设备、电网、待机/增产剂耗电；`construction` 上游未提供，`features.construction = false`，界面与摘要继续显示 `—`，不伪造 0。
- 副产物：核心只统计扣掉本方案内部消耗后的净富余。实测 DSP 宇宙矩阵（社区俗称“白糖”，6006）×100：424 座设备、额定耗电 1,369,200 kW；原油分馏等联产的氢全部被本方案内部消耗，净富余为 0，因此副产物卡为 0 而非未计算。
- 采矿机的无投入采矿配方仍按上游数据作为原料来源计入；开采速率受矿脉/科技影响，本数据包未按存档建模，结果仅供规划参考。

## 复现

```bash
python tools/extract_dsp.py
python tools/import_dsp_icons.py
python tools/check_packs.py dsp
```
