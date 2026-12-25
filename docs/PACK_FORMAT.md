# 游戏包格式（packs/<key>.json）

一个游戏包 = 一套配方数据 + 名字表。内核（kernel.py）只认这个格式，不认具体游戏。
新增游戏只需要写一个转换脚本，把该游戏的数据转成这个 JSON。

```json
{
  "key": "foundry",
  "title": "FOUNDRY 铸造",
  "features": {
    "construction": true,     // 建筑有一次性建材成本
    "power": false,           // 建筑有电力（负=耗电）
    "map": false,             // 有地块/地图（选址用）
    "rate_unit": "每分"       // 速率单位，仅用于展示
  },
  "notes": ["...数据来源与已知简化..."],
  "items": {
    "_base_iron_ingot": { "zh": "铁锭", "en": "Iron Ingot" }
  },
  "buildings": {
    "_base_assembler_i": { "zh": "装配机I", "size": [3, 3] }
  },
  "units": [
    {
      "id": "_base_assembler_i::_base_admin_bot_i",
      "building": "_base_assembler_i",
      "label_zh": "装配机I－小型操作员机器人",
      "input":  { "_base_polymer_board": 3.0 },
      "output": { "_base_admin_bot_i": 3.0 },
      "construction": { "_base_iron_plate": 10 },
      "power": 0
    }
  ],
  "goals": { "tech": "science_item_id", "econ": "coin_item_id" }
}
```

## 增益（modifiers，可选）

用于模拟增产剂 / 生产力插件这类全局加成：

~~~json
"modifiers": [
  {"key": "prod3", "label_zh": "增产剂 III（生产 +25%）",
   "label_en": "Proliferator III (+25% output)", "output": 1.25},
  {"key": "speed3", "label_zh": "增产剂 III（速度 +100%）",
   "label_en": "Proliferator III (+100% speed)", "speed": 2.0}
]
~~~

- `output`：产出倍率（输入不变，模拟生产力/增产剂生产模式）
- `speed`：速度倍率（输入输出同时放大）
- `requires` + `level`（可选）：白名单。只有 unit 里同名字段 ≥ level 时才吃增益，
  例如 DSP 增产剂用 `requires: "proliferate_level"`，采矿配方（level 0）不会被放大
- `note_zh` / `note_en`（可选）：假设说明，界面选中增益时显示
  （例如「信标额外耗电未计」「增产剂喷涂成本未计」）
- 界面「增益」下拉选择，CLI 用 `--modifier <key>`；不选即基础速率

## 规则

- `units` 是"建筑 × 配方"的原子单位；一个建筑能接多条配方就是多个 unit。
- `input`/`output` 的数量单位统一为"每周期"（建议分钟），内核只做比例运算。
- 多产出（副产品）可以写在同一个 unit 的 `output` 里，内核按"只取需要的那个"处理。
- 没有 `construction` 就当作 0（Industry Idle 这类没有建材的游戏）。
- `goals` 可选：给无脑模式的"涨科技/涨经济"用；不填则该游戏的建议只报缺口。
- 名字找不到时回退 id，不影响计算。

## 现有包

| 包 | 来源 | 状态 |
|---|---|---|
| foundry | 游戏自带 StreamingAssets/Templates YAML + locale .mo | 可用（887 单元，含液体/气体输入） |
| satisfactory | SatisfactoryTools data.json（在线下载） | 可用（211 单元，英文名） |
| factorio | 官方 factorio-data recipe.lua（lupa 执行 Lua） | 可用（188 单元，英文名，速度按装配机Mk2/钢炉折算） |
| cividle / industryidle | 原有数据转换 | 可用（CivIdle 131 单元；Industry Idle 104 单元、110 座建筑） |
| mindustry | 开源仓库 Blocks.java（正则解析） | 可用（18 单元，英文名，液体输入未纳入） |
| dsp | dsp-calc 开源数据集（MulanPSL-2.0） | 可用（611 单元，中文名，按机器档位速度折算） |
| sample | 纯合成示例 | 可用（4 单元，用于测试与演示） |

## 原计划列表的现状

下表最初是「计划中的包」，其中前四个已经落地（见上表「现有包」），此表只保留来源与当时难点的记录；endfield 仍不接入。

| 包 | 数据来源 | 当时的难点 / 现状 |
|---|---|---|
| factorio | 官方 wube/factorio-data（Lua），或社区 JSON 导出 | Lua 解析 → 已落地 |
| satisfactory | SatisfactoryTools 的数据 JSON / docs.json | 文件大、字段多 → 已落地 |
| mindustry | 开源仓库（Java 内容），社区 JSON | 配方写在 Java 里 → 已落地（液体输入未纳入） |
| dsp | 社区开源数据集 JSON（MulanPSL-2.0） | 已落地（按机器档位速度折算） |
| endfield | 仅网上数据，版本会变 | 暂不接入：线上运营、无权威离线数据 |


## 物品 / 建筑图标（可选，本地资源）

图标不写进数据包，按文件名约定放在仓库的 `icons/` 下：

| 用途 | 路径 |
|---|---|
| 物品图标（层级树、配方书、目标预览） | `icons/<pack_key>/<item_id>.png` |
| 游戏页签图标 | `icons/games/<pack_key>.png` |
| 用户自定义页签图标（优先） | `icons/games/custom/<pack_key>.png` |

- `python tools/make_item_icons.py`：给缺图标的物品生成分类色徽章；已安装的 DSP 会尝试从游戏资源提取真实图标，FOUNDRY 已有图标会被压缩到 128px
- `python tools/fetch_item_icons.py`：从 Factorio/Satisfactory/FOUNDRY 维基和 Mindustry GitHub 抓原版物品图标
- `python tools/extract_civ_icons.py`：从 CivIdle 安装目录的 app.asar 提取建筑/资源图标
- 图标来源记录在 `icons/sources.json`（badge / dsp-sprite / wiki:... / cividle-atlas 等），抓取工具只覆盖 badge 项
- `python tools/make_game_icons.py`：生成页签图标（已装游戏提取 exe 图标，其余徽章）
- `python tools/fetch_game_icons.py`：从 Steam 公开 CDN 抓游戏封面做页签图标
- 本仓库/完整版 Release 包含 `icons/`，版权归各自权利人、不适用 MIT（详见 DISCLAIMER.md）；`tools/make_public_release.py` 仍可用于按需裁剪生成不含真实数据/图标的精简副本
