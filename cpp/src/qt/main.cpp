// Factory Balancing Calculator - first C++/Qt 6 prototype (cpp-rewrite branch).
// Goals demonstrated here: modern flat layout, settings-based UI scaling (not Ctrl+wheel),
// larger DPI-friendly icons with generated fallback badges, categorized recipe book,
// localization status, and native animated movable game tabs.
#include "theme.hpp"
#include "pack.hpp"
#include "sankey_widget.hpp"
#include <QAbstractItemView>
#include <QApplication>
#include <QButtonGroup>
#include <QCheckBox>
#include <QClipboard>
#include <QComboBox>
#include <QCloseEvent>
#include <QDialog>
#include <QDoubleSpinBox>
#include <QFrame>
#include <QHeaderView>
#include <QHBoxLayout>
#include <QVBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QMainWindow>
#include <QSignalBlocker>
#include <QMessageBox>
#include <QPushButton>
#include <QSettings>
#include <QScrollArea>
#include <QScreen>
#include <QGuiApplication>
#include <QShortcut>
#include <QKeySequence>
#include <QSlider>
#include <QSplitter>
#include <QTabBar>
#include <QTabWidget>
#include <QTableWidget>
#include <QTimer>
#include <QTreeWidget>
#include <QFile>
#include <QTextStream>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

static double gScale = 1.0;
static int S(double v) { return qMax(1, int(std::lround(v * gScale))); }

static QString joinAmounts(const PackData& pack, const fbc::Amounts& m) {
    QStringList parts;
    for (const auto& kv : m) parts << QStringLiteral("%1 ×%2").arg(pack.itemName(QString::fromStdString(kv.first)), fbcFmtNum(kv.second));
    return parts.isEmpty() ? QStringLiteral("—") : parts.join(QStringLiteral("，"));
}

static QLabel* sectionTitle(const QString& text) {
    auto* l = new QLabel(text);
    l->setObjectName(QStringLiteral("sectionTitle"));
    return l;
}
static QLabel* fieldLabel(const QString& text) {
    auto* l = new QLabel(text);
    l->setObjectName(QStringLiteral("fieldLabel"));
    return l;
}

// ---------------------------------------------------------------- Stat card
class StatCard : public QFrame {
public:
    StatCard(const QString& title, const QString& accent, const QString& unitHint, QWidget* parent = nullptr)
        : QFrame(parent) {
        setObjectName(QStringLiteral("kpi"));
        auto* lay = new QHBoxLayout(this);
        lay->setContentsMargins(S(16), S(14), S(16), S(14));
        lay->setSpacing(S(12));
        auto* bar = new QFrame;
        bar->setFixedWidth(S(4));
        bar->setStyleSheet(QStringLiteral("background:%1;border-radius:%2px;").arg(accent).arg(S(2)));
        lay->addWidget(bar);
        auto* col = new QVBoxLayout;
        col->setSpacing(S(2));
        auto* t = new QLabel(title);
        m_title = t;
        t->setObjectName(QStringLiteral("kpiTitle"));
        m_value = new QLabel(QStringLiteral("—"));
        m_value->setStyleSheet(QStringLiteral("color:%1;font-size:%2px;font-weight:800;").arg(accent).arg(S(27)));
        auto* u = new QLabel(unitHint);
        m_unit = u;
        u->setObjectName(QStringLiteral("kpiUnit"));
        col->addWidget(t);
        col->addWidget(m_value);
        col->addWidget(u);
        lay->addLayout(col, 1);
        setMinimumHeight(S(106));
    }
    void setValue(const QString& v) { m_value->setText(v); }
    void setTitle(const QString& v) { m_title->setText(v); }
    void setUnitHint(const QString& v) { m_unit->setText(v); }
    QString valueText() const { return m_value->text(); }
private:
    QLabel* m_value;
    QLabel* m_title;
    QLabel* m_unit;
};

// ---------------------------------------------------------------- Recipe book
class RecipeBookDialog : public QDialog {
public:
    RecipeBookDialog(const PackData* pack, const QString& initial, QWidget* parent = nullptr)
        : QDialog(parent), m_pack(pack) {
        setWindowTitle(QStringLiteral("配方书 · 选择目标物品"));
        setModal(true);
        resize(S(900), S(700));
        auto* lay = new QVBoxLayout(this);
        lay->setContentsMargins(S(24), S(22), S(24), S(20));
        lay->setSpacing(S(12));

        auto* title = new QLabel(QStringLiteral("配方书"));
        title->setStyleSheet(QStringLiteral("color:%1;font-size:%2px;font-weight:800;").arg(fbcC(QStringLiteral("#0f172a"), QStringLiteral("#f1f5f9"))).arg(S(23)));
        lay->addWidget(title);
        int loc = pack->localizedCount();
        int total = pack->items.size();
        double pct = total ? 100.0 * loc / total : 0.0;
        auto* sub = new QLabel(QStringLiteral("%1  ·  共 %2 种物品，已汉化 %3 种（%4%）  ·  原材料/暂无配方已单独归类")
                                   .arg(pack->title).arg(total).arg(loc).arg(QString::number(pct, 'f', 1)));
        sub->setObjectName(QStringLiteral("hint"));
        sub->setWordWrap(true);
        lay->addWidget(sub);

        auto* searchRow = new QHBoxLayout;
        searchRow->setSpacing(S(8));
        m_search = new QLineEdit;
        m_search->setPlaceholderText(QStringLiteral("搜索中文名、英文名或物品 id…"));
        m_search->setClearButtonEnabled(true);
        searchRow->addWidget(m_search, 1);

        lay->addLayout(searchRow);

        auto* filterRow = new QHBoxLayout;
        filterRow->setSpacing(S(8));
        auto* group = new QButtonGroup(this);
        group->setExclusive(true);
        const QString labels[7] = {
            QStringLiteral("全部"),
            QStringLiteral("最终产物 %1").arg(pack->countCategory(CatFinal)),
            QStringLiteral("中间产物 %1").arg(pack->countCategory(CatIntermediate)),
            QStringLiteral("自然资源 %1").arg(pack->countCategory(CatNatural)),
            QStringLiteral("建筑与机器 %1").arg(pack->countCategory(CatMachine)),
            QStringLiteral("暂无配方 %1").arg(pack->countCategory(CatNoRecipe)),
            QStringLiteral("特殊获取 %1").arg(pack->countCategory(CatSpecial))
        };
        const int ids[7] = {-1, CatFinal, CatIntermediate, CatNatural, CatMachine, CatNoRecipe, CatSpecial};
        for (int i = 0; i < 7; ++i) {
            auto* b = new QPushButton(labels[i]);
            if (ids[i] != -1 && pack->countCategory(ids[i]) == 0) b->hide();
            b->setObjectName(QStringLiteral("ghostButton"));
            b->setCheckable(true);
            b->setCursor(Qt::PointingHandCursor);
            group->addButton(b, ids[i]);
            filterRow->addWidget(b);
            if (i == 0) b->setChecked(true);
        }
        filterRow->addStretch(1);
        lay->addLayout(filterRow);

        m_tree = new QTreeWidget;
        m_tree->setColumnCount(3);
        m_tree->setHeaderLabels({QStringLiteral("物品"), QStringLiteral("ID"), QStringLiteral("分类")});
        m_tree->setRootIsDecorated(true);
        m_tree->setIndentation(S(22));
        m_tree->setAnimated(true);
        m_tree->setIconSize(QSize(S(36), S(36)));
        m_tree->setSelectionMode(QAbstractItemView::SingleSelection);
        m_tree->setUniformRowHeights(false);
        m_tree->header()->setStretchLastSection(false);
        m_tree->header()->setSectionResizeMode(0, QHeaderView::Stretch);
        m_tree->header()->setSectionResizeMode(1, QHeaderView::Interactive);
        m_tree->header()->setSectionResizeMode(2, QHeaderView::Fixed);
        m_tree->setColumnWidth(1, S(250));
        m_tree->setColumnWidth(2, S(175));
        lay->addWidget(m_tree, 1);

        for (int c = 0; c < 6; ++c) {
            m_parent[c] = new QTreeWidgetItem(m_tree);
            m_parent[c]->setFlags(Qt::ItemIsEnabled);
            QFont f = m_parent[c]->font(0);
            f.setBold(true);
            f.setPointSizeF(f.pointSizeF() * 1.05);
            for (int col = 0; col < 3; ++col) {
                m_parent[c]->setFont(col, f);
                m_parent[c]->setForeground(col, QColor(fbcC(QStringLiteral("#475569"), QStringLiteral("#cbd5e1"))));
            }
        }

        QVector<QTreeWidgetItem*> order[6];
        for (auto it = pack->items.constBegin(); it != pack->items.constEnd(); ++it) {
            const QString& id = it.key();
            int cat = pack->category.value(id, CatNoRecipe);
            auto* child = new QTreeWidgetItem(m_parent[cat]);
            child->setText(0, it.value().primary());
            child->setText(1, id);
            bool isInput = pack->usedAsInput.contains(id);
            child->setText(2, fbcCategoryTitle(cat, isInput));
            const int stageLv = fbcStageLevel(pack->key, id);
            if (stageLv > 0) {
                child->setText(2, QStringLiteral("阶段目标 · 第%1级").arg(stageLv));
                child->setToolTip(0, QStringLiteral("DSP 可合成科研矩阵 · 阶段目标第 %1 级（矩阵等级由低到高：电磁 → 能量 → 结构 → 信息 → 引力 → 宇宙）").arg(stageLv));
            } else if (cat == CatSpecial) {
                child->setToolTip(0, QStringLiteral("当前配方数据中没有产出该物品的合成线路，按特殊获取处理，不计入六种可合成阶段矩阵"));
                child->setForeground(2, QColor(fbcC(QStringLiteral("#be123c"), QStringLiteral("#fb7185"))));
            }
            if (!it.value().hasZh) {
                child->setToolTip(0, QStringLiteral("该数据包缺少中文译名，暂显示原文：%1").arg(it.value().primary()));
                child->setForeground(0, QColor(fbcC(QStringLiteral("#b45309"), QStringLiteral("#fbbf24"))));
                child->setForeground(2, QColor(fbcC(QStringLiteral("#b45309"), QStringLiteral("#fbbf24"))));
                child->setText(2, child->text(2) + QStringLiteral(" · 未汉化"));
            } else if (it.value().zhFromOfficialWiki) {
                child->setToolTip(0, QStringLiteral("中文名来源：Official Factorio Wiki 中文页面「%1」（rev %2）").arg(it.value().zhSourceTitle).arg(it.value().zhSourceRevision));
            }
            child->setData(0, Qt::UserRole, id);
            child->setData(0, Qt::UserRole + 1, cat);
            child->setIcon(0, fbcItemIcon(*pack, id, S(36)));
            child->setSizeHint(0, QSize(0, S(46)));
            order[cat].push_back(child);
        }
        for (int c = 0; c < 6; ++c) {
            std::sort(order[c].begin(), order[c].end(), [&](QTreeWidgetItem* a, QTreeWidgetItem* b) {
                int byName = QString::localeAwareCompare(a->text(0), b->text(0));
                return byName != 0 ? byName < 0 : a->text(1) < b->text(1);
            });
            m_parent[c]->setData(0, Qt::UserRole + 1, c);
            m_parent[c]->setToolTip(0, c == CatNatural ? QStringLiteral("自然资源 / 自然方块：不被任何配方产出，但作为原料被消耗；Mindustry 中按星球自然资源清单强制归类") : (c == CatMachine ? QStringLiteral("建筑与机器：游戏数据 buildings 表中的可放置设施/机器/装饰，不再与消耗品成品混在一起") : (c == CatIntermediate ? QStringLiteral("中间产物：会作为其他配方投入，或已知处于未建模冶炼链中的混合物（如 FOUNDRY 异铁石-伊格尼姆矿石混合物）") : (c == CatFinal ? QStringLiteral("最终产物 / 阶段目标：不被其他配方消耗，或显式列出的游戏阶段目标（如 DSP 七种矩阵）") : QString()))));
            m_children += order[c];
        }

        auto* bottom = new QHBoxLayout;
        bottom->setSpacing(S(10));
        m_selectedInfo = new QLabel(QStringLiteral("双击物品，或选中后点右侧按钮"));
        m_selectedInfo->setObjectName(QStringLiteral("hint"));
        bottom->addWidget(m_selectedInfo, 1);
        auto* cancel = new QPushButton(QStringLiteral("取消"));
        cancel->setObjectName(QStringLiteral("dialogButton"));
        cancel->setCursor(Qt::PointingHandCursor);
        m_ok = new QPushButton(QStringLiteral("选择该物品"));
        m_ok->setObjectName(QStringLiteral("dialogPrimary"));
        m_ok->setCursor(Qt::PointingHandCursor);
        m_ok->setEnabled(false);
        bottom->addWidget(cancel);
        bottom->addWidget(m_ok);
        lay->addLayout(bottom);

        connect(cancel, &QPushButton::clicked, this, &QDialog::reject);
        connect(m_ok, &QPushButton::clicked, this, [this]() { acceptSelection(); });
        connect(m_tree, &QTreeWidget::itemDoubleClicked, this, [this](QTreeWidgetItem* item, int) {
            if (item && !item->data(0, Qt::UserRole).toString().isEmpty()) acceptSelection();
        });
        connect(m_tree, &QTreeWidget::itemSelectionChanged, this, [this]() {
            auto* item = m_tree->currentItem();
            QString id = item ? item->data(0, Qt::UserRole).toString() : QString();
            m_ok->setEnabled(!id.isEmpty());
            if (!id.isEmpty()) {
                const ItemInfo& inf = m_pack->info(id);
                m_selectedInfo->setText(QStringLiteral("已选：%1  ·  %2").arg(inf.primary(), id));
            }
        });
        connect(m_search, &QLineEdit::textChanged, this, [this](const QString&) { applyFilter(); });
        connect(group, &QButtonGroup::idClicked, this, [this](int id) { m_group = id; applyFilter(); });

        applyFilter();
        if (!initial.isEmpty()) {
            for (auto* child : m_children) {
                if (child->data(0, Qt::UserRole).toString() == initial) {
                    if (child->isHidden()) { m_group = -1; m_search->clear(); applyFilter(); }
                    m_tree->setCurrentItem(child);
                    child->setSelected(true);
                    m_tree->scrollToItem(child, QAbstractItemView::PositionAtCenter);
                    break;
                }
            }
        }
    }
    QString selectedId() const { return m_selected; }

private:
    void acceptSelection() {
        auto* item = m_tree->currentItem();
        if (!item) return;
        QString id = item->data(0, Qt::UserRole).toString();
        if (id.isEmpty()) return;
        m_selected = id;
        accept();
    }
    void applyFilter() {
        QString needle = m_search->text().trimmed();
        int visible[6] = {0, 0, 0, 0, 0, 0};
        for (auto* child : m_children) {
            int cat = child->data(0, Qt::UserRole + 1).toInt();
            const ItemInfo& ii = m_pack->info(child->data(0, Qt::UserRole).toString());
            bool match = needle.isEmpty() || child->text(0).contains(needle, Qt::CaseInsensitive) || child->text(1).contains(needle, Qt::CaseInsensitive) || ii.en.contains(needle, Qt::CaseInsensitive) || ii.zh.contains(needle, Qt::CaseInsensitive);
            bool show = match && (m_group == -1 || m_group == cat);
            child->setHidden(!show);
            if (show) ++visible[cat];
        }
        const QString naturalTitle = m_pack->key == QStringLiteral("mindustry") ? QStringLiteral("自然资源（自然方块）") : (m_pack->key == QStringLiteral("endfield") ? QStringLiteral("自然资源（野生 / 种植 / 抽取）") : QStringLiteral("自然资源"));
        const QString titles[6] = {QStringLiteral("最终产物 / 阶段目标"), QStringLiteral("中间产物"), naturalTitle, QStringLiteral("建筑与机器"), QStringLiteral("暂无配方"), QStringLiteral("特殊获取（不可合成）")};
        for (int c = 0; c < 6; ++c) {
            m_parent[c]->setHidden(visible[c] == 0);
            m_parent[c]->setText(0, QStringLiteral("%1（%2）").arg(titles[c]).arg(visible[c]));
            if (!needle.isEmpty() || m_group != -1) m_parent[c]->setExpanded(true);
            else m_parent[c]->setExpanded(c == CatFinal || c == CatIntermediate);
        }
    }
    const PackData* m_pack;
    QLineEdit* m_search = nullptr;
    QTreeWidget* m_tree = nullptr;
    QTreeWidgetItem* m_parent[6] = {nullptr, nullptr, nullptr, nullptr, nullptr, nullptr};
    QVector<QTreeWidgetItem*> m_children;
    QLabel* m_selectedInfo = nullptr;
    QPushButton* m_ok = nullptr;
    QString m_selected;
    int m_group = -1;
};

