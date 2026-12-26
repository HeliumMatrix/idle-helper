# 交接文档 · Factory Balancing Calculator（C++/Qt 原生原型）

> **2026-12-26 第二轮续作（v0.40 UI 打磨，接在 v0.39 之后）**：新增 `tools/ui_smoke.py` 16 项离屏冒烟矩阵全部 PASS；PackHost 页面纵向滚动兜底、StatCard 长数值自动缩字、窄宽度 KPI 2×2、左配置卡宽度夹紧；配方书分类胶囊 FlowLayout 自动换行与选中同步/Enter 确认；设置宽度钳制与 QKeySequenceEdit 样式；夜间选中文字对比度修正；页签拖动顺序 `tabOrderV1` 持久化；CLI 新增 `--settings-screenshot/--settings-tab`。CTest 2/2 passed（Qt selftest 约13s）、旧 Python 113 tests OK。仍未做真实桌面人工审美验收/控件矩形重叠自动报告，详见 cpp/README.md v0.40。
>
> **2026-12-26 第一轮续作（v0.39，高于下方旧快照）**：本地分支 `cpp-rewrite` 已提交 `530562a`（v0.39 反馈批量落地），**尚未 push、未打包新 Release**；下方第 1 节及后文关于 HEAD/v0.36/v0.38 的描述为历史快照，以本节与实际 `git log -1` 为准。
>
> - 本轮已落地：FOUNDRY 标题补“厂”；示例页签隐藏（仅作 selftest 夹具）；DSP 全部真实彩色物品/建筑图标；DSP 电力建模与 Speed/耗电纠正（白糖=宇宙矩阵 6006×100：424 座、-1,369,200 kW、净副产物 0、造价上游缺失仍显示 —）；DSP 下拉标注速度倍率+kW；FOUNDRY 装配机三档；自定义 FbcTabBar 短拖滑动/长按 1s 环形蓄力后拖动重排、去掉箭头；Mindustry 双星球默认合并到一个页签+内部切换器，设置 splitPacks 拆分为可选；设置重构为 外观与缩放 / 快捷键与操作 / 关于 三页，快捷键可编辑或清空禁用；滚轮防误触 WheelGuard；配方书列表/图标网格切换；明细视图按上下游层级排序并缩进；按游戏分类标题与可选 category 覆盖；移除无说明横线。详见 cpp/README.md v0.39 与 docs/DSP_DATA.md。
> - 验证：`ctest --test-dir cpp/build/mingw` 2/2 passed（Qt selftest 约 11s，含 PACK_GROUPS/TABS/WHEEL/SETTINGS/BOOK/DETAIL/DSP plan 等新断言）；`python tools/check_packs.py dsp` OK；旧版 Python 113 tests OK。新增 `--book-view grid` 可截图标网格；示例已不是游戏页签，`--pack sample` 不再用于截图。
> - 本轮未做/后续：其余游戏汉化包调研与补译；更多获取提示（本机 Steam 已安装 DSP/FOUNDRY/Mindustry/CivIdle/IndustryIdle 等，DSP/FOUNDRY 为 Unity，可继续从 Locale/资源提取但注意别提交游戏原始大文件）；剩余徽章图标（FOUNDRY 116、CivIdle 97、IndustryIdle 87、Factorio 17）；逐游戏逐物品的分类数据审计（目前是每游戏标题+启发式+可选覆盖）；DSP 建筑造价暂无上游来源；更多档位族与真实桌面人工验收；发布需用户授权。注意旧 `SettingsDialog` 仍在 main.cpp 中但已不被调用，可后续清理。


> 记录时间：2026-12-26（Asia/Shanghai）  
> 目的：把本轮长期开发/优化/发布结果完整交给同工作区的新会话继续推进。**新会话请先读本文件，再按需读 [cpp/README.md](cpp/README.md) 与 docs/ 专题文档。**

---

## 1. 当前状态速览（权威快照）

