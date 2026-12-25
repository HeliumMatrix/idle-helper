# -*- coding: utf-8 -*-
"""界面多语言：中文 / English。

用法：
    import i18n
    i18n.set_lang('en')
    i18n.tr('pack.plan')          # -> "Plan"
    i18n.tr('pack.info', title=..., items=..., units=...)

新增语言：在 STRINGS 里加一个同 key 的字典。
"""
LANG = 'zh'

STRINGS = {
    'zh': {
        'app.title': '配平计算器 v2.0 · 离线',
        'bar.preset': '方案',
        'bar.save': '保存方案',
        'bar.load': '载入',
        'bar.delete': '删除',
        'bar.export': '导出报告',
        'bar.about': '关于',
        'bar.tips': '提示',
        'bar.lang': '语言',
        'bar.tagline': '只读 · 离线 · 不改游戏',

        'tab.civ': '放置文明 CivIdle',
        'tab.ind': '放置工业 Industry Idle',
        'tab.shapez': 'Shapez 形状',
        'tab.sample': '示例（合成数据）',

        'dlg.save.title': '保存方案',
        'dlg.save.prompt': '方案名称：',
        'dlg.load.title': '载入方案',
        'dlg.load.hint': '先在左侧选一个方案名。',
        'dlg.load.missing': '找不到方案：{name}',
        'dlg.load.unknown': '方案对应的游戏未知。',
        'dlg.delete.title': '删除方案',
        'dlg.delete.ask': '确定删除方案「{name}」？',
        'preset.unsupported': '当前页签不支持保存方案（方案只适用于放置文明/放置工业）。',
        'export.unsupported': '当前页签不支持导出报告。',
        'export.title': '导出报告',
        'export.failed': '导出失败',
        'export.saved': '报告已导出：%s',
        'export.open': '已保存到：\n%s\n\n现在打开所在文件夹？',
        'report.name': '配平计算器报告_%s.md',

        'about.title': '关于',
        'about.text': (
            '配平计算器 v2.0\n\n'
            '给工厂 / 自动化类游戏用的离线配平计算器：'
            '读取配方表，算出要产 X 需要多少建筑、多少上游、多少建材。\n\n'
            '· 只读、离线：不联网、不读游戏进程、不自动操作游戏\n'
            '· 完整版随附各游戏数据包与图标；也可用 tools/ 脚本从本地游戏文件重新生成\n'
            '· 开源内核 + 提取脚本，格式见 docs/PACK_FORMAT.md；素材来源与许可见 DISCLAIMER.md'),

        'tips.title': '使用提示与已知限制',
        'tips.text': (
            '【怎么用】\n'
            '1. 顶部选游戏页签，选目标物品和数量，点「生成计划」\n'
            '2. 文本视图看每座建筑的产出/投入；层级视图可折叠\n'
            '3. 「桑基图」会生成流程图并自动用浏览器打开\n\n'
            '【已知限制】\n'
            '· 副产物不计入供给：多产出配方只按目标产物算，'
            '顺带的产物会在结果里标「副产物（不计入供给）」\n'
            '· 环状配方：依赖排序会断环，环上的需求量可能偏小\n'
            '· 现有建筑只按规划器选中的那条产线抵扣\n'
            '· plan_best 是单变量贪心，不保证全局最优\n'
            '· 桑基图连线按产量比例近似，看结构可以，别做精确核算\n'
            '· Shapez 求解只覆盖原版机制：支持 1~4 层、单象限/混合象限与跨层不同形状类型；超过 4 层或非法码会报错\n\n'
            '【数据缺口（不是 bug）】\n'
            '· Factorio 没有机器功耗数据：信标/插件的额外耗电未计\n'
            '· DSP 数据集没有增产剂消耗量：喷涂成本未计\n'
            '· FOUNDRY 高炉：模式模板没有每批次耗时，速率取决于炉温与热风，未建模\n\n'
            '【数据】\n'
            '完整版随附各游戏数据包与图标，版权归各自权利人、仅用于非官方离线学习交流（详见 DISCLAIMER.md）；'
            '也可用 tools/ 下的脚本从你自己的游戏文件重新生成。'),

        'pack.info': '{title} · {items} 物品 · {units} 单元',
        'pack.target': '目标物品',
        'pack.book': '配方书…',
        'book.title': '配方书 · 选择目标物品',
        'book.search': '搜索',
        'book.placeholder': '输入名称或 id 过滤',
        'book.count': '共 %d 个物品',
        'book.name': '名称',
        'book.id': 'ID',

        'pack.qty': '数量',
        'pack.modifier': '增益',
        'pack.modifier.none': '（无）',
        'pack.modifier.note': '说明：{note}',
        'menu.file': '文件',
        'menu.export': '导出报告',
        'menu.exit': '退出',
        'menu.view': '视图',
        'menu.dark': '深色主题',
        'menu.lang': '语言',
        'menu.help': '帮助',
        'menu.sample': '显示示例页签',
        'shapez.current': '当前画笔',
        'shapez.stack': '叠放预览',
        'shapez.emptyquad': '空',
        'shapez.canvas.hint': '点预览里的象限应用画笔；右键清除该象限',
        'shapez.layer': '第%d层',
        'shapez.shape': '形状',
        'shapez.color': '颜色',
        'shapez.clear': '清空本层',
        'shapez.clearall': '全部清空',
        'shapez.apply': '应用形状码',
        'shapez.type.C': '圆 (C)',
        'shapez.type.S': '方 (S)',
        'shapez.type.R': '长条 (R)',
        'shapez.type.W': '风车 (W)',
        'shapez.color.u': '无色 (u)',
        'shapez.color.r': '红 (r)',
        'shapez.color.g': '绿 (g)',
        'shapez.color.b': '蓝 (b)',
        'shapez.color.c': '青 (c)',
        'shapez.color.m': '品红 (m)',
        'shapez.color.y': '黄 (y)',
        'shapez.color.w': '白 (w)',
        'shapez.color.k': '黑 (k)',
        'shapez.color.p': '紫 (p)',
        'shapez.color.o': '橙 (o)',
        'menu.shapez': '显示形状求解器',

        'menu.icons': '游戏图标…',
        'menu.hud': '施工单配色',
        'menu.hud.auto': '跟随主窗口',
        'menu.hud.light': '浅色',
        'menu.hud.dark': '深色',
        'icons.title': '游戏图标管理',
        'icons.pick': '选择图片…',
        'icons.clear': '清除自定义',
        'icons.close': '关闭',
        'icons.hint': '点某一行选中它；点「选择图片」或直接把图片拖进本窗口（会自动裁成方形）',
        'icons.ok': '已设置图标：%s',
        'icons.cleared': '已清除：%s 的自定义图标',
        'icons.no_custom': '没有自定义图标',
        'icons.convert_fail': '图片转换失败，请换一张 PNG/JPG',
        'ctx.copy': '复制此行',
        'ctx.target': '设为目标物品',
        'ctx.have': '记为现有建筑',
        'ctx.have.done': '已加入现有建筑：%s',
        'ctx.no_item': '这一行没有可识别的物品',

        'menu.tips': '提示',
        'menu.about': '关于',
        'pack.copy': '复制结果',
        'pack.expand': '全部展开',
        'pack.collapse': '全部折叠',
        'pack.summary': '新增 {builds} 座 · 建材 {mats} 项 · 净电力 {power}',
        'pack.copied': '结果已复制到剪贴板',

        'pack.plan': '生成计划',
        'pack.sankey': '桑基图',
        'pack.clear': '清空',
        'pack.have': '现有建筑（unit_id:数量，可空）',
        'pack.text': '文本',
        'pack.tree': '层级（可折叠）',
        'pack.notes': '数据说明：',
        'pack.hint': '选目标物品和数量，点「生成计划」：文本看明细（点击行可切换目标），层级可折叠，桑基图看结构。',
        'pack.sankey.tab': '桑基图',
        'pack.sankey.help': '滚轮滚动 · Ctrl+滚轮缩放 · 中键拖动平移',
        'pack.export.svg': '导出 SVG',
        'pack.export.png': '导出 PNG',
        'pack.sankey.png_saved': 'PNG 已保存：{path}',
        'pack.have.edit': '表格编辑…',
        'pack.sort': '排序',
        'pack.report.title': '配平计算器 · %s',
        'pack.report.time': '时间：%s',
        'pack.report.target': '目标：%s ×%s',
        'pack.report.have': '现有建筑：%s',
        'pack.report.plan': '## 规划结果',

        'pack.sort.default': '按依赖',
        'pack.sort.name': '按名称',
        'pack.sort.count': '按座数',
        'tip.produce': '产出：',
        'tip.consume': '消耗：',
        'tip.none': '（无）',

        'have.title': '现有建筑',
        'have.unit': '建筑',
        'have.count': '数量',
        'have.add': '添加',
        'have.del': '删除选中',
        'have.ok': '确定',
        'have.cancel': '取消',

        'pack.err.title': '游戏包',
        'pack.err.item': '目标物品',
        'pack.err.qty': '数量',
        'pack.sankey.err': '桑基图',
        'pack.item.warn': '请从下拉里选一个物品。',
        'pack.qty.warn': '数量要是数字。',
        'pack.fail': '规划失败',
        'pack.sankey.warn': '请先选目标物品。',
        'pack.sankey.saved': '桑基图已保存：{path}',

        'shapez.code': '形状码',
        'shapez.solve': '求解',
        'shapez.hint': '例：CrCgCgCr = 左红右绿；CuCuCuCu = 无色圆；',
        'shapez.error': '无法求解：{msg}',
        'lang.zh': '中文',
        'lang.en': 'English',
    },
    'en': {
        'app.title': 'Balance Calculator v2.0 · Offline',
        'bar.preset': 'Preset',
        'bar.save': 'Save',
        'bar.load': 'Load',
        'bar.delete': 'Delete',
        'bar.export': 'Export',
        'bar.about': 'About',
        'bar.tips': 'Tips',
        'bar.lang': 'Language',
        'bar.tagline': 'Read-only · offline · no game modification',

        'tab.civ': 'CivIdle',
        'tab.ind': 'Industry Idle',
        'tab.shapez': 'Shapez Shapes',
        'tab.sample': 'Sample (synthetic)',

        'dlg.save.title': 'Save Preset',
        'dlg.save.prompt': 'Preset name:',
        'dlg.load.title': 'Load Preset',
        'dlg.load.hint': 'Pick a preset name first.',
        'dlg.load.missing': 'Preset not found: {name}',
        'dlg.load.unknown': 'Unknown game for this preset.',
        'dlg.delete.title': 'Delete Preset',
        'dlg.delete.ask': 'Delete preset \"{name}\"?',
        'preset.unsupported': 'This tab does not support presets (only CivIdle / Industry Idle).',
        'export.unsupported': 'This tab does not support report export.',
        'export.title': 'Export Report',
        'export.failed': 'Export failed',
        'export.saved': 'Report exported: %s',
        'export.open': 'Saved to:\n%s\n\nOpen the folder now?',
        'report.name': 'balance_report_%s.md',

        'about.title': 'About',
        'about.text': (
            'Balance Calculator v2.0\n\n'
            'Offline factory-balancing calculator: read a recipe book and compute '
            'how many buildings, upstream chains and materials you need for a target.\n\n'
            '· Read-only and offline: no network, no game process access, no automation\n'
            '· The full edition bundles game data packs and icons; you can also regenerate packs locally with tools/\n'
            '· Open-source kernel + extractors; see docs/PACK_FORMAT.md; sources and licensing in DISCLAIMER.md'),

        'tips.title': 'Tips and Known Limitations',
        'tips.text': (
            '[How to use]\n'
            '1. Pick a game tab, choose the target item and quantity, click Plan\n'
            '2. Text view shows per-building outputs/inputs; the tree view is collapsible\n'
            '3. Sankey generates a flow chart and opens it in your browser\n\n'
            '[Known limitations]\n'
            '· Byproducts are not counted as supply: only the target output is planned; '
            'extra outputs are listed as "Byproduct (not counted)"\n'
            '· Cyclic recipes: the DAG is broken at cycles, demand on the cycle may be underestimated\n'
            '· Existing buildings are credited only for the selected producer unit\n'
            '· plan_best is a greedy single-variable search, not globally optimal\n'
            '· Sankey links are proportional approximations, good for structure only\n'
            '· Shapez solver covers vanilla mechanics only: supports 1-4 layers, single/mixed quadrants and different shape types across layers; more than 4 layers or invalid codes raise an error\n\n'
            '[Known data gaps, not bugs]\n'
            '· Factorio packs have no machine power data: beacon/module energy penalty not modeled\n'
            '· DSP dataset has no proliferator consumption: spray cost not modeled\n'
            '· FOUNDRY blast furnace: mode templates lack batch duration; rate depends on temperature and hot air\n\n'
            '[Data]\n'
            'The full edition bundles game data packs and icons; copyrights belong to their respective owners and are for unofficial offline study only (see DISCLAIMER.md). '
            'You can also regenerate packs locally from your own game files with scripts under tools/.'),

        'pack.info': '{title} · {items} items · {units} units',
        'pack.target': 'Target',
        'pack.qty': 'Amount',
        'pack.modifier': 'Boost',
        'pack.modifier.none': '(none)',
        'pack.modifier.note': 'Note: {note}',
        'menu.file': 'File',
        'menu.export': 'Export Report',
        'menu.exit': 'Exit',
        'menu.view': 'View',
        'menu.dark': 'Dark theme',
        'menu.lang': 'Language',
        'menu.help': 'Help',
        'menu.sample': 'Show sample tab',
        'shapez.current': 'Brush',
        'shapez.stack': 'Stack preview',
        'shapez.emptyquad': 'empty',
        'shapez.canvas.hint': 'Click a quadrant to paint the brush; right-click to clear it',
        'shapez.layer': 'Layer %d',
        'shapez.shape': 'Shape',
        'shapez.color': 'Color',
        'shapez.clear': 'Clear layer',
        'shapez.clearall': 'Clear all',
        'shapez.apply': 'Apply code',
        'shapez.type.C': 'Circle (C)',
        'shapez.type.S': 'Square (S)',
        'shapez.type.R': 'Strip (R)',
        'shapez.type.W': 'Windmill (W)',
        'shapez.color.u': 'None (u)',
        'shapez.color.r': 'Red (r)',
        'shapez.color.g': 'Green (g)',
        'shapez.color.b': 'Blue (b)',
        'shapez.color.c': 'Cyan (c)',
        'shapez.color.m': 'Magenta (m)',
        'shapez.color.y': 'Yellow (y)',
        'shapez.color.w': 'White (w)',
        'shapez.color.k': 'Black (k)',
        'shapez.color.p': 'Purple (p)',
        'shapez.color.o': 'Orange (o)',
        'menu.shapez': 'Show shape solver',

        'menu.icons': 'Game icons…',
        'menu.hud': 'HUD colors',
        'menu.hud.auto': 'Follow main window',
        'menu.hud.light': 'Light',
        'menu.hud.dark': 'Dark',
        'icons.title': 'Game Icon Manager',
        'icons.pick': 'Choose image…',
        'icons.clear': 'Clear custom',
        'icons.close': 'Close',
        'icons.hint': 'Click a row to select it; choose an image or drag one into this window',
        'icons.ok': 'Icon set: %s',
        'icons.cleared': 'Cleared custom icon: %s',
        'icons.no_custom': 'No custom icon',
        'icons.convert_fail': 'Image conversion failed; try PNG/JPG',
        'ctx.copy': 'Copy this line',
        'ctx.target': 'Set as target',
        'ctx.have': 'Add as existing building',
        'ctx.have.done': 'Added to existing buildings: %s',
        'ctx.no_item': 'No recognizable item on this line',

        'menu.tips': 'Tips',
        'menu.about': 'About',
        'pack.copy': 'Copy result',
        'pack.expand': 'Expand all',
        'pack.collapse': 'Collapse all',
        'pack.summary': '{builds} new buildings · {mats} materials · net power {power}',
        'pack.copied': 'Result copied to clipboard',

        'pack.plan': 'Plan',
        'pack.sankey': 'Sankey',
        'pack.clear': 'Clear',
        'pack.have': 'Existing buildings (unit_id:count, optional)',
        'pack.text': 'Text',
        'pack.tree': 'Tree (collapsible)',
        'pack.notes': 'Notes: ',
        'pack.hint': 'Pick a target item and amount, then click Plan: text for details (click a line to retarget), tree for structure, Sankey for flow.',
        'pack.sankey.tab': 'Sankey',
        'pack.sankey.help': 'Wheel: scroll · Ctrl+wheel: zoom · Middle drag: pan',
        'pack.export.svg': 'Export SVG',
        'pack.export.png': 'Export PNG',
        'pack.sankey.png_saved': 'PNG saved: {path}',
        'pack.have.edit': 'Table…',
        'pack.sort': 'Sort',
        'pack.report.title': 'Balancer · %s',
        'pack.report.time': 'Time: %s',
        'pack.report.target': 'Target: %s ×%s',
        'pack.report.have': 'Existing buildings: %s',
        'pack.report.plan': '## Plan',

        'pack.sort.default': 'By chain',
        'pack.sort.name': 'By name',
        'pack.sort.count': 'By count',
        'tip.produce': 'Producers: ',
        'tip.consume': 'Consumers: ',
        'tip.none': '(none)',

        'have.title': 'Existing buildings',
        'have.unit': 'Building',
        'have.count': 'Count',
        'have.add': 'Add',
        'have.del': 'Remove selected',
        'have.ok': 'OK',
        'have.cancel': 'Cancel',

        'pack.err.title': 'Data Pack',
        'pack.err.item': 'Target item',
        'pack.err.qty': 'Amount',
        'pack.sankey.err': 'Sankey',
        'pack.item.warn': 'Pick an item from the list.',
        'pack.qty.warn': 'Amount must be a number.',
        'pack.fail': 'Planning failed',
        'pack.sankey.warn': 'Choose a target item first.',
        'pack.sankey.saved': 'Sankey saved: {path}',

        'shapez.code': 'Shape code',
        'shapez.solve': 'Solve',
        'shapez.hint': 'e.g. CrCgCgCr = left red right green; CuCuCuCu = plain circle',
        'shapez.error': 'Cannot solve: {msg}',
        'lang.zh': '中文',
        'lang.en': 'English',
    },
}