// ---------------------------------------------------------------- Settings
class SettingsDialog : public QDialog {
public:
    SettingsDialog(double initialScale, bool initialDark, QWidget* parent = nullptr) : QDialog(parent), m_dark(initialDark) {
        setWindowTitle(QStringLiteral("设置"));
        setModal(true);
        setFixedWidth(S(560));
        auto* lay = new QVBoxLayout(this);
        lay->setContentsMargins(S(26), S(24), S(26), S(22));
        lay->setSpacing(S(12));
        auto* title = new QLabel(QStringLiteral("设置"));
        title->setStyleSheet(QStringLiteral("color:%1;font-size:%2px;font-weight:800;").arg(fbcC(QStringLiteral("#0f172a"), QStringLiteral("#f1f5f9"))).arg(S(24)));
        lay->addWidget(title);
        // ---- unified settings: appearance section ----
        auto* appearanceCard = new QFrame;
        appearanceCard->setObjectName(QStringLiteral("card"));
        auto* ac = new QVBoxLayout(appearanceCard);
        ac->setContentsMargins(S(18), S(14), S(18), S(16));
        ac->setSpacing(S(8));
        ac->addWidget(sectionTitle(QStringLiteral("外观主题")));
        auto* themeDesc = new QLabel(QStringLiteral("浅色适合白天；夜间模式会同步调整界面、表格、图标底色与标题栏，应用后立即生效并记住。"));
        themeDesc->setObjectName(QStringLiteral("hint"));
        themeDesc->setWordWrap(true);
        ac->addWidget(themeDesc);
        auto* themeRow = new QHBoxLayout;
        themeRow->setSpacing(S(8));
        m_themeLight = new QPushButton(QStringLiteral("浅色模式"));
        m_themeDark = new QPushButton(QStringLiteral("夜间模式"));
        for (auto* b : {m_themeLight, m_themeDark}) { b->setObjectName(QStringLiteral("ghostButton")); b->setCheckable(true); b->setCursor(Qt::PointingHandCursor); }
        m_themeLight->setChecked(!initialDark);
        m_themeDark->setChecked(initialDark);
        themeRow->addWidget(m_themeLight);
        themeRow->addWidget(m_themeDark);
        themeRow->addStretch(1);
        ac->addLayout(themeRow);
        lay->addWidget(appearanceCard);

        // ---- unified settings: scale section ----
        auto* scaleCard = new QFrame;
        scaleCard->setObjectName(QStringLiteral("card"));
        auto* sc = new QVBoxLayout(scaleCard);
        sc->setContentsMargins(S(18), S(14), S(18), S(16));
        sc->setSpacing(S(8));
        sc->addWidget(sectionTitle(QStringLiteral("界面缩放")));
        auto* desc = new QLabel(QStringLiteral("统一调整字体、图标、间距与控件尺寸；只在设置中手动调整，不启用 Ctrl+滚轮缩放。"));
        desc->setObjectName(QStringLiteral("hint"));
        desc->setWordWrap(true);
        sc->addWidget(desc);

        auto* valRow = new QHBoxLayout;

        auto* lbl = fieldLabel(QStringLiteral("缩放比例"));
        m_valueLabel = new QLabel(QStringLiteral("%1%").arg(qRound(initialScale * 100)));
        m_valueLabel->setStyleSheet(QStringLiteral("color:%1;font-size:%2px;font-weight:800;").arg(fbcC(QStringLiteral("#4338ca"), QStringLiteral("#a5b4fc"))).arg(S(18)));
        valRow->addWidget(lbl);
        valRow->addStretch(1);
        valRow->addWidget(m_valueLabel);
        lay->addLayout(valRow);

        m_slider = new QSlider(Qt::Horizontal);
        m_slider->setRange(80, 160);
        m_slider->setSingleStep(5);
        m_slider->setPageStep(10);
        m_slider->setValue(qRound(initialScale * 100));
        m_slider->setTickInterval(10);
        m_slider->setTickPosition(QSlider::TicksBelow);
        lay->addWidget(m_slider);

        auto* scaleRow = new QHBoxLayout;
        scaleRow->setSpacing(S(8));
        const int presets[] = {80, 90, 100, 110, 125, 150};
        for (int p : presets) {
            auto* b = new QPushButton(QStringLiteral("%1%").arg(p));
            b->setObjectName(QStringLiteral("presetButton"));
            b->setCursor(Qt::PointingHandCursor);
            connect(b, &QPushButton::clicked, this, [this, p]() { m_slider->setValue(p); });
            scaleRow->addWidget(b);
        }
        scaleRow->addStretch(1);
        lay->addLayout(scaleRow);

        m_previewBox = new QFrame;
        m_previewBox->setObjectName(QStringLiteral("previewBox"));
        auto* pv = new QVBoxLayout(m_previewBox);
        pv->setContentsMargins(S(16), S(14), S(16), S(14));
        m_preview = new QLabel(QStringLiteral("配平结果预览 · 新增 6 座建筑 · 建材 70\n齿轮 ×10  →  装配机 ×2、熔炉 ×2、矿机 ×2"));
        m_preview->setWordWrap(true);
        pv->addWidget(m_preview);
        sc->addWidget(m_previewBox);
        lay->addWidget(scaleCard);

        auto* note = new QLabel(QStringLiteral("所有偏好保存在本机 QSettings（FactoryBalancingCalculator），下次启动自动恢复。以后新增的语言、默认游戏包等选项也统一放在此设置窗口。"));
        note->setObjectName(QStringLiteral("hint"));
        note->setWordWrap(true);
        lay->addWidget(note);

        auto* btnRow = new QHBoxLayout;
        auto* reset = new QPushButton(QStringLiteral("恢复默认"));
        reset->setObjectName(QStringLiteral("dialogButton"));
        reset->setCursor(Qt::PointingHandCursor);
        auto* cancel = new QPushButton(QStringLiteral("取消"));
        cancel->setObjectName(QStringLiteral("dialogButton"));
        cancel->setCursor(Qt::PointingHandCursor);
        auto* ok = new QPushButton(QStringLiteral("应用"));
        ok->setObjectName(QStringLiteral("dialogPrimary"));
        ok->setCursor(Qt::PointingHandCursor);
        btnRow->addWidget(reset);
        btnRow->addStretch(1);
        btnRow->addWidget(cancel);
        btnRow->addWidget(ok);
        lay->addLayout(btnRow);

        m_themeGroup = new QButtonGroup(this);
        m_themeGroup->setExclusive(true);
        m_themeGroup->addButton(m_themeLight, 0);
        m_themeGroup->addButton(m_themeDark, 1);
        connect(m_themeGroup, &QButtonGroup::idClicked, this, [this](int id) { m_dark = (id == 1); updatePreview(m_slider->value()); });
        connect(m_slider, &QSlider::valueChanged, this, [this](int v) { updatePreview(v); });
        connect(reset, &QPushButton::clicked, this, [this]() { m_slider->setValue(100); m_themeLight->setChecked(true); m_dark = false; updatePreview(m_slider->value()); });
        connect(cancel, &QPushButton::clicked, this, &QDialog::reject);
        connect(ok, &QPushButton::clicked, this, &QDialog::accept);
        updatePreview(m_slider->value());
    }
    double scale() const { return m_slider->value() / 100.0; }
    bool darkTheme() const { return m_dark; }

private:
    void updatePreview(int percent) {
        m_valueLabel->setText(QStringLiteral("%1%").arg(percent));
        int base = qRound(16.0 * percent / 100.0); // preview uses the chosen ratio, not current global gScale
        if (m_dark) {
            m_previewBox->setStyleSheet(QStringLiteral("QFrame#previewBox{background:#0f172a;border:1px dashed #475569;border-radius:%1px;}").arg(S(12)));
            m_preview->setStyleSheet(QStringLiteral("color:#f1f5f9;font-size:%1px;font-weight:600;line-height:140%;").arg(base));
        } else {
            m_previewBox->setStyleSheet(QStringLiteral("QFrame#previewBox{background:#f8fafc;border:1px dashed #cbd5e1;border-radius:%1px;}").arg(S(12)));
            m_preview->setStyleSheet(QStringLiteral("color:#0f172a;font-size:%1px;font-weight:600;line-height:140%;").arg(base));
        }
    }
    QSlider* m_slider = nullptr;
    QLabel* m_valueLabel = nullptr;
    QLabel* m_preview = nullptr;
    QFrame* m_previewBox = nullptr;
    QPushButton* m_themeLight = nullptr;
    QPushButton* m_themeDark = nullptr;
    QButtonGroup* m_themeGroup = nullptr;
    bool m_dark = false;
};

