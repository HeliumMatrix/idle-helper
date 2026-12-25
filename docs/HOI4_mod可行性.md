# HOI4 自动化/辅助 Mod 可行性简报（子智能体 B，2026-11 访问）

红线声明：以下仅为正版环境下 mod 数据文件创作的研发结论。开发、测试与发布一律基于 Steam 正版 HOI4 与官方启动器；不研究、不触碰任何 DRM/破解内容。证据来自 hoi4.paradoxwikis.com 当前文档（页面标注至 1.19）。

## 一、标准结构与发布
mod 放在用户目录 mod/ 下：外层 .mod 描述文件 + mod 目录内 descriptor.mod（name/path/tags/supported_version/version）、thumbnail.png，目录结构镜像游戏（common/events/interface/history/localisation/gfx）。同名文件覆盖原版、独立文件名追加；txt 用 UTF-8 无 BOM、yml 用 BOM；禁止直改游戏安装目录。发布经启动器 Upload mod 上传创意工坊（按 remote_file_id 存储），即必须经 Steam 正版客户端。
证据：https://hoi4.paradoxwikis.com/Mod_structure ，https://hoi4.paradoxwikis.com/Modding

## 二、五功能可行性矩阵
| 功能 | 判定 | 关键证据 |
|---|---|---|
| 1 接管军队 | 受限 | 作战命令自动执行是原版功能（前线+进攻线激活即自动执行）；脚本层只有 ai_strategy（front_control 可设 execution_type/execute_order/manual_attack）能影响 AI 国家的行为，无任何 effect 可直接给玩家师下令 |
| 2 自动规划 | 部分可行 | add_building_construction（level/instant_build）操作建造；add_equipment_production 新建生产线并指定工厂数/效率；贸易法=idea 可切换，进口可脚本化为 create_purchase_contract；科研无挂队列：set_technology 直接授予、add_tech_bonus 加成、add_research_slot 加槽 |
| 3 托管经济 | 部分可行 | on_actions 提供 on_daily/on_weekly/on_monthly（含 on_daily_TAG 单国版）周期 tick，wiki 明确警告逐国 on_daily 属 performance heavy；scripted GUI（common/scripted_guis 加 interface/*.gui，含 effects/triggers/AI 字段）做总控面板 |
| 4 性能优化 | 部分可行 | 公认瓶颈：前线 AI、师/空军数量、逐 tick 事件；mod 层可压 AI 师数（build_army/unit_ratio/role_ratio）、少用逐国 tick |
| 5 重写教程 | 部分可行（工作量大） | 原版教程是独立脚本系统 tutorial/tutorial.txt（须含至少一个 tutorial={}，引用 state ID，损坏即启动崩溃，mod 覆盖须保持原文件名）；wiki 无专门教程 modding 页；建议改用 scripted GUI 加事件做引导式新教程而非整体替换 |
证据：https://hoi4.paradoxwikis.com/AI_modding ，https://hoi4.paradoxwikis.com/Division_modding ，https://hoi4.paradoxwikis.com/Technology_modding ，https://hoi4.paradoxwikis.com/On_action ，https://hoi4.paradoxwikis.com/Scripted_GUI_modding ，https://hoi4.paradoxwikis.com/Patch_1.11.X ，https://hoi4.paradoxwikis.com/Troubleshooting

## 三、推荐架构（目录草案）
```
autohoi/
  descriptor.mod            # supported_version 随版本更新
  common/on_actions/        # 优先 on_daily_TAG / on_weekly
  common/scripted_guis/     # 总控面板（开关/预算/优先级）
  common/scripted_effects/  # 决策内核：建造/生产/贸易/科研/训练/记账
  common/ai_strategy/       # 托管模式行为偏好
  common/defines/           # AI 上限与性能调参
  events/  interface/  localisation/
```
拆成可独立开关的子 mod（经济包/军事包/教程包），减少覆盖冲突、便于维护。核心瓶颈：脚本只能写入游戏状态、无法读取既有建造/生产/科研队列，必须用变量自行记账。

## 四、合规与发布要点
- 正版前提：开发、测试、发布仅用 Steam 正版与官方启动器；Workshop 上传走启动器 Upload mod；付费/捐赠式分发须看 App-Specific Terms。
- Steam 条款（已核实）：上传即向 Valve 免费授予许可，Valve 有权因任何原因限制或下架（SSA 6.B，https://store.steampowered.com/subscriber_agreement/ ）。
- Paradox 条款：发布前须读 EULA/用户内容条款（legal.paradoxplaza.com；本环境无法访问，需在正常网络逐条核实，本文不转述未核实内容）。
- 遵守 wiki 规范：不直改安装目录、独立文件名优先、UTF-8 编码、Git 加 WinMerge 做版本合并；supported_version 每个大版本（当前 1.19）跟进。

## 调研备注（给上游）
hoi4 wiki 全程可访问（web_fetch 200）；Paradox 官方法务站 legal.paradoxplaza.com 与 paradoxinteractive.com/legal/ 在本环境无法访问（DNS/404），Paradox EULA 原文条款未能核实，已如实标注；Steam 订阅协议 6.B 已全文核实。