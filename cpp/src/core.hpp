// Factory Balancing Calculator - C++ port of planner.py (core planning kernel).
// C++11 compatible. No third-party dependencies.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <functional>
#include <iomanip>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace fbc {

using Counts = std::map<std::string, long long>;
using Amounts = std::map<std::string, double>;
using Strings = std::vector<std::string>;

struct Recipe {
    Amounts input, output, construction;
    double power;
    Recipe() : power(0.0) {}
    Recipe(Amounts in, Amounts out, Amounts con, double pw)
        : input(std::move(in)), output(std::move(out)), construction(std::move(con)), power(pw) {}
};

using Recipes = std::map<std::string, Recipe>;
using Producers = std::map<std::string, Strings>;
using Forced = std::map<std::string, std::string>;

inline double round6(double v) { return std::round(v * 1e6) / 1e6; }

inline double get_or(const Amounts& m, const std::string& k, double d = 0.0) {
    auto it = m.find(k);
    return it == m.end() ? d : it->second;
}
inline long long get_or(const Counts& m, const std::string& k, long long d = 0) {
    auto it = m.find(k);
    return it == m.end() ? d : it->second;
}
inline double output_of(const Recipes& recipes, const std::string& b, const std::string& res) {
    auto it = recipes.find(b);
    if (it == recipes.end()) return 0.0;
    return get_or(it->second.output, res, 0.0);
}

inline long long ceil_div(double amount, double per) {
    if (per <= 0.0) return 0;
    long long v = static_cast<long long>(std::ceil(amount / per - 1e-9));
    return v < 0 ? 0 : v;
}

struct ProducerChoice {
    std::string unit;
    double per;
    ProducerChoice() : per(0.0) {}
    ProducerChoice(const std::string& u, double p) : unit(u), per(p) {}
};

inline ProducerChoice choose_producer(const Recipes& recipes, const Producers& producers,
                                      const std::string& res, const Forced* forced = nullptr) {
    if (forced) {
        auto f = forced->find(res);
        if (f != forced->end()) return {f->second, output_of(recipes, f->second, res)};
    }
    auto p = producers.find(res);
    if (p == producers.end() || p->second.empty()) return {"", 0.0};
    std::string best;
    size_t bestKinds = 0;
    double bestNegOut = 0.0;
    bool first = true;
    for (const auto& b : p->second) {
        auto r = recipes.find(b);
        if (r == recipes.end()) continue;
        size_t kinds = r->second.input.size();
        double out = get_or(r->second.output, res, 0.0);
        double negOut = -out;
        if (first || std::tie(kinds, negOut, b) < std::tie(bestKinds, bestNegOut, best)) {
            first = false; best = b; bestKinds = kinds; bestNegOut = negOut;
        }
    }
    return ProducerChoice(best, output_of(recipes, best, res));
}

inline Strings dependency_order(const Recipes& recipes, const Producers& producers,
                                const Strings& roots, const Forced* forced = nullptr) {
    Strings order;
    std::map<std::string, int> state;  // 0 visiting, 1 done
    std::function<void(const std::string&)> visit = [&](const std::string& res) {
        auto st = state.find(res);
        if (st != state.end() && (st->second == 0 || st->second == 1)) return;
        state[res] = 0;
        ProducerChoice b = choose_producer(recipes, producers, res, forced);
        if (!b.unit.empty()) {
            auto r = recipes.find(b.unit);
            if (r != recipes.end()) for (const auto& kv : r->second.input) visit(kv.first);
        }
        state[res] = 1;
        order.push_back(res);
    };
    Strings sortedRoots = roots;
    std::sort(sortedRoots.begin(), sortedRoots.end());
    sortedRoots.erase(std::unique(sortedRoots.begin(), sortedRoots.end()), sortedRoots.end());
    for (const auto& r : sortedRoots) visit(r);
    return order;
}

struct Balance {
    Amounts prod, cons;
    double power = 0.0;
};

inline Balance balance(const Recipes& recipes, const Counts& counts) {
    Balance out;
    for (const auto& kv : counts) {
        auto it = recipes.find(kv.first);
        if (it == recipes.end()) continue;
        const Recipe& r = it->second;
        out.power += r.power * static_cast<double>(kv.second);
        for (const auto& kv2 : r.output) out.prod[kv2.first] += kv2.second * kv.second;
        for (const auto& kv2 : r.input) out.cons[kv2.first] += kv2.second * kv.second;
    }
    return out;
}

struct PlanResult {
    Amounts targets;
    Counts builds, credited, extra_builds, stock_used, unproducible, byproducts;
    Amounts materials, materials_raw;
    double power = 0.0;
    Strings warnings;
    std::vector<std::pair<std::string, Strings>> chains;

    Counts all_builds() const {
        Counts t = builds;
        for (const auto& kv : extra_builds) t[kv.first] += kv.second;
        return t;
    }
    long long total_buildings() const {
        long long n = 0;
        for (const auto& kv : all_builds()) n += kv.second;
        return n;
    }
};

struct SolvedUnits {
    Amounts demand;
    Counts builds, credited, unproducible, byproducts;
};