- 仓库：`D:/GitHub/factory-balancing-calculator`
- 当前检出分支：`cpp-rewrite`
- 代码基线：**`dea3c2e`**（Sync main merge commit into cpp-rewrite）；本交接文档作为其后一次独立 docs 提交，本地 HEAD 与远端 `origin/cpp-rewrite` / `origin/main` 同样同步到含本文件的最新提交（以 `git log -1 --oneline` 与实际 `git ls-remote` 为准）
- 工作区：干净（无未提交改动 / 无 untracked 临时文件）
- GitHub：<https://github.com/HeliumMatrix/factory-balancing-calculator>
- PR #1（C++ rewrite 合入 main）已合并：<https://github.com/HeliumMatrix/factory-balancing-calculator/pull/1>，merge commit `20b6fbf`，之后 SFX 工具提交 `f28707c` 已同步 main 至 `dea3c2e`。
- 自主目标：上一轮目标（“持续优化各个方面……”）已标记 **complete**；新会话默认没有 active goal，需按用户新指令创建/继续。
- 最新 Release：`v0.36.0-cpp-prototype`，已发布、非草稿、**Latest**  
  <https://github.com/HeliumMatrix/factory-balancing-calculator/releases/tag/v0.36.0-cpp-prototype>

### Release 最终附件（已验证 GitHub digest 与本地一致）

| 附件 | 大小 | SHA-256 |
|---|---:|---|
| `factory-balancing-calculator-v0.36.0-cpp-prototype-win64-sfx.exe` | 29,619,569 字节（约 28.25MB） | `7e80d022c396318fa2baf9296b725a0ce3b44040d06316b7463f4aaab3fe56bc` |
| `factory-balancing-calculator-v0.36.0-cpp-prototype-win64.zip` | 29,703,313 字节（约 28.33MB） | `9218018baf2b469030a59ee71d0a07c6a5404f75dd59c6a044da1fbb44f51dee` |
| `SHA256SUMS.txt` | 258 字节 | 同时列出以上 zip 与 sfx |

- 本地成品目录：`D:/GitHub/_local/factory-balancing-calculator/release-cpp/`
  - 同名 zip、sfx、`SHA256SUMS.txt`、解压目录 `factory-balancing-calculator-v0.36.0-cpp-prototype-win64/`
- 旧 Python 稳定版 Release `v2.0.0`（含旧 `idle-helper-v2.0.0-win-x64.zip/sfx.exe`）仍在，不要覆盖/删除。
- Release 说明已更新：含 zip、SFX 说明、两个 SHA-256、功能范围、验证、限制、非官方声明。
- 注意：zip/sfx 哈希会随重新打包时文件时间戳改变。**不要把 zip 自身哈希固化进包内文档**；以 Release 的 `SHA256SUMS.txt` 与 Release 说明为准。重新发布时需同时更新 zip、sfx、SUMS、Release 说明中的哈希。

---

## 2. 用户偏好、约束与沟通方式

- 用户使用中文交流；喜欢简洁、直观、易用、高效、兼容的软件，也重视桌面端/原生 C++ 路线（有 OI/C++ 背景，不喜欢被说成 Rust 重写炒作）。
- **诚实标注数据与限制**：没有官方/可靠中文就保留原文并标黄“未汉化”，不做自动机翻冒充官方；没有核对的开采/获取资料就显示“离线获取资料待补全”，不伪造 Wiki；没建模电力/造价时显示 `—`，不能显示误导性的 `+0 / 0件`。
- **来源与许可必须可追溯**：新增游戏/图标/数据要写清上游、版本/快照、许可、修改/转换口径，更新根 README、DISCLAIMER、docs。
- 用户希望不断检查之前工作的不完善/bug；扩展游戏时宁可不仓促上线会算错的数据包，也不为了数量堆垃圾数据。
- 游戏扩展偏好：曾明确要求支持更多常见自动化游戏/热门 Mod，接受先做“实验性/英文未汉化”的包但要明确标注限制；对 Evospace 当前定位可接受，后续可继续补中文/建模或清洗 Captain of Industry。
- 发布习惯：用户会自己在 GitHub Desktop 点 Push，也会要求助手直接发布；本会话已获授权完成 PR 创建/合并与 Release 上传。**不要公开/写入任何 GitHub token**。

