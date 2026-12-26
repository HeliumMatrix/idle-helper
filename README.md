# 配平计算器（Factory Balancing Calculator）

给工厂 / 自动化类游戏用的**离线配平计算器**：读取配方表，算出"要产 X 需要多少建筑、
多少上游、多少建材"，并给出桑基图和可折叠的生产链。

> 本项目只做计算与展示：不联网、不读游戏进程、不自动操作游戏。

## 支持的游戏（数据包）

| 包 | 单元数 | 数据来源 |
|---|---|---|
| FOUNDRY | 887 | 游戏自带 StreamingAssets/Templates（YAML）+ 官方中文语言包（含液体/气体） |
| Satisfactory | 211 | SatisfactoryTools 社区数据 |
| Factorio | 188 | 官方 factorio-data 的 recipe.lua（速度按装配机Mk2/钢炉折算） |
| CivIdle / Industry Idle | 131 / 104 | 游戏资源只读抽取（Industry Idle 另有 110 座建筑） |
| Mindustry | 18 | 开源仓库 Blocks.java |
| DSP 戴森球计划 | 611 | dsp-calc 开源数据集（按机器档位速度折算） |
| 明日方舟：终末地 | 367 | rmxlinux/EndfieldData 1.7 解包数据 → OoWJZZoO/endfield-recipes 整理（非官方同人；详见 docs/ENDFIELD_DATA.md） |
| Evospace（实验性/未汉化） | 1786 | doubleaxe/daxfb-calculator MIT 社区解析数据，按机器档位展开；详见 docs/EVOSPACE_DATA.md |
| sample | 4 | 纯合成示例（用于测试与演示） |

**本仓库已按作者决定完整公开**：`packs/`、`data/`、`icons/` 随仓库与 Release 提供（来源、许可边界与免责声明见 [DISCLAIMER.md](DISCLAIMER.md)）；也可以用仓库脚本从你本地的游戏文件重新生成；
没装游戏也可以先用 packs/sample.json 体验：只有示例包时软件会自动显示「示例」页签；
一旦生成了真实游戏数据包，示例页签默认隐藏（可在 视图→显示示例页签 手动打开）。

## C++ / Qt 6 原生原型（当前分支 `cpp-rewrite`）

Python 版仍是完整旧版；C++/Qt 6 版是正在持续迭代的**原生桌面原型**，最终用户无需安装 Python。

- 源码：`cpp/src/core.hpp`（纯标准 C++17 配平内核）+ `cpp/src/qt/`（Qt Widgets 界面、数据加载、主题、原生桑基流向图）；核心可脱离 Qt 单独构建。
- 当前内置/随仓库 11 个页签：FOUNDRY、Satisfactory、Factorio、**明日方舟：终末地**、**Evospace（实验性/未汉化）**、CivIdle、Industry Idle、Mindustry·塞普罗、Mindustry·埃里克尔、DSP 戴森球计划、示例；额外 `packs/<key>.json` 可自动发现，无需重编译。
- 已迁移功能：配方书分类/中英文搜索/真实图标与徽章、实时配平、新增建筑与建材/副产物明细、桑基流向图页签、DSP 六种可合成矩阵层级与设备档位选择、Factorio 官方 Wiki 中文译名与获取提示、Endfield 367 条常驻配方与非官方归属说明、一键复制方案摘要、恢复本页默认。
- 体验：浅色/夜间、80%–160% 统一缩放、可拖动动画游戏页签（窄窗滚动箭头）、`Ctrl+F` 配方搜索、`Alt+1…9/0` 切游戏、页面状态跨主题重建保持、会话与窗口几何跨重启保存、数据来源弹窗。
- Windows 构建（Qt 6.8.3 + MinGW GCC 13）：见 [cpp/README.md](cpp/README.md)。测试统一用 `ctest --test-dir cpp/build/mingw --output-on-failure`：核心测试 + Qt 离屏完整 selftest（独立测试设置命名空间）。
- 当前定位与限制：C++ 原型尚未打包正式安装器，Windows x64 实测；其他自动化游戏/热门 Mod 的来源、许可与建模差异调研见 [docs/EXPANSION_RESEARCH.md](docs/EXPANSION_RESEARCH.md)，坚持不仓促接入会算错或来源不明的数据。
## 界面

