# 离线百科与获取提示：数据与许可设计（2026-12-26）

目标：让配平计算器同时成为「随取随用的离线游戏百科」。计算仍由 C++ 核心完成；百科/开采资料是独立的知识层，不混入配方 JSON，运行时不联网。

## 1. 四层数据

| 层 | 位置（规划） | 作用 | 许可 |
|---|---|---|---|
| 计算数据 | `packs/*.json` | 配方、建筑、输入输出 | 现有项目策略，代码 MIT 不含第三方素材 |
| Wiki 原文快照 | `knowledge/wiki/<site>/<lang>/<slug>.json`（生成物） | 带 revision、时间、URL 的 MediaWiki 原始 wikitext；可重新渲染、局部更新 | 各 Wiki 自己的 CC 许可，必须署名 |
| 结构化资料 | `knowledge/acquisition/*.json`、`knowledge/i18n/*.json` | 从原文人工/半自动抽取的获取方式、设备、条件与译名；每条引用 wiki revision 或游戏官方 locale | 事实性资料；摘录文本仍遵循来源许可 |
| 搜索索引 | `knowledge/index/*.json` 或 SQLite（构建生成） | 离线全文搜索的键值/倒排索引；可由快照重建 | 随知识数据 |

原则：**Wiki 原文快照与作者原创代码许可分离**。MIT 只覆盖代码；`knowledge/` 中的第三方文本按来源 CC 许可分发，并在软件「关于/许可」页逐条列出来源、许可链接、作者（Wiki 贡献者）与免责声明。

## 2. 已实际核实的 Wiki API 与许可（2026-12-26 通过 MediaWiki siteinfo rightsinfo）

| 站点 | API | 站点名 | rightsinfo | 说明 |
|---|---|---|---|---|
| Factorio | https://wiki.factorio.com/api.php | Official Factorio Wiki | CC BY-NC-SA 3.0 | 官方；非商业、署名、相同方式共享。TextExtracts plaintext 返回空，必须用 `revisions` 的 raw wikitext（已验证 Iron ore rev 219487 2082 字符）。 |
| Satisfactory | https://satisfactory.wiki.gg/api.php | Satisfactory Wiki | CC BY-NC-SA 4.0 | wiki.gg 托管；是否官方需向发行商核实，至少非商业。 |
| FOUNDRY | https://foundry.wiki.gg/api.php | FOUNDRY Wiki | CC BY-SA 4.0 | wiki.gg 托管；需署名、相同方式共享。 |
| DSP | https://dsp-wiki.com/api.php | DSP Wiki | CC BY-SA 4.0 | 社区 wiki，未确认官方，UI 不得标「官方」。 |
| Mindustry | mindustry.wiki.gg | — | 未知 | API 返回 HTTP 401 Not Authorized；不绕过，改用官方 GitHub 语言文件/官方允许的 dump 或取得许可。 |
| CivIdle | cividle.wiki.gg | — | 未知 | API 401；同上。 |

机器可读版本在 `tools/wiki_sources.json`，`tools/wiki_fetch.py info` 可打印。许可结论：Factorio/Satisfactory 属 NC，带这些文本的发行版必须保持免费、无广告付费墙；不能把百科当作商业 API 卖。FOUNDRY/DSP 是 SA，修改后的摘录/整理文本要以同 license 提供。最稳妥是 Wiki 知识包与程序拆成两个可独立更新的发布物（与数据包策略一致），程序单独 MIT。

## 3. 抓取管线（第一步已完成）

`tools/wiki_fetch.py` 仅用标准库通过公开 MediaWiki API 获取 raw wikitext，不抓 HTML、不下载图片、不绕过权限：

```bash
python tools/wiki_fetch.py info
python tools/wiki_fetch.py search --site factorio --query "iron ore"
python tools/wiki_fetch.py fetch --site factorio --titles "Iron ore" "Copper ore" --out D:/tmp/wiki-test --lang en --insecure
```

- 输出每个页面的 JSON：`site,title,pageid,revision,revision_timestamp,fetched_at,url,license,license_url,official,wikitext`，并维护 `manifest.json`。
- `--insecure` 仅用于本机证书链异常；正常环境不需。
- 已验证抓取 Factorio `Iron ore`（rev 219487）与 `Copper ore`（rev 221359）到临时目录，原始 wikitext 可读，含采集/冶炼线索（如 furnace 熔炼、Space Age 各表面获取方式）。
- 下一步需要增加 wikitext 清洗/纯文本或受限 Markdown 渲染：模板 `{{...}}`、链接 `[[...]]`、表格、infobox 需要解析，绝不能把任意 HTML 直接塞进 Qt 富文本；先用有限白名单渲染。

## 4. 与计算器联动的离线百科体验

1. **物品详情抽屉**：在配方书/结果表点击物品图标或名称 → 右侧或底部详情面板：简介、获取/开采方式、配方、用途、来源与最后更新时间。
2. **开采提示**：对自然资源（自然方块）及方案的原料上游资源显示「怎么获得」卡片：矿点/液体/生物采集等类型、所需采集器/钻机/泵、燃料/电力、品质或纯度、游戏阶段限制；没有可靠资料的显示「暂无可靠资料」，不猜。
3. **离线搜索**：一个搜索框搜物品/配方/百科正文；索引完全本地。支持中英文别名（来自译名表）。
4. **知识包版本化**：界面显示「百科快照 2026-12-26 · Factorio rev xxx」；单独增量更新，不强制更新程序。

## 5. 汉化补全过程（官方来源优先）