---

## 3. 工具链与本机环境

- Windows x64（截图机器分辨率上下文/路径见下），Bash 在 DSH 中；已安装工具：
  - Qt 6.8.3：`D:/devtools/Qt/6.8.3/mingw_64/`（windeployqt、platforms 插件）
  - Qt 自带 MinGW GCC 13.1：`D:/devtools/Qt/Tools/mingw1310_64/bin`
  - Python 3.13：`C:/Users/Administrator/AppData/Local/Programs/Python/Python313/python.exe`（PATH 中有时需绝对路径；Pillow 13 可用）
  - CMake 4.5.1 + Ninja 1.13.2 在 Python Scripts / PATH
  - .NET Framework C# 编译器（SFX stub 用）：`C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe`
  - Node/pnpm 存在（DSH GUI 自身用，项目不依赖）
  - `gh` CLI 不在 PATH（`gh: command not found`）；GitHub REST API 可通过登录用的凭据完成（Windows 上已有 GitHub Desktop 凭据；具体凭据不得输出/提交）。
- 每次构建命令前缀：
  ```bash
  export PATH="/d/devtools/Qt/Tools/mingw1310_64/bin:/d/devtools/Qt/6.8.3/mingw_64/bin:/c/Users/Administrator/AppData/Local/Programs/Python/Python313:/c/Users/Administrator/AppData/Local/Programs/Python/Python313/Scripts:$PATH"
  ```
- 主构建目录：`cpp/build/mingw`（生成器 Ninja，Release，g++）。重新配置：
  ```bash
  cmake -S cpp -B cpp/build/mingw -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=g++
  cmake --build cpp/build/mingw
  ```
- 产物 exe：`cpp/build/mingw/fbc_qt.exe`（WIN32 GUI 子系统）。
- 无 Qt 核心构建验证：
  `cmake -S cpp -B <tmp> -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=g++ -DCMAKE_DISABLE_FIND_PACKAGE_Qt6=TRUE` → 只构建 `fbc_core_tests.exe`、ctest 1/1 passed。

---

## 4. 代码结构地图

| 文件 | 作用 |
|---|---|
| `cpp/src/core.hpp` | 纯标准 C++17 核心（namespace fbc）：Recipe/Recipes/Producers/PlanResult/PlanOptions、plan/plan_best/build_producers 等；无 Qt/Windows 依赖。 |
| `cpp/tests/test_core.cpp`、`CMakeLists.txt` | 核心 ctest（27 项左右）；CMake 注册 `fbc_core_tests` 与 Qt6 找到时 `fbc_qt_selftest`。 |
| `cpp/src/qt/main.cpp` | 最大文件：StatCard、RecipeBookDialog、SettingsDialog、PackPage、MainWindow、CLI 参数解析、selftest。 |
| `cpp/src/qt/pack.hpp` | 数据包 JSON 加载、名称/图标/分类、翻译覆盖、设备档位、获取资料、PackData 缓存等。 |
| `cpp/src/qt/theme.hpp` | QSS 主题（浅/夜间，token {sNN} 按 gScale 缩放），fbcApplyTheme/fbcC/fbcDarkRef 等。 |
| `cpp/src/qt/sankey_widget.hpp` | 原生 QPainter 桑基流向图控件，纯 Qt 无第三方依赖。 |
| `cpp/assets/app.png`、`app.ico`、`app.rc` | 应用图标/Windows 资源。 |
| `cpp/README.md` | 极详细的逐轮 v0.1–v0.38 变更/验证/限制/设计决策长日志；新会话改代码前可读相关条目。 |
| `tools/make_cpp_release.py` | 打包 Release：windeployqt + 文档/数据/图标 + zip + SFX + SHA256SUMS；输出到外部 `_local/.../release-cpp`。 |
| `tools/sfx_launcher/LauncherCpp.cs` | 新自解压启动桩，C#/WinForms、.NET Framework、自有 MIT 代码；编译/追加 zip 由 make_cpp_release 完成。 |
| `tools/sfx_launcher/Launcher.cs` | 旧 Python 版 SFX 启动桩（保留历史，不要破坏旧 Release）。 |
| `tools/make_pack_endfield.py` | Endfield JSON 转换器。 |
| `tools/make_pack_evospace.py` | Evospace JSON 转换器（上游 tier/unitMul 公式）。 |
| `tools/import_evospace_icons.py` | 从 32px 图集裁剪并 NEAREST 放大 128px 写 `icons/evospace/` 与 `icons/games/evospace.png`。 |
| `packs/`、`icons/`、`knowledge/`、`data/_dl/`、`docs/` | 运行时数据/图标/知识/上游快照/文档。 |