// ---------------------------------------------------------------- Pack page
class PackPage : public QWidget {
public:
    PackPage(const QString& root, const PackData* pack, QWidget* parent = nullptr,
             const QString& savedTarget = QString(), double savedQty = 0.0, bool savedExpand = false, const QStringList& savedDevices = QStringList())
        : QWidget(parent), m_root(root), m_pack(pack) {
        m_acq = fbcLoadAcquisition(root, pack->key);
        m_acqCard = new QFrame;
        m_acqCard->setObjectName(QStringLiteral("acqCard"));
        auto* acl = new QVBoxLayout(m_acqCard);
        acl->setContentsMargins(S(16), S(10), S(16), S(10));
        acl->setSpacing(S(4));
        auto* acqHead = new QHBoxLayout;
        acqHead->setSpacing(S(8));
        m_acqTitle = new QLabel;
        m_acqTitle->setObjectName(QStringLiteral("acqTitle"));
        m_acqToggle = new QPushButton(QStringLiteral("展开详情 ▾"));
        m_acqToggle->setObjectName(QStringLiteral("linkButton"));
        m_acqToggle->setCursor(Qt::PointingHandCursor);
        connect(m_acqToggle, &QPushButton::clicked, this, [this]() { m_acqExpanded = !m_acqExpanded; refreshAcqText(); });
        acqHead->addWidget(m_acqTitle);
        acqHead->addStretch(1);
        acqHead->addWidget(m_acqToggle);
        acl->addLayout(acqHead);
        m_acqBody = new QLabel;
        m_acqBody->setObjectName(QStringLiteral("acqBody"));
        m_acqBody->setWordWrap(true);
        m_acqBody->setTextFormat(Qt::PlainText);
        m_acqBody->setTextInteractionFlags(Qt::TextSelectableByMouse);
        m_acqSource = new QLabel;
        m_acqSource->setObjectName(QStringLiteral("acqSource"));
        m_acqSource->setWordWrap(true);
        m_acqSource->setTextFormat(Qt::PlainText);
        m_acqSource->setTextInteractionFlags(Qt::TextSelectableByMouse);
        acl->addWidget(m_acqBody);
        acl->addWidget(m_acqSource);
        m_acqCard->hide();
        auto* rootLay = new QHBoxLayout(this);
        rootLay->setContentsMargins(0, S(4), 0, 0);
        rootLay->setSpacing(S(18));

        // ---------- left configuration card
        auto* left = new QFrame;
        left->setObjectName(QStringLiteral("card"));
        left->setFixedWidth(S(360));
        auto* ll = new QVBoxLayout(left);
        ll->setContentsMargins(S(22), S(20), S(22), S(22));
        ll->setSpacing(S(10));
        auto* packMeta = new QLabel(QStringLiteral("%1  ·  %2 条产线  ·  %3 种物品").arg(pack->title).arg(pack->units.size()).arg(pack->items.size()));
        packMeta->setObjectName(QStringLiteral("packMeta"));
        packMeta->setWordWrap(true);
        ll->addWidget(packMeta);
        ll->addWidget(sectionTitle(QStringLiteral("规划新的产能")));
        ll->addSpacing(S(4));
        ll->addWidget(fieldLabel(QStringLiteral("目标物品")));
        m_targetButton = new QPushButton;
        m_targetButton->setObjectName(QStringLiteral("targetButton"));
        m_targetButton->setCursor(Qt::PointingHandCursor);
        m_targetButton->setIconSize(QSize(S(38), S(38)));
        m_targetButton->setMinimumHeight(S(62));
        ll->addWidget(m_targetButton);
        m_targetMeta = new QLabel;
        m_targetMeta->setObjectName(QStringLiteral("hint"));
        m_targetMeta->setWordWrap(true);
        ll->addWidget(m_targetMeta);

        ll->addSpacing(S(4));
        ll->addWidget(fieldLabel(QStringLiteral("目标增量（每周期净增）")));
        auto* qtyRow = new QHBoxLayout;
        m_qty = new QDoubleSpinBox;
        m_qty->setObjectName(QStringLiteral("qtySpin"));
        m_qty->setRange(0.01, 1e12);
        m_qty->setDecimals(2);
        m_qty->setValue(10.0);
        m_qty->setButtonSymbols(QAbstractSpinBox::NoButtons);
        m_qty->setKeyboardTracking(false);
        qtyRow->addWidget(m_qty, 1);
        auto* qtySide = new QLabel(QStringLiteral("件 / 周期"));
        qtySide->setObjectName(QStringLiteral("hint"));
        qtyRow->addWidget(qtySide);
        ll->addLayout(qtyRow);

        auto* presetRow = new QHBoxLayout;
        presetRow->setSpacing(S(6));
        auto* presetLabel = new QLabel(QStringLiteral("快捷："));
        presetLabel->setObjectName(QStringLiteral("hint"));
        presetRow->addWidget(presetLabel);
        const double presets[] = {10, 60, 100, 1000};
        for (double p : presets) {
            auto* b = new QPushButton(fbcFmtNum(p));
            b->setObjectName(QStringLiteral("presetButton"));
            b->setCursor(Qt::PointingHandCursor);
            connect(b, &QPushButton::clicked, this, [this, p]() { m_qty->setValue(p); runPlan(); });
            presetRow->addWidget(b);
        }
        presetRow->addStretch(1);
        ll->addLayout(presetRow);

        ll->addSpacing(S(6));
        m_expand = new QCheckBox(QStringLiteral("建材也纳入扩建链（最多展开 3 层）"));
        ll->addWidget(m_expand);
        connect(m_expand, &QCheckBox::toggled, this, [this](bool) { runPlan(); });
        // Optional device-family tier selectors (currently DSP): override only the resources that the selected family can produce.
        m_families = fbcLoadDeviceFamilies(root, pack->key);
        if (!m_families.isEmpty()) {
            ll->addSpacing(S(2));
            auto* prefTitle = fieldLabel(QStringLiteral("制造设备等级偏好（未选的族自动择优）"));
            prefTitle->setWordWrap(true);
            ll->addWidget(prefTitle);
            for (const DeviceFamily& fam : m_families) {
                auto* row = new QHBoxLayout;
                row->setSpacing(S(8));
                auto* lab = new QLabel(fam.label);
                lab->setObjectName(QStringLiteral("hint"));
                lab->setMinimumWidth(S(56));
                auto* combo = new QComboBox;
                combo->setCursor(Qt::PointingHandCursor);
                combo->setToolTip(QStringLiteral("选择该设备族后，可由此族生产的物料会优先用该档设备；其他设备族保持自动，结果表会显示实际使用的产线。"));
                combo->addItem(QStringLiteral("自动（核心择优）"), QString());
                for (const DeviceOption& o : fam.options) combo->addItem(o.label, o.building);
                connect(combo, QOverload<int>::of(&QComboBox::currentIndexChanged), this, [this](int) { runPlan(); });
                m_familyCombos.push_back(combo);
                row->addWidget(lab);
                row->addWidget(combo, 1);
                ll->addLayout(row);
            }
        }
        ll->addSpacing(S(4));
        auto* divider = new QFrame;
        divider->setObjectName(QStringLiteral("divider"));
        ll->addWidget(divider);
        auto* note = new QLabel(QStringLiteral("计算口径：副产物不计入供给；结果由 C++ 核心实时计算，完全离线，不读取游戏进程或存档。"));
        note->setObjectName(QStringLiteral("hint"));
        note->setWordWrap(true);
        ll->addWidget(note);
        ll->addStretch(1);

        m_planButton = new QPushButton(QStringLiteral("生成配平方案  →"));
        m_planButton->setObjectName(QStringLiteral("primaryButton"));
        m_planButton->setCursor(Qt::PointingHandCursor);
        m_planButton->setMinimumHeight(S(50));
        ll->addWidget(m_planButton);
        auto* shortcutHint = new QLabel(QStringLiteral("提示：更改数量后按 Enter 或点击按钮重新生成"));
        shortcutHint->setObjectName(QStringLiteral("hint"));
        shortcutHint->setAlignment(Qt::AlignCenter);
        ll->addWidget(shortcutHint);
        connect(m_planButton, &QPushButton::clicked, this, [this]() { runPlan(); });
        connect(m_qty, QOverload<double>::of(&QDoubleSpinBox::valueChanged), this, [this](double) { m_autoPlanTimer->start(220); });
        m_autoPlanTimer = new QTimer(this);
        m_autoPlanTimer->setSingleShot(true);
        connect(m_autoPlanTimer, &QTimer::timeout, this, [this]() { runPlan(); });
        m_targetButton->setDefault(false);
        m_planButton->setDefault(true);

        // ---------- right results
        auto* right = new QVBoxLayout;
        right->setSpacing(S(14));
        auto* headRow = new QHBoxLayout;
        m_resultTitle = new QLabel(QStringLiteral("配平结果"));
        m_resultTitle->setObjectName(QStringLiteral("resultTitle"));
        headRow->addWidget(m_resultTitle);
        headRow->addStretch(1);
        auto* copySummaryBtn = new QPushButton(QStringLiteral("复制方案摘要"));
        copySummaryBtn->setObjectName(QStringLiteral("ghostButton"));
        copySummaryBtn->setCursor(Qt::PointingHandCursor);
        copySummaryBtn->setToolTip(QStringLiteral("复制目标、建筑清单、电力/耗电、建材与副产物为纯文本（Ctrl+Shift+C），方便发到聊天或记笔记"));
        connect(copySummaryBtn, &QPushButton::clicked, this, [this, copySummaryBtn]() {
            QApplication::clipboard()->setText(summaryText());
            copySummaryBtn->setText(QStringLiteral("已复制 ✓"));
            QTimer::singleShot(1600, copySummaryBtn, [copySummaryBtn]() { copySummaryBtn->setText(QStringLiteral("复制方案摘要")); });
        });
        headRow->addWidget(copySummaryBtn);
        auto* resetDefaultsBtn = new QPushButton(QStringLiteral("恢复本页默认"));
        resetDefaultsBtn->setObjectName(QStringLiteral("ghostButton"));
        resetDefaultsBtn->setCursor(Qt::PointingHandCursor);
        resetDefaultsBtn->setToolTip(QStringLiteral("恢复本页默认目标、数量 10、关闭建材展开，并把本游戏设备档位全部恢复自动（Ctrl+Shift+R）"));
        connect(resetDefaultsBtn, &QPushButton::clicked, this, [this]() { resetPageDefaults(); });
        auto* copySc = new QShortcut(QKeySequence(QStringLiteral("Ctrl+Shift+C")), this);
        copySc->setObjectName(QStringLiteral("shortcutCopySummary"));
        copySc->setContext(Qt::WidgetWithChildrenShortcut);
        connect(copySc, &QShortcut::activated, this, [this]() { QApplication::clipboard()->setText(summaryText()); });
        auto* resetSc = new QShortcut(QKeySequence(QStringLiteral("Ctrl+Shift+R")), this);
        resetSc->setObjectName(QStringLiteral("shortcutResetDefaults"));
        resetSc->setContext(Qt::WidgetWithChildrenShortcut);
        connect(resetSc, &QShortcut::activated, this, [this]() { resetPageDefaults(); });
        headRow->addWidget(resetDefaultsBtn);

        auto* engineTag = new QLabel(QStringLiteral("离线计算  ·  即时刷新"));
        engineTag->setObjectName(QStringLiteral("hint"));
        headRow->addWidget(engineTag);
        right->addLayout(headRow);

        m_warning = new QLabel;
        m_warning->setObjectName(QStringLiteral("statusWarn"));
        m_warning->setWordWrap(true);
        m_warning->hide();
        right->addWidget(m_warning);
        right->addWidget(m_acqCard);

        auto* kpiRow = new QHBoxLayout;
        kpiRow->setSpacing(S(12));
        m_cardBuildings = new StatCard(QStringLiteral("新增建筑"), fbcC(QStringLiteral("#4f46e5"), QStringLiteral("#818cf8")), QStringLiteral("座（含建材自产线）"), this);
        m_cardPower = new StatCard(QStringLiteral("净新增电力"), fbcC(QStringLiteral("#0f766e"), QStringLiteral("#2dd4bf")), QStringLiteral("正值发电 / 负值耗电"), this);
        m_cardMaterials = new StatCard(QStringLiteral("建材需求"), fbcC(QStringLiteral("#d97706"), QStringLiteral("#fbbf24")), QStringLiteral("件（已扣库存）"), this);
        m_cardByproducts = new StatCard(QStringLiteral("副产物"), fbcC(QStringLiteral("#0891b2"), QStringLiteral("#22d3ee")), QStringLiteral("仅提示，不计入供给"), this);
        if (pack->key == QStringLiteral("endfield")) {
            // Endfield pack currently models facility consumption only (pure generators are not in the item-recipe conversion yet).
            m_cardPower->setTitle(QStringLiteral("预计设备耗电"));
            m_cardPower->setUnitHint(QStringLiteral("正值耗电 · 暂未计发电"));
        }
        if (!pack->hasPowerModel) {
            m_cardPower->setTitle(QStringLiteral("电力"));
            m_cardPower->setUnitHint(QStringLiteral("该数据包暂未建模电力"));
            m_cardPower->setValue(QStringLiteral("—"));
        }
        if (!pack->hasConstructionModel) {
            m_cardMaterials->setTitle(QStringLiteral("建材造价"));
            m_cardMaterials->setUnitHint(QStringLiteral("暂未收录建筑造价数据"));
            m_cardMaterials->setValue(QStringLiteral("—"));
        }
        kpiRow->addWidget(m_cardBuildings, 1);
        kpiRow->addWidget(m_cardPower, 1);
        kpiRow->addWidget(m_cardMaterials, 1);
        kpiRow->addWidget(m_cardByproducts, 1);
        right->addLayout(kpiRow);

        auto* split = new QSplitter(Qt::Horizontal);
        split->setChildrenCollapsible(false);
        split->setHandleWidth(S(10));

        auto* buildCard = new QFrame;
        buildCard->setObjectName(QStringLiteral("card"));
        auto* bl = new QVBoxLayout(buildCard);
        bl->setContentsMargins(S(20), S(18), S(20), S(18));
        bl->setSpacing(S(8));
        auto* bTitleRow = new QHBoxLayout;
        bTitleRow->addWidget(sectionTitle(QStringLiteral("需要新建的建筑")));
        bTitleRow->addStretch(1);
        m_buildCountHint = new QLabel;
        m_buildCountHint->setObjectName(QStringLiteral("hint"));
        bTitleRow->addWidget(m_buildCountHint);
        bl->addLayout(bTitleRow);
        m_buildTable = new QTableWidget(0, 4);
        m_buildTable->setHorizontalHeaderLabels({QStringLiteral("建筑 / 产线"), QStringLiteral("每座产出"), QStringLiteral("每座投入"), QStringLiteral("新增")});
        configureTable(m_buildTable);
        m_buildTable->horizontalHeader()->setSectionResizeMode(0, QHeaderView::Stretch);
        m_buildTable->horizontalHeader()->setSectionResizeMode(1, QHeaderView::Stretch);
        m_buildTable->horizontalHeader()->setSectionResizeMode(2, QHeaderView::Stretch);
        m_buildTable->horizontalHeader()->setSectionResizeMode(3, QHeaderView::Fixed);
        m_buildTable->setColumnWidth(3, S(76));
        bl->addWidget(m_buildTable, 1);
        m_buildEmpty = new QLabel(QStringLiteral("没有需要新建的产线\n该目标可能没有产出配方，或已有建筑已经足够。"));
        m_buildEmpty->setObjectName(QStringLiteral("hint"));
        m_buildEmpty->setAlignment(Qt::AlignCenter);
        m_buildEmpty->setWordWrap(true);
        m_buildEmpty->hide();
        bl->addWidget(m_buildEmpty, 1);

        auto* rightColWidget = new QWidget;
        auto* rcl = new QVBoxLayout(rightColWidget);
        rcl->setContentsMargins(0, 0, 0, 0);
        rcl->setSpacing(S(12));
        auto* matCard = new QFrame;
        matCard->setObjectName(QStringLiteral("card"));
        auto* ml = new QVBoxLayout(matCard);
        ml->setContentsMargins(S(20), S(18), S(20), S(18));
        ml->setSpacing(S(8));
        auto* mTitleRow = new QHBoxLayout;
        mTitleRow->addWidget(sectionTitle(QStringLiteral("建材需求")));
        mTitleRow->addStretch(1);
        m_materialHint = new QLabel;
        m_materialHint->setObjectName(QStringLiteral("hint"));
        mTitleRow->addWidget(m_materialHint);
        ml->addLayout(mTitleRow);
        m_materialTable = new QTableWidget(0, 2);
        m_materialTable->setHorizontalHeaderLabels({QStringLiteral("建材"), QStringLiteral("需求量")});
        configureTable(m_materialTable);
        m_materialTable->horizontalHeader()->setSectionResizeMode(0, QHeaderView::Stretch);
        m_materialTable->horizontalHeader()->setSectionResizeMode(1, QHeaderView::Fixed);
        m_materialTable->setColumnWidth(1, S(96));
        ml->addWidget(m_materialTable, 1);
        m_materialEmpty = new QLabel(QStringLiteral("无需额外建材\n库存或已有建筑已经覆盖了本次扩建。"));
        m_materialEmpty->setObjectName(QStringLiteral("hint"));
        m_materialEmpty->setAlignment(Qt::AlignCenter);
        m_materialEmpty->setWordWrap(true);
        m_materialEmpty->hide();
        ml->addWidget(m_materialEmpty, 1);
        rcl->addWidget(matCard, 1);
        m_byproductLabel = new QLabel;
        m_byproductLabel->setObjectName(QStringLiteral("statusOk"));
        m_byproductLabel->setWordWrap(true);
        m_byproductLabel->hide();
        rcl->addWidget(m_byproductLabel);
        split->addWidget(buildCard);
        split->addWidget(rightColWidget);
        split->setStretchFactor(0, 3);
        split->setStretchFactor(1, 2);
        split->setSizes({S(580), S(390)});
        m_viewTabs = new QTabWidget;
        m_viewTabs->setDocumentMode(true);
        m_viewTabs->setFocusPolicy(Qt::NoFocus);
        m_sankey = new SankeyWidget(pack);
        m_sankey->setUiScale(gScale);
        auto* flowPage = new QWidget;
        auto* flowLay = new QVBoxLayout(flowPage);
        flowLay->setContentsMargins(S(16), S(10), S(16), S(8));
        flowLay->setSpacing(S(4));
        auto* flowHint = new QLabel(QStringLiteral("流向图（桑基原型）· 颜色：原料/自然 青绿、中间产物 靛蓝、最终产物 琥珀、建筑 蓝色；连线带宽 = 每周期额定流量；悬停节点可看汇总，大方案可滚动"));
        flowHint->setObjectName(QStringLiteral("hint"));
        flowHint->setWordWrap(true);
        flowLay->addWidget(flowHint);
        auto* flowScroll = new QScrollArea;
        flowScroll->setWidgetResizable(true);
        flowScroll->setFrameShape(QFrame::NoFrame);
        flowScroll->setStyleSheet(QStringLiteral("QScrollArea{background:transparent;} QScrollArea > QWidget > QWidget{background:transparent;}"));
        flowScroll->setWidget(m_sankey);
        flowLay->addWidget(flowScroll, 1);
        m_viewTabs->addTab(split, QStringLiteral("明细视图"));
        m_viewTabs->addTab(flowPage, QStringLiteral("流向图（桑基）"));
        right->addWidget(m_viewTabs, 1);

        rootLay->addWidget(left);
        rootLay->addLayout(right, 1);

        // Restore saved target/quantity/options/device preferences before the first (and only) plan at construction.
        for (int i = 0; i < m_familyCombos.size(); ++i) {
            const QString want = i < savedDevices.size() ? savedDevices[i] : QString();
            const int idx = m_familyCombos[i]->findData(want);
            QSignalBlocker blocker(m_familyCombos[i]);
            m_familyCombos[i]->setCurrentIndex(idx >= 0 ? idx : 0);
        }
        { QSignalBlocker blocker(m_expand); m_expand->setChecked(savedExpand); }
        if (savedQty > 0.0) { QSignalBlocker blocker(m_qty); m_qty->setValue(savedQty); }
        QString init = (!savedTarget.isEmpty() && pack->items.contains(savedTarget)) ? savedTarget : fbcDefaultTarget(*pack);
        if (!init.isEmpty()) setTarget(init, false);
        connect(m_targetButton, &QPushButton::clicked, this, [this]() { openBook(); });
        runPlan();
    }

