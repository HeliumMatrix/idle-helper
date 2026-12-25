# 配平计算器 v2.0

**一个程序，同时服务两个游戏：CivIdle（放置文明）与 Industry Idle（放置工业）。**
双击 exe 即用，完全离线。

## 特点

- 只读、本地、不联网、不碰游戏进程，不模拟任何操作
- 两个游戏各一个页签，共用同一套规划内核，配方表都打包在 exe 里
- 数据来自内置配方表（游戏 app.asar 只读抽取）与游戏内导出的存档
- 中文资源名 + 游戏内部代码同时显示，输入哪种都能识别
- 单目标 / 多目标一次求解，多个目标共享的中间产物只算一次
- 建材需求自动扣除库存，可选「建材也纳入扩建链」
- 放置工业额外算新增净电力
- 方案（目标 + 建筑 + 库存）可命名保存，下次一键载入

## 启动

方式一：exe（推荐）

桌面「放置类顾问」文件夹（已部署好，双击即可）：

    放置类顾问.exe                        单文件版，约 10 MB
    放置类顾问-文件夹版\放置类顾问-文件夹版.exe   文件夹版，启动更快

**重要**：exe 不要放在 DSH 工作区（default-workspace）里运行。工作区里的程序会被
限制写临时目录，单文件版会报「Could not create temporary directory」；复制到桌面
或其它普通目录就正常。

单文件版运行时会把自己解包到临时目录。如果安全软件拦了这一步（报
「Could not create temporary directory」），要么把程序加进信任区，要么直接用
免解包的文件夹版：

    dist\放置类顾问-文件夹版\放置类顾问-文件夹版.exe

加信任区（以本机在用的火绒为例）：火绒主界面 → 右上角齿轮「设置」→
「安全设置」→「信任区」→「添加文件」选中 放置类顾问.exe（或「添加目录」
选中整个 dist 文件夹）→ 确定。之后双击单文件版即可。

win10/11 自带 Defender 的话：设置 → 隐私和安全性 → Windows 安全中心 →
病毒和威胁防护 → 管理设置 → 排除项 → 添加排除项 → 文件或文件夹。

方式二：源码

    python idle-app/main.py

（Python 3.10+，仅用标准库 tkinter，无需安装任何依赖）

## 最快上手：无脑模式

打开程序 → 自动读取最新存档 → 直接显示「现在最该做的事」（2-3 条）：

1. 先补当前缺口（会卡住产线的资源）
2. 涨科技（科学类资源，按最浅的链给）
3. 涨经济：放置文明看硬币产线；放置工业读存档里的市场价，算你已有产线里
   单座净赚最多的一条（卖价 − 原料价），建议扩产它

顶部有「下一步做什么」按钮，随时按当前存档重算。
下面的目标规划、选址、体检是进阶功能，不需要的话完全不用碰。

## 用法

1. **导入存档**（两个游戏都支持）
   - 点「自动扫描」：按内容自动识别属于哪个游戏，只列当前页签对应的存档
     - 放置文明：%APPDATA%\CivIdleSaves（最新）与 CivIdleLocal（备份 CivIdle_1..10）
     - 放置工业：%APPDATA%\IndustryIdle\IdlePinballBreakout（明文 JSON）
   - 也可以手动「选择存档文件」
   - 放置工业的存档是明文 JSON，直接读，不用手动填建筑
2. 导入后右侧显示**产消平衡**：缺口为红字，双击某一行可把它加入目标
3. **加目标**：选资源 + 填数量 →「加入目标」，可以加多个；
   也可以选**策略**（科研优先 / 经济优先 / 信仰文化 / 均衡发展），
   点「按策略填目标」一次填好一组带权重的目标（以「数量/周期」为主目标基准）
4. **生成扩建计划**：新增建筑清单（含为产目标而建的上游）、建材需求，
   放置工业还给出新增净电力
5. **查看生产链** / **单步建议**：看某个资源的完整上游，或「下一座建什么最划算」
6. **施工单**：生成计划后点「施工单」，弹出置顶小窗，列出每座建筑「已建/需建」，
   每 4 秒重读存档自动勾进度，全部完成会提示。它只读存档、只显示，不向游戏发任何操作。
7. **选址建议**（放置文明）：按扩建清单给每座新建筑列出候选地块与理由，
   附一张字符地图（@ 已有建筑 / # 空地+沉积 / 数字=建议点）；
   还会指出「占着沉积却没用到的建筑」，这类是可以验证的搬迁建议
6. **方案**：底部输入名字 →「保存方案」；下次「载入」即可恢复目标和库存
8. **导出报告**：当前页签的 Markdown / JSON，默认存到桌面（两个游戏各导各的）

## 规划口径（重要）

- 目标数量 = **每周期净增**，不是总产量
- 「现有建筑」按**空闲产能**抵扣：导入存档后会自动填入，但它默认假定这些建筑
  是空闲的；若它们正在为现有产线服务，规划会少算，请清空该框再规划
  （计划里会标明抵扣了几座，看到提示即可判断）
