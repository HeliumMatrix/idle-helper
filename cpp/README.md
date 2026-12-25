# C++ 重写分支（cpp-rewrite）

目标：在保留 Python 版作为参考实现与数据提取工具的前提下，把配平计算器核心和界面逐步迁到 C++。

## 当前进度（第一阶段）

- `src/core.hpp`：`planner.py` 的核心规划逻辑 C++ 移植，无第三方依赖，C++11/14 可编译。
  已实现：`ceil_div`、`choose_producer`（投入种类最少 > 单座产量最高 > id 字典序）、
  依赖后序/断环、需求传播、现有建筑抵扣、副产物统计（不计入供给）、建材库存抵扣、
  建材自产线最多 N 层展开、`plan`、`plan_best` 局部换线贪心、`build_producers`、链式明细。
- `tests/test_core.cpp`：27 项黄金用例，覆盖示例包 gear×10、现有建筑抵扣、库存、建材展开、
  浮点误差/NaN/负数/极小目标、多产线择优、副产物、分数产量、环依赖。
- 已用 Dev-C++ 自带 MinGW g++ 4.9.2 以及新装的 GCC 13.1.0 分别编译并全部通过。

## 本地构建（当前阶段）

```bat
mkdir cpp\build
"C:\Program Files (x86)\Dev-Cpp\MinGW64\bin\g++.exe" -std=c++14 -O2 -Wall -Wextra -o cpp\build\test_core.exe cpp\tests\test_core.cpp
cpp\build\test_core.exe
```

安装 CMake 后也可：`cmake -S cpp -B cpp/build && cmake --build cpp/build && ctest --test-dir cpp/build --output-on-failure`。

## 尚未完成 / 下一步

1. JSON 数据包加载（`packs/*.json`、中文/英文名解析、modifiers）、`kernel` CLI 与 Python 结果逐项对拍；
2. `advice.py`、`sankey.py`、`shapez.py` 等模块按优先级逐步迁移（Python 版始终可作为 oracle）；
3. Qt 6 新界面（另建 target，不污染核心）：
   - 外观：现代扁平主题、统一间距/字体层级，目标高 DPI；
   - **缩放：优先在设置里提供界面缩放/字体缩放，不默认启用 Ctrl+滚轮实时缩放**（避免内外窗口比例不一致、误触）；
   - 图标：按 DPI 提供多倍图/矢量图标，尺寸加大，修复截字与缺失缩略图；
   - 配方书：按「可生产成品 / 中间产物 / 原材料（无产出配方）/ 暂未收录配方」分类，原材料单独大类，支持搜索与常用置顶；
   - 名称本地化：补齐各数据包中文译名，保留原文/id 兜底；
   - 页签拖拽：拖动残影 + 插入位置指示线 + 吸附反馈；
   - 其他用户反馈（2026-12-25）：整体不顺手的问题在原型阶段重新审视信息架构与操作路径。

## 设计原则

- 纯计算核心不依赖 GUI、Qt、网络或游戏进程；数据包仍用现有 JSON 格式。
- C++ 核心是 Python 版的移植/后继，不改变既有选线、取整、抵扣规则；行为差异由对拍测试暴露后再讨论。
- 工具链已准备：`D:\devtools` 下有 GCC 13.1.0（`Qt\Tools\mingw1310_64`）、Qt 6.8.3 mingw_64 Widgets/Gui/Core/Svg、CMake 4.5.1、Ninja 1.13.2、GDB 11.2；用户 PATH 与 `CMAKE_PREFIX_PATH` 已设置，详见 `D:\devtools\README.md`。核心已用新工具链经 CMake+Ninja 重编并通过 27 项测试，Qt Widgets 烟测 offscreen 退出码 0。
- 构建：`cmake -S cpp -B cpp/build/mingw -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=g++ && cmake --build cpp/build/mingw`（若当前 shell 未继承新 PATH，先 `call D:\devtools\env.cmd`）。
