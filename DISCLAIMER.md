# 来源、许可边界与免责声明

本文件适用于「配平计算器」（idle-helper）仓库及其 Release。

## 1. 项目性质与免责声明

- 本项目是个人开发的**非官方、离线、只读**辅助计算工具，与各游戏的开发商、发行商以及下列社区数据源作者**没有隶属、合作、赞助或认可关系**。游戏名称、配方、物品图标、封面等素材和商标归各自权利人所有，提及仅作指称，不暗示官方认可。
- 计算结果基于社区整理或本地导出的配方数据，并含速度档位折算、副产物不计入供给、贪心选线等简化（见 `docs/ALGORITHM.md` 与各数据包 `notes`），**可能与实际游戏版本不一致，仅供规划参考，不构成任何保证**。
- 本项目不联网、不读取运行中的游戏进程、不修改游戏存档或内存、不提供自动化/外挂/作弊功能。
- 请遵守各游戏服务条款、EULA 与所在地区法律。因使用、修改、分发本项目或其生成的数据产生的风险与损失由使用者自行承担；作者不对游戏封禁、数据误差或第三方权利主张作担保。
- **权利人通知**：本仓库应项目所有者要求，公开了其本地整理的配方数据包、原始资料副本与图标素材，便于学习交流与离线使用。若权利人认为任何内容侵犯了您的权利，请通过 GitHub Issues 联系，我们会及时核实并移除相关内容。

## 2. 代码与素材许可

- 作者原创的代码、提取/转换脚本、测试与文档采用 `LICENSE` 的 **MIT License**。
- **游戏配方数据、抽取的原始资料、物品图标/封面等第三方素材不属于 MIT，版权归各自权利人**；随仓库/Release 提供的仅限个人学习与离线使用，不得用于商业再分发或冒充官方；后续是否继续公开由权利人通知决定。
- 第三方依赖见 `docs/THIRD_PARTY.md`，各自保留许可。

## 3. 来源明细