    struct PageState {
        QString target;
        double qty = 10.0;
        bool expandMaterials = false;
        QStringList deviceBuildings;
    };
    void captureState(PageState& st) const {
        st.target = m_targetId; st.qty = m_qty->value(); st.expandMaterials = m_expand->isChecked(); st.deviceBuildings.clear();
        for (QComboBox* c : m_familyCombos) st.deviceBuildings << c->currentData().toString();
    }
    void restoreState(const PageState& st) {
        m_expand->setChecked(st.expandMaterials);
        for (int i = 0; i < m_familyCombos.size(); ++i) {
            const QString want = i < st.deviceBuildings.size() ? st.deviceBuildings[i] : QString();
            const int idx = m_familyCombos[i]->findData(want);
            m_familyCombos[i]->setCurrentIndex(idx >= 0 ? idx : 0);
        }
        if (st.qty > 0.0) m_qty->setValue(st.qty);
        if (!st.target.isEmpty() && m_pack->items.contains(st.target)) setTarget(st.target, false);
        runPlan();
    }
    QString targetId() const { return m_targetId; }
    double quantity() const { return m_qty->value(); }
    bool expandMaterials() const { return m_expand->isChecked(); }
    QString deviceBuilding(const QString& familyKey) const {
        for (int i = 0; i < m_familyCombos.size() && i < m_families.size(); ++i) if (m_families[i].key == familyKey) return m_familyCombos[i]->currentData().toString();
        return QString();
    }
    bool setDevicePreference(const QString& familyKey, const QString& building) {
        for (int i = 0; i < m_familyCombos.size() && i < m_families.size(); ++i) if (m_families[i].key == familyKey) {
            const int idx = m_familyCombos[i]->findData(building);
            if (idx < 0) return false;
            m_familyCombos[i]->setCurrentIndex(idx);
            return true;
        }
        return false;
    }
    const PackData* pack() const { return m_pack; }
    const fbc::PlanResult& lastResult() const { return m_last; }
    void showFlow() { if (m_viewTabs) m_viewTabs->setCurrentIndex(1); }
    SankeyWidget* sankey() const { return m_sankey; }
    void selectTargetForTest(const QString& id) { setTarget(id, false); runPlan(); }