### C++ 原型已实现功能/行为要点

- 动态/自动数据包发现：`fbcPackOrder` 保持内置键顺序，再发现 `packs/*.json` 未列出的合法额外包（忽略 `_` 开头）；额外包损坏只 stderr 警告跳过，内置缺失/损坏 GUI QMessageBox 说明原因。当前内置/随仓库共 11 页签（含 sample、Evospace、Endfield、两 Mindustry 星球）。
- 加载器可选字段：`data_version`、`notes`、`features.power/construction`（缺省 true）、`endfield_category`、`is_base_resource`。旧包缺字段兼容。
- 分类枚举 `CatFinal=0,CatIntermediate=1,CatNatural=2,CatNoRecipe=3,CatMachine=4,CatSpecial=5`。Endfield 用上游 category；DSP 6001–6006 六可合成层级，5201 黑雾矩阵 `CatSpecial`。
- `fbcItemIcon` 缓存（variant|id|size）：unit 优先机器/建筑图标→主产物图标→中文徽章；DSP 纯白 sprite 自动合成底 tile；Endfield/Evospace 图标齐全。
- PackPage：配方书（分类/中文英文id搜索/图标/未汉化标黄/官方分类标题）、目标数量 presets/自动防抖计划、DSP 设备族下拉→`PlanOptions.forced`、实时 KPI/建筑表/建材表/副产物、原生桑基图（颜色图例、悬停汇总）、获取提示卡（已知/待补全/混合）、原生按钮「复制方案摘要」（Ctrl+Shift+C）、「恢复本页默认」（Ctrl+Shift+R）、自动计算、恢复状态只规划一次。
- MainWindow：hero + 设置（浅/夜间/80–160%）+ 数据来源弹窗、可拖动页签+滚动箭头、Ctrl+F 当前页配方书、Alt+1…9/0 切页签、`applyScale` 重建前捕获每页 `PageState{target,qty,expandMaterials,deviceBuildings}` 并直接构造传入恢复；启动恢复 QSettings `uiScale/theme/sessionStateV1/windowGeometry`，窗口最小尺寸钳制，真实交互才恢复几何；真实关闭保存会话/几何。
- 测试隔离：`--selftest` 在构造 QSettings 前切换 org/app 到 `FactoryBalancingCalculatorSelfTest/QtPrototypeSelfTest`，真实应用保持 `FactoryBalancingCalculator/FactoryBalancingCalculatorQtPrototype`（见 main.cpp）。
- CLI：`--root <dir>` / `FBC_ROOT`、`--selftest --report <file>`、`--pack <key>`、`--scale 80..160`、`--theme light|dark`、`--screenshot <png>`、`--dialog-screenshot <png>`、`--view sankey`。无效显式 root 退出码2并清楚诊断；内置包失败退出3；selftest/截图不弹 GUI 错误。

---

## 5. 数据包现状

