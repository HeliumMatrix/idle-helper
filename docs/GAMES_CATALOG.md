# 自动化 / 工厂类游戏数据总目录

> 用途：决定"下一个加哪个游戏"。判定标准只有一条：**能不能拿到完整配方数据**。
> 状态：✅ 已有包 ｜ 🔜 计划中 ｜ ⚠️ 数据难 ｜ ❌ 暂不考虑

## 一、已有游戏包

| 游戏 | 数据来源 | 状态 |
|---|---|---|
| 放置文明 CivIdle | 游戏 app.asar 内配方表（只读抽取） | ✅ |
| 放置工业 Industry Idle | 游戏 app.asar 内建筑表 + 存档市场价 | ✅ |
| FOUNDRY | StreamingAssets/Templates YAML + locale .mo | ✅ 887 单元（含液体/气体） |

## 二、官方数据可直接拿（优先做）

| 游戏 | 数据形态 | 来源 | 难度 |
|---|---|---|---|
| 异星工厂 Factorio | Lua 原型（data.raw） | 官方 wube/factorio-data 仓库；本机装了可直接跑 data 导出 | 中（要 Lua 解析或社区 JSON） |
| Satisfactory | JSON（data.json） | SatisfactoryTools 仓库（已下载，见 data/_dl/） | ✅ 211 单元（英文名，待补中文） |
| Mindustry | Java 内容类 | 开源仓库 Blocks.java（GPLv3） | ✅ 18 单元（英文名，液体输入未纳入） |
| 戴森球计划 DSP | dsp-calc 开源数据集 JSON（MulanPSL-2.0） | 社区开源仓库 | ✅ 611 单元（中文名，按机器档位速度折算） |
| Shapez / Shapez 2 | 图案合成规则（非传统配方） | 游戏数据 + 社区 | ✅ Shapez 1 已内置形状求解器页签；Shapez 2 平台化模型不适用，暂不接入 |
| Captain of Industry | Unity 资源 | 游戏内数据 + 社区表格 | 中高 |
| 缺氧 Oxygen Not Included | Unity 资源（元素/配方） | 游戏内数据 + 社区数据库 | 中高 |

## 三、数据在游戏里但要解包（次优先）

| 游戏 | 形态 | 解包难度 |
|---|---|---|
| Anno 1800 | .rda 归档 + 社区计算器 | 中（有开源 rda 工具） | 暂不接入：需 .rda 解包链路，社区已有成熟计算器，优先级低 |
| 工厂镇 Factory Town | Unity 资源 | 中 |
| 生产线 Production Line | Unity 资源 | 中 |
| Big Pharma | 自定义数据 | 中 |
| Autonauts | Unity 资源 | 中 |
| Desynced | Unity 资源 | 中 |
| Techtonica | UE .pak | 高（需 FModel） |
| Astro Colony | UE .pak | 高 |
| Nova Lands | Unity | 中 |
| Forge Industry | Unity | 中 |
| Plan B: Terraform | Unity | 中 |
| The Crust | UE .pak | 高 |
| RAILGRADE | UE .pak（本机已装） | 高 |
| Modulus（新作） | 未知 | 待查 |

## 四、社区数据为主（需爬取，注意授权）

| 游戏 | 社区源 |
|---|---|
| Anno 1800 | anno-calculator / 各 wiki 生产链表 |
| Factorio 模组 | 官方 mod portal 的 data.raw 导出、社区 JSON |
| Satisfactory 模组 | SMR 模组页面 |
| DSP 模组（创世之书 GenesisBook 等） | GitHub 仓库 / 社区攻略 |
| Mindustry 模组 | 模组仓库（JSON 格式，易接入） |
| FOUNDRY 模组 | Steam 创意工坊 / 模组仓库 |

## 五、暂不考虑

| 游戏 | 原因 |
|---|---|
| 明日方舟：终末地 | 线上运营，无权威离线数据；版本会新增配方；本机未安装 |
| Infinifactory / Opus Magnum | 关卡制，没有持续生产链，模型不适用 |
| 异星探险家 Astroneer | 有制造但无自动化产线 |
| 我的世界科技模组 | 数据分散在数百个模组，工作量不可控 |

## 六、模组处理原则

模组 = 在原版包上打补丁：
1. 先有原版包；
2. 模组包只记录"新增/修改/删除"的配方（delta）；
3. 加载时原版 + delta 合并，避免每个模组复制一份完整数据。

## 七、开源合规（重要）

- 仓库只提交**转换脚本 + 包格式**，不提交游戏美术资源；
- 配方数值是否可直接分发：不同游戏授权不同，Factorio/Mindustry 社区惯例较宽松，
  Satisfactory/FOUNDRY 保守；默认策略是**提供脚本让用户本地生成**；
- 图标一律不打包，除非明确授权；用户本地可自行提取。