- 菜单栏：文件（导出报告/退出）、视图（深色主题）、帮助（提示/关于）
- 结果按类型着色（目标/建材/副产物）；层级树图标 20px；桑基图节点可点击切换目标
- 主题色对比度可自检：python tools/contrast_audit.py（当前浅色/深色均 0 项 <3:1）
- 结果文本也能点：点某一行里的资源名，直接把它设为目标
- 施工单 HUD 跟随深/浅色主题（也可在 视图→施工单配色 里独立指定）
- 页签图标：视图→游戏图标… 里选图或直接把图片拖进窗口（自动裁方）；也可手动放 icons/games/custom/<key>.png
- 也可以自动抓 Steam 公开封面：python tools/fetch_game_icons.py（图标素材版权归各自权利人，不适用 MIT；详见 DISCLAIMER.md）
- 「配方书…」打开带图标的物品列表（可搜索、双击选中）；物品图标放 icons/<pack>/<item_id>.png
  - 原版图标：python tools/fetch_item_icons.py（Factorio/Satisfactory/FOUNDRY 维基、Mindustry GitHub）
  - CivIdle 可从安装目录提取：python tools/extract_civ_icons.py
  - 缺图的物品用工具生成分类色徽章：python tools/make_item_icons.py
- 层级树右键：设为目标 / 复制 / 记为现有建筑（支持多选批量）；选中树节点会高亮桑基图对应节点
- 现有建筑支持「表格编辑」；桑基图可导出 SVG 或 PNG（1x/2x/4x）
- 桑基图节点悬停显示产出/消耗明细；层级树可切换排序（依赖/名称/座数）
- 切换主题/语言时，已打开的施工单会先记录并在重建后恢复
- 结果区右键菜单：复制此行 / 设为目标物品 / 记为现有建筑
- 顶部游戏页签：带游戏图标、**可拖拽排序**（左右拖动），顺序与窗口大小都会记住。
  图标由 tools/make_game_icons.py 本地生成（已装游戏提取 exe 图标，其余用自绘徽章），来源元数据见 icons/sources.json
- 目标物品下拉可输入过滤；Ctrl+Enter 生成计划；结果可一键复制；层级树可全部展开/折叠
- 「文本 / 层级 / 桑基图」三个视图：桑基图直接画在窗口里，也可导出 SVG
- 「增益」下拉：模拟 DSP 增产剂（按配方白名单）、Factorio 生产力/速度插件与信标叠加
- 底部「提示」按钮：用法说明 + 已知限制（软件内可查）
- 中英文切换：右下角语言框，切换后界面即时重建（覆盖全部页签的界面文案；
  游戏内物品名保持数据包语言）

## 快速开始

~~~bash
# 1) 跑通界面（用合成示例包）
python kernel.py sample plan 齿轮 10
python idle-app/main.py          # 源码运行；或直接运行 Release 的 exe

# 2) 可选：重新生成真实游戏的数据包（以 FOUNDRY 为例；仓库已内置 packs/）
python tools/extract_foundry.py
python tools/make_pack_foundry.py
~~~

## 可选依赖（仅数据/图标工具）

~~~bash
pip install -r requirements-tools.txt
~~~

运行计算器本体只需要 Python 标准库；只有 `tools/` 里的提取/抓图脚本需要上面这些库。

## Shapez 形状求解（图形化）

「Shapez 形状」页签：左侧选形状/颜色画笔，右侧两层「四等分画板」上点/拖象限即可拼形状
（每个象限画的是形状的四分之一，四块拼成完整图形），旁边还有叠放预览；形状码自动同步并
立即给出加工步骤；也可以直接输入形状码（如 CrCgCgCr）点「求解」。
任意混合象限都能求解：每层按「整层 / 半层 / 四分之一块」拆开制作，再用叠放器合并；
支持 1~4 层叠放（混合形状/颜色都可以）。
注意：形状求解器是独立小工具，演示版（只有示例包）默认隐藏，可在 视图→显示形状求解器 打开。

## 架构