    bool selftest(QString& report) {
        report += QStringLiteral("PACK %1 items=%2 units=%3 final=%4 intermediate=%5 natural=%6 machine=%7 norecipe=%8 localized=%9\n")
                      .arg(m_pack->variant).arg(m_pack->items.size()).arg(m_pack->recipes.size())
                      .arg(m_pack->countCategory(CatFinal)).arg(m_pack->countCategory(CatIntermediate)).arg(m_pack->countCategory(CatNatural)).arg(m_pack->countCategory(CatMachine)).arg(m_pack->countCategory(CatNoRecipe))
                      .arg(m_pack->localizedCount());
        if (m_pack->key == QStringLiteral("factorio")) {
            selectTargetForTest(QStringLiteral("iron-plate"));
            m_qty->setValue(10);
            runPlan();
            const bool acqShown = !m_acqCard->isHidden();
            report += QStringLiteral("FACTORIO iron-plate x10: buildings=%1 acquisitionCard=%2 warningHidden=%3\n").arg(m_last.total_buildings()).arg(acqShown ? QStringLiteral("shown") : QStringLiteral("HIDDEN")).arg(m_warning->isHidden() ? QStringLiteral("yes") : QStringLiteral("no"));
            if (!acqShown || !m_warning->isHidden()) return false;
            const bool zhOk = m_pack->localizedCount() == 66 && m_pack->info(QStringLiteral("iron-ore")).zh == QStringLiteral("铁矿") && m_pack->info(QStringLiteral("advanced-circuit")).zh == QStringLiteral("集成电路") && m_pack->info(QStringLiteral("iron-ore")).zhFromOfficialWiki && !m_pack->info(QStringLiteral("steam-engine")).hasZh;
            report += QStringLiteral("FACTORIO wiki-zh localized=%1/%2 iron-ore=%3 rev=%4 untranslated-fallback(steam-engine)=%5\n").arg(m_pack->localizedCount()).arg(m_pack->items.size()).arg(m_pack->info(QStringLiteral("iron-ore")).zh).arg(m_pack->info(QStringLiteral("iron-ore")).zhSourceRevision).arg(!m_pack->info(QStringLiteral("steam-engine")).hasZh ? QStringLiteral("en") : QStringLiteral("unexpected-zh"));
            if (!zhOk) return false;
            selectTargetForTest(QStringLiteral("iron-ore"));
            runPlan();
            report += QStringLiteral("FACTORIO target iron-ore: acquisitionCard=%1 warningHidden=%2\n").arg(!m_acqCard->isHidden() ? QStringLiteral("shown") : QStringLiteral("HIDDEN"), m_warning->isHidden() ? QStringLiteral("yes") : QStringLiteral("no"));
            if (m_acqCard->isHidden()) return false;
            const bool compactOk = !m_acqExpanded && !m_acqBody->text().contains(QStringLiteral("获取方式：")) && m_acqSource->text().contains(QStringLiteral("展开详情"));
            m_acqExpanded = true; refreshAcqText();
            const bool expandedOk = m_acqBody->text().contains(QStringLiteral("获取方式：")) && m_acqBody->text().contains(QStringLiteral("说明：")) && m_acqSource->text().contains(QStringLiteral("CC BY-NC-SA 3.0")) && m_acqSource->text().contains(QStringLiteral("rev 219487"));
            m_acqExpanded = false; refreshAcqText();
            report += QStringLiteral("FACTORIO acquisition compact=%1 expanded=%2\n").arg(compactOk ? QStringLiteral("ok") : QStringLiteral("FAIL")).arg(expandedOk ? QStringLiteral("ok") : QStringLiteral("FAIL"));
            if (!compactOk || !expandedOk) return false;
        }
        if (m_pack->key == QStringLiteral("dsp")) {
            auto findCombo = [&](const QString& key) -> QComboBox* { for (int i = 0; i < m_familyCombos.size() && i < m_families.size(); ++i) if (m_families[i].key == key) return m_familyCombos[i]; return nullptr; };
            QComboBox* asmCombo = findCombo(QStringLiteral("assembler"));
            QComboBox* smCombo = findCombo(QStringLiteral("smelter"));
            if (!asmCombo || !smCombo) return false;
            const int markIdx = asmCombo->findData(QStringLiteral("2303"));
            const int negIdx = smCombo->findData(QStringLiteral("2319"));
            if (markIdx < 0 || negIdx < 0) return false;
            asmCombo->setCurrentIndex(markIdx);
            selectTargetForTest(QStringLiteral("1201")); m_qty->setValue(10); runPlan();
            const bool asmOk = m_last.builds.count("2303::5") > 0 && !m_last.builds.count("2304::5") && !m_last.builds.count("2305::5") && !m_last.builds.count("2318::5");
            report += QStringLiteral("DSP device tier assembler=Mk.I -> gear producer 2303::5=%1 (Mk.II/III/重组 excluded=%2) buildings=%3\n").arg(asmOk ? QStringLiteral("yes") : QStringLiteral("NO")).arg(asmOk ? QStringLiteral("yes") : QStringLiteral("NO")).arg(m_last.total_buildings());
            asmCombo->setCurrentIndex(0);
            smCombo->setCurrentIndex(negIdx);
            selectTargetForTest(QStringLiteral("1101")); m_qty->setValue(10); runPlan();
            const bool smOk = m_last.builds.count("2319::1") > 0 && !m_last.builds.count("2302::1") && !m_last.builds.count("2315::1");
            report += QStringLiteral("DSP device tier smelter=负熵 -> iron ingot producer 2319::1=%1 (电弧/位面 excluded=%2) buildings=%3\n").arg(smOk ? QStringLiteral("yes") : QStringLiteral("NO")).arg(smOk ? QStringLiteral("yes") : QStringLiteral("NO")).arg(m_last.total_buildings());
            smCombo->setCurrentIndex(0);
            selectTargetForTest(QStringLiteral("1201")); m_qty->setValue(10); runPlan();
            const bool autoUsesAlt = m_last.builds.count("2303::5") == 0 && (m_last.builds.count("2304::5") || m_last.builds.count("2305::5") || m_last.builds.count("2318::5"));
            report += QStringLiteral("DSP device tier reset to auto -> gear uses higher-tier producer=%1\n").arg(autoUsesAlt ? QStringLiteral("yes") : QStringLiteral("no"));
            if (!asmOk || !smOk) return false;
        }
        if (m_pack->key == QStringLiteral("mindustry") && m_pack->planet == QStringLiteral("serpulo")) {
            selectTargetForTest(QStringLiteral("copper")); m_qty->setValue(10); runPlan();
            const bool pendingShown = !m_acqCard->isHidden() && m_acqTitle->text().contains(QStringLiteral("待补全")) && m_acqToggle->isHidden() && m_warning->isHidden() && m_acqCompactLines.size() == 1;
            report += QStringLiteral("MIND natural-resource pending hint: card=%1 title=\"%2\" toggleHidden=%3 warningHidden=%4\n").arg(!m_acqCard->isHidden() ? QStringLiteral("shown") : QStringLiteral("HIDDEN")).arg(m_acqTitle->text()).arg(m_acqToggle->isHidden() ? QStringLiteral("yes") : QStringLiteral("no")).arg(m_warning->isHidden() ? QStringLiteral("yes") : QStringLiteral("no"));
            if (!pendingShown) return false;
        }
        if (m_pack->key == QStringLiteral("endfield")) {
            const bool planOk = m_hasPlan && m_last.total_buildings() > 0 && m_last.power < 0;
            const bool kpiHonest = m_cardPower->valueText() == QStringLiteral("5") && m_cardMaterials->valueText() == QStringLiteral("—");
            report += QStringLiteral("ENDFIELD default-plan target=%1 buildings=%2 power=%3 status=%4\n").arg(m_targetId).arg(m_last.total_buildings()).arg(fbcFmtNum(m_last.power)).arg(planOk ? QStringLiteral("ok") : QStringLiteral("FAIL"));
            report += QStringLiteral("ENDFIELD KPI semantics: consumptionShownPositive=%1 constructionUnavailableDash=%2 ok=%3\n").arg(m_cardPower->valueText(), m_cardMaterials->valueText()).arg(kpiHonest ? QStringLiteral("yes") : QStringLiteral("NO"));
            const QString efSummary = summaryText();
            const bool efSumOk = efSummary.contains(QStringLiteral("游戏：终末地 Endfield")) && efSummary.contains(QStringLiteral("预计设备耗电：5（仅计设施耗电，暂未计发电）")) && efSummary.contains(QStringLiteral("建材造价：暂未收录建筑造价数据")) && efSummary.contains(QStringLiteral("建筑清单："));
            report += QStringLiteral("ENDFIELD summary-text semantics honest=%1\n").arg(efSumOk ? QStringLiteral("yes") : QStringLiteral("NO"));
            const QString srcInfo = sourceInfoText();
            const bool srcOk = srcInfo.contains(QStringLiteral("数据版本：1.7")) && srcInfo.contains(QStringLiteral("rmxlinux/EndfieldData")) && srcInfo.contains(QStringLiteral("267 个物品")) && srcInfo.contains(QStringLiteral("中文化 267/267"));
            report += QStringLiteral("SOURCE dialog text: carriesVersion=%1 attribution=%2 localizedCoverage=%3 ok=%4\n").arg(srcInfo.contains(QStringLiteral("1.7")) ? QStringLiteral("yes") : QStringLiteral("NO")).arg(srcInfo.contains(QStringLiteral("EndfieldData")) ? QStringLiteral("yes") : QStringLiteral("NO")).arg(srcInfo.contains(QStringLiteral("中文化 267/267")) ? QStringLiteral("yes") : QStringLiteral("NO")).arg(srcOk ? QStringLiteral("yes") : QStringLiteral("NO"));
            if (!kpiHonest || !efSumOk || !srcOk) return false;
            if (!planOk) return false;
        }
        if (m_pack->key == QStringLiteral("evospace")) {
            const bool evPlanOk = m_hasPlan && m_last.total_buildings() > 0;
            const bool evFlagsOk = !m_pack->hasPowerModel && !m_pack->hasConstructionModel && m_cardPower->valueText() == QStringLiteral("—") && m_cardMaterials->valueText() == QStringLiteral("—");
            const QString evSum = summaryText();
            const bool evSumOk = evSum.contains(QStringLiteral("电力：该数据包暂未建模电力")) && evSum.contains(QStringLiteral("建材造价：暂未收录建筑造价数据")) && evSum.contains(QStringLiteral("游戏：Evospace"));
            report += QStringLiteral("EVOSPACE experimental: target=%1 buildings=%2 powerModel=%3 constructionModel=%4 KPI-dash=%5 summaryHonest=%6 result=%7\n").arg(m_targetId).arg(m_last.total_buildings()).arg(m_pack->hasPowerModel ? QStringLiteral("yes") : QStringLiteral("no")).arg(m_pack->hasConstructionModel ? QStringLiteral("yes") : QStringLiteral("no")).arg(evFlagsOk ? QStringLiteral("yes") : QStringLiteral("NO")).arg(evSumOk ? QStringLiteral("yes") : QStringLiteral("NO")).arg(evPlanOk && evFlagsOk && evSumOk ? QStringLiteral("ok") : QStringLiteral("FAIL"));
            if (!evPlanOk || !evFlagsOk || !evSumOk) return false;
        }
        if (m_pack->key == QStringLiteral("sample")) {
            selectTargetForTest(QStringLiteral("gear"));
            m_qty->setValue(10);
            runPlan();
            if (!m_hasPlan) return false;
            report += QStringLiteral("SAMPLE gear x10: buildings=%1 power=%2 materials_raw=%3 builds=%4\n")
                          .arg(m_last.total_buildings()).arg(fbcFmtNum(m_last.power)).arg(fbcFmtNum(fbc::get_or(m_last.materials_raw, "plate"))).arg(m_last.builds.size());
            if (m_last.total_buildings() != 6) return false;
            if (std::fabs(m_last.power + 70.0) > 1e-6) return false;
            if (std::fabs(fbc::get_or(m_last.materials_raw, "plate") - 70.0) > 1e-6) return false;
            if (m_last.builds.size() != 3) return false;
            m_expand->setChecked(true);
            if (m_last.total_buildings() != 16) return false;
            m_expand->setChecked(false);
            const int sn = m_sankey ? m_sankey->nodeCount() : -1;
            const int se = m_sankey ? m_sankey->edgeCount() : -1;
            report += QStringLiteral("SANKEY sample nodes=%1 edges=%2\n").arg(sn).arg(se);
            if (sn != 6 || se != 5) return false;
            const QString sum = summaryText();
            const bool sumOk = sum.contains(QStringLiteral("【配平计算器 · 方案摘要】")) && sum.contains(QStringLiteral("目标：齿轮 ×10 /周期")) && sum.contains(QStringLiteral("新增建筑：6 座")) && sum.contains(QStringLiteral("净新增电力：-70")) && sum.contains(QStringLiteral("建材需求：70 件")) && sum.contains(QStringLiteral("建筑清单：")) && sum.contains(QStringLiteral("×2 座"));
            report += QStringLiteral("SUMMARY sample plain-text: chars=%1 checks=%2\n").arg(sum.size()).arg(sumOk ? QStringLiteral("ok") : QStringLiteral("FAIL"));
            if (!sumOk) return false;
            auto* cs = findChild<QShortcut*>(QStringLiteral("shortcutCopySummary"));
            auto* rs = findChild<QShortcut*>(QStringLiteral("shortcutResetDefaults"));
            const bool actionScOk = cs && cs->key() == QKeySequence(QStringLiteral("Ctrl+Shift+C")) && rs && rs->key() == QKeySequence(QStringLiteral("Ctrl+Shift+R"));
            if (m_pack->variant == QStringLiteral("sample")) { report += QStringLiteral("SHORTCUTS page actions: copy=Ctrl+Shift+C reset=Ctrl+Shift+R ok=%1\n").arg(actionScOk ? QStringLiteral("yes") : QStringLiteral("NO")); if (!actionScOk) return false; }
        }
        return true;
    }

private:
    void configureTable(QTableWidget* t) {
        t->verticalHeader()->setVisible(false);
        t->verticalHeader()->setDefaultSectionSize(S(50));
        t->setShowGrid(false);
        t->setEditTriggers(QAbstractItemView::NoEditTriggers);
        t->setSelectionBehavior(QAbstractItemView::SelectRows);
        t->setSelectionMode(QAbstractItemView::SingleSelection);
        t->setFocusPolicy(Qt::NoFocus);
        t->setIconSize(QSize(S(32), S(32)));
        t->setWordWrap(false);
    }
    void setTarget(const QString& id, bool plan) {
        m_targetId = id;
        const ItemInfo& inf = m_pack->info(id);
        QString display = inf.primary().isEmpty() ? id : inf.primary();
        m_targetButton->setIcon(fbcItemIcon(*m_pack, id, S(38)));
        m_targetButton->setText(QStringLiteral("  %1    ▾").arg(display));
        if (!inf.hasZh) m_targetMeta->setText(QStringLiteral("%1  ·  该数据包缺少中文译名，暂显示原文").arg(id));
        else if (inf.zhFromOfficialWiki) m_targetMeta->setText(QStringLiteral("%1  ·  中文名来自 Official Factorio Wiki（rev %2）").arg(id).arg(inf.zhSourceRevision));
        else m_targetMeta->setText(QStringLiteral("%1  ·  已汉化").arg(id));
        if (plan) runPlan();
    }
    void openBook() {
        RecipeBookDialog dlg(m_pack, m_targetId, this);
        if (dlg.exec() == QDialog::Accepted && !dlg.selectedId().isEmpty()) setTarget(dlg.selectedId(), true);
    }
    void setRowIcon(QTableWidgetItem* item, const QIcon& icon) { item->setIcon(icon); }
    void refreshAcqText() {
        if (m_acqExpanded) {
            m_acqBody->setText(m_acqDetailLines.join(QStringLiteral("\n\n")));
            m_acqSource->setText(m_acqSourceFull);
            m_acqToggle->setText(QStringLiteral("收起详情 ▴"));
        } else {
            m_acqBody->setText(m_acqCompactLines.join(QStringLiteral("\n")));
            m_acqSource->setText(m_acqSourceShort);
            m_acqToggle->setText(QStringLiteral("展开详情 ▾"));
        }
    }
    void updateAcquisition(const QStringList& ids) {
        m_acqExpanded = false;
        m_acqCompactLines.clear(); m_acqDetailLines.clear();
        QSet<QString> seen;
        QStringList sources;
        QString license, sourceName;
        int unknown = 0;
        for (const QString& id : ids) {
            if (seen.contains(id)) continue;
            seen.insert(id);
            auto it = m_acq.find(id);
            if (it == m_acq.end()) {
                // Natural resource but no verified offline notes yet: show a calm, honest placeholder instead of a fake recipe error.
                ++unknown;
                const QString name = m_pack->itemName(id);
                m_acqCompactLines << QStringLiteral("【%1】自然资源 · 需在游戏内采集 / 抽取（离线获取资料待补全）").arg(name);
                continue;
            }
            const AcquisitionInfo& a = it.value();
            // compact: one item per line, enough to know how/where to acquire; long notes stay behind "展开详情"
            m_acqCompactLines << QStringLiteral("【%1】%2  ·  %3").arg(m_pack->itemName(id), a.method, a.facility);
            m_acqDetailLines << QStringLiteral("【%1】获取方式：%2\n所需设施：%3\n说明：%4").arg(m_pack->itemName(id), a.method, a.facility, a.notes);
            sources << QStringLiteral("%1 · %2（rev %3）").arg(a.sourceName, a.sourceTitle).arg(a.revision);
            license = a.license; sourceName = a.sourceName;
        }
        if (m_acqCompactLines.isEmpty()) { m_acqCard->hide(); return; }
        if (m_acqDetailLines.isEmpty()) {
            m_acqTitle->setText(QStringLiteral("获取提示 · 原料清单（%1 项）· 离线获取资料待补全").arg(m_acqCompactLines.size()));
            m_acqSourceFull.clear();
            m_acqSourceShort = QStringLiteral("这些原料尚未录入经核对的离线获取资料；不猜测开采方式，后续将从官方 Wiki / 游戏语言资料逐步补全。");
            m_acqToggle->hide();
        } else {
            m_acqTitle->setText(unknown > 0
                ? QStringLiteral("获取提示 · 需要采集 / 抽取的原料（%1 项，其中 %2 项资料待补全）").arg(m_acqCompactLines.size()).arg(unknown)
                : QStringLiteral("获取提示 · 需要采集 / 抽取的原料（%1 项）· 离线资料").arg(m_acqCompactLines.size()));
            m_acqSourceFull = QStringLiteral("资料摘要来源：%1\n许可：%2（署名·非商业·相同方式共享；详见 docs/OFFLINE_KNOWLEDGE.md）").arg(sources.join(QStringLiteral("；")), license);
            m_acqSourceShort = QStringLiteral("离线资料摘要 · 来源与 revision 见「展开详情」· 许可：%1").arg(license);
            m_acqToggle->show();
        }
        refreshAcqText();
        m_acqCard->show();
    }

public:
    void resetPageDefaults() {
        for (QComboBox* combo : m_familyCombos) { QSignalBlocker blocker(combo); combo->setCurrentIndex(0); }
        { QSignalBlocker blocker(m_expand); m_expand->setChecked(false); }
        { QSignalBlocker blocker(m_qty); m_qty->setValue(10.0); }
        const QString init = fbcDefaultTarget(*m_pack);
        if (!init.isEmpty()) setTarget(init, false);
        runPlan();
    }
public:
    QString sourceInfoText() const {
        QStringList lines;
        lines << QStringLiteral("【%1】").arg(m_pack->title);
        lines << QStringLiteral("数据包标识：%1").arg(m_pack->variant.isEmpty() ? m_pack->key : m_pack->variant);
        lines << QStringLiteral("规模：%1 个物品 · %2 条产线单元 · %3 条配方 · 中文化 %4/%5").arg(m_pack->items.size()).arg(m_pack->units.size()).arg(m_pack->recipes.size()).arg(m_pack->localizedCount()).arg(m_pack->items.size());
        if (m_pack->localizedCount() < m_pack->items.size()) lines << QStringLiteral("未汉化条目保留原文并标黄，不做自动机翻。");
        if (!m_pack->dataVersion.isEmpty()) lines << QStringLiteral("数据版本：%1").arg(m_pack->dataVersion);
        lines << QStringLiteral("计算口径：副产物不计入供给；结果由内置 C++ 核心离线计算，不读取游戏进程或存档。");
        if (!m_pack->notes.isEmpty()) {
            lines << QStringLiteral("数据来源与范围：");
            for (const QString& n : m_pack->notes) lines << QStringLiteral("· %1").arg(n);
        } else {
            lines << QStringLiteral("数据来源与许可：此数据包未附带 notes 元数据，请查阅仓库 README / DISCLAIMER / docs 数据来源文档。");
        }
        lines << QStringLiteral("完整许可、再分发条件与图标来源见仓库 DISCLAIMER.md 与 docs/。");
        return lines.join(QLatin1Char('\n'));
    }
private:
    QString summaryText() const {
        if (!m_hasPlan) return QString();
        const ItemInfo& inf = m_pack->info(m_targetId);
        QString display = inf.primary().isEmpty() ? m_targetId : inf.primary();
        if (!inf.hasZh) display += QStringLiteral("（未汉化）");
        QStringList lines;
        lines << QStringLiteral("【配平计算器 · 方案摘要】");
        lines << QStringLiteral("游戏：%1").arg(m_pack->title);
        lines << QStringLiteral("目标：%1 ×%2 /周期").arg(display, fbcFmtNum(m_qty->value()));
        lines << QStringLiteral("新增建筑：%1 座").arg(m_last.total_buildings());
        if (!m_pack->hasPowerModel) {
            lines << QStringLiteral("电力：该数据包暂未建模电力");
        } else if (m_pack->key == QStringLiteral("endfield")) {
            lines << QStringLiteral("预计设备耗电：%1（仅计设施耗电，暂未计发电）").arg(fbcFmtNum(std::fabs(m_last.power)));
        } else {
            lines << QStringLiteral("净新增电力：%1%2").arg(m_last.power > 0 ? QStringLiteral("+") : QString()).arg(fbcFmtNum(m_last.power));
        }
        if (!m_pack->hasConstructionModel) {
            lines << QStringLiteral("建材造价：暂未收录建筑造价数据");
        } else {
            double matSum = 0.0; for (const auto& kv : m_last.materials) matSum += kv.second;
            lines << QStringLiteral("建材需求：%1 件（已扣库存）").arg(fbcFmtNum(matSum));
        }
        if (!m_last.byproducts.empty()) {
            QStringList parts;
            for (const auto& kv : m_last.byproducts) parts << QStringLiteral("%1 ×%2").arg(m_pack->itemName(QString::fromStdString(kv.first)), fbcFmtNum(kv.second));
            lines << QStringLiteral("副产物（不计入供给）：") + parts.join(QStringLiteral("，"));
        }
        lines << QStringLiteral("建筑清单：");
        const fbc::Recipes& recipes = m_pack->recipes;
        fbc::Counts all = m_last.all_builds();
        std::vector<std::pair<std::string, int>> rows;
        for (const auto& kv : all) if (kv.second > 0) rows.push_back(kv);
        std::sort(rows.begin(), rows.end(), [](const auto& a, const auto& b) {
            if (a.second != b.second) return a.second > b.second;
            return a.first < b.first;
        });
        for (const auto& row : rows) {
            const std::string& uid = row.first;
            const fbc::Recipe& rec = recipes.at(uid);
            QString out, in;
            for (const auto& kv : rec.output) out += (out.isEmpty() ? QString() : QStringLiteral(" + ")) + m_pack->itemName(QString::fromStdString(kv.first)) + QStringLiteral(" ×") + fbcFmtNum(kv.second);
            for (const auto& kv : rec.input) in += (in.isEmpty() ? QString() : QStringLiteral(" + ")) + m_pack->itemName(QString::fromStdString(kv.first))+ QStringLiteral(" ×") + fbcFmtNum(kv.second);
            QString line = QStringLiteral("- %1 ×%2 座：%3").arg(m_pack->unitName(QString::fromStdString(uid))).arg(row.second).arg(out);
            if (!in.isEmpty()) line += QStringLiteral("  ← 投入 %1 /周期").arg(in);
            lines << line;
        }
        lines << QStringLiteral("—— 离线计算，仅供规划参考");
        return lines.join(QLatin1Char('\n'));
    }