| 页签 key / variant | 物品 / 单元（近似） | 状态与已落地内容 |
|---|---|---|
| foundry | 541 / 887 | 原有包；分类启发式；图标等已有；本会话主要回归验证 |
| satisfactory | 152 / 211 | 原有包；未汉化0? selftest 显示 localized=0（用英文原文）；待补官方中文/获取资料 |
| factorio | 194 / 188 | 官方 Wiki 中文覆盖 **66/194**（`knowledge/i18n/factorio.json`，来源 revision/URL；首段首加粗中文才收，{{Translation|English}}拒收）；`knowledge/acquisition/factorio.json` 7 项经核对自然资源；其余保留原文标未汉化/获取待补全 |
| endfield | 267 / 367 | **新游戏**：来源 rmxlinux/EndfieldData 1.7→OoWJZZoO/endfield-recipes；20设施；367常驻物品配方；全部中文名+267真实图标+17/20设施图标；采用上游官方 category 分类 natural51/final40/inter157/norecipe19；KPI 专用耗电正值（未计发电）、建材造价 `—`；详见 docs/ENDFIELD_DATA.md |
| evospace | 234 / 1786 | **实验性/英文未汉化**：来源 doubleaxe/daxfb-calculator MIT parsed version19；选301生产基础配方(剔除946蓝图/93纯资源)，146机器档位×配方→1786 unit；按上游 `count*unitMul*1.5^tierDiff*20/Ticks` 每秒 ×60每分；无中文、无电力/造价模型（KPI `—`），有380个128px像素图标；docs/EVOSPACE_DATA.md |
| cividle | 243 / 131 | 原有 |
| industryidle | 87 / 104 | 原有 |
| mindustry-serpulo | 17 / 11 | 原有双星拆分（units 带 planet） |
| mindustry-erekir | 12 / 7 | 同上 |
| dsp | 172 / 611 | 原有+本会话：六矩阵层级 6001–6006 Lv1..Lv6；5201黑雾特殊不可合成；5设备族档位选择器（熔炉2302/2315/2319，制造台2303/2304/2305/2318，化工2309/2317，研究站2901/2902，采矿2301/2316）；knowledge/device_tiers/dsp.json |
| sample | 4 / 4 | 合成示例 |

- 关键词：`knowledge/i18n/factorio.json`、`knowledge/acquisition/factorio.json`、`knowledge/device_tiers/dsp.json`；原始快照 `data/_dl/endfield_recipes.json`、`data/_dl/evospace_data.json/images.json/images.png`。
- `iconCache` 存于 PackData（QIcon 按 variant|id|size）。
- Evospace 文本全英文，配方书标黄未汉化属预期；不把机器当物料（items仅234被生产配方引用的物料，buildings146机器实体）。
- Endfield 不建模建筑造价（construction空）、纯发电未纳入；skip活动限时21/无物品产出12；未收录游戏图标之外未有的设施图标3个会回退主产物图标。

---

## 6. 测试与验证命令

完整快速验收入口（建议每次改动后）：

```bash
export PATH="/d/devtools/Qt/Tools/mingw1310_64/bin:/d/devtools/Qt/6.8.3/mingw_64/bin:/c/Users/Administrator/AppData/Local/Programs/Python/Python313:/c/Users/Administrator/AppData/Local/Programs/Python/Python313/Scripts:$PATH"
cmake --build cpp/build/mingw
ctest --test-dir cpp/build/mingw --output-on-failure
# 期望 2/2 passed：fbc_core_tests + fbc_qt_selftest（离屏）
# 报告：cpp/build/mingw/fbc_qt_selftest_report.txt
python -m unittest discover -s tests -q        # 旧 Python 版 113 tests OK
python tools/check_packs.py                     # 10 packs OK（含 evospace）
python tools/audit_plans.py evospace            # 40 targets ×4 amounts 全通过
```

- Qt selftest 重点断言（输出报告应全 PASS）：PACKS 11；PACK 每包统计；Factorio 中文/获取卡 compact/expanded；DSP 档位强制/恢复自动、层级；Endfield 默认规划 & KPI & summary 诚实 & SOURCE dialog & categories；Evospace experimental 默认目标 AluminiumBlockStaticItem buildings=8 powerModel=no constructionModel=no KPI-dash=yes summaryHonest=yes；Mindustry pending natural hint；sample gear x10 buildings6 power-70 materials70 sankey nodes6 edges5；STATE retention target1201 device2303；SESSION persistence round-trip；WINDOW geometry round-trip；RESET page defaults target1131；SHORTCUTS.
- 部署版最小 PATH：
  `PATH="/c/Windows/system32:/c/Windows" QT_QPA_PLATFORM=offscreen <exe> --selftest --report D:/tmp/report.txt`