~~~
planner.py     规划内核：需求传播、产线择优、建材、电力（游戏无关）
kernel.py      游戏包加载器 + CLI（只认 packs/*.json）
advice.py      无脑模式："现在最该做的几件事"
placement.py   地块选址（CivIdle 存档，含沉积/距离/邻接打分）
sankey.py      桑基图（纯标准库生成 SVG）
hud.py         置顶施工单（只读存档、自动勾进度）
idle-app/      tkinter 界面
packs/         游戏数据包（含完整真实包与合成示例，来源见 DISCLAIMER.md）
tools/         各游戏的提取/转换脚本
docs/          包格式、游戏目录、开源策略
tests/         113 项单元测试（110 项纯合成数据；3 项读取本地真实数据，缺 data/ 时自动跳过）
~~~

## 添加一个新游戏

1. 写一个提取脚本，把该游戏的配方转成 packs/<key>.json（格式见 docs/PACK_FORMAT.md）；
2. 运行 python kernel.py <key> plan <物品> <数量> 验证；
3. 界面「通用计算器」页签会自动列出这个包，无需改代码。

## 开源与数据

- 内核、界面、提取脚本：开源；
- 游戏数据、图标：随仓库与 Release 完整公开，版权归各自权利人、不适用 MIT（详见 DISCLAIMER.md 与 docs/OPEN_SOURCE.md）；
- 游戏数据与图标随仓库/Release 一并提供，仅用于非官方离线学习交流，版权归各自权利人；如权利人提出异议请联系移除（见 DISCLAIMER.md）。

## 测试

~~~bash
python tests/test_planner.py     # 20
python tests/test_placement.py   # 8
python tests/test_advice.py      # 7
python tests/test_kernel.py      # 12
python tests/test_edge_cases.py  # 32
python tests/test_more_edges.py  # 17
python tests/test_shapez.py      # 17
# 一次跑完全部：for t in tests/test_*.py; do python "$t" || exit 1; done
~~~

## 反馈与参与

欢迎在 GitHub Issues 反馈使用问题、配方数据偏差、功能建议或文档错漏。反馈时请尽量附上：游戏名与版本、目标/数量、期望结果与实际结果、是否选中了增益；涉及数据包时请说明使用的是哪个游戏包 / sample 示例以及数据来源。请勿在 Issue 中上传游戏原始资源、存档或账号信息。

## 许可与免责声明

本项目代码（内核、界面、提取脚本、文档）采用 `LICENSE` 里的 MIT 协议；
第三方组件与数据来源见 `docs/THIRD_PARTY.md`；素材来源、许可边界与免责声明见 [DISCLAIMER.md](DISCLAIMER.md)。
本仓库/Release 按作者决定包含游戏配方数据与美术素材，版权归各自权利人、不适用 MIT；本项目为非官方离线工具，与各游戏厂商及社区数据源作者无隶属关系，权利人如提出异议请联系移除。

## 构建

带数据的本地版（需要先按 docs/DATA_SOURCES.md 生成数据包）：

~~~bash
cd idle-app
python -m PyInstaller --noconfirm --onedir --windowed --name "配平计算器" ^
  --paths .. --add-data "..\data;data" --add-data "..\packs;packs" main.py
~~~

说明：程序兼容不含真实数据的精简副本（仍可启动，只保留通用计算器、合成示例与 Shapez 页签）；但当前 GitHub 仓库与 Release 统一发布完整版。

## 可选：构建不含真实数据的精简副本

~~~bash
python tools/make_public_release.py
# 产物：dist-public/配平计算器-公开版/ 与同名 zip
# 自动检查：不含真实数据包、data/、icons/
~~~

该脚本仅用于按需裁剪出精简副本，不是当前主要 Release 的发布方式。

## 后续方向（尚未实现）

- **Android 版**：当前是 Python + tkinter 桌面程序，不能直接打包成 Android 应用。后续可评估用 Kotlin/Flutter 重写界面，或迁移到 Kivy/BeeWare，并保持算法与 JSON 数据包格式兼容；目前没有 Android 安装包或移动端源码。
- 其他方向：更多游戏包与数据校正、界面体验、社区反馈的配方偏差修正。

## 免责声明

本项目与各游戏开发商无关，不提供任何自动化/外挂功能。数据提取仅用于个人离线计算，
请遵守各游戏的服务条款。