- 未计伟人 / 奇观 / 科技 / 政策带来的等级加成与产出倍率（游戏里是全局 levelBoost），
  这部分数据在服务端，客户端 bundle 里没有，离线算不出来
- 选址按「沉积匹配 + 到上游距离 + 紧邻同类 + 邻接密度 + 离主干距离」打分，
  仍未计奇观半径与道路加成
- 选产线：先按「投入种类少 + 单座产量高」出方案，再在链上逐条换产线试算，
  保留新增建筑最少的组合（plan_best，约 3 ms）。仍可能不是全局最优，但已避开
  「+5 科学要 250 座采砂场」这类跨时代方案
- 建材需求是**一次性**消耗，扣库存后给出剩余缺口
- 新建 vs 升级：游戏公式是 \`成本 = 建造材料 × 10 × 1.5^当前等级\`（新建 = 等级 0），
  所以只要还有空地，新建永远比升级省材料；升级的价值是"不占新地块"。
  计划里会对已有同类建筑给出这两条路的成本对比
- 放置工业的耗电按建筑 power 字段累加，负值即耗电；净电力为负时
  会给出「补电参考」（优先无燃料电厂：风电/太阳能/地热/水电，按座数从少到多）

## 目录

| 路径 | 作用 |
|---|---|
| idle-app/main.py | tkinter 界面（两个页签） |
| idle-app/README.md | 本文档 |
| idle-app/dist/ | 打包产物（单文件版 + 文件夹版） |
| idle-app/build_exe.ps1 | 一键重新打包（需 pip install pyinstaller） |
| idle-app/make_icon.py | 生成 icon.ico（需 Pillow，仅构建用） |
| planner.py | 规划内核：多目标、共享中间产物、建材、电力 |
| cividle_advisor.py / industryidle_advisor.py | 数据加载 + 命令行 |
| paths.py | 源码 / 打包两种运行方式的路径 |
| data/ | 配方表、中文名 |
| tests/test_planner.py | 规划内核单元测试 |

## 通用计算器（多游戏）

第三个页签「通用计算器」加载 packs/*.json，不绑定具体游戏：

1. 选游戏包 → 选目标物品（中文名或 id 都能认）→ 填数量 →「生成计划」
2. 输出分两个视图：
   - **文本**：每座建筑产出/投入
   - **层级（可折叠）**：目标 → 上游逐层展开，Treeview 原生折叠
3. 「桑基图」：生成 SVG 流程图（资源为节点、线宽=流量），自动用浏览器打开

现有数据包：CivIdle、Industry Idle、FOUNDRY、Satisfactory、Factorio，外加一个
纯合成的 sample 包（clone 后立刻能跑通界面）。

图标：若 `icons/<包名>/<物品id>.png` 存在，层级视图会自动显示图标；
`tools/extract_icons_foundry.py` 可从 FOUNDRY 资源包批量提取（需 UnityPy；图标来源与许可边界见仓库根目录 DISCLAIMER.md）。

## 命令行也能用

    python cividle_advisor.py plan Tool:5,Steel:3 LumberMill:2 --stock Wood:40
    python cividle_advisor.py next LumberMill:2,IronForge:1 Tool
    python cividle_advisor.py review            # 地块体检：占沉积、无下游、每格产出
    python cividle_advisor.py grow Hut 5        # 新建 vs 升级的成本对比
    python industryidle_advisor.py plan Steel:4 SteelMill:2
    python industryidle_advisor.py balance SteelMill:2,LumberMill:1

## 开发者

    python tests/test_planner.py      # 规划内核单元测试（11 项）
    python idle-app/main.py --selftest  # 界面自检（不开窗、跑通规划，退出码 0 即通过）
    powershell -ExecutionPolicy Bypass -File idle-app/build_exe.ps1   # 重新打包

自检结果会写进 %APPDATA%\IdleHelper\selftest.log（打包后的 windowed exe 没有控制台，
靠这个文件取证；也可用环境变量 IDLE_SELFTEST_LOG 指定路径）。

## 数据与用户文件

| 内容 | 位置 |
|---|---|
| 配方表 | data/cividle_recipes.json、data/industryidle_buildings.json |
| 中文名 | data/names_zh.json（CivIdle 段为游戏内置简体语言包，官方译名） |
| 游戏全量译名 | data/cividle_zh_full.json（1544 条，用于奇观等配方表外条目） |
| 保存的方案 | %APPDATA%\IdleHelper\presets.json |
| 自检日志 | %APPDATA%\IdleHelper\selftest.log |

## 拒绝自动化的说明

Fishpond 工作室的服务条款禁止自动化 / bot / 修改游戏，所以本工具**只做分析和建议**，
建造与操作全部由你手动完成。
