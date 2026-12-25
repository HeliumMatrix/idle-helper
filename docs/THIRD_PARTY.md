# 第三方组件与许可

## 运行时依赖

| 组件 | 用途 | 许可 |
|---|---|---|
| Python 3.13（含 tkinter） | 运行时 / GUI | PSF License |
| PyYAML | 解析 FOUNDRY 的 YAML 模板 | MIT |
| lupa | 执行 Factorio 的 Lua 数据 | MIT |
| Pillow | 图标缩放 / 截图 | MIT（仅开发与打包用到） |
| UnityPy | 从 Unity 资源包提取图标 | MIT（仅本地提取用，不打包） |

## 打包工具

| 工具 | 许可 | 说明 |
|---|---|---|
| PyInstaller | GPLv2 + bootloader exception | 允许打包分发闭源/开源程序；exe 中 bootloader 仍受其许可约束 |

## 数据来源

| 来源 | 用途 | 许可说明 |
|---|---|---|
| FOUNDRY 游戏文件（YAML + locale） | 生成数据包 | 受游戏 EULA 约束；作者确认风险后随完整仓库/Release 提供，不适用 MIT |
| SatisfactoryTools data.json | 生成数据包 | 社区项目，使用前请自行确认其许可 |
| wube/factorio-data | 生成数据包 | 官方为模组开发提供的仓库，再分发受 EULA 约束 |
| Anuken/Mindustry（GPLv3） | 生成数据包 | 开源项目，保留出处即可 |
| CivIdle / Industry Idle 游戏资源 | 生成数据包 | 受各自 EULA 约束 |

## 商标

各游戏名称与商标归其各自所有者。本项目与任何游戏开发商无关，
文档中使用游戏名仅作指称，不表示官方认可。
