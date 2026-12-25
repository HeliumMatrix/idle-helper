# 开源策略（2026-12-25 更新：完整公开）

## 结论

项目所有者已明确确认并承担风险：本仓库改为**完整公开**，除作者原创代码（MIT）外，也随仓库和 Release 提供作者本机整理的 7 个真实游戏数据包、原始抽取资料与图标素材，方便社区直接使用、核对与反馈。

## 仓库里放什么

| 内容 | 是否入库 | 说明 |
|---|---|---|
| planner.py / kernel.py / advice.py / placement.py / sankey.py / shapez.py / hud.py / i18n.py 等 | ✅ | 作者原创代码，MIT |
| idle-app/ 界面、测试、tools/ 提取与抓取脚本、docs/ | ✅ | MIT；含真实数据相关的可选测试，本地缺 data/ 时自动跳过 |
| packs/<游戏>.json（含真实包与 sample/_template） | ✅ | 由作者本地游戏文件/公开数据转换；受各游戏 EULA/第三方许可约束，不适用 MIT |
| data/（配方、译名、data/_dl 下载的原始资料） | ✅ | 来源见 DISCLAIMER.md 与 docs/DATA_SOURCES.md |
| icons/（物品/页签图标、封面、sources.json） | ✅ | 版权归各自权利人；不适用 MIT；仅非官方个人学习离线使用 |
| idle-app/dist 等旧构建产物、__pycache__、_backup、_publish、私有交接文档 | ❌ | 构建产物走 GitHub Release；私有交接含账号信息不公开 |

## 为什么可以这样公开

1. 项目所有者已了解并确认：游戏配方/美术可能受 EULA/版权约束，愿意自行承担被投诉或下架的风险。
2. 公开时保留完整来源、许可说明与免责声明（DISCLAIMER.md、docs/THIRD_PARTY.md）；应项目所有者要求删除仅含合成数据的公开版，仓库与 Release 统一提供完整版。
3. 若权利人提出异议，通过 GitHub Issues 联系后应及时核实并移除相关内容。

## 测试口径

- 公开仓库可运行的单测大多只用合成配方；另有 3 项读取仓库内 `data/` 真实数据的回归测试，缺少 `data/` 时自动跳过（例如导出源码包给不含 data 的环境时）。

## 后续可选

- 如果以后想再生成一个「不含真实数据/图标」的精简公开版，仍可用 `tools/make_public_release.py` 从当前源码重新裁剪生成；完整的真实数据/图标请以本仓库和 GitHub Release 为准。
