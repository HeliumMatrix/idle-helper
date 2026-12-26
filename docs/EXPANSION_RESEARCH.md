# 新游戏 / 热门 Mod 扩展调研（2026-12-26）

目标：在已落地的《明日方舟：终末地》之外继续扩展更多自动化游戏或热门 Mod，同时坚持来源可追溯、许可明确、数据质量可审计。

## 已调研候选

| 候选 | 上游/数据形态 | 许可 | 评估与阻碍 | 结论 |
|---|---|---|---|---|
| Captain of Industry | `doubleaxe/daxfb-calculator`，`data/coi/parsed/data.json` 597KB：361 items、122 recipeDictionaries、691 recipes | 仓库 MIT | 数据完整但仅英文 Label；recipes 含 Worker/Maintenance 消耗、MechPower/Electricity 虚拟产物与 56 条 Contract 贸易配方，需要剔除虚拟流/合同并处理电力正产出；没有官方中文名称，直接机翻会冒充官方，不符合现有汉化口径 | 暂缓，等中文术语来源/或明确允许英文未汉化 pack 后再做 |
| Evospace | 同仓库 `data/evospace/parsed/data.json` 1.07MB：54 recipe dictionaries、714 items；另有 `images.png` 图集 | 仓库 MIT | 数据可解析且为真正自动化工厂游戏，但 714 items 只有英文 Label；剔除 Constructor/Deconstructor 946 条建筑蓝图配方与 93 条无物品产出条目后仍有 301 条生产配方/234 物品，含 Builder 类物品；更重要的是上游 `calculator.ts` 表明产速=`count*unitMul*1.5^tierDiff*20/Ticks`（每档机器 +50% 速，还有 pump 特殊档位表），Our pack schema only unit rate without tier multiplier, naive amount/Ticks would be wrong | 暂缓；需要先支持机器档位倍率/unitMul 建模后再转换 |
| Techtonica | `rhys-ender/techtonica-calculator`（GPL-3.0）含 extractor 从本机游戏读取 asset，但仓库未提交配方 output；`maxime-lucas/techtonica-calculator` 无 license 且数据硬编码 TS | GPL-3.0 / 无许可 | 没有独立可再分发的干净数据文件；后者缺乏许可不宜复用 | 暂不采用 |
| Anno 1800 | `NiHoel/Anno1800Calculator` ★119、MIT；另有多个 MIT 计算器 | MIT | 数据可能可提取，但属于城市/生产链模拟而非典型传送带自动化工厂，物品链/人口需求模型与当前单目标 recipe planner 不完全同构 | 候选池，优先级低于纯自动化工厂 |
| Oxygen Not Included | `david-j-lee/oni-calc`（MIT）、`ChrisBeaumont/oni`（MIT）等 | MIT | 元素/相变/气压/复制人系统与普通配方差异大，数据可能是 Python/JS 模型不可直接映射 packs schema | 候选池，需单独建模 |
| Factory Town | 多个社区计算器，多数无 license / 无独立结构化数据 | 不详 | 数据来源和许可不清 | 不使用来源不明的数据 |
| Shapez 2 | `no-one-0/shapez2-ros-calc` BSD-2、`Kaiolohia/Shapez-2-Python-MAM-planner` 无 license | BSD-2 / 无 | Shapez 是图形/形状加工模型，已有旧 Python Shapez 求解器；不是普通离散配方配平 | 不作为普通 pack，保留独立求解器路线 |

## Factorio 热门 Mod 的可行性

- 优点：普通配方数值可以复用现有 recipe→pack schema；Factorio 模组通常自带 locale（可能含 zh-CN）和图标，百科/官方 Wiki 内容缺失只影响「获取提示」，不妨碍配平与配方书。
- 难点：Krastorio 2 / Space Exploration 等主流大 Mod 的原型分散在多阶段 Lua/数据阶段，包含脚本生成配方、复杂科技/品质/流体条件；仓库现有静态提取正则无法可靠直接导入，需要实际执行 Factorio data 阶段或使用可靠的社区 data.raw 导出源；此外需逐个确认 Mod 许可与再分发条款。
- 建议路线：先选 1 个结构简单、明确许可、提供 data.raw JSON 或独立 locale 的热门 Mod 做垂直切片；百科提示可标记为「该 Mod 暂无离线资料」，UI 继续使用通用自然原料待补全卡，不伪造 Wiki。

## 下一步排序

1. 先做「英文可用、明确标未汉化」的通用导入能力，再考虑 Evospace / Captain of Industry 这类 MIT 数据无中文的包；保持不把机翻当官方。
2. 若用户偏好中文完整度，优先寻找带官方中文/官方 Wiki 的新游戏，而不是为了数量堆英文包。
3. Factorio Mod 支持作为独立里程碑，先做单 Mod 数据来源与许可审计。
