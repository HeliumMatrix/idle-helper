// Factory Balancing Calculator - Qt 6 prototype theme (C++/Qt rewrite branch).
#pragma once
#include <QApplication>
#include <QFont>
#include <QHash>
#include <QRegularExpression>
#include <QString>
#include <cmath>

inline bool& fbcDarkRef() { static bool dark = false; return dark; }
inline QString fbcC(const QString& light, const QString& dark) { return fbcDarkRef() ? dark : light; }

inline QString fbcThemeCss(double scale, bool dark = false) {
    static const char* tpl = R"QSS(
QWidget { color: #1e293b; font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; }
QMainWindow, QDialog { background: #f1f5f9; }
QToolTip { background: #0f172a; color: #f8fafc; border: none; padding: {s6}px {s8}px; border-radius: {s6}px; }
QFrame#hero { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1e3a8a, stop:0.52 #4338ca, stop:1 #0f766e); border-radius: {s22}px; }
QLabel#heroKicker { color: #c7d2fe; font-size: {s11}px; font-weight: 600; letter-spacing: {s2}px; }
QLabel#heroTitle { color: #ffffff; font-size: {s30}px; font-weight: 700; }
QLabel#heroSub { color: #e0e7ff; font-size: {s12}px; }
QLabel#versionBadge { background: rgba(255,255,255,0.16); color: #ffffff; border: 1px solid rgba(255,255,255,0.22); border-radius: {s12}px; padding: {s6}px {s12}px; font-size: {s11}px; font-weight: 600; }
QPushButton#heroButton { background: rgba(255,255,255,0.14); color: #ffffff; border: 1px solid rgba(255,255,255,0.28); border-radius: {s12}px; padding: {s9}px {s16}px; font-size: {s13}px; font-weight: 600; }
QPushButton#heroButton:hover { background: rgba(255,255,255,0.26); }
QPushButton#heroButton:pressed { background: rgba(255,255,255,0.10); }
QTabWidget::pane { border: none; background: transparent; top: {s8}px; }
QTabBar { background: transparent; }
QTabBar::tab { background: #ffffff; color: #64748b; border: 1px solid #e2e8f0; border-radius: {s12}px; padding: {s9}px {s16}px; margin-right: {s8}px; margin-bottom: {s4}px; font-size: {s13}px; font-weight: 600; }
QTabBar::tab:hover { background: #eef2ff; color: #4338ca; border-color: #c7d2fe; }
QTabBar::tab:selected { background: #4338ca; color: #ffffff; border-color: #4338ca; }
QFrame#card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: {s18}px; }
QFrame#kpi { background: #ffffff; border: 1px solid #e2e8f0; border-radius: {s16}px; }
QFrame#divider { background: #e2e8f0; border: none; max-height: 1px; min-height: 1px; }
QLabel#sectionTitle { color: #0f172a; font-size: {s16}px; font-weight: 700; }
QLabel#fieldLabel { color: #64748b; font-size: {s12}px; font-weight: 600; }
QLabel#hint { color: #94a3b8; font-size: {s11}px; }
QLabel#packMeta { color: #64748b; font-size: {s11}px; }
QLabel#kpiTitle { color: #64748b; font-size: {s12}px; font-weight: 600; }
QLabel#kpiUnit { color: #94a3b8; font-size: {s11}px; }
QLabel#resultTitle { color: #0f172a; font-size: {s19}px; font-weight: 700; }
QPushButton#primaryButton { background: #4f46e5; color: #ffffff; border: none; border-radius: {s12}px; padding: {s13}px {s18}px; font-size: {s15}px; font-weight: 700; }
QPushButton#primaryButton:hover { background: #4338ca; }
QPushButton#primaryButton:pressed { background: #3730a3; }
QPushButton#ghostButton { background: #f8fafc; color: #475569; border: 1px solid #e2e8f0; border-radius: {s10}px; padding: {s7}px {s12}px; font-size: {s12}px; font-weight: 600; }
QPushButton#ghostButton:hover { background: #eef2ff; color: #4338ca; border-color: #c7d2fe; }
QPushButton#ghostButton:checked { background: #4338ca; color: #ffffff; border-color: #4338ca; }
QPushButton#targetButton { background: #f8fafc; color: #0f172a; border: 1px solid #cbd5e1; border-radius: {s14}px; padding: {s10}px {s12}px; text-align: left; font-size: {s14}px; font-weight: 600; }
QPushButton#targetButton:hover { background: #eef2ff; border-color: #818cf8; }
QPushButton#presetButton { background: #f1f5f9; color: #475569; border: none; border-radius: {s8}px; padding: {s5}px {s10}px; font-size: {s11}px; font-weight: 600; }
QPushButton#presetButton:hover { background: #e0e7ff; color: #3730a3; }
QPushButton#linkButton { background: transparent; color: #4f46e5; border: none; padding: {s2}px; font-size: {s12}px; font-weight: 600; text-align: left; }
QPushButton#linkButton:hover { color: #3730a3; }
QDoubleSpinBox#qtySpin { background: #f8fafc; color: #0f172a; border: 1px solid #cbd5e1; border-radius: {s12}px; padding: {s9}px {s12}px; font-size: {s20}px; font-weight: 700; selection-background-color: #c7d2fe; }
QDoubleSpinBox#qtySpin:focus { border: 1px solid #6366f1; background: #ffffff; }
QCheckBox { color: #475569; spacing: {s8}px; font-size: {s12}px; }
QCheckBox::indicator { width: {s17}px; height: {s17}px; border-radius: {s5}px; border: 1px solid #cbd5e1; background: #ffffff; }
QCheckBox::indicator:checked { background: #4f46e5; border-color: #4f46e5; }
QLineEdit { background: #f8fafc; color: #0f172a; border: 1px solid #cbd5e1; border-radius: {s12}px; padding: {s10}px {s12}px; font-size: {s13}px; selection-background-color: #c7d2fe; }
QLineEdit:focus { border-color: #6366f1; background: #ffffff; }
QKeySequenceEdit { background: #f8fafc; border: 1px solid #cbd5e1; border-radius: {s10}px; padding: {s3}px {s6}px; }
QKeySequenceEdit:focus { border-color: #6366f1; background: #ffffff; }
QTableWidget { background: transparent; border: none; gridline-color: transparent; outline: 0; font-size: {s13}px; selection-background-color: #e0e7ff; selection-color: #1e1b4b; }
QTableWidget::item { padding: {s6}px {s4}px; border-bottom: 1px solid #f1f5f9; }
QHeaderView::section { background: transparent; color: #64748b; border: none; border-bottom: 1px solid #e2e8f0; padding: {s7}px {s4}px; font-size: {s11}px; font-weight: 600; }
QTableCornerButton::section { background: transparent; border: none; }
QTreeWidget { background: transparent; border: none; outline: 0; font-size: {s13}px; }
QTreeWidget::item { padding: {s6}px {s4}px; border-radius: {s8}px; }
QTreeWidget::item:selected { background: #e0e7ff; color: #1e1b4b; }
QTreeWidget::item:hover:!selected { background: #f8fafc; }
QListWidget#recipeGrid { background: transparent; border: none; outline: 0; font-size: {s12}px; }
QListWidget#recipeGrid::item { color: #1e293b; border: 1px solid transparent; border-radius: {s12}px; padding: {s6}px {s2}px; }
QListWidget#recipeGrid::item:hover { background: #f8fafc; border-color: #e2e8f0; }
QListWidget#recipeGrid::item:selected { background: #e0e7ff; border-color: #818cf8; color: #1e1b4b; }
QHeaderView::section:first { padding-left: {s8}px; }
QScrollBar:vertical { background: transparent; width: {s10}px; margin: 0; }
QScrollBar::handle:vertical { background: #cbd5e1; border-radius: {s5}px; min-height: {s30}px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QSlider::groove:horizontal { height: {s6}px; background: #e2e8f0; border-radius: {s3}px; }
QSlider::sub-page:horizontal { background: #4f46e5; border-radius: {s3}px; }
QSlider::handle:horizontal { background: #ffffff; border: 2px solid #4f46e5; width: {s18}px; height: {s18}px; margin: -{s8}px 0; border-radius: {s10}px; }
QFrame#previewBox { background: #f8fafc; border: 1px dashed #cbd5e1; border-radius: {s12}px; }
QPushButton#dialogButton { background: #f1f5f9; color: #475569; border: none; border-radius: {s10}px; padding: {s9}px {s16}px; font-size: {s12}px; font-weight: 600; }
QPushButton#dialogButton:hover { background: #e2e8f0; }
QPushButton#dialogPrimary { background: #4f46e5; color: #ffffff; border: none; border-radius: {s10}px; padding: {s9}px {s18}px; font-size: {s12}px; font-weight: 700; }
QPushButton#dialogPrimary:hover { background: #4338ca; }
QPushButton#dialogPrimary:disabled { background: #c7d2fe; }
QLabel#statusOk { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; border-radius: {s10}px; padding: {s9}px {s12}px; font-size: {s12}px; }
QLabel#statusWarn { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; border-radius: {s10}px; padding: {s9}px {s12}px; font-size: {s12}px; }
QFrame#acqCard { background: #eef2ff; border: 1px solid #c7d2fe; border-radius: {s16}px; }
QLabel#acqTitle { color: #1e3a8a; font-size: {s14}px; font-weight: 700; }
QLabel#acqBody { color: #475569; font-size: {s12}px; }
QLabel#acqSource { color: #64748b; font-size: {s11}px; }
QComboBox { background: #f8fafc; color: #1e293b; border: 1px solid #cbd5e1; border-radius: {s9}px; padding: {s5}px {s9}px; font-size: {s12}px; }
QComboBox:hover { border-color: #818cf8; }
QComboBox:focus { border-color: #6366f1; background: #ffffff; }
QComboBox::drop-down { border: none; width: {s22}px; }
QComboBox QAbstractItemView { background: #ffffff; color: #1e293b; border: 1px solid #cbd5e1; outline: 0; selection-background-color: #e0e7ff; selection-color: #1e1b4b; }
)QSS";
    QString css = QString::fromUtf8(tpl);
    QRegularExpression re(QStringLiteral("\\{s(\\d+)\\}"));
    QString out;
    int last = 0;
    auto it = re.globalMatch(css);
    while (it.hasNext()) {
        auto m = it.next();
        out += css.mid(last, m.capturedStart() - last);
        double v = m.captured(1).toDouble() * scale;
        out += QString::number(qMax(1, int(std::lround(v))));
        last = m.capturedEnd();
    }
    out += css.mid(last);
    // ---- dark palette: remap the light palette tokens in one pass ----
    if (dark) {
        css = out;
        css.replace(QStringLiteral("background: #ffffff;"), QStringLiteral("background: __SURFACE1__;"));
        css.replace(QStringLiteral("background: #f8fafc;"), QStringLiteral("background: __SURFACE2__;"));
        css.replace(QStringLiteral("background: #0f172a;"), QStringLiteral("background: __TOOLTIP__;"));
        static const QHash<QString, QString> remap = {
            {"#1e293b", "#e2e8f0"}, {"#0f172a", "#f1f5f9"}, {"#f1f5f9", "#0b1220"},
            {"#e2e8f0", "#334155"}, {"#64748b", "#94a3b8"}, {"#475569", "#cbd5e1"}, {"#94a3b8", "#8296b0"},
            {"#cbd5e1", "#475569"}, {"#eef2ff", "#1e1b4b"}, {"#e0e7ff", "#312e81"}, {"#4338ca", "#a5b4fc"},
            {"#c7d2fe", "#4f46e5"}, {"#3730a3", "#c7d2fe"}, {"#ecfdf5", "#052e2b"}, {"#047857", "#34d399"}, {"#1e3a8a", "#bfdbfe"},
            {"#a7f3d0", "#065f46"}, {"#fffbeb", "#3b1d06"}, {"#b45309", "#fbbf24"}, {"#fde68a", "#92400e"},
            {"#f1f5f9", "#0b1220"}, {"#111827", "#111827"}, {"#1e1b4b", "#e0e7ff"},
        };
        QRegularExpression hex(QStringLiteral("#[0-9a-fA-F]{6}"));
        QString mapped; int lastPos = 0; auto hit = hex.globalMatch(css);
        while (hit.hasNext()) { auto m = hit.next(); mapped += css.mid(lastPos, m.capturedStart() - lastPos);
            QString v = m.captured(); mapped += remap.value(v.toLower(), v); lastPos = m.capturedEnd(); }
        mapped += css.mid(lastPos);
        mapped.replace(QStringLiteral("__SURFACE1__"), QStringLiteral("#111827"));
        mapped.replace(QStringLiteral("__SURFACE2__"), QStringLiteral("#0f172a"));
        mapped.replace(QStringLiteral("__TOOLTIP__"), QStringLiteral("#e2e8f0"));
        // QToolTip color should be dark after remap of #f8fafc? it stays light; force readable pair
        mapped.replace(QStringLiteral("QToolTip { background: #e2e8f0; color: #f8fafc;"), QStringLiteral("QToolTip { background: #e2e8f0; color: #0f172a;"));
        return mapped;
    }
    return out;
}

inline void fbcApplyTheme(double scale, bool dark = false) {
    fbcDarkRef() = dark;
    QFont font(QStringLiteral("Microsoft YaHei UI"));
    font.setPointSizeF(9.6 * scale);
    font.setStyleStrategy(QFont::PreferAntialias);
    qApp->setFont(font);
    qApp->setStyleSheet(fbcThemeCss(scale, dark));
}