| 对象 | 来源 | 说明 |
|---|---|---|
| FOUNDRY 数据包/原始模板 | 本机已安装游戏的 `StreamingAssets/Templates` YAML + `locale` .mo；`tools/extract_foundry.py`、`tools/make_pack_foundry.py` | 受游戏 EULA 约束，非官方分发；详见 `docs/DATA_SOURCES.md` |
| CivIdle / Industry Idle 数据与图标 | 本机游戏客户端资源只读抽取；`tools/make_packs_legacy.py`、`tools/extract_civ_icons.py` | 受各自 EULA 约束；图标部分来自客户端 PIXI spritesheet（cividle-atlas） |
| Factorio | 官方模组数据仓库 `wube/factorio-data` 的 `recipe.lua`；`tools/extract_factorio.py` 解析；速度按装配机 Mk2 / 钢炉折算 | 再分发受 Factorio EULA 约束 |
| Satisfactory | SatisfactoryTools 社区数据：数据 URL `https://raw.githubusercontent.com/greeny/SatisfactoryTools/master/data/data.json`，项目 `https://github.com/greeny/SatisfactoryTools`；`tools/make_pack_satisfactory.py` | 社区项目数据，许可与再分发条件请以该仓库为准 |
| Mindustry | 官方开源仓库 `Anuken/Mindustry` 的 `core/src/mindustry/content/Blocks.java`：`https://raw.githubusercontent.com/Anuken/Mindustry/master/core/src/mindustry/content/Blocks.java`；`tools/extract_mindustry.py` | 项目 GPLv3，保留出处；液体输入未纳入 |
| 戴森球计划 DSP | 社区开源数据集 `https://github.com/antian369/dsp-calc` 的 `Vanilla.json`/`Buildings.json`，许可 MulanPSL-2.0；`tools/extract_dsp.py` 按机器档位速度折算 | 依 MulanPSL-2.0 保留出处 |
| 终末地 Endfield 数据包 `packs/endfield.json` 与原始快照 `data/_dl/endfield_recipes.json` | 《明日方舟：终末地》1.7 TableCfg 解包数据链：`rmxlinux/EndfieldData` → `OoWJZZoO/endfield-recipes`（构建代码 MIT，快照 2026-11-27）；本仓库 `tools/make_pack_endfield.py` 再转换为每分速率/负耗电 | 非官方同人数据工具，与鹰角网络/GRYPHLINE 无关联；游戏名称/数据/美术版权归权利人；包含派生的配方数值/中英文名称，以及由该仓库快照 `165138e` 导入的 267 个物品图标、17/20 个设施图标与页签 artwork（原 NOTICE 注明图标源 gameheads.gg / static.warfarin.wiki，游戏美术非 MIT）；详见 `docs/ENDFIELD_DATA.md` 与 `docs/third_party/endfield-recipes-NOTICE` |
| Evospace 实验性数据包 `packs/evospace.json`、快照 `data/_dl/evospace_data.json` | `doubleaxe/daxfb-calculator`（MIT）的 `data/evospace/parsed/data.json` version19 社区解析数据；`tools/make_pack_evospace.py` 按上游 calculator.ts 档位倍率展开 | 仓库代码/整理数据 MIT；Evospace 游戏名称/配方数值归权利人；当前派生数值/英文 Label，并从上游 parsed 32px 图集提取380个物品/机器图标；游戏美术权利仍归权利人，上游 LICENSE 存 `docs/third_party/daxfb-calculator-LICENSE`；详见 `docs/EVOSPACE_DATA.md` |
| sample / _template | 作者自编合成示例 | 随项目 MIT |
| 物品图标 `icons/<pack>/` | 逐项来源在 `icons/sources.json`（公开副本 `docs/icon_provenance.json`，1415 条元数据）：Factorio 官方 Wiki `wiki.factorio.com`、Satisfactory Wiki `satisfactory.wiki.gg`、FOUNDRY Wiki `foundry.wiki.gg`、Mindustry GitHub、CivIdle 客户端图集 `cividle-atlas`、DSP 客户端精灵 `dsp-sprite`、Steam 公开 CDN 封面（`tools/fetch_game_icons.py` 本地抓取）、脚本生成的分类色徽章 `badge` | 图标/封面为游戏美术或 Wiki 素材，版权归各自权利人；统计：wiki 754、badge 405、cividle-atlas 146、dsp-sprite 88、github 22 |
| CivIdle 中文名表 `data/cividle_zh_full.json`、`data/names_zh.json` | 游戏内置语言包/名称表只读抽取 | 受游戏 EULA 约束 |
| 外部工具与地址 | `tools/fetch_item_icons.py`、`tools/fetch_game_icons.py`、`tools/make_item_icons.py`、`tools/extract_*.py` 中记录的公开 URL、Steam appid 与本地游戏路径 | 仅用于用户本机复现抓取/提取；本地路径为作者机器路径，可按需修改 |

## 4. Release 文件说明

- `配平计算器-完整版-Windows-x64.zip`：免安装完整便携版，解压后运行 `配平计算器/配平计算器.exe`，内含 7 个真实游戏包、本地数据与图标。
- `配平计算器-完整版-Windows-x64-自解压.exe`：同一完整便携版的自解压封装（无安装行为），双击后自动解到 `%LOCALAPPDATA%\Programs\IdleHelper\portable-<哈希>` 并启动，无需额外解压软件。启动器源码见仓库说明/作者本地，功能仅为解压 zip 并运行主程序。
- 仓库内保留提取/转换脚本与原始资料，供复现、审计与社区修正；完整版与源码同步维护。

### DSP 图标与数据补充（2026-12-26）

- `icons/dsp/` 中的物品与建筑图标来自开源项目 antian369/dsp-calc 的 `icon/Vanilla` 图标集（MulanPSL-2.0，快照 commit ef52e2b8f596）；游戏美术版权归 Youthcat Studio / 《戴森球计划》所有，仅用于本地非官方工具的识别展示，不主张任何美术权利。
- DSP 机器速度与额定耗电换算口径、覆盖范围、未建模项见 `docs/DSP_DATA.md`。

## 5. 相关文档

- `docs/THIRD_PARTY.md`、`docs/OPEN_SOURCE.md`、`docs/DATA_SOURCES.md`、`docs/PACK_FORMAT.md`、`docs/icon_provenance.json`。