- SFX 验证（已做）：运行本地 SFX `--extract-only` → `%LOCALAPPDATA%/Programs/FactoryBalancingCalculator/cpp-portable-1cb913c5baa6`（缓存名随载荷 hash 更改）；缓存内 exe 用最小 PATH selftest 退出0 PACKS11 PASS。
- 无 Qt 核心配置 ctest 1/1 passed（此前验证；临时 build 目录在 /d/tmp，可重建）。
- 注意：离屏 offscreen 平台虚拟屏幕约800×800，geometry restore 会钳到最小尺寸，不应断言精确像素。
- 本机只有 GCC13/MinGW + Windows x64 实测；Clang/macOS/Linux Qt 配置兼容但未真机验证。Qt 开发者部署目录 translations 缺 catalogs.json 时 windeployqt 会警告无翻译，不影响自包含运行，exe 业务 UI 中文由源码字面量/自绘保证。

---

## 7. 发布 / 打包流程（传统艺能 SFX）

1. 确保已构建最新 Release exe：`cpp/build/mingw/fbc_qt.exe`，并跑完 CTest。
2. 文档先定稿（不要在包内文档写本次 zip 自身 sha）。
3. 生成：
   ```bash
   export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
   python tools/make_cpp_release.py --version v0.36.0
   ```
   - 默认输出 `D:/GitHub/_local/factory-balancing-calculator/release-cpp/`，不污染 git。
   - 过程：复制 stage（exe 改名 `配平计算器.exe`、packs、icons、knowledge、docs、cpp/docs、cpp/assets、README/DISCLAIMER/LICENSE/CHANGELOG、`运行说明.txt`）→ windeployqt `--release --compiler-runtime --no-opengl-sw --no-system-d3d-compiler` → 补 qoffscreen/qminimal、libgcc/libstdc++/libwinpthread → zip level9 → .NET csc 编译 LauncherCpp.cs 成 stub → 追加 marker `<<<FBC-CPP-ZIP-V1>>>` + 内层 zip（根无外层目录）成 `*-sfx.exe` → 写 `SHA256SUMS.txt` 两行（zip + sfx）。
   - 当前脚本被验证在 `D:/devtools/Qt/...` 本机路径；换机器需改脚本顶部 QT_BIN/QT_PLUGINS/MINGW_BIN/CSC。
4. 验证 stage 或 SFX 解压缓存 exe 最小 PATH selftest；与 GitHub Release 附件对照 sha。
5. 发布：本机 GitHub Desktop 已登录 HeliumMatrix，REST API 用 Windows 凭据（不要把 token 写文件/输出）。此前用：
   - `GET /repos/HeliumMatrix/factory-balancing-calculator/releases/tags/v0.36.0-cpp-prototype` 得到 release id `497948558`；
   - `PATCH /releases/{id}` 更新 body 中的 zip/SFX SHA 与说明；
   - 替换附件需 `DELETE /releases/assets/{id}` 旧 zip/SHA，再 `POST upload_url?name=...` 上传新 zip/sfx/SHA（timeout180s），确认 API 返回 state=uploaded 且 digest 一致；
   - 浏览器 GitHub Desktop 也能手动管理 Release，但本会话是通过已授权 REST API 完成。
6. 代码变更发布前记得 push/同步 main 与 cpp-rewrite；远程 User 可能要求先由他审核。

---

## 8. 待继续的开发方向 / 已知不足（按优先级建议）

