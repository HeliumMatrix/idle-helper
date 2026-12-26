// JSON pack loader + display helpers + resource lookup for the Qt prototype.
#pragma once
#include "../core.hpp"
#include <QColor>
#include <QDir>
#include <QFile>
#include <QFont>
#include <QHash>
#include <QIcon>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLinearGradient>
#include <QMap>
#include <QPainter>
#include <QPainterPath>
#include <QPixmap>
#include <QSet>
#include <QString>
#include <QVector>
#include <cmath>

enum ItemCategory { CatFinal = 0, CatIntermediate = 1, CatRaw = 2 };

struct ItemInfo {
    QString id, zh, en;
    bool hasZh = false;
    QString primary() const {
        if (hasZh) return zh;
        if (!en.isEmpty()) return en;
        if (!zh.isEmpty()) return zh;
        return id;
    }
};

struct UnitInfo {
    QString id, building, labelZh, labelEn, label;
    QString display() const { return !label.isEmpty() ? label : id; }
};

inline bool fbcContainsCjk(const QString& s) {
    for (const QChar ch : s) {
        ushort u = ch.unicode();
        if ((u >= 0x3400 && u <= 0x9fff) || (u >= 0xf900 && u <= 0xfaff)) return true;
    }
    return false;
}

struct PackData {
    QString key, title, tabTitle;
    QMap<QString, ItemInfo> items;
    QMap<QString, UnitInfo> units;
    QMap<QString, int> category;
    QSet<QString> usedAsInput;
    fbc::Recipes recipes;
    fbc::Producers producers;
    QString root;

    const ItemInfo& info(const QString& id) const {
        static const ItemInfo empty;
        auto it = items.find(id);
        return it == items.end() ? empty : it.value();
    }
    QString itemName(const QString& id) const {
        const ItemInfo& i = info(id);
        QString n = i.primary();
        return n.isEmpty() ? id : n;
    }
    QString unitName(const QString& uid) const {
        auto it = units.find(uid);
        return it == units.end() ? uid : it.value().display();
    }
    int countCategory(int cat) const {
        int n = 0;
        for (auto it = category.constBegin(); it != category.constEnd(); ++it) if (it.value() == cat) ++n;
        return n;
    }
    int localizedCount() const {
        int n = 0;
        for (auto it = items.constBegin(); it != items.constEnd(); ++it) if (it.value().hasZh) ++n;
        return n;
    }
};

inline QString fbcFmtNum(double v) {
    if (!std::isfinite(v)) return QStringLiteral("—");
    double r = std::round(v);
    if (std::fabs(v - r) < 1e-6) return QString::number((qlonglong)std::llround(r));
    QString s = QString::number(v, 'f', 3);
    while (s.endsWith('0')) s.chop(1);
    if (s.endsWith('.')) s.chop(1);
    return s;
}

inline QString fbcCategoryTitle(int cat, bool rawIsInput) {
    if (cat == CatFinal) return QStringLiteral("成品");
    if (cat == CatIntermediate) return QStringLiteral("中间产物");
    return rawIsInput ? QStringLiteral("原材料") : QStringLiteral("暂无配方");
}

inline QPixmap fbcMakeBadge(const QString& seedText, const QString& glyphText, int size) {
    QPixmap pm(size, size);
    pm.fill(Qt::transparent);
    QPainter p(&pm);
    p.setRenderHint(QPainter::Antialiasing, true);
    int hue = int(qHash(seedText) % 360);
    QLinearGradient g(0, 0, size, size);
    g.setColorAt(0.0, QColor::fromHsv(hue, 155, 238));
    g.setColorAt(1.0, QColor::fromHsv((hue + 32) % 360, 185, 176));
    p.setPen(Qt::NoPen);
    p.setBrush(g);
    double r = size * 0.27;
    p.drawRoundedRect(QRectF(0, 0, size, size), r, r);
    QFont f(QStringLiteral("Microsoft YaHei UI"));
    f.setPixelSize(qMax(10, int(size * 0.46)));
    f.setBold(true);
    p.setFont(f);
    p.setPen(Qt::white);
    QString glyph = glyphText.trimmed().isEmpty() ? QStringLiteral("?") : glyphText.trimmed().left(1).toUpper();
    p.drawText(QRect(0, 0, size, size), Qt::AlignCenter, glyph);
    return pm;
}

inline QString fbcIconFile(const PackData& pack, const QString& itemId) {
    Q_UNUSED(pack);
    return itemId;
}

inline QIcon fbcItemIcon(const PackData& pack, const QString& itemId, int size) {
    QString file = fbcIconFile(pack, itemId);
    QString path = QDir(pack.root).filePath(QStringLiteral("icons/%1/%2.png").arg(pack.key, file));
    QPixmap src(path);
    if (!src.isNull()) {
        QPixmap scaled = src.scaled(size, size, Qt::KeepAspectRatio, Qt::SmoothTransformation);
        return QIcon(scaled);
    }
    return QIcon(fbcMakeBadge(itemId, pack.itemName(itemId), size));
}

