# 更新说明（摘要）

## 未发布（2026-12-25）

- 项目所有者在安装 GitHub Desktop 后确认承担版权/EULA 风险：公开仓库与 Release 改为提供完整版（含真实数据包、原始资料与图标），移除仅含合成数据的公开版产物；DISCLAIMER/OPEN_SOURCE/README 同步改为完整公开口径

- 测试与文档校正：Shapez 求解器已支持单象限、混合象限与跨层不同形状类型；更新仍按旧限制断言的 `test_more_edges`、`test_edge_cases`，同步 `docs/ALGORITHM.md`、`docs/PACK_FORMAT.md`、README 的过时口径（不改变求解逻辑）
- README 测试清单补全 7 个测试文件与当前项数（113 项）；Industry Idle 单元数更正为 104（110 是建筑数）
- 新增 `DISCLAIMER.md` 与 `docs/icon_provenance.json`（图标来源元数据）：逐项列出来源、许可边界与免责声明，并纳入公开版构建；README 增加反馈与免责声明入口
- `tests/test_planner.py` 的 3 项真实数据回归加 `skipUnless(REAL_DATA)`：本地有 `data/` 照常运行，公开版缺数据自动跳过；重建公开版并通过副本自测

## v2.0

- 多游戏页签（可拖拽排序、可隐藏示例页签）、中英文切换、深色/浅色主题
- 通用计算器：配方文本 / 可折叠层级树 / 内嵌桑基图；结果点击切换目标、右键菜单
- 桑基图：节点悬停明细、点击联动目标、导出 SVG / PNG（1x/2x/4x）
- 施工单 HUD：置顶、跟随主题、切换主题/语言后自动恢复
- 配方书：带图标的可搜索物品选择（图标可本地生成/提取/抓取）
- 方案保存/载入、报告导出（Markdown / JSON）、产消平衡与无脑建议
- 数据包与图标不入库：数据由工具从本地游戏文件生成，图标仅本地使用
