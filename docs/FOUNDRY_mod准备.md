# FOUNDRY（铸造厂）Mod 开发准备（Lead 亲自侦察，2026-11-08）

## 已核实事实
- Steam 正版 appid 983870；安装目录 D 盘 Steam 库；版本 0.6.0.26518；开发者 Channel 3 Entertainment，发行带 PDX SDK 与 Paradox Launcher。
- 引擎：Unity + Mono 后端。游戏逻辑在 foundry_Data\Managed\Main.dll（约 5MB），未做 IL2CPP。含义：可用 BepInEx(Mono) + Harmony 做代码层 patch，这是此类游戏的标准 mod 链。
- 数据层：全部游戏数据库为明文 YAML，位于 foundry_Data\StreamingAssets\Templates\<类型>\<id>.yaml。类型含 CraftingRecipe、BuildableObjectTemplate、ItemTemplate、ResearchTemplate、ElementTemplate、LiquidTemplate、OreVeinTemplate、SectorTemplate、GalaxyTemplate、IndustryTemplate、SpaceShipTemplate、TrainVehicleTemplate 等数十种。配方示例首行已确认为 CraftingRecipe: 嵌套结构（revision、name、icon、category 等字段）。
- 本地化：StreamingAssets\locale\zh-CN 等二十余语言目录（需确认格式）。
- 无 mods 目录、launcher-settings.json 未配置 mod 通道：目前没有官方 mod 装载器。
- 存档目录：%USERPROFILE%\AppData\LocalLow\Channel 3 Entertainment\Foundry（需确认格式）。

## 推荐技术路线（待你明天定目标后细化）
1 数据层（内容 mod：新配方/新建筑/数值调整/汉化）：YAML 明文可直读可改；但无官方 mod 装载器，直接替换游戏文件会被更新覆盖且不利于分发。拟用 BepInEx 侧插件实现一个 ModLoader：启动时扫描自定义 mods 目录的 override/addon YAML，注入游戏模板注册流程。
2 代码层（行为 mod：自动布局/自动产线/辅助 UI 等）：BepInEx(Mono) + Harmony patch Main.dll 的相关系统。注意 0.6 版仍是抢先体验，类结构与字段可能随版本变动，patch 要做抽象封装并随版本回归测试。
3 交互层：Unity IMGUI 或复用游戏 UI 做控制面板（开关、参数、预览）。

## 待确认（等你给目标后的第一步）
- 读取一个完整 CraftingRecipe 与 BuildableObjectTemplate 的全部字段（弄清 duration、inputs、outputs、电力/维护、解锁条件如何表达）。
- 确认存档与 locale 文件格式。
- 你希望优先做什么方向的 mod（辅助决策面板？自动规划？数值/内容扩展？汉化补全？）再定 patch 点清单。

## 合规备注
FOUNDRY 为你 Steam 正版，读取自己机器上的游戏文件、为其做 mod 属正常使用；不触碰 DRM、不分发游戏本体资源。若未来发布（Steam Workshop 若开放、或 GitHub），注意游戏数据库 YAML 的版权（内容资产）与二进制资产（AssetBundle）不要整体再分发，mod 只发增量改动。