    void runPlan() {
        m_autoPlanTimer->stop();
        if (m_targetId.isEmpty()) return;
        fbc::Amounts targets;
        targets[m_targetId.toStdString()] = m_qty->value();
        fbc::PlanOptions opt;
        opt.expand_materials = m_expand->isChecked();
        m_forced.clear();
        for (QComboBox* combo : m_familyCombos) {
            const QString building = combo->currentData().toString();
            if (building.isEmpty()) continue;
            for (const auto& kv : m_pack->producers) {
                for (const auto& cand : kv.second) {
                    auto uit = m_pack->units.find(QString::fromStdString(cand));
                    if (uit != m_pack->units.end() && uit->building == building) { m_forced[kv.first] = cand; break; }
                }
            }
        }
        if (!m_forced.empty()) opt.forced = &m_forced;
        m_last = fbc::plan(m_pack->recipes, m_pack->producers, targets, opt);

        m_hasPlan = true;
        const ItemInfo& inf = m_pack->info(m_targetId);
        QString display = inf.primary().isEmpty() ? m_targetId : inf.primary();
        if (!inf.hasZh) display += QStringLiteral("（未汉化）");
        m_resultTitle->setText(QStringLiteral("配平结果 · %1 ×%2").arg(display, fbcFmtNum(m_qty->value())));

        // KPI cards
        m_cardBuildings->setValue(QString::number(m_last.total_buildings()));
        if (!m_pack->hasPowerModel) {
            m_cardPower->setValue(QStringLiteral("—"));
        } else if (m_pack->key == QStringLiteral("endfield")) {
            m_cardPower->setValue(fbcFmtNum(std::fabs(m_last.power)));
        } else {
            m_cardPower->setValue(QStringLiteral("%1%2").arg(m_last.power > 0 ? QStringLiteral("+") : QString(), fbcFmtNum(m_last.power)));
        }
        if (!m_pack->hasConstructionModel) {
            m_cardMaterials->setValue(QStringLiteral("—"));  // missing upstream construction data must not be shown as 0 demand
        } else {
            double matSum = 0.0;
            for (const auto& kv : m_last.materials) matSum += kv.second;
            m_cardMaterials->setValue(fbcFmtNum(matSum));
        }
        double bySum = 0.0;
        for (const auto& kv : m_last.byproducts) bySum += kv.second;
        m_cardByproducts->setValue(fbcFmtNum(bySum));

        // Warnings + acquisition hints for verified natural raw resources
        QStringList warns, acqIds;
        for (const std::string& w : m_last.warnings) warns << QString::fromStdString(w);
        for (const auto& kv : m_last.unproducible) {
            if (kv.second == 0) continue;
            const QString id = QString::fromStdString(kv.first);
            if (m_pack->category.value(id) == CatNatural) {
                acqIds << id;
                continue;  // natural raw material: not a missing recipe error; show verified or pending acquisition notes below
            }
            warns << QStringLiteral("「%1」没有可扩建的产出配方（缺口 %2）").arg(m_pack->itemName(id), fbcFmtNum(kv.second));
        }
        updateAcquisition(acqIds);
        if (warns.isEmpty()) m_warning->hide();
        else { m_warning->setText(QStringLiteral("提示：") + warns.join(QStringLiteral("；"))); m_warning->show(); }

        // Buildings table
        fbc::Counts all = m_last.all_builds();
        std::vector<std::pair<std::string, long long>> rows;
        for (const auto& kv : all) if (kv.second != 0) rows.push_back(kv);
        std::sort(rows.begin(), rows.end(), [](const std::pair<std::string, long long>& a, const std::pair<std::string, long long>& b) {
            if (a.second != b.second) return a.second > b.second;
            return a.first < b.first;
        });
        m_buildTable->setRowCount(int(rows.size()));
        m_buildTable->setVisible(!rows.empty());
        m_buildEmpty->setVisible(rows.empty());
        m_buildCountHint->setText(rows.empty() ? QStringLiteral("无需新建") : QStringLiteral("%1 种产线").arg(qint64(rows.size())));
        for (int r = 0; r < int(rows.size()); ++r) {
            const QString uid = QString::fromStdString(rows[r].first);
            const fbc::Recipe& rec = m_pack->recipes.at(rows[r].first);
            auto* nameItem = new QTableWidgetItem(m_pack->unitName(uid));
            nameItem->setIcon(fbcItemIcon(*m_pack, uid, S(32)));
            nameItem->setToolTip(uid);
            m_buildTable->setItem(r, 0, nameItem);
            m_buildTable->setItem(r, 1, new QTableWidgetItem(joinAmounts(*m_pack, rec.output)));
            m_buildTable->setItem(r, 2, new QTableWidgetItem(joinAmounts(*m_pack, rec.input)));
            auto* cnt = new QTableWidgetItem(QStringLiteral("×%1").arg(rows[r].second));
            cnt->setTextAlignment(Qt::AlignCenter);
            QFont cf = cnt->font();
            cf.setBold(true);
            cnt->setFont(cf);
            cnt->setForeground(QColor(fbcC(QStringLiteral("#4338ca"), QStringLiteral("#a5b4fc"))));
            if (m_last.extra_builds.count(rows[r].first) && !m_last.builds.count(rows[r].first)) cnt->setToolTip(QStringLiteral("为生产建材而新增的产线"));
            m_buildTable->setItem(r, 3, cnt);
        }

        // Materials table
        std::vector<std::pair<std::string, double>> mats;
        for (const auto& kv : m_last.materials) if (kv.second > 0) mats.push_back(kv);
        std::sort(mats.begin(), mats.end(), [](const std::pair<std::string, double>& a, const std::pair<std::string, double>& b) {
            if (std::fabs(a.second - b.second) > 1e-9) return a.second > b.second;
            return a.first < b.first;
        });
        m_materialTable->setRowCount(int(mats.size()));
        m_materialTable->setVisible(!mats.empty());
        m_materialEmpty->setVisible(mats.empty());
        m_materialHint->setText(mats.empty() ? QStringLiteral("无需额外建材") : QStringLiteral("%1 种建材").arg(qint64(mats.size())));
        for (int r = 0; r < int(mats.size()); ++r) {
            const QString id = QString::fromStdString(mats[r].first);
            auto* mi = new QTableWidgetItem(m_pack->itemName(id));
            mi->setIcon(fbcItemIcon(*m_pack, id, S(32)));
            mi->setToolTip(id);
            m_materialTable->setItem(r, 0, mi);
            auto* amt = new QTableWidgetItem(fbcFmtNum(mats[r].second));
            amt->setTextAlignment(Qt::AlignCenter);
            QFont af = amt->font();
            af.setBold(true);
            amt->setFont(af);
            amt->setForeground(QColor(fbcC(QStringLiteral("#b45309"), QStringLiteral("#fbbf24"))));
            m_materialTable->setItem(r, 1, amt);
        }

        // Byproducts note
        if (m_last.byproducts.empty()) m_byproductLabel->hide();
        else {
            QStringList parts;
            for (const auto& kv : m_last.byproducts) parts << QStringLiteral("%1 ×%2").arg(m_pack->itemName(QString::fromStdString(kv.first)), fbcFmtNum(kv.second));
            m_byproductLabel->setText(QStringLiteral("副产物（不计入供给）：") + parts.join(QStringLiteral("，")));
            m_byproductLabel->show();
        }
        if (m_sankey) m_sankey->setPlan(m_last);
    }

    QString m_root;
    const PackData* m_pack;
    QString m_targetId;
    QPushButton* m_targetButton = nullptr;
    QLabel* m_targetMeta = nullptr;
    QDoubleSpinBox* m_qty = nullptr;
    QCheckBox* m_expand = nullptr;
    QPushButton* m_planButton = nullptr;
    QTimer* m_autoPlanTimer = nullptr;
    QLabel* m_resultTitle = nullptr;
    QLabel* m_warning = nullptr;
    StatCard* m_cardBuildings = nullptr;
    StatCard* m_cardPower = nullptr;
    StatCard* m_cardMaterials = nullptr;
    StatCard* m_cardByproducts = nullptr;
    QTableWidget* m_buildTable = nullptr;
    QTableWidget* m_materialTable = nullptr;
    QLabel* m_buildCountHint = nullptr;
    QLabel* m_materialHint = nullptr;
    QLabel* m_buildEmpty = nullptr;
    QLabel* m_materialEmpty = nullptr;
    QLabel* m_byproductLabel = nullptr;
    QTabWidget* m_viewTabs = nullptr;
    SankeyWidget* m_sankey = nullptr;
    AcquisitionMap m_acq;
    QVector<DeviceFamily> m_families;
    QVector<QComboBox*> m_familyCombos;
    fbc::Forced m_forced;
    QFrame* m_acqCard = nullptr;
    QLabel* m_acqTitle = nullptr;
    QLabel* m_acqBody = nullptr;
    QLabel* m_acqSource = nullptr;
    QPushButton* m_acqToggle = nullptr;
    QStringList m_acqCompactLines, m_acqDetailLines;
    QString m_acqSourceShort, m_acqSourceFull;
    bool m_acqExpanded = false;
    fbc::PlanResult m_last;
    bool m_hasPlan = false;
};

// ---------------------------------------------------------------- Main window
class MainWindow : public QMainWindow {
public:
    MainWindow(const QString& root, const QVector<PackData>& packs, double scale, bool dark, bool restoreUiState = false, QWidget* parent = nullptr)
        : QMainWindow(parent), m_root(root), m_packs(packs), m_scale(scale), m_dark(dark), m_restoreUiState(restoreUiState) {
        setWindowTitle(QStringLiteral("配平计算器 · Factory Balancing Calculator"));
        QIcon appIcon(QDir(root).filePath(QStringLiteral("cpp/assets/app.png")));
        if (!appIcon.isNull()) setWindowIcon(appIcon);
        auto* central = new QWidget;
        auto* lay = new QVBoxLayout(central);
        lay->setContentsMargins(S(22), S(20), S(22), S(18));
        lay->setSpacing(S(14));

        auto* hero = new QFrame;
        hero->setObjectName(QStringLiteral("hero"));
        auto* hl = new QHBoxLayout(hero);
        hl->setContentsMargins(S(28), S(20), S(24), S(20));
        hl->setSpacing(S(16));
        auto* titleCol = new QVBoxLayout;
        titleCol->setSpacing(S(2));
        auto* kicker = new QLabel(QStringLiteral("FACTORY BALANCING CALCULATOR"));
        kicker->setObjectName(QStringLiteral("heroKicker"));
        auto* title = new QLabel(QStringLiteral("配平计算器"));
        title->setObjectName(QStringLiteral("heroTitle"));
        auto* sub = new QLabel(QStringLiteral("给工厂与自动化类游戏用的离线配平工具  ·  只读、离线、不碰游戏进程"));
        sub->setObjectName(QStringLiteral("heroSub"));
        titleCol->addWidget(kicker);
        titleCol->addWidget(title);
        titleCol->addWidget(sub);
        hl->addLayout(titleCol, 1);
        auto* badge = new QLabel(QStringLiteral("C++ / Qt 6 原生原型 · 多游戏"));
        badge->setObjectName(QStringLiteral("versionBadge"));
        hl->addWidget(badge, 0, Qt::AlignVCenter);
        auto* settingsBtn = new QPushButton(QStringLiteral("设置"));
        settingsBtn->setObjectName(QStringLiteral("heroButton"));
        settingsBtn->setCursor(Qt::PointingHandCursor);
        hl->addWidget(settingsBtn, 0, Qt::AlignVCenter);
        settingsBtn->setToolTip(QStringLiteral("打开统一设置（Ctrl+,）"));
        connect(settingsBtn, &QPushButton::clicked, this, [this]() { openSettings(); });
        auto* sourceBtn = new QPushButton(QStringLiteral("数据来源"));
        sourceBtn->setObjectName(QStringLiteral("heroButton"));
        sourceBtn->setCursor(Qt::PointingHandCursor);
        sourceBtn->setToolTip(QStringLiteral("查看当前游戏数据包的版本、规模、中文化覆盖与来源/许可说明"));
        connect(sourceBtn, &QPushButton::clicked, this, [this]() {
            auto* p = dynamic_cast<PackPage*>(m_tabs->currentWidget());
            if (!p) return;
            QMessageBox box(this);
            box.setWindowTitle(QStringLiteral("数据来源与计算口径 · %1").arg(p->pack()->title));
            box.setIcon(QMessageBox::Information);
            box.setText(p->sourceInfoText());
            box.setDetailedText(QStringLiteral("离线源码：cpp/src/core.hpp（规划核心） · cpp/src/qt/pack.hpp（数据包兼容加载）\n仓库文档：README.md · DISCLAIMER.md · docs/OFFLINE_KNOWLEDGE.md · docs/ENDFIELD_DATA.md · docs/EXPANSION_RESEARCH.md"));
            box.exec();
        });
        hl->addWidget(sourceBtn, 0, Qt::AlignVCenter);
        auto* settingsShortcut = new QShortcut(QKeySequence(QStringLiteral("Ctrl+,")), this);
        connect(settingsShortcut, &QShortcut::activated, this, [this]() { openSettings(); });
        auto* findShortcut = new QShortcut(QKeySequence(QKeySequence::Find), this);
        findShortcut->setObjectName(QStringLiteral("shortcutFind"));
        findShortcut->setContext(Qt::WindowShortcut);
        connect(findShortcut, &QShortcut::activated, this, [this]() { if (auto* p = dynamic_cast<PackPage*>(m_tabs->currentWidget())) showRecipeBook(p->pack()->key, QString()); });
        lay->addWidget(hero);

        m_tabs = new QTabWidget;
        m_tabs->setMovable(true);          // native animated drag-to-reorder tabs with visual sliding feedback
        m_tabs->setDocumentMode(true);
        m_tabs->setUsesScrollButtons(true);   // with 10 game tabs, narrow/minimized windows must expose arrow buttons instead of clipping tabs
        m_tabs->setElideMode(Qt::ElideNone);
        m_tabs->tabBar()->setExpanding(false);
        m_tabs->tabBar()->setDrawBase(false);
        m_tabs->setFocusPolicy(Qt::NoFocus);
        for (int i = 0; i < 10; ++i) {
            auto* hop = new QShortcut(QKeySequence(QStringLiteral("Alt+%1").arg((i + 1) % 10)), this);
            hop->setObjectName(QStringLiteral("shortcutTab%1").arg(i));
            connect(hop, &QShortcut::activated, this, [this, i]() { if (i < m_tabs->count()) m_tabs->setCurrentIndex(i); });
        }
        lay->addWidget(m_tabs, 1);

        auto* footer = new QLabel(QStringLiteral("配平内核：C++11/14 可编译、零第三方依赖  ·  UI：Qt 6 Widgets  ·  当前为原型：暂未实现存档导入、增益/插件、库存表格与桑基图"));
        footer->setObjectName(QStringLiteral("hint"));
        footer->setAlignment(Qt::AlignCenter);
        lay->addWidget(footer);
        setCentralWidget(central);
        const int savedIndex = loadSession();
        applyScale(m_scale, savedIndex);
        if (m_restoreUiState) {
            QSettings st;
            const QByteArray geo = st.value(QStringLiteral("windowGeometry")).toByteArray();
            if (!geo.isEmpty()) {
                restoreGeometry(geo);
                // Multi-monitor / resolution changes can make an old geometry violate current minimums or land off-screen.
                if (width() < minimumWidth() || height() < minimumHeight()) resize(qMax(width(), minimumWidth()), qMax(height(), minimumHeight()));
            }
        }
    }

