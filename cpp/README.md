# C++ 重写分支（cpp-rewrite）

目标：在保留 Python 版作为参考实现与数据提取工具的前提下，把配平计算器核心和界面逐步迁到 C++。

## 当前进度

### 第一阶段：核心规划内核（已完成）

- `src/core.hpp`：`planner.py` 核心规划逻辑 C++ 移植，无第三方依赖，C++11/14 可编译。
  已实现：`ceil_div`、`choose_producer`（投入种类最少 > 单座产量最高 > id 字典序）、
  依赖后序/断环、需求传播、现有建筑抵扣、副产物统计（不计入供给）、建材库存抵扣、
  建材自产线最多 N 层展开、`plan`、`plan_best` 局部换线贪心、`build_producers`、链式明细。
- `tests/test_core.cpp`：27 项黄金测试全部通过（GCC 13.1 + CMake + Ninja 与旧 GCC 4.9.2 均验证）。

### 第二阶段：Qt 6 界面原型 v0.1（可运行，首版原型）

运行：`cpp/build/mingw/fbc_qt.exe`（已用 windeployqt 部署 Qt DLL/插件与 MinGW 运行库，可脱离开发环境直接双击；源码根目录含 `packs/`、`icons/`，exe 会自动向上定位）。也可重新构建：

```bash
call D:\devtools\env.cmd
cmake -S cpp -B cpp/build/mingw -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=g++
cmake --build cpp/build/mingw
```

无界面自检（离屏）：`set QT_QPA_PLATFORM=offscreen && cpp\build\mingw\fbc_qt.exe --selftest --report D:\tmp\fbc_selftest.txt`
截图：`fbc_qt.exe --pack sample --scale 100 --screenshot D:\tmp\fbc_main.png`；`--pack foundry --scale 125 --screenshot ...`；`--dialog-screenshot ...`。

首版原型已实现（对应真实用户反馈）：

- **界面重做**：Qt 6 Widgets 现代扁平风：蓝紫到青绿渐变标题栏、圆角卡片、四张 KPI 卡片（新增建筑/净新增电力/建材需求/副产物）、分组表格；中文字体 Microsoft YaHei UI。
- **设置项 UI 缩放**：标题栏「界面与缩放设置」打开对话框，滑杆 80%–160% + 预设 80/90/100/110/125/150；应用后统一重建字体、图标、间距、控件尺寸并写入 QSettings；**不启用 Ctrl+滚轮缩放**，外层面板与内层内容共用同一倍率，避免双重缩放。
- **图标显示**：物品/产线/建材图标放大为 32–40px 平滑缩放（原来约 20px）；缺少图片的条目运行时绘制彩色首字徽章，不再空白；图标路径 `icons/<pack>/<id>.png`，页签图标 `icons/games/<pack>.png`。
- **配方书分类**：新对话框 `RecipeBookDialog`，物品按数据自动分为「成品（有产出配方且不作为其他配方投入）」「中间产物（有产出且被消耗）」「原材料 / 暂无配方（无产出配方，单独一大类，默认折叠）」；支持搜索中文名/英文名/id、分类筛选胶囊按钮、分组计数、36px 图标、双击选择、返回选择结果。无产出配方的原材料不会和可生产成品混在一起。
- **汉化缺口显式化**：优先使用含中文的 `zh` 名称；缺中文名的条目显示原文并标为琥珀色「未汉化」，配方书顶部显示「共 N 种，已汉化 M 种（百分比）」。真实数据统计：FOUNDRY 540/541、DSP 172/172、sample 4/4、CivIdle 112/243、Industry Idle 79/87、Satisfactory/Factorio/Mindustry 0（这些包仍待补译名）。
- **页签拖拽**：游戏页签使用 `QTabWidget::setMovable(true)` 的原生可拖动标签栏，拖动时页签本身平滑移动作为视觉反馈；页签带游戏图标。
- **实时配平结果**：真实读取 8 个数据包 JSON（QJsonDocument），调用 C++ `fbc::plan`：自动选择默认目标并出方案；数量快捷 10/60/100/1000；勾选「建材也纳入扩建链」；显示缺口/无产线警告、每座产出投入、新增座数、建材表（已扣库存逻辑在核心中保留）。
- 截图：`docs/prototype-main.png`（示例包 100%）、`docs/prototype-scale-125.png`（FOUNDRY 125%）、`docs/prototype-recipe-book.png`（FOUNDRY 配方书）。

**验证**：`fbc_qt.exe --selftest` 离屏自检退出码 0；8 个包全部加载（FOUNDRY 541 物品/887 产线等）；配方分类计数合计与各包物品数一致；示例包 gear×10 新建 6 座、净电力 -70、建材 70、3 条产线；勾选建材扩建链后总建筑 16 座；与 Python 版结果一致。100% 与 125% 离屏截图均成功渲染（尺寸 1480×920），配方书截图 900×700；部署后的 exe 在最小 PATH 下 offscreen 与 windows 平台均自检通过。

首版原型暂未实现（后续迭代）：旧版 Python 的存档导入/产消平衡/现有建筑表格/增益插件/桑基图/Shapez 页面/方案保存导出等尚未迁入；中文名仍缺游戏较多，需要补译名数据；未打包安装器；只做了浅色主题；截图是离屏渲染的基础外观，仍需要真实桌面上人工体验后继续打磨细节。

## 尚未完成 / 下一步

1. 继续打磨 Qt UI：真实运行反馈、主题/暗色模式、空状态/提示、表格列宽自适应、键盘导航、页签拖拽的进一步插入指示。
2. 完善数据层：补齐中文译名、解析 modifiers（增益）、建筑/资源按游戏展示、更多 Python 版功能的移植；CLI 与 Python 全量对拍。
3. `advice.py`、`sankey.py`、`shapez.py` 等模块按优先级逐步迁移（Python 版始终可作为 oracle）；
4. 用 `windeployqt` 打包并发布新的原型构建（当前构建目录 `cpp/build/` 被 gitignore，未入仓库）。

## 设计原则

- 纯计算核心不依赖 GUI、Qt、网络或游戏进程；数据包仍用现有 JSON 格式。
- C++ 核心是 Python 版的移植/后继，不改变既有选线、取整、抵扣规则。
- UI 缩放只在设置中提供，不用 Ctrl+滚轮；外层面板与内层内容共用同一倍率。
- 工具链：`D:\devtools` 下有 GCC 13.1.0、Qt 6.8.3 mingw_64 Widgets/Gui/Core/Svg、CMake 4.5.1、Ninja 1.13.2、GDB 11.2；用户 PATH 与 `CMAKE_PREFIX_PATH` 已设置，详见 `D:\devtools\README.md`。
