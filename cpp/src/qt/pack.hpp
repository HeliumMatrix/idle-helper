// JSON pack loader + display helpers + resource lookup for the Qt prototype.
#pragma once
#include "../core.hpp"
#include <QColor>
#include <QDir>
#include <QFile>
#include <QFont>
#include <QHash>
#include <QIcon>
#include <QImage>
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

// Categories are a guidance heuristic, not official game data:
// Final = stage targets (explicit list) or outputs not consumed as an input; Intermediate = consumed or known unfinished-chain intermediates;
// Natural = raw resources/natural blocks; Machine = placeable buildings/machines; NoRecipe = neither produced nor consumed.
enum ItemCategory { CatFinal = 0, CatIntermediate = 1, CatNatural = 2, CatNoRecipe = 3, CatMachine = 4, CatSpecial = 5 };

struct ItemInfo {
    QString id, zh, en;
    bool hasZh = false;
    bool zhFromOfficialWiki = false;
    QString sourceCategory;   // optional category label from upstream dataset (e.g. Endfield endfield_category)
    bool isBaseResource = false;
    int categoryOverride = -1;   // optional explicit per-game category from pack data / knowledge overrides
    QString zhSourceTitle;
    int zhSourceRevision = 0;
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
    QString key, title, tabTitle, variant, planet;
    QString group;          // tabs with the same group (planets / recipe books / mods of one game) can merge into one tab
    QString groupTitle;     // label used for the merged tab
    QString variantLabel;   // label shown in the merged tab's recipe-book switcher
    QString dataVersion;
    bool hasPowerModel = true;
    bool hasConstructionModel = true;
    QStringList notes;   // upstream provenance / scope notes shown in the in-app data-source dialog
    QMap<QString, ItemInfo> items;
    QMap<QString, UnitInfo> units;
    QMap<QString, int> category;
    QSet<QString> usedAsInput;
    QSet<QString> buildingIds;
    fbc::Recipes recipes;
    fbc::Producers producers;
    QString root;
    mutable QHash<QString, QIcon> iconCache;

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
    // Per-game category wording: each game has its own natural resources / facilities / stage goals.
    QString categoryTitle(int cat) const {
        const bool mdt = (key == QStringLiteral("mindustry"));
        const bool endf = (key == QStringLiteral("endfield"));
        const bool dsp = (key == QStringLiteral("dsp"));
        const bool foundry = (key == QStringLiteral("foundry"));
        switch (cat) {
        case CatFinal:
            if (dsp) return QStringLiteral("最终产物 / 科研矩阵（阶段目标）");
            if (foundry) return QStringLiteral("成品 / 最终产物");
            return QStringLiteral("最终产物 / 阶段目标");
        case CatIntermediate:
            if (dsp) return QStringLiteral("中间产物 / 材料与部件");
            if (foundry) return QStringLiteral("中间产物 / 半成品");
            return QStringLiteral("中间产物");
        case CatNatural:
            if (mdt) return QStringLiteral("自然资源（自然方块）");
            if (endf) return QStringLiteral("自然资源（野生 / 种植 / 抽取）");
            if (dsp) return QStringLiteral("自然资源（矿物 / 流体 / 采集物）");
            if (foundry) return QStringLiteral("自然资源（矿石 / 液体 / 气体）");
            return QStringLiteral("自然资源");
        case CatMachine:
            if (endf) return QStringLiteral("设施与建筑");
            if (dsp) return QStringLiteral("建筑 / 物流 / 电力设施");
            if (foundry) return QStringLiteral("建筑与机器");
            return QStringLiteral("建筑与机器");
        case CatSpecial:
            if (dsp) return QStringLiteral("特殊获取（黑雾矩阵，不可合成）");
            return QStringLiteral("特殊获取（不可合成）");
        default:
            return QStringLiteral("暂无配方");
        }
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
    Q_UNUSED(rawIsInput);
    if (cat == CatFinal) return QStringLiteral("最终产物 / 阶段目标");
    if (cat == CatIntermediate) return QStringLiteral("中间产物");
    if (cat == CatNatural) return QStringLiteral("自然资源");
    if (cat == CatMachine) return QStringLiteral("建筑与机器");
    if (cat == CatSpecial) return QStringLiteral("特殊获取（不可合成）");
    return QStringLiteral("暂无配方");
}

inline int fbcParseCategory(const QString& s) {
    const QString v = s.trimmed().toLower();
    if (v == QStringLiteral("final") || v == QStringLiteral("finished")) return CatFinal;
    if (v == QStringLiteral("intermediate")) return CatIntermediate;
    if (v == QStringLiteral("natural") || v == QStringLiteral("raw")) return CatNatural;
    if (v == QStringLiteral("machine") || v == QStringLiteral("building")) return CatMachine;
    if (v == QStringLiteral("special")) return CatSpecial;
    if (v == QStringLiteral("norecipe") || v == QStringLiteral("none")) return CatNoRecipe;
    return -1;
}

inline bool fbcIsStageTarget(const QString& packKey, const QString& id) {
    // DSP: six research matrices + Dark Fog matrix (the seventh matrix) are game-stage goals.
    if (packKey == QStringLiteral("dsp")) {
        return id == QStringLiteral("6001") || id == QStringLiteral("6002") || id == QStringLiteral("6003") || id == QStringLiteral("6004") || id == QStringLiteral("6005") || id == QStringLiteral("6006");
    }
    return false;
}

// DSP research matrices form a six-level progression; 5201 Dark Fog matrix is NOT a craftable stage target.
inline int fbcStageLevel(const QString& packKey, const QString& id) {
    if (packKey != QStringLiteral("dsp")) return 0;
    static const QHash<QString, int> levels = {{"6001", 1}, {"6002", 2}, {"6003", 3}, {"6004", 4}, {"6005", 5}, {"6006", 6}};
    return levels.value(id, 0);
}

inline bool fbcIsMindustryNatural(const QString& id) {
    static const QSet<QString> natural = {"coal", "copper", "lead", "liquid-water", "titanium", "sand", "thorium", "beryllium", "tungsten", "liquid-oil"};
    return natural.contains(id);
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

inline QPixmap fbcComposeDspTile(const QString& seed, const QImage& glyph, int size) {
    // DSP's extracted sprites are pure-white line art on transparent background.
    // Real in-game item buttons put such glyphs on a colored rounded tile; compose that tile at runtime.
    const int big = qMax(size * 4, 128);
    QPixmap tile(big, big);
    tile.fill(Qt::transparent);
    QPainter p(&tile);
    p.setRenderHint(QPainter::Antialiasing, true);
    int hue = int(qHash(QStringLiteral("dsp:%1").arg(seed)) % 360);
    // keep tiles in a vivid blue/teal/violet family with per-item hue variation
    int h1 = 205 + (hue % 95);
    if (h1 > 359) h1 -= 360;
    QLinearGradient g(0, 0, big, big);
    g.setColorAt(0.0, QColor::fromHsv(h1, 170, 242));
    g.setColorAt(1.0, QColor::fromHsv((h1 + 24) % 360, 205, 168));
    QPainterPath path;
    path.addRoundedRect(QRectF(0, 0, big, big), big * 0.23, big * 0.23);
    p.fillPath(path, g);
    // soft top highlight
    QLinearGradient hl(0, 0, 0, big);
    hl.setColorAt(0.0, QColor(255, 255, 255, 70));
    hl.setColorAt(0.45, QColor(255, 255, 255, 0));
    p.fillPath(path, hl);
    int glyphSide = int(big * 0.70);
    QImage scaled = glyph.scaled(glyphSide, glyphSide, Qt::KeepAspectRatio, Qt::SmoothTransformation);
    int gx = (big - scaled.width()) / 2;
    int gy = (big - scaled.height()) / 2;
    p.drawImage(gx, gy, scaled);
    p.end();
    return tile.scaled(size, size, Qt::KeepAspectRatio, Qt::SmoothTransformation);
}

inline QIcon fbcItemIconUncached(const PackData& pack, const QString& itemId, int size) {
    auto tryIconFile = [&](const QString& key) -> QIcon {
        QString path = QDir(pack.root).filePath(QStringLiteral("icons/%1/%2.png").arg(pack.key, key));
        if (pack.key == QStringLiteral("dsp")) {
            QImage img(path);
            if (!img.isNull()) {
                double graySum = 0.0; int opaque = 0;
                for (int y = 0; y < img.height(); y += 2) for (int x = 0; x < img.width(); x += 2) {
                    QRgb c = img.pixel(x, y);
                    if (qAlpha(c) > 100) { graySum += qGray(c); ++opaque; }
                }
                if (opaque > 0 && graySum / opaque > 235.0) return QIcon(fbcComposeDspTile(key, img, size));
            }
        }
        QPixmap src(path);
        if (!src.isNull()) return QIcon(src.scaled(size, size, Qt::KeepAspectRatio, Qt::SmoothTransformation));
        return QIcon();
    };
    // Units in result tables/Sankey: prefer machine/building icon, then primary output product icon, then a readable badge.
    if (pack.units.contains(itemId)) {
        const UnitInfo& ui = pack.units.value(itemId);
        QIcon ic = tryIconFile(ui.building);
        if (!ic.isNull()) return ic;
        auto rit = pack.recipes.find(itemId.toStdString());
        if (rit != pack.recipes.end()) {
            for (const auto& out : rit->second.output) {
                QString oid = QString::fromStdString(out.first);
                ic = tryIconFile(oid);
                if (!ic.isNull()) return ic;
            }
        }
        return QIcon(fbcMakeBadge(itemId, ui.display(), size));
    }
    QIcon ic = tryIconFile(itemId);
    if (!ic.isNull()) return ic;
    return QIcon(fbcMakeBadge(itemId, pack.itemName(itemId), size));
}
inline QIcon fbcItemIcon(const PackData& pack, const QString& itemId, int size) {
    // Decoding/scaling PNGs on every keystroke was unnecessary; cache by pack variant + icon key + logical size.
    const QString cacheKey = (pack.variant.isEmpty() ? pack.key : pack.variant) + QLatin1Char('|') + itemId + QLatin1Char('|') + QString::number(size);
    auto hit = pack.iconCache.constFind(cacheKey);
    if (hit != pack.iconCache.constEnd()) return hit.value();
    QIcon ic = fbcItemIconUncached(pack, itemId, size);
    pack.iconCache.insert(cacheKey, ic);
    return ic;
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

inline bool fbcLoadPack(const QString& root, const QString& key, PackData& pack, QString* error, const QString& planetFilter = QString(), const QString& variantKey = QString()) {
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
    pack.variant = variantKey.isEmpty() ? key : variantKey;
    pack.planet = planetFilter;
    pack.title = rootObj.value(QStringLiteral("title")).toString(key);
    pack.tabTitle = pack.title;
    pack.group = rootObj.value(QStringLiteral("group")).toString();
    pack.groupTitle = rootObj.value(QStringLiteral("group_title")).toString();
    pack.variantLabel = rootObj.value(QStringLiteral("variant_label")).toString();
    if (planetFilter == QStringLiteral("serpulo")) { pack.title = QStringLiteral("Mindustry 像素工厂 · 塞普罗（Serpulo）"); pack.tabTitle = QStringLiteral("Mindustry · 塞普罗"); pack.group = QStringLiteral("mindustry"); pack.groupTitle = QStringLiteral("Mindustry 像素工厂"); pack.variantLabel = QStringLiteral("塞普罗（Serpulo）"); }
    else if (planetFilter == QStringLiteral("erekir")) { pack.title = QStringLiteral("Mindustry 像素工厂 · 埃里克尔（Erekir）"); pack.tabTitle = QStringLiteral("Mindustry · 埃里克尔"); pack.group = QStringLiteral("mindustry"); pack.groupTitle = QStringLiteral("Mindustry 像素工厂"); pack.variantLabel = QStringLiteral("埃里克尔（Erekir）"); }
    if (pack.group.isEmpty()) pack.group = key;
    if (pack.groupTitle.isEmpty()) pack.groupTitle = pack.title;
    if (pack.variantLabel.isEmpty()) pack.variantLabel = pack.tabTitle;
    if (key == QStringLiteral("endfield")) pack.tabTitle = QStringLiteral("终末地");
    if (key == QStringLiteral("sample")) pack.tabTitle = QStringLiteral("示例");
    if (key == QStringLiteral("cividle") && pack.tabTitle.isEmpty()) pack.tabTitle = QStringLiteral("CivIdle");
    pack.root = root;
    pack.dataVersion = rootObj.value(QStringLiteral("data_version")).toString();
    const QJsonObject features = rootObj.value(QStringLiteral("features")).toObject();
    if (features.contains(QStringLiteral("power"))) pack.hasPowerModel = features.value(QStringLiteral("power")).toBool(true);
    if (features.contains(QStringLiteral("construction"))) pack.hasConstructionModel = features.value(QStringLiteral("construction")).toBool(true);
    for (const QJsonValue& nv : rootObj.value(QStringLiteral("notes")).toArray()) { const QString n = nv.toString(); if (!n.isEmpty()) pack.notes << n; }

    QJsonObject itemsObj = rootObj.value(QStringLiteral("items")).toObject();
    for (auto it = itemsObj.constBegin(); it != itemsObj.constEnd(); ++it) {
        QJsonObject o = it.value().toObject();
        ItemInfo info;
        info.id = it.key();
        info.zh = o.value(QStringLiteral("zh")).toString();
        info.en = o.value(QStringLiteral("en")).toString();
        info.hasZh = !info.zh.isEmpty() && fbcContainsCjk(info.zh);
        info.sourceCategory = o.value(QStringLiteral("endfield_category")).toString();
        info.isBaseResource = o.value(QStringLiteral("is_base_resource")).toBool(false);
        info.categoryOverride = fbcParseCategory(o.value(QStringLiteral("category")).toString());
        pack.items.insert(info.id, info);
    }
    // Optional reviewed translation overrides (e.g. official wiki zh pages), kept separate from extraction data.
    QFile i18nFile(QDir(root).filePath(QStringLiteral("knowledge/i18n/%1.json").arg(key)));
    if (i18nFile.open(QIODevice::ReadOnly)) {
        QJsonParseError ipe;
        QJsonDocument idoc = QJsonDocument::fromJson(i18nFile.readAll(), &ipe);
        if (ipe.error == QJsonParseError::NoError && idoc.isObject()) {
            QJsonObject iitems = idoc.object().value(QStringLiteral("items")).toObject();
            for (auto it = iitems.constBegin(); it != iitems.constEnd(); ++it) {
                auto existing = pack.items.find(it.key());
                if (existing == pack.items.end() || existing.value().hasZh) continue;
                QJsonObject o = it.value().toObject();
                QString zh = o.value(QStringLiteral("zh")).toString();
                if (zh.isEmpty() || !fbcContainsCjk(zh)) continue;
                existing.value().zh = zh;
                existing.value().hasZh = true;
                existing.value().zhFromOfficialWiki = true;
                existing.value().zhSourceTitle = o.value(QStringLiteral("source_title")).toString();
                existing.value().zhSourceRevision = o.value(QStringLiteral("source_revision")).toInt();
            }
        }
    }
    QJsonObject buildingsObj = rootObj.value(QStringLiteral("buildings")).toObject();
    for (auto it = buildingsObj.constBegin(); it != buildingsObj.constEnd(); ++it) pack.buildingIds.insert(it.key());
    QJsonArray unitsArr = rootObj.value(QStringLiteral("units")).toArray();
    for (const QJsonValue& uv : unitsArr) {
        QJsonObject o = uv.toObject();
        QString id = o.value(QStringLiteral("id")).toString();
        if (id.isEmpty()) continue;
        if (!planetFilter.isEmpty() && o.value(QStringLiteral("planet")).toString() != planetFilter) continue;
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
    if (!planetFilter.isEmpty()) {
        // Per-planet virtual pack: keep only items referenced by that planet's recipes/construction costs.
        QSet<QString> referenced;
        for (const auto& kv : pack.recipes) {
            for (const auto& x : kv.second.input) referenced.insert(QString::fromStdString(x.first));
            for (const auto& x : kv.second.output) referenced.insert(QString::fromStdString(x.first));
            for (const auto& x : kv.second.construction) referenced.insert(QString::fromStdString(x.first));
        }
        for (auto it = pack.items.begin(); it != pack.items.end();) {
            if (!referenced.contains(it.key())) it = pack.items.erase(it); else ++it;
        }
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
        int cat;
        const QString display = it.value().primary();
        if (it.value().categoryOverride >= 0) cat = it.value().categoryOverride;   // explicit per-game category wins over heuristics
        else if (fbcIsStageTarget(pack.key, id)) cat = CatFinal;
        else if (pack.key == QStringLiteral("dsp") && id == QStringLiteral("5201")) cat = CatSpecial;  // Dark Fog matrix: no producer in data, special/non-craftable
        else if (pack.key == QStringLiteral("mindustry") && fbcIsMindustryNatural(id)) cat = CatNatural;
        else if (pack.key == QStringLiteral("endfield") && (it.value().sourceCategory == QStringLiteral("natural_resource") || it.value().sourceCategory == QStringLiteral("collection_material"))) cat = CatNatural;  // upstream official category: farmed seeds/crops/liquids plus wild resources
        else if (pack.buildingIds.contains(id)) cat = CatMachine;
        else if (!hasProducer) cat = used ? CatNatural : CatNoRecipe;
        else if (used) cat = CatIntermediate;
        else if (pack.key == QStringLiteral("foundry") && (display.contains(QStringLiteral("混合物")) || it.value().en.contains(QStringLiteral("Blend"), Qt::CaseInsensitive) || it.value().en.contains(QStringLiteral("Mixture"), Qt::CaseInsensitive))) cat = CatIntermediate;
        else cat = CatFinal;
        pack.category.insert(id, cat);
    }
    return true;
}

struct AcquisitionInfo {
    QString itemId, method, facility, notes, sourceTitle, sourceUrl, license, sourceName;
    int revision = 0;
};
using AcquisitionMap = QMap<QString, AcquisitionInfo>;

inline AcquisitionMap fbcLoadAcquisition(const QString& root, const QString& packKey) {
    AcquisitionMap out;
    QFile f(QDir(root).filePath(QStringLiteral("knowledge/acquisition/%1.json").arg(packKey)));
    if (!f.open(QIODevice::ReadOnly)) return out;
    QJsonParseError pe;
    QJsonDocument doc = QJsonDocument::fromJson(f.readAll(), &pe);
    if (pe.error != QJsonParseError::NoError || !doc.isObject()) return out;
    QJsonObject obj = doc.object();
    QString sourceName = obj.value(QStringLiteral("source_name")).toString();
    QString license = obj.value(QStringLiteral("license")).toString();
    QJsonObject items = obj.value(QStringLiteral("items")).toObject();
    for (auto it = items.constBegin(); it != items.constEnd(); ++it) {
        QJsonObject o = it.value().toObject();
        AcquisitionInfo a;
        a.itemId = it.key();
        a.method = o.value(QStringLiteral("method")).toString();
        a.facility = o.value(QStringLiteral("facility")).toString();
        a.notes = o.value(QStringLiteral("notes")).toString();
        a.sourceTitle = o.value(QStringLiteral("source_title")).toString();
        a.sourceUrl = o.value(QStringLiteral("source_url")).toString();
        a.revision = o.value(QStringLiteral("source_revision")).toInt();
        a.license = o.value(QStringLiteral("license")).toString(license);
        a.sourceName = o.value(QStringLiteral("source_name")).toString(sourceName);
        out.insert(a.itemId, a);
    }
    return out;
}

struct DeviceOption { QString building, label; double speed = 0.0; double powerKw = 0.0; QString note; QString displayLabel() const {
        QString s = label;
        if (speed > 0.0) s += QStringLiteral(" · 速度 ×%1").arg(fbcFmtNum(speed));
        if (powerKw > 0.0) s += QStringLiteral(" · %1 kW").arg(fbcFmtNum(powerKw));
        return s;
    } };
struct DeviceFamily { QString key, label; QVector<DeviceOption> options; };

inline QVector<DeviceFamily> fbcLoadDeviceFamilies(const QString& root, const QString& packKey) {
    QVector<DeviceFamily> out;
    QFile f(QDir(root).filePath(QStringLiteral("knowledge/device_tiers/%1.json").arg(packKey)));
    if (!f.open(QIODevice::ReadOnly)) return out;
    QJsonParseError pe;
    QJsonDocument doc = QJsonDocument::fromJson(f.readAll(), &pe);
    if (pe.error != QJsonParseError::NoError || !doc.isObject()) return out;
    QJsonArray arr = doc.object().value(QStringLiteral("families")).toArray();
    for (const QJsonValue& fv : arr) {
        QJsonObject fo = fv.toObject();
        DeviceFamily fam;
        fam.key = fo.value(QStringLiteral("key")).toString();
        fam.label = fo.value(QStringLiteral("label")).toString();
        QJsonArray opts = fo.value(QStringLiteral("options")).toArray();
        for (const QJsonValue& ov : opts) {
            QJsonObject oo = ov.toObject();
            DeviceOption o; o.building = oo.value(QStringLiteral("building")).toString(); o.label = oo.value(QStringLiteral("label")).toString();
            o.speed = oo.value(QStringLiteral("speed")).toDouble(0.0); o.powerKw = oo.value(QStringLiteral("power_kw")).toDouble(0.0); o.note = oo.value(QStringLiteral("note")).toString();
            if (!o.building.isEmpty()) fam.options.push_back(o);
        }
        if (!fam.options.isEmpty()) out.push_back(fam);
    }
    return out;
}

inline QString fbcDefaultTarget(const PackData& pack) {
    for (auto it = pack.items.constBegin(); it != pack.items.constEnd(); ++it) {
        if (pack.category.value(it.key()) == CatFinal && it.value().hasZh) return it.key();
    }
    for (auto it = pack.items.constBegin(); it != pack.items.constEnd(); ++it) {
        if (pack.category.value(it.key()) == CatFinal) return it.key();
    }
    for (auto it = pack.items.constBegin(); it != pack.items.constEnd(); ++it) {
        int c = pack.category.value(it.key());
        if (c != CatNatural && c != CatNoRecipe) return it.key();
    }
    return pack.items.isEmpty() ? QString() : pack.items.firstKey();
}
