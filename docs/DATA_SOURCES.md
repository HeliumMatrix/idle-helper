# 各游戏的数据来源（dump 适配器契约）

每个游戏一个导出脚本，输出统一格式 packs/<key>.json（格式见 PACK_FORMAT.md）。

"读取运行中的游戏"在本项目里 = **用户在本机导出一次**，而不是程序去读进程内存。
这样每个游戏只需要一个适配器，出口格式统一，界面自动出现新页签。

## 通用流程

~~~bash
# 1) 从游戏导出原始数据（各游戏不同，见下表）
python tools/extract_<game>.py

# 2) 规范成标准包（校验 + 补名字 + 去重）
python tools/import_pack.py data/<game>_raw.json -o packs/<game>.json

# 3) 验证
python kernel.py <game> plan <物品> <数量>
python tools/check_packs.py <game>
~~~

## 各游戏导出方式

| 游戏 | 导出方式 | 脚本 | 状态 |
|---|---|---|---|
| FOUNDRY | 游戏自带 StreamingAssets/Templates（YAML）+ locale .mo；含 ElementTemplate 液体/气体 | extract_foundry.py + make_pack_foundry.py | 可用（887 单元） |
| Satisfactory | 社区 docs.json / SatisfactoryTools data.json | make_pack_satisfactory.py | 可用 |
| Factorio | 官方 data.raw（Lua）；有条件时可用 factorio.exe --dump-data | extract_factorio.py | 可用（速度按装配机Mk2/钢炉折算；插件用「增益」下拉） |
| Mindustry | 开源仓库 Blocks.java | extract_mindustry.py | 可用 |
| CivIdle / Industry Idle | 游戏资源包内配方表 | make_packs_legacy.py | 可用 |
| DSP 戴森球计划 | 社区开源数据集 Vanilla.json + Buildings.json（MulanPSL-2.0） | extract_dsp.py | 可用（611 单元；机器档位速度 + 增产剂按配方白名单） |
| 任意其它单机自动化游戏 | 自行提取后按模板输出 JSON | import_pack.py 校验 | 待适配 |

## 适配器写法（新游戏）

1. 读取该游戏的原始数据（文件/资源/控制台导出）；
2. 组装成最小 JSON：items + units（模板见 packs/_template.json）；
3. 跑 import_pack.py 规范化；
4. 跑 check_packs.py 体检；
5. 启动界面，新包会自动出现在页签里。

## 不适用的游戏

- **纯线上运营、配方只存在服务端的游戏**（如终末地）：无法离线导出，不纳入；
- 数据加密/混淆严重且无模组接口的游戏：成本过高；
- 没有合成/生产链系统的游戏：模型不适用。

## 这个约定的边界

能做到"任意**能导出数据**的单机自动化游戏"，
做不到"任意游戏"：入口侧每个游戏都必须单独写适配器，
统一的是出口格式（packs/*.json），不是读取方式。