def set_lang(code):
    global LANG
    LANG = code if code in STRINGS else 'zh'
    return LANG


def get_lang():
    return LANG




# ---------------------------------------------------------------------------
# 游戏页（CivIdle / Industry Idle）文案：中文原文 -> 英文
# 界面里用 gt('中文') 包裹，英文模式下自动替换；查不到就回落中文。
# ---------------------------------------------------------------------------
GAME_STRINGS = {
    '   (%d, %d) %s 占着 %s，可考虑搬迁': '   (%d, %d) %s occupies %s, consider relocating',
    '   发电 %g/座': '   generates %g each',
    '   已探索区域没有 %s 沉积，需要先探索新地块。': '   No %s deposits in the explored area; explore more tiles first.',
    '   没有可用的已探索空地。': '   No explored empty tiles available.',
    '   耗电 %.1f/座': '   consumes %.1f each',
    '  建材 %g': '  material %g',
    '  目标 +%.2f/周期%s  效率 %.3f': '  target +%.2f/cycle%s  efficiency %.3f',
    '  耗电 %.1f': '  power %.1f',
    '  （为产建材）': '  (for materials)',
    '# 放置类顾问报告\n\n': '# Balance Calculator Report\n\n',
    '## 建筑清单\n\n| 建筑 | 数量 | 合计等级 |\n|---|---:|---:|\n':
        '## Buildings\n\n| Building | Count | Total level |\n|---|---:|---:|\n',
    '%s  +%g/周期': '%s  +%g/cycle',
    '%s %d 座': '%s x%d',
    '%s +%g/周期': '%s +%g/cycle',
    '%s ×%d（补足 %+g）': '%s x%d (fills %+g)',
    '(未选择存档)': '(no save selected)',
    '- 时间：%s\n- 游戏：%s\n- 存档：%s\n\n': '- Time: %s\n- Game: %s\n- Save: %s\n\n',
    '=== %s 的生产链 ===': '=== Production chain: %s ===',
    '=== 单步建议：每建 1 座对目标产出的边际贡献 ===':
        '=== Next steps: marginal gain per building ===',
    '=== 现在最该做的事 ===': '=== What to do next ===',
    '=== 目标：%s ===': '=== Target: %s ===',
    '=== 选址建议（参考，地图 %d 格）===': '=== Site suggestions (map: %d tiles) ===',
    '\n## 产消平衡\n\n| 资源 | 产出 | 消耗 | 净额 |\n|---|---:|---:|---:|\n':
        '\n## Balance\n\n| Resource | Output | Input | Net |\n|---|---:|---:|---:|\n',
    '\n## 规划结果\n\n': '\n## Plan\n\n',
    '\n注意：地图上还没有探明 %s 沉积，涉及 %d 座采矿建筑，':
        '\nNote: %s deposits not explored yet; %d mining buildings involved,',
    '\n（按%s估算）\n': '\n(estimated by %s)\n',
    '— 占着沉积却没用到 —': '— on deposits but unused —',
    '— 地图（数字对应上面的建议）—': '— map (numbers match suggestions) —',
    '—— 按当前存档算的；想细调再用下面的「目标规划」，不需要就忽略。':
        '— computed from the current save; use Target planner for fine tuning.',
    '下一步': 'Next',
    '下一步做什么': 'What to do next',
    '产出': 'Output',
    '产消平衡': 'Balance',
    '先在「目标规划」里加目标（或按策略填目标）。':
        'Add targets in Target planner first (or fill by strategy).',
    '先导入存档，或手动填「现有建筑」。': 'Import a save, or fill in Existing buildings.',
    '先导入存档：施工单要按存档算进度。': 'Import a save first: the checklist tracks progress from it.',
    '先导入或选择放置文明的存档。': 'Import or select a CivIdle save first.',
    '先生成扩建计划，有计划才有清单。': 'Generate a plan first.',
    '先选一个目标资源。': 'Select a target resource first.',
    '先选一个目标资源并填数量（点「加入目标」）。':
        'Select a target resource and amount (click Add target).',
    '净额': 'Net',
    '删除选中': 'Remove selected',
    '加入目标': 'Add target',
    '单步建议': 'Next steps',
    '合计等级': 'Total level',
    '图例：@ 已有建筑   # 空地+沉积   . 空地   空白=未探索   数字=建议位置':
        'Legend: @ built  # empty+deposit  . empty  blank=unexplored  digit=suggested site',
    '地块体检': 'Tile review',
    '地块体检完成': 'Tile review done',
    '存档文件': 'Save files',
    '导入失败': 'Import failed',
    '导入存档': 'Import save',
    '导入完成：%s（%d 种 / %d 座）': 'Imported: %s (%d types / %d buildings)',
    '就绪': 'Ready',
    '已按「现有建筑」抵扣：%s': 'Credited existing buildings: %s',
    '已按当前存档给出 %d 条建议': '%d suggestions from the current save',
    '已探索空地 %d 格 · 已探明沉积 %s': '%d explored empty tiles · deposits: %s',
    '座数': 'Buildings',
    '建材也纳入扩建链': 'Include material production',
    '建材产线：为造上面这些建材额外新增 %d 座（已计入清单）。':
        'Material lines: %d extra buildings for these materials (already counted).',
    '建材需求（已扣库存%s）：': 'Materials needed (after stock%s):',
    '建筑': 'Building',
    '建筑清单': 'Buildings',
    '当前没有明显要补的东西，随便玩。': 'Nothing obviously missing right now.',
    '所有文件': 'All files',
    '找到 %d 个候选存档：\n%s\n\n用第一个导入？': 'Found %d candidate saves:\n%s\n\nImport the first one?',
    '按%s估算 · 没有缺口': 'Estimated by %s · no gaps',
    '按%s估算 · 缺口 %d 项': 'Estimated by %s · %d gaps',
    '按策略填目标': 'Fill targets by strategy',
    '提示': 'Tip',
    '数量': 'Amount',
    '数量/周期': 'Amount/cycle',
    '数量要大于 0。': 'Amount must be greater than 0.',
    '数量需要是数字。': 'Amount must be a number.',
    '新增净电力：%+.1f（负值为耗电）': 'Net power added: %+.1f (negative = consumption)',
    '新增建筑（%d 类 / %d 座）：': 'New buildings (%d types / %d total):',
    '新建 vs 升级（同一批产出，两条路）：': 'Build vs upgrade (same output, two routes):',
    '施工单': 'Checklist',
    '施工单已打开（置顶小窗，可拖动）': 'Checklist opened (always-on-top, draggable)',
    '无': 'None',
    '无法通过扩建解决（无产线 / 需地块 / 需解锁）：':
        'Cannot be solved by expansion (no recipe / needs tiles / needs unlock):',
    '有效等级（等级+电气化，×容量）': 'Effective level (level + electrification, x capacity)',
    '未在游戏 AppData 中找到存档。': 'No save found in the game AppData.',
    '查看生产链': 'Show chain',
    '没有可推荐的动作。': 'No recommendations.',
    '没有识别出这个资源，请从下拉列表里选。': 'Resource not recognized; pick one from the list.',
    '注意：这假定被抵扣的建筑是空闲产能。': 'Note: credited buildings are assumed idle.',
    '注：效率 = 目标边际产出 / 成本，成本为建材总量或耗电；仅供参考。':
        'Note: efficiency = marginal output / cost; reference only.',
    '注：未计伟人 / 奇观 / 科技倍率，实际速率请对照游戏内数据。':
        'Note: great people / wonders / tech multipliers are not included.',
    '消耗': 'Input',
    '清空': 'Clear',
    '现有建材': 'Materials in stock',
    '现有建筑(按空闲计)': 'Existing buildings (as idle)',
    '现有建筑已足够，无需新建。': 'Existing buildings are enough; nothing to build.',
    '生产链': 'Chain',
    '生产链：%s': 'Chain: %s',
    '生成扩建计划': 'Generate plan',
    '目前只支持放置文明（地图来自存档）。': 'Only CivIdle is supported (map comes from the save).',
    '目前只支持放置文明：地图数据来自存档。':
        'Only CivIdle is supported: map data comes from the save.',
    '目标规划': 'Target planner',
    '目标资源': 'Target resource',
    '策略': 'Strategy',
    '策略「%s」：%s（基准 %g/周期）': 'Strategy "%s": %s (base %g/cycle)',
    '自动扫描': 'Auto scan',
    '自定义': 'Custom',
    '补电参考（无燃料电厂优先）：': 'Power options (fuel-free first):',
    '规划完成 · 新增 %d 座%s': 'Plan done · %d new%s',
    '请先选择存档文件。': 'Select a save file first.',
    '资源': 'Resource',
    '还没有建筑数据': 'No building data yet',
    '这个游戏没有可用的该策略，或还没选策略。':
        'This strategy is not available for the game, or none selected.',
    '选址失败': 'Site suggestion failed',
    '选址建议': 'Site suggestions',
    '选址：%d 座建筑给出了 %d 个候选地块': 'Sites: %d buildings, %d candidate tiles',
    '选择存档': 'Choose save',
    '选择存档文件（游戏内导出的存档）': 'Select a save file (exported in game)',
    '（双击右侧平衡表也可加入）': '(double-click the balance table to add)',
    '（每周期 · 缺口通常靠市场购买）': '(per cycle · gaps are usually bought from market)',
    '（每周期，未计倍率）': '(per cycle, multipliers not included)',
    '，共用掉 ': ', used ',
    '，缺沉积': ', missing deposits',
    '；%d 种未收录配方，未计入平衡（%s）':
        '; %d recipes not in the balance table (%s)',
    '无建材': 'no materials',
    '，': ', ',
    '、': ', ',
    '；': '; ',
    '%d 座 %s': '%d x %s',
    '建 %d 座 %s（%s +%g/周期）': 'Build %d x %s (%s +%g/cycle)',
    '顺带 ': 'plus ',
    '要 ': 'needs ',
    '还没有建筑数据：先导入存档。': 'No building data yet: import a save first.',
    '电力缺口 %+g → 建 %d 座 %s（补足 %+g）': 'Power gap %+g -> build %d x %s (fills %+g)',
    '补缺口：%s %+g/周期 → 建 %d 座 %s（需 %s）': 'Fix gap: %s %+g/cycle -> build %d x %s (needs %s)',
    '涨科技：': 'Tech: ',
    '涨经济：': 'Economy: ',
    '涨经济：扩产 %s（+1 座约净赚 %s/周期，按市场价；原料可直接买）':
        'Economy: expand %s (+1 building nets %s/cycle at market prices)',
    '用法：\n  1) 导入存档（放置工业请手填「现有建筑」，如 SteelMill:2,IronMine:4）\n'
    '  2) 选目标资源 + 数量 →「加入目标」，可加多个\n'
    '  3) 点「生成扩建计划」看新增建筑与建材\n':
        'Usage:\n  1) Import a save (for Industry Idle type Existing buildings, e.g. SteelMill:2)\n'
        '  2) Pick a resource + amount, click Add target (repeatable)\n'
        '  3) Click Generate plan to see new buildings and materials\n',
}


def gt(text):
    """游戏页文案翻译：英文模式查 GAME_STRINGS，查不到回落中文。"""
    if LANG == 'en':
        return GAME_STRINGS.get(text, text)
    return text


def tr(key, **fmt):
    table = STRINGS.get(LANG) or STRINGS['zh']
    text = table.get(key)
    if text is None:
        text = STRINGS['zh'].get(key, key)
    if fmt:
        try:
            return text.format(**fmt)
        except (KeyError, IndexError, ValueError):
            return text
    return text