    PackPage* pageFor(const QString& key) const {
        for (int i = 0; i < m_tabs->count(); ++i) {
            auto* p = dynamic_cast<PackPage*>(m_tabs->widget(i));
            if (p && p->pack()->key == key) return p;
        }
        return nullptr;
    }
    int pageIndex(const QString& key) const {
        for (int i = 0; i < m_tabs->count(); ++i) {
            auto* p = dynamic_cast<PackPage*>(m_tabs->widget(i));
            if (p && p->pack()->key == key) return i;
        }
        return -1;
    }
    void selectPack(const QString& key) { int i = pageIndex(key); if (i >= 0) m_tabs->setCurrentIndex(i); }
    void showFlowFor(const QString& key) { PackPage* p = key.isEmpty() ? nullptr : pageFor(key); if (!p) p = dynamic_cast<PackPage*>(m_tabs->currentWidget()); if (p) p->showFlow(); }
    void showRecipeBook(const QString& key, const QString& initial) {
        PackPage* page = pageFor(key);
        if (!page) return;
        RecipeBookDialog dlg(page->pack(), initial, this);
        dlg.exec();
    }
    QString heroTitleText() const { return windowTitle(); }
    bool runSelftest(QString& report) {
        report += QStringLiteral("ROOT %1\nPACKS %2\nSCALE %3\n").arg(m_root).arg(m_tabs->count()).arg(m_scale);
        bool ok = true;
        bool shortcutsOk = false;
        if (auto* fs = findChild<QShortcut*>(QStringLiteral("shortcutFind"))) shortcutsOk = fs->key() == QKeySequence(QKeySequence::Find);
        int hopsOk = 0;
        for (int i = 0; i < 10; ++i) if (auto* hop = findChild<QShortcut*>(QStringLiteral("shortcutTab%1").arg(i))) if (hop->key() == QKeySequence(QStringLiteral("Alt+%1").arg((i + 1) % 10))) ++hopsOk;
        report += QStringLiteral("SHORTCUTS find=%1 tabHops=%2/10\n").arg(shortcutsOk ? QStringLiteral("Ctrl+F") : QStringLiteral("FAIL")).arg(hopsOk);
        if (!shortcutsOk || hopsOk != 10) ok = false;
        for (int i = 0; i < m_tabs->count(); ++i) {
            auto* p = dynamic_cast<PackPage*>(m_tabs->widget(i));
            if (!p) continue;
            ok = p->selftest(report) && ok;
        }
        PackPage* foundryPage = pageFor(QStringLiteral("foundry"));
        PackPage* samplePage = pageFor(QStringLiteral("sample"));
        if (!foundryPage || foundryPage->pack()->recipes.size() != 887 || foundryPage->pack()->items.size() != 541) ok = false;
        if (!foundryPage || foundryPage->pack()->countCategory(CatNatural) <= 0 || foundryPage->pack()->countCategory(CatMachine) <= 0 || foundryPage->pack()->countCategory(CatNoRecipe) <= 0) ok = false;
        if (foundryPage && (foundryPage->pack()->category.value(QStringLiteral("_base_steel_mixture")) != CatIntermediate || foundryPage->pack()->category.value(QStringLiteral("_base_advanced_steel_mixture")) != CatIntermediate)) ok = false;
        if (!samplePage || samplePage->pack()->countCategory(CatFinal) != 2 || samplePage->pack()->countCategory(CatIntermediate) != 2 || samplePage->pack()->countCategory(CatNatural) != 0 || samplePage->pack()->countCategory(CatMachine) != 0 || samplePage->pack()->countCategory(CatNoRecipe) != 0) ok = false;
        PackPage* dspPage = pageFor(QStringLiteral("dsp"));
        if (!dspPage || dspPage->pack()->category.value(QStringLiteral("6001")) != CatFinal || dspPage->pack()->category.value(QStringLiteral("6006")) != CatFinal || dspPage->pack()->category.value(QStringLiteral("5201")) != CatSpecial || fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("6001")) != 1 || fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("6006")) != 6 || fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("5201")) != 0) ok = false;
        PackPage* mdtPage = pageFor(QStringLiteral("mindustry"));
        if (!mdtPage || mdtPage->pack()->category.value(QStringLiteral("copper")) != CatNatural || mdtPage->pack()->category.value(QStringLiteral("sand")) != CatNatural) ok = false;
        PackPage* erekirPage = nullptr;
        for (int i = 0; i < m_tabs->count(); ++i) {
            auto* pp = dynamic_cast<PackPage*>(m_tabs->widget(i));
            if (pp && pp->pack()->variant == QStringLiteral("mindustry-erekir")) erekirPage = pp;
        }
        if (!mdtPage || !erekirPage) ok = false;
        else {
            const PackData* sp = mdtPage->pack(); const PackData* ep = erekirPage->pack();
            const bool planetOk = sp->recipes.size() == 11 && ep->recipes.size() == 7 && sp->items.size() == 17 && ep->items.size() == 12
                && !sp->recipes.count("oxidation-chamber::HeatProducer") && !ep->recipes.count("graphite-press::GenericCrafter")
                && !sp->items.contains(QStringLiteral("tungsten")) && !sp->items.contains(QStringLiteral("carbide"))
                && !ep->items.contains(QStringLiteral("sporePod")) && !ep->items.contains(QStringLiteral("plastanium"))
                && sp->category.value(QStringLiteral("copper")) == CatNatural && sp->category.value(QStringLiteral("sand")) == CatNatural;
            report += QStringLiteral("CHECK mindustry serpulo=%1u/%2i erekir=%3u/%4i splitOk=%5\n").arg(uint(sp->recipes.size())).arg(sp->items.size()).arg(uint(ep->recipes.size())).arg(ep->items.size()).arg(planetOk ? QStringLiteral("yes") : QStringLiteral("NO"));
            if (!planetOk) ok = false;
        }
        report += QStringLiteral("CHECK foundry steel_mixture=%1 advanced=%2 ; dsp 6001=%3 5201=%4 ; mdt copper=%5 sand=%6\n").arg(foundryPage ? fbcCategoryTitle(foundryPage->pack()->category.value(QStringLiteral("_base_steel_mixture")), true) : QStringLiteral("?")).arg(foundryPage ? fbcCategoryTitle(foundryPage->pack()->category.value(QStringLiteral("_base_advanced_steel_mixture")), true) : QStringLiteral("?")).arg(dspPage ? fbcCategoryTitle(dspPage->pack()->category.value(QStringLiteral("6001")), true) : QStringLiteral("?")).arg(dspPage ? fbcCategoryTitle(dspPage->pack()->category.value(QStringLiteral("5201")), true) : QStringLiteral("?")).arg(mdtPage ? fbcCategoryTitle(mdtPage->pack()->category.value(QStringLiteral("copper")), true) : QStringLiteral("?")).arg(mdtPage ? fbcCategoryTitle(mdtPage->pack()->category.value(QStringLiteral("sand")), true) : QStringLiteral("?"));
        if (dspPage) {
            const bool stagesOk = fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("6001")) == 1 && fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("6002")) == 2 && fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("6003")) == 3 && fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("6004")) == 4 && fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("6005")) == 5 && fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("6006")) == 6 && fbcStageLevel(QStringLiteral("dsp"), QStringLiteral("5201")) == 0 && dspPage->pack()->category.value(QStringLiteral("5201")) == CatSpecial && dspPage->pack()->countCategory(CatFinal) == 48 && dspPage->pack()->countCategory(CatSpecial) == 1;
            report += QStringLiteral("CHECK dsp stages 6001..6006=Lv1..Lv6 ok=%1 ; final=%2 special=%3 (5201 Dark Fog non-craftable excluded from stage targets)\n").arg(stagesOk ? QStringLiteral("yes") : QStringLiteral("NO")).arg(dspPage->pack()->countCategory(CatFinal)).arg(dspPage->pack()->countCategory(CatSpecial));
            if (!stagesOk) ok = false;
        }
        if (dspPage) {
            // Theme/scale rebuilds must not throw away user's target/quantity/options/device-tier preferences.
            dspPage->selectTargetForTest(QStringLiteral("1201"));
            dspPage->setDevicePreference(QStringLiteral("assembler"), QStringLiteral("2303"));
            const double keepScale = m_scale; const int keepIdx = m_tabs->currentIndex();
            applyScale(1.1, keepIdx);
            PackPage* rebuilt = pageFor(QStringLiteral("dsp"));
            const bool retained = rebuilt && rebuilt->targetId() == QStringLiteral("1201") && rebuilt->deviceBuilding(QStringLiteral("assembler")) == QStringLiteral("2303") && std::fabs(rebuilt->quantity() - 10.0) < 1e-9 && !rebuilt->expandMaterials();
            applyScale(keepScale, keepIdx);
            PackPage* again = pageFor(QStringLiteral("dsp"));
            const bool retainedAgain = again && again->targetId() == QStringLiteral("1201") && again->deviceBuilding(QStringLiteral("assembler")) == QStringLiteral("2303");
            report += QStringLiteral("STATE retention across UI rebuild: target=%1 device=%2 retainedAfterScale=%3 retainedAfterRestore=%4\n").arg(again ? again->targetId() : QStringLiteral("?")).arg(again ? again->deviceBuilding(QStringLiteral("assembler")) : QStringLiteral("?")).arg(retained ? QStringLiteral("ok") : QStringLiteral("FAIL")).arg(retainedAgain ? QStringLiteral("ok") : QStringLiteral("FAIL"));
            if (!retained || !retainedAgain) ok = false;
        }
        if (dspPage) {
            // Serialization round-trip for restart persistence; restore any pre-existing user setting afterwards.
            QSettings st;
            const bool hadOld = st.contains(QStringLiteral("sessionStateV1"));
            const QVariant oldVal = st.value(QStringLiteral("sessionStateV1"));
            m_tabs->setCurrentIndex(pageIndex(QStringLiteral("dsp")));
            persistSession();
            m_pageStates.clear();
            const int loadedIdx = loadSession();
            const PackPage::PageState sd = m_pageStates.value(QStringLiteral("dsp"));
            const bool sessionOk = loadedIdx == pageIndex(QStringLiteral("dsp")) && sd.target == QStringLiteral("1201") && sd.deviceBuildings.size() > 1 && sd.deviceBuildings.at(1) == QStringLiteral("2303") && std::fabs(sd.qty - 10.0) < 1e-9 && !sd.expandMaterials;
            if (hadOld) st.setValue(QStringLiteral("sessionStateV1"), oldVal); else st.remove(QStringLiteral("sessionStateV1"));
            st.sync();
            report += QStringLiteral("SESSION persistence round-trip: current=dsp target=%1 device=%2 qty=%3 expand=%4 result=%5\n").arg(sd.target, sd.deviceBuildings.size() > 1 ? sd.deviceBuildings.at(1) : QStringLiteral("?")).arg(sd.qty).arg(sd.expandMaterials ? QStringLiteral("true") : QStringLiteral("false")).arg(sessionOk ? QStringLiteral("ok") : QStringLiteral("FAIL"));
            if (!sessionOk) ok = false;
        }
        {
            // Geometry persistence round-trip without leaving test traces in the real user settings.
            QSettings st;
            const bool hadGeo = st.contains(QStringLiteral("windowGeometry"));
            const QVariant oldGeo = st.value(QStringLiteral("windowGeometry"));
            const bool hadSession = st.contains(QStringLiteral("sessionStateV1"));
            const QVariant oldSession = st.value(QStringLiteral("sessionStateV1"));
            const QSize original = size();
            const QSize probe(original.width() + 17, original.height() + 11);
            const bool prevRestore = m_restoreUiState;
            m_restoreUiState = true;
            resize(probe);
            const QByteArray probeGeo = saveGeometry();
            persistSession();
            const QByteArray savedGeo = st.value(QStringLiteral("windowGeometry")).toByteArray();
            const bool storedMatch = savedGeo == probeGeo;
            resize(minimumWidth(), minimumHeight());
            const bool rv = restoreGeometry(savedGeo);
            const QSize afterRestore = size();
            // Offscreen platform may clamp to its virtual screen, so verify stored bytes + acceptance + minimum-size invariant rather than exact pixels.
            const bool restored = !savedGeo.isEmpty() && rv && storedMatch && afterRestore.width() >= minimumWidth() && afterRestore.height() >= minimumHeight();
            if (hadGeo) st.setValue(QStringLiteral("windowGeometry"), oldGeo); else st.remove(QStringLiteral("windowGeometry"));
            if (hadSession) st.setValue(QStringLiteral("sessionStateV1"), oldSession); else st.remove(QStringLiteral("sessionStateV1"));
            st.sync();
            m_restoreUiState = prevRestore;
            resize(original);
            report += QStringLiteral("WINDOW geometry round-trip: bytes=%1 storedMatch=%2 restoreAccepted=%3 savedSize=%4x%5 offscreenActual=%6x%7 min=%8x%9 result=%10\n").arg(savedGeo.size()).arg(storedMatch ? QStringLiteral("yes") : QStringLiteral("no")).arg(rv ? QStringLiteral("yes") : QStringLiteral("no")).arg(probe.width()).arg(probe.height()).arg(afterRestore.width()).arg(afterRestore.height()).arg(minimumWidth()).arg(minimumHeight()).arg(restored ? QStringLiteral("ok") : QStringLiteral("FAIL"));
            if (!restored) ok = false;
        }
        if (PackPage* dspReset = pageFor(QStringLiteral("dsp"))) {
            dspReset->selectTargetForTest(QStringLiteral("1201"));
            dspReset->setDevicePreference(QStringLiteral("assembler"), QStringLiteral("2303"));
            dspReset->resetPageDefaults();
            const bool resetOk = dspReset->targetId() == fbcDefaultTarget(*dspReset->pack()) && dspReset->deviceBuilding(QStringLiteral("assembler")).isEmpty() && std::fabs(dspReset->quantity() - 10.0) < 1e-9 && !dspReset->expandMaterials();
            report += QStringLiteral("RESET page defaults: target=%1 deviceAuto=%2 qty=%3 expand=%4 result=%5\n").arg(dspReset->targetId(), dspReset->deviceBuilding(QStringLiteral("assembler")).isEmpty() ? QStringLiteral("yes") : QStringLiteral("NO")).arg(dspReset->quantity()).arg(dspReset->expandMaterials() ? QStringLiteral("true") : QStringLiteral("false")).arg(resetOk ? QStringLiteral("ok") : QStringLiteral("FAIL"));
            if (!resetOk) ok = false;
        }
        PackPage* endfieldPage = pageFor(QStringLiteral("endfield"));
        const bool endfieldCountsOk = endfieldPage && endfieldPage->pack()->items.size() == 267 && endfieldPage->pack()->recipes.size() == 367 && endfieldPage->pack()->countCategory(CatFinal) == 40 && endfieldPage->pack()->countCategory(CatIntermediate) == 157 && endfieldPage->pack()->countCategory(CatNatural) == 51 && endfieldPage->pack()->countCategory(CatNoRecipe) == 19;
        report += QStringLiteral("ENDFIELD categories from upstream metadata: natural=51 (48 natural_resource + collection_material + farmed) final=40 intermediate=157 norecipe=19 countsOk=%1\n").arg(endfieldCountsOk ? QStringLiteral("yes") : QStringLiteral("NO"));
        if (!endfieldCountsOk) ok = false;
        if (m_tabs->count() < 10) ok = false;  // built-ins = 10 tabs; optional drop-in extras may add more
        report += QStringLiteral("SELFTEST %1\n").arg(ok ? QStringLiteral("PASS") : QStringLiteral("FAIL"));
        return ok;
    }