inline QIcon fbcGameIcon(const QString& root, const QString& key, int size) {
    QString path = QDir(root).filePath(QStringLiteral("icons/games/%1.png").arg(key));
    QPixmap src(path);
    if (!src.isNull()) return QIcon(src.scaled(size, size, Qt::KeepAspectRatio, Qt::SmoothTransformation));
    QString label = key.left(1).toUpper();
    if (key == QStringLiteral("cividle")) label = QStringLiteral("C");
    return QIcon(fbcMakeBadge(key, label, size));
}

inline fbc::Amounts fbcReadAmounts(const QJsonValue& v) {
    fbc::Amounts out;
    if (!v.isObject()) return out;
    QJsonObject o = v.toObject();
    for (auto it = o.constBegin(); it != o.constEnd(); ++it) {
        if (it.value().isDouble()) out[it.key().toStdString()] = it.value().toDouble();
    }
    return out;
}

inline bool fbcLoadPack(const QString& root, const QString& key, PackData& pack, QString* error) {
    QFile f(QDir(root).filePath(QStringLiteral("packs/%1.json").arg(key)));
    if (!f.open(QIODevice::ReadOnly)) { if (error) *error = QStringLiteral("无法打开 %1").arg(f.fileName()); return false; }
    QJsonParseError pe;
    QJsonDocument doc = QJsonDocument::fromJson(f.readAll(), &pe);
    if (pe.error != QJsonParseError::NoError || !doc.isObject()) {
        if (error) *error = QStringLiteral("JSON 解析失败：%1 (%2)").arg(f.fileName(), pe.errorString());
        return false;
    }
    QJsonObject rootObj = doc.object();
    pack.key = key;
    pack.title = rootObj.value(QStringLiteral("title")).toString(key);
    pack.tabTitle = pack.title;
    if (key == QStringLiteral("sample")) pack.tabTitle = QStringLiteral("示例");
    if (key == QStringLiteral("cividle") && pack.tabTitle.isEmpty()) pack.tabTitle = QStringLiteral("CivIdle");
    pack.root = root;

    QJsonObject itemsObj = rootObj.value(QStringLiteral("items")).toObject();
    for (auto it = itemsObj.constBegin(); it != itemsObj.constEnd(); ++it) {
        QJsonObject o = it.value().toObject();
        ItemInfo info;
        info.id = it.key();
        info.zh = o.value(QStringLiteral("zh")).toString();
        info.en = o.value(QStringLiteral("en")).toString();
        info.hasZh = !info.zh.isEmpty() && fbcContainsCjk(info.zh);
        pack.items.insert(info.id, info);
    }
    QJsonArray unitsArr = rootObj.value(QStringLiteral("units")).toArray();
    for (const QJsonValue& uv : unitsArr) {
        QJsonObject o = uv.toObject();
        QString id = o.value(QStringLiteral("id")).toString();
        if (id.isEmpty()) continue;
        UnitInfo ui;
        ui.id = id;
        ui.building = o.value(QStringLiteral("building")).toString();
        ui.labelZh = o.value(QStringLiteral("label_zh")).toString();
        ui.labelEn = o.value(QStringLiteral("label_en")).toString();
        ui.label = !ui.labelZh.isEmpty() ? ui.labelZh : (!ui.labelEn.isEmpty() ? ui.labelEn : id);
        pack.units.insert(id, ui);
        fbc::Recipe rec;
        rec.input = fbcReadAmounts(o.value(QStringLiteral("input")));
        rec.output = fbcReadAmounts(o.value(QStringLiteral("output")));
        rec.construction = fbcReadAmounts(o.value(QStringLiteral("construction")));
        rec.power = o.value(QStringLiteral("power")).toDouble(0.0);
        pack.recipes[id.toStdString()] = rec;
    }
    pack.producers = fbc::build_producers(pack.recipes);
    for (const auto& kv : pack.recipes) {
        for (const auto& inp : kv.second.input) pack.usedAsInput.insert(QString::fromStdString(inp.first));
    }
    for (auto it = pack.items.constBegin(); it != pack.items.constEnd(); ++it) {
        const QString& id = it.key();
        std::string sid = id.toStdString();
        auto p = pack.producers.find(sid);
        bool hasProducer = p != pack.producers.end() && !p->second.empty();
        bool used = pack.usedAsInput.contains(id);
        int cat = !hasProducer ? CatRaw : (used ? CatIntermediate : CatFinal);
        pack.category.insert(id, cat);
    }
    return true;
}

inline QString fbcDefaultTarget(const PackData& pack) {
    for (auto it = pack.items.constBegin(); it != pack.items.constEnd(); ++it) {
        if (pack.category.value(it.key()) == CatFinal && it.value().hasZh) return it.key();
    }
    for (auto it = pack.items.constBegin(); it != pack.items.constEnd(); ++it) {
        if (pack.category.value(it.key()) == CatFinal) return it.key();
    }
    for (auto it = pack.items.constBegin(); it != pack.items.constEnd(); ++it) {
        if (pack.category.value(it.key()) != CatRaw) return it.key();
    }
    return pack.items.isEmpty() ? QString() : pack.items.firstKey();
}
