# Evospace 实验性数据包说明

`packs/evospace.json` 是第二个新增真实游戏数据包（实验性），由 `tools/make_pack_evospace.py` 从 MIT 许可的 `doubleaxe/daxfb-calculator` 社区解析数据生成。

## 来源与许可

- 上游仓库：`https://github.com/doubleaxe/daxfb-calculator`（MIT LICENSE）；数据文件 `data/evospace/parsed/data.json`，抓取/解析目录 version19。
- 本仓库快照：`data/_dl/evospace_data.json`（约1.0MB），转换脚本 `tools/make_pack_evospace.py`，生成 `packs/evospace.json`（约1.2MB）。
- Evospace 是商业游戏；其名称/配方数值/美术版权归权利人。本包再分发社区整理的数值标签与从 MIT 仓库 parsed 图集提取的小图标（原始游戏美术权利仍归权利人）；使用英文原文并明确标「未汉化」。上游 LICENSE 副本：`docs/third_party/daxfb-calculator-LICENSE`。

## 清洗与建模口径

- 原始 54 配方字典 / 714 项物品。剔除 Constructor/Deconstructor **946 条**建筑蓝图/拆解配方（否则会把造机器当生产）；再剔除无物品输入/产出（纯资源/能量转换等）**93 条**；保留 27 个生产字典的 **301 条**基础生产配方、**234 个**被这些配方引用的物料物品。
- 上游每个配方字典对应多种机器档位（如 Macerator Tier1..7）。按 `Items[].Recipe.{RecipeDictionary,Tier}` 找出可用机器，共 **146 种机器/档位**；每条基础配方按可用机器展开为产线单元，去重后 **1786 个** `machineName::recipeName` 单元。
- 产速严格按上游 `data/evospace/calculator/calculator.ts`（TICKS_PER_SECOND=20）：

```text
每秒 = count × item.UnitMul × 1.5^(machineTier - dictionaryStartTier) × 20 / Ticks
每分 = 上式 × 60 = count × item.UnitMul × 1.5^tierDiff × 1200 / Ticks
```

  `unitMul` 取物品自身字段（缺省1），`tierDiff` 以该配方字典最小可用机器档位为0。机器档位展开后每个 unit 的 `speed_factor` 固定，核心可按普通离散配方计数，无需更改核心模型。
- **未建模**：电力/热/动能等 `ResourceInput/ResourceOutput`（Evospace 的机器速度档位表/泵特殊倍率未用于额外功耗换算）、建筑造价、科技解锁、流体容量 Capacity、资源生成/采集设备；`features.power=false, construction=false`，界面 KPI 明确显示「— / 该数据包暂未建模电力」「建材造价暂未收录」，摘要同样如实说明。

## 验证

- `tools/check_packs.py evospace`：234物品/146建筑/1786单元/214产出/0纯发电/0问题 OK。
- `tools/audit_plans.py evospace`：检查40个目标×4种数量，全部通过。
- C++ `PACK evospace items=234 units=1786 final=53 intermediate=161 natural=20 machine=0 norecipe=0 localized=0`；默认目标 `AluminiumBlockStaticItem`（Aluminium Block）新建8座。
- 自检 `EVOSPACE experimental: target=AluminiumBlockStaticItem buildings=8 powerModel=no constructionModel=no KPI-dash=yes summaryHonest=yes result=ok`；CTest 2/2 passed（Qt selftest PACKS 11）。截图 `cpp/docs/prototype-evospace.png`（真实图标）、`cpp/docs/prototype-recipe-book-evospace.png`。

## 局限

- 全部英文，属于**实验性/未汉化**包；配方书会标黄提示未汉化，不把机翻当官方。已通过 `tools/import_evospace_icons.py` 从上游 `images.png`(320×2304, 32px格)+`images.json` 提取图标：`icons/evospace/` 共 **380 个 PNG（234物品 + 146机器，全匹配无缺失）**，均从32px源用最近邻整数放大到128px保留像素风锐利边缘，供高 DPI 使用；页签 `icons/games/evospace.png` 同样128px，使用 Copper Macerator 图块；没有图标的额外美术不伪造。
- 只支持离散物品配方；仅资源转换的蒸汽/发电/热交换等不在包内；配方产出中的资源输出被忽略。
- 仅用于规划参考，不应视为 Evospace 完整游戏模拟；若上游数据/公式更新，重新运行转换脚本并审计。