inline SolvedUnits solve_units(const Recipes& recipes, const Producers& producers,
                               const Amounts& targets, const Counts& have, const Forced* forced) {
    SolvedUnits out;
    out.demand = targets;
    Counts available = have;
    Strings roots;
    for (const auto& kv : targets) if (kv.second > 0) roots.push_back(kv.first);
    Strings order = dependency_order(recipes, producers, roots, forced);
    for (auto it = order.rbegin(); it != order.rend(); ++it) {
        const std::string& r = *it;
        double amount = get_or(out.demand, r, 0.0);
        if (amount <= 0.0) continue;
        ProducerChoice b = choose_producer(recipes, producers, r, forced);
        if (b.unit.empty()) { out.unproducible[r] += 1; continue; }
        double per = output_of(recipes, b.unit, r);
        if (per <= 0.0) { out.unproducible[r] += 1; continue; }
        long long units = ceil_div(amount, per);
        long long credit = std::min(units, get_or(available, b.unit));
        if (credit > 0) {
            available[b.unit] -= credit;
            out.credited[b.unit] += credit;
        }
        long long added = units - credit;
        if (added <= 0) continue;
        out.builds[b.unit] += added;
        const Recipe& rec = recipes.at(b.unit);
        for (const auto& inp : rec.input) out.demand[inp.first] += inp.second * static_cast<double>(added);
        for (const auto& o : rec.output) if (o.first != r) out.byproducts[o.first] += o.second * static_cast<double>(added);
    }
    // unproducible stores amounts rather than counts in the Python version
    // (kept separately below to avoid integer truncation).
    return out;
}

// Same as solve_units but records unproducible demand as floating point amounts.
inline void solve_units_impl(const Recipes& recipes, const Producers& producers,
                             const Amounts& targets, const Counts& have, const Forced* forced,
                             SolvedUnits& out, Amounts& unproducible_amounts) {
    out.demand = targets;
    Counts available = have;
    Strings roots;
    for (const auto& kv : targets) if (kv.second > 0) roots.push_back(kv.first);
    Strings order = dependency_order(recipes, producers, roots, forced);
    for (auto it = order.rbegin(); it != order.rend(); ++it) {
        const std::string& r = *it;
        double amount = get_or(out.demand, r, 0.0);
        if (amount <= 0.0) continue;
        ProducerChoice b = choose_producer(recipes, producers, r, forced);
        if (b.unit.empty()) { unproducible_amounts[r] += amount; continue; }
        double per = output_of(recipes, b.unit, r);
        if (per <= 0.0) { unproducible_amounts[r] += amount; continue; }
        long long units = ceil_div(amount, per);
        long long credit = std::min(units, get_or(available, b.unit));
        if (credit > 0) { available[b.unit] -= credit; out.credited[b.unit] += credit; }
        long long added = units - credit;
        if (added <= 0) continue;
        out.builds[b.unit] += added;
        const Recipe& rec = recipes.at(b.unit);
        for (const auto& inp : rec.input) out.demand[inp.first] += inp.second * static_cast<double>(added);
        for (const auto& o : rec.output) if (o.first != r) out.byproducts[o.first] += o.second * static_cast<double>(added);
    }
}

struct PlanOptions {
    const Counts* have = nullptr;
    const std::map<std::string, double>* stock = nullptr;
    bool expand_materials = false;
    int max_material_depth = 3;
    const Forced* forced = nullptr;
};

inline Strings chain_lines(const Recipes& recipes, const Producers& producers,
                           const std::string& target, double amount,
                           const Counts& have, const PlanResult& res) {
    Strings lines;
    std::set<std::string> seen;
    std::function<void(const std::string&, double, int)> walk = [&](const std::string& r, double amt, int level) {
        if (seen.count(r)) { lines.push_back(std::string(level * 2, ' ') + "... " + r + " (cycle truncated)"); return; }
        if (level > 6) return;
        ProducerChoice b = choose_producer(recipes, producers, r);
        if (b.unit.empty()) { lines.push_back(std::string(level * 2, ' ') + r + ": no producer"); return; }
        seen.insert(r);
        double per = output_of(recipes, b.unit, r);
        long long units = per > 0.0 ? ceil_div(amt, per) : 0;
        long long added = get_or(res.builds, b.unit);
        long long credit = get_or(have, b.unit);
        std::ostringstream os;
        os << std::string(level * 2, ' ') << b.unit << "  x" << added << " (need " << units << ", have " << credit << ")";
        lines.push_back(os.str());
        const Recipe& rec = recipes.at(b.unit);
        for (const auto& inp : rec.input) {
            std::ostringstream os2;
            os2 << std::string((level + 1) * 2, ' ') << "input " << inp.second << " x " << inp.first;
            lines.push_back(os2.str());
            walk(inp.first, inp.second * static_cast<double>(std::max<long long>(units, 1)), level + 1);
        }
        seen.erase(r);
    };
    walk(target, amount, 0);
    return lines;
}