private:
    void openSettings() {
        SettingsDialog dlg(m_scale, m_dark, this);
        if (dlg.exec() == QDialog::Accepted) {
            double ns = dlg.scale();
            bool nd = dlg.darkTheme();
            QSettings st;
            st.setValue(QStringLiteral("uiScale"), ns);
            st.setValue(QStringLiteral("theme"), nd ? QStringLiteral("dark") : QStringLiteral("light"));
            int idx = m_tabs->currentIndex();
            m_dark = nd;
            applyScale(ns, idx);
        }
    }
    void captureCurrentPages() {
        for (int i = 0; i < m_tabs->count(); ++i) {
            auto* p = dynamic_cast<PackPage*>(m_tabs->widget(i));
            if (!p) continue;
            PackPage::PageState st; p->captureState(st); m_pageStates.insert(p->pack()->variant, st);
        }
    }
    void persistSession() {
        captureCurrentPages();
        QJsonObject pagesObj;
        for (auto it = m_pageStates.constBegin(); it != m_pageStates.constEnd(); ++it) {
            QJsonObject o;
            o.insert(QStringLiteral("target"), it.value().target);
            o.insert(QStringLiteral("qty"), it.value().qty);
            o.insert(QStringLiteral("expandMaterials"), it.value().expandMaterials);
            QJsonArray dev; for (const QString& d : it.value().deviceBuildings) dev.append(d);
            o.insert(QStringLiteral("deviceBuildings"), dev);
            pagesObj.insert(it.key(), o);
        }
        QJsonObject root;
        root.insert(QStringLiteral("pages"), pagesObj);
        auto* cur = dynamic_cast<PackPage*>(m_tabs->currentWidget());
        root.insert(QStringLiteral("currentVariant"), cur ? cur->pack()->variant : QString());
        QSettings st;
        st.setValue(QStringLiteral("sessionStateV1"), QString::fromUtf8(QJsonDocument(root).toJson(QJsonDocument::Compact)));
        if (m_restoreUiState) st.setValue(QStringLiteral("windowGeometry"), saveGeometry());
    }
    int loadSession() {
        QSettings st;
        const QString raw = st.value(QStringLiteral("sessionStateV1")).toString();
        if (raw.isEmpty()) return -1;
        QJsonParseError pe;
        QJsonDocument doc = QJsonDocument::fromJson(raw.toUtf8(), &pe);
        if (pe.error != QJsonParseError::NoError || !doc.isObject()) return -1;
        QJsonObject root = doc.object();
        QJsonObject pagesObj = root.value(QStringLiteral("pages")).toObject();
        for (auto it = pagesObj.constBegin(); it != pagesObj.constEnd(); ++it) {
            QJsonObject o = it.value().toObject();
            PackPage::PageState ps;
            ps.target = o.value(QStringLiteral("target")).toString();
            ps.qty = o.value(QStringLiteral("qty")).toDouble(10.0);
            ps.expandMaterials = o.value(QStringLiteral("expandMaterials")).toBool(false);
            for (const QJsonValue& dv : o.value(QStringLiteral("deviceBuildings")).toArray()) ps.deviceBuildings << dv.toString();
            if (ps.qty <= 0.0) ps.qty = 10.0;
            m_pageStates.insert(it.key(), ps);
        }
        const QString curVariant = root.value(QStringLiteral("currentVariant")).toString();
        for (int i = 0; i < m_packs.size(); ++i) if (m_packs[i].variant == curVariant) return i;
        return -1;
    }
    void closeEvent(QCloseEvent* event) override {
        persistSession();
        QMainWindow::closeEvent(event);
    }

    void applyScale(double scale, int keepIndex) {
        double oldScale = gScale;
        bool firstBuild = (m_tabs->count() == 0);
        if (!firstBuild) {
            // Switching theme or UI scale rebuilds pages; keep target, quantity, options and device-tier preferences.
            for (int i = 0; i < m_tabs->count(); ++i) {
                auto* oldPage = dynamic_cast<PackPage*>(m_tabs->widget(i));
                if (!oldPage) continue;
                PackPage::PageState st; oldPage->captureState(st); m_pageStates.insert(oldPage->pack()->variant, st);
            }
        }
        m_scale = qBound(0.8, scale, 1.6);
        gScale = m_scale;
        fbcApplyTheme(m_scale, m_dark);
        m_tabs->clear();
        m_tabs->setIconSize(QSize(S(24), S(24)));
        for (const PackData& p : m_packs) {
            auto saved = m_pageStates.constFind(p.variant);
            auto* page = saved == m_pageStates.constEnd()
                ? new PackPage(m_root, &p, this)
                : new PackPage(m_root, &p, this, saved->target, saved->qty, saved->expandMaterials, saved->deviceBuildings);
            int idx = m_tabs->addTab(page, fbcGameIcon(m_root, p.key, S(26)), p.tabTitle);
            m_tabs->setTabToolTip(idx, p.title);
        }
        if (keepIndex >= 0 && keepIndex < m_tabs->count()) m_tabs->setCurrentIndex(keepIndex);
        else m_tabs->setCurrentIndex(0);
        // Resize the top-level window only on startup or when the scale actually changes; clamp to the real screen so 125%–160% does not overflow a 1920px display.
        if (firstBuild || std::fabs(oldScale - m_scale) > 1e-9) {
            int prefW = S(1480), prefH = S(920), minW = S(1120), minH = S(720);
            if (QScreen* scr = QGuiApplication::primaryScreen()) {
                QRect avail = scr->availableGeometry();
                if (avail.width() >= 1024 && avail.height() >= 700) {
                    prefW = qMin(prefW, qMax(S(640), avail.width() - S(24)));
                    prefH = qMin(prefH, qMax(S(480), avail.height() - S(24)));
                    minW = qMin(minW, avail.width());
                    minH = qMin(minH, avail.height());
                }
            }
            setMinimumSize(minW, minH);
            resize(prefW, prefH);
        }
    }

    QString m_root;
    QVector<PackData> m_packs;
    double m_scale = 1.0;
    bool m_dark = false;
    bool m_restoreUiState = false;  // only real interactive launch saves/restores window geometry (keeps selftest/screenshots deterministic)
    QHash<QString, PackPage::PageState> m_pageStates;
    QTabWidget* m_tabs = nullptr;
};

static QStringList fbcPackOrder(const QString& root) {
    // Curated built-ins keep stable tab order; any additional valid packs/<key>.json is discovered without recompiling.
    QStringList order = {QStringLiteral("foundry"), QStringLiteral("satisfactory"), QStringLiteral("factorio"), QStringLiteral("endfield"), QStringLiteral("cividle"), QStringLiteral("industryidle"), QStringLiteral("mindustry"), QStringLiteral("dsp"), QStringLiteral("sample")};
    const QSet<QString> builtin(order.cbegin(), order.cend());
    QStringList extras;
    QDir dir(QDir(root).filePath(QStringLiteral("packs")));
    for (const QString& name : dir.entryList({QStringLiteral("*.json")}, QDir::Files, QDir::Name)) {
        const QString key = QFileInfo(name).completeBaseName();
        if (key.startsWith(QLatin1Char('_')) || builtin.contains(key)) continue;
        extras << key;
    }
    order << extras;
    return order;
}

static QString findProjectRoot(const QString& explicitRoot) {
    if (!explicitRoot.isEmpty()) {
        QDir d(explicitRoot);
        return QFileInfo::exists(d.filePath(QStringLiteral("packs/sample.json"))) ? d.absolutePath() : QString();  // reject typo/missing --root cleanly at root check, not as obscure pack-load error
    }
    QString env = qEnvironmentVariable("FBC_ROOT");
    if (!env.isEmpty() && QFileInfo::exists(QDir(env).filePath(QStringLiteral("packs/sample.json")))) return QDir(env).absolutePath();
    QDir dir(QCoreApplication::applicationDirPath());
    for (int i = 0; i < 10; ++i) {
        if (QFileInfo::exists(dir.filePath(QStringLiteral("packs/sample.json")))) return dir.absolutePath();
        if (!dir.cdUp()) break;
    }
    return QString();
}

int main(int argc, char** argv) {
    QApplication app(argc, argv);
    QCoreApplication::setOrganizationName(QStringLiteral("FactoryBalancingCalculator"));
    QCoreApplication::setApplicationName(QStringLiteral("FactoryBalancingCalculatorQtPrototype"));

    QString explicitRoot, screenshotPath, dialogScreenshotPath, reportPath, packKey, viewName;
    double forcedScale = -1.0;
    int forcedDark = -1;
    bool selftest = false;
    QStringList args = app.arguments();
    for (int i = 1; i < args.size(); ++i) {
        if (args[i] == QStringLiteral("--root") && i + 1 < args.size()) explicitRoot = args[++i];
        else if (args[i] == QStringLiteral("--selftest")) selftest = true;
        else if (args[i] == QStringLiteral("--screenshot") && i + 1 < args.size()) screenshotPath = args[++i];
        else if (args[i] == QStringLiteral("--dialog-screenshot") && i + 1 < args.size()) dialogScreenshotPath = args[++i];
        else if (args[i] == QStringLiteral("--scale") && i + 1 < args.size()) forcedScale = args[++i].toDouble() / 100.0;
        else if (args[i] == QStringLiteral("--theme") && i + 1 < args.size()) forcedDark = (args[++i].toLower() == QStringLiteral("dark")) ? 1 : 0;
        else if (args[i] == QStringLiteral("--view") && i + 1 < args.size()) viewName = args[++i].toLower();
        else if (args[i] == QStringLiteral("--pack") && i + 1 < args.size()) packKey = args[++i];
        else if (args[i] == QStringLiteral("--report") && i + 1 < args.size()) reportPath = args[++i];
    }
    if (selftest) {
        // Automated/offscreen selftests must never read or leave traces in the real user QSettings namespace.
        QCoreApplication::setOrganizationName(QStringLiteral("FactoryBalancingCalculatorSelfTest"));
        QCoreApplication::setApplicationName(QStringLiteral("QtPrototypeSelfTest"));
    }
    QString root = findProjectRoot(explicitRoot);
    if (root.isEmpty()) {
        const QString msg = QStringLiteral("找不到数据目录（需要包含 packs/sample.json）。\n\n请把程序放在完整数据包目录旁，或设置环境变量 FBC_ROOT / 使用 --root <目录> 指向仓库根目录。");
        fprintf(stderr, "Cannot find project root with packs/sample.json. Use --root <repo> or FBC_ROOT.\n");
        if (!selftest && screenshotPath.isEmpty() && dialogScreenshotPath.isEmpty() && reportPath.isEmpty()) QMessageBox::critical(nullptr, QStringLiteral("配平计算器 · 无法启动"), msg);
        return 2;
    }
    const QStringList builtin = {QStringLiteral("foundry"), QStringLiteral("satisfactory"), QStringLiteral("factorio"), QStringLiteral("endfield"), QStringLiteral("cividle"), QStringLiteral("industryidle"), QStringLiteral("mindustry"), QStringLiteral("dsp"), QStringLiteral("sample")};
    const QSet<QString> builtinSet(builtin.cbegin(), builtin.cend());
    const QStringList order = fbcPackOrder(root);
    QVector<PackData> packs;
    for (const QString& key : order) {
        if (key == QStringLiteral("mindustry")) {
            // Mindustry v7 has two separate planets/tech trees; never mix Serpulo and Erekir recipes in one planner tab.
            const QString planets[2] = {QStringLiteral("serpulo"), QStringLiteral("erekir")};
            for (int j = 0; j < 2; ++j) {
                PackData p; QString err;
                if (!fbcLoadPack(root, key, p, &err, planets[j], QStringLiteral("mindustry-") + planets[j])) {
                    const QString msg = QStringLiteral("内置数据包加载失败：%1 / %2\n%3\n\n数据文件可能损坏、版本不配套或缺少必要字段。可重新获取完整发布包，或在仓库中运行 selftest 查看详细错误。").arg(key, planets[j], err);
                    fprintf(stderr, "load pack %s/%s failed: %s\n", key.toUtf8().constData(), planets[j].toUtf8().constData(), err.toUtf8().constData());
                    if (!selftest && screenshotPath.isEmpty() && dialogScreenshotPath.isEmpty() && reportPath.isEmpty()) QMessageBox::critical(nullptr, QStringLiteral("配平计算器 · 数据包错误"), msg);
                    return 3;
                }
                packs.push_back(p);
            }
            continue;
        }
        PackData p;
        QString err;
        if (!fbcLoadPack(root, key, p, &err)) {
            fprintf(stderr, "load pack %s failed: %s\n", key.toUtf8().constData(), err.toUtf8().constData());
            if (!builtinSet.contains(key)) { fprintf(stderr, "extra pack %s skipped; built-in packs remain usable.\n", key.toUtf8().constData()); continue; }
            const QString msg = QStringLiteral("内置数据包加载失败：%1\n%2\n\n数据文件可能损坏、版本不配套或缺少必要字段。可重新获取完整发布包，或在仓库中运行 selftest 查看详细错误。").arg(key, err);
            if (!selftest && screenshotPath.isEmpty() && dialogScreenshotPath.isEmpty() && reportPath.isEmpty()) QMessageBox::critical(nullptr, QStringLiteral("配平计算器 · 数据包错误"), msg);
            return 3;
        }
        packs.push_back(p);
    }
    double scale = 1.0;
    bool dark = false;
    if (forcedScale >= 0.8 && forcedScale <= 1.6) {
        scale = forcedScale;
    } else if (!selftest) {
        QSettings st;
        scale = st.value(QStringLiteral("uiScale"), 1.0).toDouble();
        if (scale < 0.8 || scale > 1.6) scale = 1.0;
        dark = st.value(QStringLiteral("theme"), QStringLiteral("light")).toString() == QStringLiteral("dark");
    }
    if (forcedDark >= 0) dark = (forcedDark == 1);
    QIcon appIcon(QDir(root).filePath(QStringLiteral("cpp/assets/app.png")));
    if (!appIcon.isNull()) app.setWindowIcon(appIcon);
    MainWindow win(root, packs, scale, dark, !selftest && screenshotPath.isEmpty() && dialogScreenshotPath.isEmpty() && reportPath.isEmpty());
    if (!packKey.isEmpty()) win.selectPack(packKey);
    if (viewName == QStringLiteral("sankey")) win.showFlowFor(packKey);
    if (selftest) {
        QString report;
        bool ok = win.runSelftest(report);
        if (!reportPath.isEmpty()) {
            QFile f(reportPath);
            if (f.open(QIODevice::WriteOnly | QIODevice::Text)) {
                QTextStream ts(&f);
                ts.setEncoding(QStringConverter::Utf8);
                ts << report;
            }
        }
        fprintf(stderr, "%s", report.toUtf8().constData());
        return ok ? 0 : 1;
    }
    win.show();
    if (!dialogScreenshotPath.isEmpty()) {
        QTimer::singleShot(900, &win, [&]() {
            PackPage* page = win.pageFor(packKey.isEmpty() ? QStringLiteral("foundry") : packKey);
            if (!page) { app.quit(); return; }
            auto* dlg = new RecipeBookDialog(page->pack(), QString(), &win);
            dlg->show();
            QTimer::singleShot(900, dlg, [dlg, &app, dialogScreenshotPath]() {
                dlg->grab().save(dialogScreenshotPath);
                app.quit();
            });
        });
    } else if (!screenshotPath.isEmpty()) {
        QTimer::singleShot(1400, &win, [&]() {
            QPixmap shot = win.grab();
            shot.save(screenshotPath);
            app.quit();
        });
    }
    return app.exec();
}
