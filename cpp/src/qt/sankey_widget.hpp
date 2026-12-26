// Native Qt flow (Sankey-style) diagram for a plan result.
// Restores the lost Python sankey view as an interactive prototype tab (no external deps).
#pragma once
#include "theme.hpp"
#include "pack.hpp"
#include <QMouseEvent>
#include <QPainter>
#include <QToolTip>
#include <cmath>
#include <functional>
#include <map>
#include <memory>
#include <set>
#include <vector>

class SankeyWidget : public QWidget {
public:
    explicit SankeyWidget(const PackData* pack, QWidget* parent = nullptr)
        : QWidget(parent), m_pack(pack) { setMouseTracking(true); setAttribute(Qt::WA_Hover, true); }
    void setUiScale(double s) { m_scale = s; }
    int nodeCount() const { return int(m_nodes.size()); }
    int edgeCount() const { return int(m_edges.size()); }

    void setPlan(const fbc::PlanResult& res) {
        m_nodes.clear(); m_edges.clear();
        const fbc::Recipes& recipes = m_pack->recipes;
        fbc::Counts all = res.all_builds();
        auto visited = std::make_shared<std::set<std::string>>();
        std::map<std::string,int> rMemo, uMemo;
        std::function<int(const std::string&)> rDepth, uDepth;
        uDepth = [&](const std::string& uid) -> int {
            auto m = uMemo.find(uid); if (m != uMemo.end()) return m->second;
            auto it = recipes.find(uid); if (it == recipes.end()) return 0;
            int d = 0; bool any = false;
            for (const auto& inp : it->second.input) { any = true; d = std::max(d, rDepth(inp.first) + 1); }
            if (!any) d = 0;
            uMemo[uid] = d; return d;
        };
        rDepth = [&](const std::string& r) -> int {
            auto m = rMemo.find(r); if (m != rMemo.end()) return m->second;
            if (visited->count(r)) return 0;
            fbc::Producers::const_iterator pit = m_pack->producers.find(r);
            if (pit == m_pack->producers.end()) { rMemo[r] = 0; return 0; }
            std::string chosen;
            for (const auto& cand : pit->second) if (all.count(cand) && all.at(cand) > 0) { chosen = cand; break; }
            if (chosen.empty()) { rMemo[r] = 0; return 0; }
            visited->insert(r); int d = uDepth(chosen) + 1; visited->erase(r);
            rMemo[r] = d; return d;
        };
        // create nodes
        for (const auto& kv : all) {
            if (kv.second <= 0) continue;
            auto rit = recipes.find(kv.first); if (rit == recipes.end()) continue;
            SankeyNode u; u.id = QStringLiteral("U:") + QString::fromStdString(kv.first); u.unit = true;
            u.col = uDepth(kv.first); u.label = m_pack->unitName(QString::fromStdString(kv.first));
            u.sub = QStringLiteral("×%1 座").arg(kv.second);
            u.color = QColor(fbcC(QStringLiteral("#2563eb"), QStringLiteral("#3b82f6")));
            m_nodes.push_back(u);
            for (const auto& inp : rit->second.input) addResource(inp.first, rDepth(inp.first));
            for (const auto& out : rit->second.output) addResource(out.first, rDepth(out.first));
        }
        auto findNode = [&](const QString& id) -> int { for (int i = 0; i < int(m_nodes.size()); ++i) if (m_nodes[i].id == id) return i; return -1; };
        for (const auto& kv : all) {
            if (kv.second <= 0) continue;
            auto rit = recipes.find(kv.first); if (rit == recipes.end()) continue;
            int ui = findNode(QStringLiteral("U:") + QString::fromStdString(kv.first)); if (ui < 0) continue;
            for (const auto& inp : rit->second.input) { int ri = findNode(QStringLiteral("R:") + QString::fromStdString(inp.first)); if (ri >= 0 && inp.second * kv.second > 0) m_edges.push_back({ri, ui, inp.second * kv.second}); }
            for (const auto& out : rit->second.output) { int ri = findNode(QStringLiteral("R:") + QString::fromStdString(out.first)); if (ri >= 0 && out.second * kv.second > 0) m_edges.push_back({ui, ri, out.second * kv.second}); }
        }
        m_maxFlow = 0.0; for (const auto& e : m_edges) m_maxFlow = std::max(m_maxFlow, e.value);
        relayout();
    }

protected:
    void paintEvent(QPaintEvent*) override {
        QPainter p(this); p.setRenderHint(QPainter::Antialiasing, true);
        if (m_nodes.empty()) {
            p.setPen(QColor(fbcC(QStringLiteral("#64748b"), QStringLiteral("#94a3b8"))));
            p.drawText(rect(), Qt::AlignCenter, QStringLiteral("当前方案不需要新建任何产线"));
            return;
        }
        // column captions
        QFont capFont = font(); capFont.setPixelSize(px(11)); capFont.setBold(true); p.setFont(capFont);
        p.setPen(QColor(fbcC(QStringLiteral("#64748b"), QStringLiteral("#94a3b8"))));
        for (const auto& kv : m_colTitle) p.drawText(QRectF(kv.first * m_colStep, px(4), m_nodeW, px(18)), Qt::AlignCenter, kv.second);
        // links
        std::vector<double> outUsed(m_nodes.size(), 0.0), inUsed(m_nodes.size(), 0.0);
        for (const auto& e : m_edges) {
            const SankeyNode& a = m_nodes[e.from]; const SankeyNode& b = m_nodes[e.to];
            if (a.totalOut <= 0 || b.totalIn <= 0) continue;
            double y1 = a.y + a.h * (outUsed[e.from] + e.value * 0.5) / a.totalOut;
            double y2 = b.y + b.h * (inUsed[e.to] + e.value * 0.5) / b.totalIn;
            outUsed[e.from] += e.value; inUsed[e.to] += e.value;
            double x1 = a.x + a.w, x2 = b.x;
            QPainterPath path; path.moveTo(x1, y1);
            double dx = (x2 - x1) * 0.48;
            path.cubicTo(x1 + dx, y1, x2 - dx, y2, x2, y2);
            QColor c = a.color; c.setAlpha(fbcDarkRef() ? 95 : 72);
            double w = px(1.6) + (m_maxFlow > 0 ? (e.value / m_maxFlow) * px(12) : 0);
            QPen pen(c, w, Qt::SolidLine, Qt::RoundCap); p.setPen(pen); p.setBrush(Qt::NoBrush); p.drawPath(path);
        }
        // nodes
        for (const auto& n : m_nodes) {
            QRectF r(n.x, n.y, n.w, n.h);
            QColor shadow(15, 23, 42, fbcDarkRef() ? 80 : 24);
            p.setPen(Qt::NoPen); p.setBrush(shadow); p.drawRoundedRect(r.translated(0, px(2)), px(11), px(11));
            p.setBrush(n.color); p.drawRoundedRect(r, px(11), px(11));
            QFont f = font(); f.setPixelSize(px(12)); f.setBold(true); p.setFont(f); p.setPen(Qt::white);
            QFontMetrics fm(f); QString label = fm.elidedText(n.label, Qt::ElideRight, int(r.width() - px(16)));
            p.drawText(QRectF(r.x() + px(8), r.y() + px(4), r.width() - px(16), px(18)), Qt::AlignVCenter | Qt::AlignLeft, label);
            QFont sf = font(); sf.setPixelSize(px(10)); sf.setBold(false); p.setFont(sf); p.setPen(QColor(255, 255, 255, 225));
            QString sub = fm.elidedText(n.sub, Qt::ElideRight, int(r.width() - px(16)));
            p.drawText(QRectF(r.x() + px(8), r.y() + r.height() - px(20), r.width() - px(16), px(16)), Qt::AlignVCenter | Qt::AlignLeft, sub);
        }
    }
    void resizeEvent(QResizeEvent* e) override { QWidget::resizeEvent(e); relayout(); }
    void mouseMoveEvent(QMouseEvent* e) override {
        for (const auto& n : m_nodes) if (QRectF(n.x, n.y, n.w, n.h).contains(e->pos())) { QToolTip::showText(e->globalPosition().toPoint(), n.tooltip, this); return; }
        QToolTip::hideText();
    }

private:
    struct SankeyNode { QString id, label, sub, tooltip; bool unit = false; int col = 0; double x = 0, y = 0, w = 0, h = 0, totalIn = 0, totalOut = 0; QColor color; };
    struct SankeyEdge { int from = 0, to = 0; double value = 0; };
    int px(double v) const { return qMax(1, int(std::lround(v * m_scale))); }
    void addResource(const std::string& rid, int col) {
        QString id = QStringLiteral("R:") + QString::fromStdString(rid);
        for (const auto& n : m_nodes) if (n.id == id) return;
        SankeyNode r; r.id = id; r.col = col; r.label = m_pack->itemName(QString::fromStdString(rid));
        int cat = m_pack->category.value(QString::fromStdString(rid), -1);
        if (cat == CatNatural) r.color = QColor(fbcC(QStringLiteral("#0f766e"), QStringLiteral("#0d9488")));
        else if (cat == CatIntermediate) r.color = QColor(fbcC(QStringLiteral("#4f46e5"), QStringLiteral("#6366f1")));
        else if (cat == CatMachine) r.color = QColor(fbcC(QStringLiteral("#475569"), QStringLiteral("#64748b")));
        else r.color = QColor(fbcC(QStringLiteral("#b45309"), QStringLiteral("#d97706")));
        r.unit = false; m_nodes.push_back(r);
    }
    void relayout() {
        if (m_nodes.empty()) return;
        const int n = int(m_nodes.size());
        for (auto& nd : m_nodes) { nd.totalIn = 0; nd.totalOut = 0; nd.x = 0; nd.y = 0; }
        for (const auto& e : m_edges) { m_nodes[e.from].totalOut += e.value; m_nodes[e.to].totalIn += e.value; }
        for (auto& nd : m_nodes) {
            double tot = std::max(nd.totalIn, nd.totalOut);
            nd.tooltip = nd.unit ? QStringLiteral("%1\n%2 · 每周期产出投入按额定产能估算").arg(nd.label, nd.sub) : QStringLiteral("%1\n每周期流量：%2（输入 %3 / 输出 %4）").arg(nd.label, fbcFmtNum(tot), fbcFmtNum(nd.totalIn), fbcFmtNum(nd.totalOut));
            nd.sub = nd.unit ? nd.sub : QStringLiteral("%1 /周期").arg(fbcFmtNum(tot));
        }
        int maxCol = 0; std::map<int,std::vector<int>> cols;
        for (int i = 0; i < n; ++i) { cols[m_nodes[i].col].push_back(i); maxCol = std::max(maxCol, m_nodes[i].col); }
        m_nodeW = px(124); m_nodeH = px(42); m_colStep = px(160);
        int maxRows = 0; for (auto& kv : cols) { maxRows = std::max(maxRows, int(kv.second.size())); std::stable_sort(kv.second.begin(), kv.second.end(), [&](int a, int b) { return m_nodes[a].id < m_nodes[b].id; }); }
        const int vgap = px(11);
        int needH = px(30) + maxRows * m_nodeH + (maxRows - 1) * vgap + px(18);
        int needW = px(14) + (maxCol + 1) * m_nodeW + maxCol * (m_colStep - m_nodeW) + px(14);
        if (minimumWidth() != needW || minimumHeight() != needH) setMinimumSize(needW, needH);
        int H = qMax(height(), needH);
        for (auto& kv : cols) {
            int c = kv.first; auto& ids = kv.second; int cnt = int(ids.size());
            int totalH = cnt * m_nodeH + (cnt - 1) * vgap;
            int y0 = px(30) + qMax(0, (H - px(30) - px(18) - totalH) / 2);
            for (int j = 0; j < cnt; ++j) {
                SankeyNode& nd = m_nodes[ids[j]];
                nd.w = m_nodeW; nd.h = m_nodeH; nd.x = px(14) + c * m_colStep; nd.y = y0 + j * (m_nodeH + vgap);
            }
        }
        m_colTitle.clear();
        for (int c = 0; c <= maxCol; ++c) {
            bool hasUnit = false, hasRes = false;
            for (const auto& nd : m_nodes) if (nd.col == c) { if (nd.unit) hasUnit = true; else hasRes = true; }
            if (hasUnit && !hasRes) m_colTitle[c] = QStringLiteral("建筑 / 产线");
            else if (hasRes && !hasUnit) m_colTitle[c] = (c == 0 ? QStringLiteral("原料 / 资源") : (c >= maxCol ? QStringLiteral("产出") : QStringLiteral("物料")));
            else m_colTitle[c] = QStringLiteral("资源 / 产线");
        }
    }
    const PackData* m_pack;
    double m_scale = 1.0;
    std::vector<SankeyNode> m_nodes;
    std::vector<SankeyEdge> m_edges;
    std::map<int, QString> m_colTitle;
    double m_maxFlow = 0.0;
    int m_nodeW = 124, m_nodeH = 42, m_colStep = 160;
};