- 第一优先级：游戏自带 zh-CN 语言包/官方开源仓库 locale（例如 Factorio 的 locale、Mindustry bundles、DSP 语言文件）；先在提取阶段把这些名称写入 `packs` 的 `zh`，并记录 source。
- 第二优先级：官方 Wiki 的中文页面/官方术语；无官方中文则查社区公认译名并在 `knowledge/i18n/*.json` 标记 `official:false` 与来源 URL。
- 不将机器翻译当作官方译名。保留英文原文、id 作搜索别名。
- 当前缺口（v0.2 selftest）：Satisfactory 0/152、Factorio 0/194、Mindustry 0/22 全缺；CivIdle 112/243、Industry Idle 79/87、FOUNDRY 540/541。

## 6. 里程碑

- M1（本轮）：来源登记 + raw wikitext 抓取器 + 单页实测；许可与归属写清楚。
- M2：wikitext 清洗器 + 语料覆盖（每游戏先抓 20~50 个核心资源/设备页）+ 来源页；生成离线搜索索引。
- M3：Qt 原型集成物品详情/开采提示面板与离线搜索；游戏内先查本地知识快照，不联网。
- M4：补全官方 locale 汉化，再逐步扩百科覆盖与自动更新工具。

## 7. 已落地第一份结构化开采资料（2026-12-26，goal round 2）

- 新增 `knowledge/acquisition/factorio.json`（schema `fbc-acquisition-v1`）：由 Official Factorio Wiki 的 7 个页面 wikitext 人工摘要得到 iron-ore、copper-ore、coal、stone、crude-oil、water、uranium-ore 的获取方式/所需设施/注意事项，每条记录 `source_title`、`source_revision`、`source_url`；来源文本 CC BY-NC-SA 3.0，中文摘要仍按同许可归属 Wiki 贡献者。
- 源页面 revision：Iron ore 219487、Copper ore 221359、Coal 219124、Stone 221127、Crude oil 209964、Water 213353、Uranium ore 211738（原始 wikitext 可用 `tools/wiki_fetch.py fetch --site factorio --titles ... --out <dir> --insecure` 重抓，本轮抓在临时目录未入仓库）。
- Qt 原型已接入：`fbcLoadAcquisition(root, pack)` 读取知识文件；`PackPage::runPlan` 对 `unproducible` 中归类为 `CatNatural` 且存在可靠资料的原料不再误报「没有产出配方」，改为在右侧 KPI 上方显示「获取提示 · 需要采集 / 抽取的原料（离线资料）」卡片（亮/暗两套样式），列出物品名、获取方式、所需设施、说明、Wiki 来源 revision 与许可。
- 自检新增：`FACTORIO iron-plate x10` 与目标 `iron-ore` 时 `acquisitionCard=shown warningHidden=yes`；示例 gear×10 结果不变。截图 `cpp/docs/prototype-acquisition-factorio.png`。
- 目前仅 Factorio 7 项经过核对；其他游戏无数据时保持原提示，不伪造资料。下一批仍应优先补其他游戏自然资源并有清理地扩展。

## 8. 官方 Wiki 中文名称首批落地（2026-12-26，goal round 5）

- 探测：`wube/factorio-data` 官方仓库只有 Lua 原型，没有 locale；Official Factorio Wiki 的英文条目不提供 `langlinks`，但存在 `/zh` 中文子页面（如 `Iron ore/zh`）。
- 对 Factorio 数据包 194 个物品逐个按英文名/id 生成候选中文页标题，经 MediaWiki `revisions` API 批量取 raw wikitext 到临时目录（未入仓库），只取首段第一个加粗术语；**只有该首术语本身是中文才收录**。首术语仍是 `{{Translation|English}}` 的未翻译页（如 steam-engine/stone-furnace/water/iron-plate 等）不收，后续表格里碰巧出现的加粗中文也不收，避免「煤炭消耗」「输出电力」「Empty barrel配方：」之类误抓。
- 产出 `knowledge/i18n/factorio.json`（schema `fbc-i18n-v1`）：66/194 个 Factorio 物品获得 Official Factorio Wiki 中文页首术语，逐条记录 `zh,source_title,source_revision,source_timestamp,source_url,source_kind=official-wiki-zh`；CC BY-NC-SA 3.0，属 Wiki 译名而非游戏内置 locale。样例：iron-ore→铁矿(rev222231)、copper-ore→铜矿(222217)、coal→煤矿(222245)、advanced-circuit→集成电路(222294)、processing-unit→处理器(222221)、electronic-circuit→电路板(222251)、satisfactory同理未做。
- C++ `fbcLoadPack` 在读完 packs 后异步合并 `knowledge/i18n/<pack>.json`：只填充原本没有中文的条目，写回 `ItemInfo.zh/hasZh/zhFromOfficialWiki/zhSourceTitle/zhSourceRevision`；原 packs 不被改写。UI：配方书/主界面目标元数据 tooltip 显示「中文名来源：Official Factorio Wiki 中文页面『...』（rev ...）」；搜索继续支持英文名/原文与 id 别名（按 ItemInfo.en/zh 匹配）。
- 自检新增 `FACTORIO wiki-zh localized=66/194 iron-ore=铁矿 rev=222231 untranslated-fallback(steam-engine)=en`，PASS；其他包 localized 统计不变；示例计算等回归全过。截图 `cpp/docs/prototype-recipe-book-factorio-zh.png`。
- 局限：仅 66/194 覆盖；未翻译/缺失页面仍显示英文并标「未汉化」；应继续补 Wiki 其他中文页并优先寻找游戏官方 zh-CN 语言包；不把机翻冒充官方。