inline PlanResult plan(const Recipes& recipes, const Producers& producers,
                       const Amounts& targets, const PlanOptions& opt = PlanOptions()) {
    Counts have = opt.have ? *opt.have : Counts();
    std::map<std::string, double> stock = opt.stock ? *opt.stock : std::map<std::string, double>();
    PlanResult res;
    Amounts clean;
    for (const auto& kv : targets) {
        double v = kv.second;
        if (!std::isfinite(v)) continue;
        v = round6(v);
        if (v > 0.0) clean[kv.first] += v;
    }
    res.targets = clean;
    if (clean.empty()) { res.warnings.push_back("no valid targets"); return res; }
    Amounts unproducible;
    SolvedUnits solved;
    solve_units_impl(recipes, producers, clean, have, opt.forced, solved, unproducible);
    res.builds = solved.builds; res.credited = solved.credited; res.unproducible = solved.unproducible;
    for (const auto& kv : unproducible) res.unproducible[kv.first] = static_cast<long long>(std::llround(kv.second));
    Balance b0 = balance(recipes, res.builds);
    for (const auto& kv : solved.byproducts) {
        double surplus = kv.second - get_or(b0.cons, kv.first, 0.0);
        if (surplus > 0.0) res.byproducts[kv.first] = static_cast<long long>(std::llround(round6(surplus)));
    }
    res.power = balance(recipes, res.builds).power;

    Amounts raw;
    for (const auto& kv : res.builds) {
        const Recipe& r = recipes.at(kv.first);
        for (const auto& c : r.construction) raw[c.first] += c.second * static_cast<double>(kv.second);
    }
    res.materials_raw = raw;
    Amounts net;
    for (const auto& kv : raw) {
        double available = get_or(stock, kv.first, 0.0);
        double use = std::min(kv.second, available);
        if (use > 0.0) { res.stock_used[kv.first] = static_cast<long long>(std::llround(use)); stock[kv.first] -= use; }
        if (kv.second - use > 0.0) net[kv.first] = kv.second - use;
    }
    res.materials = net;
    if (opt.expand_materials && !net.empty()) {
        Counts remaining_stock;
        for (const auto& kv : stock) remaining_stock[kv.first] = static_cast<long long>(kv.second);
        Amounts frontier = net;
        for (int d = 0; d < std::max(0, opt.max_material_depth); ++d) {
            Amounts next;
            for (const auto& kv : frontier) {
                ProducerChoice b = choose_producer(recipes, producers, kv.first);
                if (b.unit.empty() || b.per <= 0.0) continue;
                long long units = ceil_div(kv.second, b.per);
                long long credit = std::min(units, get_or(remaining_stock, b.unit));
                if (credit > 0) remaining_stock[b.unit] -= credit;
                long long added = units - credit;
                if (added <= 0) continue;
                res.extra_builds[b.unit] += added;
                const Recipe& rec = recipes.at(b.unit);
                for (const auto& inp : rec.input) next[inp.first] += inp.second * static_cast<double>(added);
            }
            frontier = next;
            if (frontier.empty()) break;
        }
        if (!res.extra_builds.empty()) res.power = balance(recipes, res.all_builds()).power;
    }
    for (const auto& t : clean) res.chains.push_back({t.first, chain_lines(recipes, producers, t.first, t.second, have, res)});
    return res;
}

inline Producers build_producers(const Recipes& recipes) {
    Producers p;
    for (const auto& kv : recipes) for (const auto& out : kv.second.output) p[out.first].push_back(kv.first);
    return p;
}

inline std::tuple<long long, double, double> plan_score(const PlanResult& r) {
    double mat = 0.0;
    for (const auto& kv : r.materials_raw) mat += kv.second;
    return std::make_tuple(r.total_buildings(), mat, std::max(0.0, -r.power));
}

inline PlanResult plan_best(const Recipes& recipes, const Producers& producers,
                            const Amounts& targets, const PlanOptions& opt = PlanOptions(),
                            int passes = 2, int max_candidates = 14) {
    PlanResult best = plan(recipes, producers, targets, opt);
    auto bestScore = plan_score(best);
    if (std::get<0>(bestScore) == 0) return best;
    Strings roots;
    for (const auto& kv : best.targets) roots.push_back(kv.first);
    Strings closure = dependency_order(recipes, producers, roots, opt.forced);
    Strings cands;
    for (const auto& r : closure) {
        auto p = producers.find(r);
        if (p != producers.end() && p->second.size() > 1) cands.push_back(r);
    }
    if (static_cast<int>(cands.size()) > max_candidates) cands.resize(max_candidates);
    if (cands.empty()) return best;
    for (int pass = 0; pass < std::max(1, passes); ++pass) {
        bool improved = false;
        for (const auto& res : cands) {
            auto p = producers.find(res);
            if (p == producers.end()) continue;
            for (const auto& alt : p->second) {
                PlanOptions o = opt;
                Forced forced;
                if (opt.forced) forced = *opt.forced;
                forced[res] = alt;
                o.forced = &forced;
                PlanResult trial = plan(recipes, producers, targets, o);
                auto score = plan_score(trial);
                if (score < bestScore) { best = trial; bestScore = score; improved = true; }
            }
        }
        if (!improved) break;
    }
    return best;
}

}  // namespace fbc
