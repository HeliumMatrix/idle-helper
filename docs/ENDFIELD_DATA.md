# 明日方舟：终末地（Endfield）数据接入说明

## 结论

`packs/endfield.json` 是原型加入的第一个新游戏数据包，已能在 C++/Qt 界面直接选择「终末地」页签计算。数据为社区整理的非官方同人资料，不是作者自己抓包；本页记录完整来源链和转换口径，再分发请保留归属。

## 来源链

1. 游戏数据原始整理：`rmxlinux/EndfieldData`，游戏版本 **1.7**（`sourceRef` 19d202b），由社区从游戏 TableCfg 解包整理。
2. 中间整理仓库：`OoWJZZoO/endfield-recipes`（https://github.com/OoWJZZoO/endfield-recipes ），其 `endfield_recipes.json` 提供 `items(267) / facilities(23) / recipes(400)`；该仓库脚本代码 MIT，NOTICE 明确说明配方数据来自 EndfieldData、游戏美术资源不属于 MIT。
3. 本仓库快照：`data/_dl/endfield_recipes.json`（248,499 字节，sha256 `90ed9157b4cb430181313e8b8cf764666839d1928a1f7d77c6db93c13cfcd8b7`，`extractedAt` 2026-11-27）。
4. 转换脚本：`tools/make_pack_endfield.py`；生成物 `packs/endfield.json`（约 200KB）。

## 转换口径

- 物品：全部 267 项保留；`zh` 用名称表的官方中文（267/267 有中文名），`en` 保留英文，另存 `endfield_category / tier / is_base_resource`。C++ 已读取 `endfield_category`：上游标记为 `natural_resource` 或 `collection_material` 的物品（包括可由种植/采种设施产出的种子、作物、惰气与水等）在配方书统一归入「自然资源」而非仅靠启发式；其余仍按配方投入关系划分为阶段/最终/中间/暂无配方。
- 建筑：23 个设施中保留被常驻物品配方使用的 20 个；`building` 为设施 id，`label_zh` 为「设施中文名－主产物中文名（+副产物）」。
- 配方：原始 400 条，跳过活动限时配方（`availability.eventId`）21 条、无物品产出的纯发电配方 12 条、无效 0 条 → 保留 **367 条常驻物品配方**。
- 速率：`每分投入/产出 = 单次 amount × 60 / craftingTime`；若同物品多项合并求和，保留 6 位小数。
- 电力：建筑耗电 `powerConsumption` 记为负值（每座），例如精炼炉/粉碎机 -5、配件机 -20、反应池 -50、扩容反应池 -100；暂未建模 `producedPowerW` 正发电（纯发电配方已被排除）及不同档位设备效率。
- 约束/缺口：未建模建筑造价（construction 为空）、科技解锁、气体环境（requiredGasEnv/producedGasEnv）、副产物供给抵扣（与 Python 核心限制一致）。
- 图标：已从 `OoWJZZoO/endfield-recipes` 快照 `165138e` 的 `assets/items/*.webp` 与 `assets/facilities/*.webp` 导入并转成 128px PNG：`icons/endfield/<itemId>.png` **267/267 全部物品有图标**；设施图标 17/20（缺图设施由通用逻辑回退到主产物图标）；页签图标 `icons/games/endfield.png` 使用设施 artwork。该仓库 NOTICE 说明图标原始来源 `gameheads.gg/images/endfield/` 与 `static.warfarin.wiki/v4/itemicon/`，游戏美术不属于 MIT、版权归鹰角/GRYPHLINE；原始 NOTICE/LICENSE 副本保存在 `docs/third_party/endfield-recipes-NOTICE`、`-LICENSE`。

## 当前 C++ 原型验证

- PACKS=10；采用上游官方分类后 `PACK endfield items=267 units=367 final=40 intermediate=157 natural=51 machine=0 norecipe=19 localized=267`（51 = 48 natural_resource + 1 collection_material + 2 其他天然产物）；旧启发式结果为 final53/int172/natural23，容易把种子等误当最终产物。自检新增 `ENDFIELD categories ... countsOk=yes`。
- 默认目标由核心自动选为 `item_Ingredient_flour_1`（面粉）：新建 1 座、电力 -5，规划正常；全部包 selftest PASS，ctest 通过。
- 截图 `cpp/docs/prototype-endfield.png`、带图标的配方书 `cpp/docs/prototype-recipe-book-endfield.png`。

## 后续

- 图标版权与署名见 NOTICE/`docs/third_party/`；如权利人要求移除会依 DISCLAIMER 处理。
- 其他自动化游戏按同一流水线扩展：合法/可追溯的数据源 → `data/_dl` 快照 → `tools/make_pack_<game>.py` → `packs/<game>.json` → C++ 页签自动出现；官方分类/阶段目标/获取提示/设备档位逐步补全。