1. **Evospace 质量提升**：中文官方/社区术语、机器档位功耗/热/动能建模、建筑造价/科技/流体容量、机器族选择 UI（当前每个 machine tier 是独立 unit，核心自动可能选高阶；未专门做档位下拉）、图标/机器区分均已部分完成。已有完整说明 docs/EVOSPACE_DATA.md。
2. **Captain of Industry**：MIT doubleaxe/daxfb-calculator `data/coi/parsed/data.json`（361物品/122字典/691配方）可作下一包，但纯英文且含 Worker/Maintenance 投入、MechPower/Electricity 虚拟产出、Contract贸易56条，需先清洗/过滤/建模并写归属。详见 docs/EXPANSION_RESEARCH.md。
3. **更多游戏/热门 Mod**：Techtonica 数据许可/导出不足；Anno1800/缺氧等建模体系不同；Factory Town来源不明；Shapez2单独求解器；Factorio Mod 可做但需 data阶段 Lua 导出/许可/ locale/图标，百科缺失用“暂无离线资料”。调研详见 docs/EXPANSION_RESEARCH.md。
4. **Factorio**：中文只66/194，其余128未汉化；获取资料只7项；可继续补官方 Wiki 中文/开采资料，不机翻。
5. **Endfield**：建筑造价、纯发电、正发电/ResourceOutput细节、部分设施图标缺失3个、设备档位/科技/气体环境尚未建；游戏版本1.7，源已快照。
6. **其他旧包**：Satisfactory localized=0、Mindustry localized=0等仍英文；FOUNDRY/其他获取提示仅通用待补全；CivIdle/IndustryIdle机器分类可能启发式；可继续官方中文化与获取资料。
7. **界面/功能**：旧 Python 完整版功能尚未全部迁入 C++（旧版现有建筑表格编辑、蓝图/存档导入、施工单/报告导出等，需要对照根 README 旧 Python 特性）；当前 C++ 是原型+便携包，不是完整替代。可继续 UI 打磨、无障碍、键盘导航、插件化数据包文档/校验。
8. **兼容性/分发**：Windows x64 实测；Clang/macOS/Linux 未实机；无正式安装器（zip/SFX便携）；图标/数据体积可进一步优化；发布签名为可选后续。
9. **代码健壮性**：main.cpp 很大，可继续拆分 pack loader/UI 组件；注意勿破坏 selftest 隔离设置、会话/窗口几何回退、动态 drop-in 跳过损坏包、未知中文 fallback、缺模型 KPI dash、Endfield/Evospace 诚实限制等关键行为。

---

## 9. 新会话建议起始步骤

1. 在 `D:/GitHub/factory-balancing-calculator` 运行 `git status -sb`、`git log --oneline -6`，确认仍在 `dea3c2e` 或更新；读取本文件、`cpp/README.md`、所需 docs。
2. 若用户未给明确新任务：询问优先方向（例如补 Evospace 中文/功耗、清洗 Captain of Industry、继续界面优化、打包新版本）。
3. 先跑 `ctest --test-dir cpp/build/mingw --output-on-failure` 确认环境仍 2/2；再改代码/文档。
4. 每轮更新 `cpp/README.md` 变更日志与相关 docs；保持中文诚实标注；发布需用户授权与现有凭据，不可泄露 token。
5. 最终状态：**所有本会话修改（含本交接文档）均已提交并推送**（远端 main/cpp-rewrite 同步到同一最新提交；代码基线 dea3c2e），Release 最新且附件已上传验证；新会话可直接从干净工作区开始。

---

## 10. 关键文件快速索引

- 根说明：[README.md](README.md)
- 免责/许可：[DISCLAIMER.md](DISCLAIMER.md)
- 详细逐轮开发日志：[cpp/README.md](cpp/README.md)
- 离线数据来源：[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)、[docs/OFFLINE_KNOWLEDGE.md](docs/OFFLINE_KNOWLEDGE.md)、[docs/THIRD_PARTY.md](docs/THIRD_PARTY.md)
- Endfield：[docs/ENDFIELD_DATA.md](docs/ENDFIELD_DATA.md)
- Evospace：[docs/EVOSPACE_DATA.md](docs/EVOSPACE_DATA.md)
- 扩展候选与阻碍：[docs/EXPANSION_RESEARCH.md](docs/EXPANSION_RESEARCH.md)
- 构建/测试：`cpp/CMakeLists.txt`、`cpp/build/mingw/fbc_qt_selftest_report.txt`
- Release 打包：[tools/make_cpp_release.py](tools/make_cpp_release.py)、`tools/sfx_launcher/LauncherCpp.cs`
- 成品：`D:/GitHub/_local/factory-balancing-calculator/release-cpp/`
