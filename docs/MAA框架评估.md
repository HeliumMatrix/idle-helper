# 技术简报：MAA 与 MaaFramework 自动化方案评估（子智能体 A，2026-11-08 抓取）

## 1 架构事实
MAA（C++20、跨平台）以外部黑盒方式控制游戏：截图（Android 端经 ADB/Minicap，桌面端经 Win32 GDI/DXGI）到识别（OpenCV 模板匹配、PaddleOCR/ONNX 文字识别、SIFT/ORB 特征匹配、数色）再到动作（点击/滑动/输入经 ADB、Minitouch/MaaTouch 或 Win32 消息注入）。任务由 resource 下的 tasks.json 等 JSON 资源描述：节点含 algorithm（MatchTemplate/OcrDetect/FeatureMatch/JustReturn）与 action（ClickSelf/ClickRect/Swipe/Stop/DoNothing 等），以 next/sub/onErrorNext/exceededNext 编排，识别到即执行并沿任务链推进，执行过程经 AsstApiCallback（msg 加 details_json）外发回调，并提供 C/Python/Java/Rust/Golang 等集成接口。
MaaFramework 是将 MAA 经验完全重写的通用自动化黑盒框架：以 Pipeline JSON 协议描述节点（recognition/action/next、超时与 on_error），支持 recognition/action 为 Custom 的自定义识别与自定义动作（NodeJS/Python 注册回调、C++ 自定义控制器，v4.x Agent 可跨进程扩展），并有 Python（MaaFw）、C#（NuGet）、Node.js、Go、Rust 绑定。
该体系全程仅读取屏幕像素并注入输入事件，不读写游戏进程内存、不修改本地游戏文件（依赖清单与文档不含任何注入组件）。

## 2 开源协议
MaaAssistantArknights 仓库 LICENSE 为 AGPL-3.0-only（LICENSE 全文核实）：修改、再分发乃至以网络服务形式提供，均须以相同协议开放全部源码；另附 MAA 用户协议：未修改情形下最终用户使用与分发不受限；Logo 不随 AGPL 开源、商用需授权；严禁冒称与 MAA Team 合作；有偿服务须明示关系并无偿提供官方仓库地址（软件免费，服务收费）。
MaaFramework 为 LGPL-3.0（LICENSE.md 全文核实）：闭源应用可以动态链接方式调用框架，但对库本体的修改仍须按 LGPL 开源，再分发与商用约束显著更宽松。

## 3 合规事实（鹰角网络）
本次检索未在明日方舟官网等官方渠道发现任何点名、授权或禁止 MAA 的公告。可核实事实仅为 MAA Team 单方面自述：MAA 系开源第三方明日方舟辅助工具，与鹰角网络无关、不获背书，仓库内明日方舟游戏数据资源版权属鹰角网络；其用户协议要求用户遵守游戏运营商的服务条款，提示带客户端反作弊系统的游戏可能将 MAA 误判为作弊工具，并禁止在森空岛及官方账号评论区讨论 MAA。鹰角官方态度无公开结论，不代下结论。

## 4 关键判断（目标 A：CivIdle 与 Industry Idle）
确定违反服务条款。理由：该条款规制的是使用自动化软件、机器人这一行为本身，而非实现手段是否修改内存，MAA 类截图识别加输入注入框架实现的无人值守操作正落入其文义；且目标 A 具备服务器账号、玩家间交易与排行榜，自动化收益必然外溢影响他人，不存在单机自用式的豁免空间。

## 5 一句话结论
MAA 类图像识别加输入注入框架属于中性工具，其合规性取决于目标产品的服务条款是否允许自动化、以及该自动化是否影响他人公平利益，而非工具本身是否修改内存。

## 可核实链接清单（本次实际抓取成功）
- MAA 官网 https://maa.plus/ ；MAA 文档站 https://docs.maa.plus/zh-cn/
- 任务流程协议（tasks.json）https://docs.maa.plus/zh-cn/protocol/task-schema.html
- 回调消息协议 https://docs.maa.plus/zh-cn/protocol/callback-schema.html
- 集成文档 https://docs.maa.plus/zh-cn/protocol/integration.html
- 开发指南 https://docs.maa.plus/zh-cn/develop/development.html
- MAA README（经 ghproxy 镜像）https://ghproxy.net/https://raw.githubusercontent.com/MaaAssistantArknights/MaaAssistantArknights/master/README.md
- MAA LICENSE（AGPL-3.0，经镜像）https://ghproxy.net/https://raw.githubusercontent.com/MaaAssistantArknights/MaaAssistantArknights/master/LICENSE
- MAA 用户协议 https://gh-proxy.com/https://raw.githubusercontent.com/MaaAssistantArknights/MaaAssistantArknights/dev/terms-of-service.md
- MaaFramework README https://ghproxy.net/https://raw.githubusercontent.com/MaaXYZ/MaaFramework/main/README.md
- MaaFramework LICENSE.md（LGPL-3.0）https://gh-proxy.com/https://raw.githubusercontent.com/MaaXYZ/MaaFramework/main/LICENSE.md
- 任务流水线协议 https://ghproxy.net/https://raw.githubusercontent.com/MaaXYZ/MaaFramework/main/docs/zh_cn/3.1-任务流水线协议.md
- 自定义识别与操作（NodeJS）https://gh-proxy.com/https://raw.githubusercontent.com/MaaXYZ/MaaFramework/main/docs/zh_cn/NodeJS/J1.2-自定义识别_操作.md
- 术语解释 https://ghproxy.net/https://raw.githubusercontent.com/MaaXYZ/MaaFramework/main/docs/zh_cn/1.2-术语解释.md
- 仓库文件清单（印证控制器/视觉模块与绑定）https://data.jsdelivr.com/v1/packages/gh/MaaXYZ/MaaFramework@main?structure=flat
- 明日方舟官网 https://ak.hypergryph.com/ ；适龄提示公告页 https://ak.hypergryph.com/news/2021059770.html
- Industry Idle 官网 https://industryidle.com/ ；CivIdle 官网 https://cividle.com/
- CivIdle Steam 页 https://store.steampowered.com/app/2181940/CivIdle/

注：GitHub 与 docs.maa.plus 首次直连超时，仓库文件经 ghproxy.net 与 gh-proxy.com 镜像抓取；docs.maa.plus 后续直连成功。本次未修改任何文件、未运行游戏相关程序。

## 本会话结论（Lead 补注）
因此对放置工业与放置文明，不用 MAA 框架；继续走离线顾问（cividle_advisor.py 与 industryidle_advisor.py），需要时再把 MAA 类技术用于 ToS 允许自动化的目标。