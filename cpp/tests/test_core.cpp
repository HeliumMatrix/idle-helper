// Golden tests for the C++ planning kernel (mirrors tests/test_planner.py cases).
#include "../src/core.hpp"
#include <iostream>
#include <stdexcept>
using namespace fbc;
static int failures = 0;
static void check(bool ok, const std::string& name) {
    if (ok) std::cout << "[PASS] " << name << "\n";
    else { std::cout << "[FAIL] " << name << "\n"; ++failures; }
}
static Recipes sample_pack() {
    Recipes r;
    r["mine::ore"] = Recipe{{}, {{"ore", 30}}, {{"plate", 5}}, -5};
    r["smelter::plate"] = Recipe{{{"ore", 30}}, {{"plate", 15}}, {{"plate", 10}}, -10};
    r["assembler::gear"] = Recipe{{{"plate", 10}}, {{"gear", 5}}, {{"plate", 20}}, -20};
    r["generator::power"] = Recipe{{}, {{"power", 50}}, {{"plate", 8}}, 0};
    return r;
}
static Recipes multi_pack() {
    Recipes r;
    r["slow"] = Recipe{{{"ore", 2}}, {{"Y", 1}}, {}, 0};
    r["fast"] = Recipe{{{"ore", 5}}, {{"Y", 3}}, {}, 0};
    return r;
}
int main() {
    Recipes sample = sample_pack();
    Producers sp = build_producers(sample);
    check(choose_producer(sample, sp, "gear").unit == "assembler::gear", "choose_producer gear");
    PlanResult p = plan(sample, sp, {{"gear", 10}});
    check(p.builds.at("assembler::gear") == 2 && p.builds.at("smelter::plate") == 2 && p.builds.at("mine::ore") == 2, "sample gear10 builds 2/2/2");
    check(p.total_buildings() == 6, "sample total buildings 6");
    check(std::fabs(p.power - (-70.0)) < 1e-9, "sample power -70");
    check(std::fabs(get_or(p.materials_raw, "plate") - 70.0) < 1e-9, "sample raw materials 70 plate");
    check(std::fabs(get_or(p.materials, "plate") - 70.0) < 1e-9, "sample net materials 70 plate");

    Counts have; have["assembler::gear"] = 1;
    PlanOptions o1; o1.have = &have;
    PlanResult p1 = plan(sample, sp, {{"gear", 10}}, o1);
    check(p1.builds.at("assembler::gear") == 1 && p1.credited.at("assembler::gear") == 1, "existing assembler credited");
    check(p1.builds.at("smelter::plate") == 1 && p1.builds.at("mine::ore") == 1, "upstream only for net new");
    check(std::fabs(p1.power - (-35.0)) < 1e-9, "credited plan power -35");
    check(p1.total_buildings() == 3, "credited total buildings 3");

    std::map<std::string, double> stock; stock["plate"] = 100;
    PlanOptions o2; o2.stock = &stock;
    PlanResult p2 = plan(sample, sp, {{"gear", 10}}, o2);
    check(p2.materials.empty() && p2.stock_used.at("plate") == 70, "stock covers materials");

    PlanOptions o3; o3.expand_materials = true; o3.max_material_depth = 3;
    PlanResult p3 = plan(sample, sp, {{"gear", 10}}, o3);
    check(p3.builds.at("assembler::gear") == 2 && p3.builds.at("smelter::plate") == 2 && p3.builds.at("mine::ore") == 2, "expand keeps target builds");
    check(p3.extra_builds.at("smelter::plate") == 5 && p3.extra_builds.at("mine::ore") == 5, "expand builds materials producers 5/5");
    check(p3.total_buildings() == 16, "expand total buildings 16");
    check(std::fabs(p3.power - (-145.0)) < 1e-9, "expand power includes extra -145");

    PlanResult pn = plan(sample, sp, {{"gear", 5.0000001}});
    PlanResult pn2 = plan(sample, sp, {{"gear", 5}});
    check(pn.builds == pn2.builds && pn.total_buildings() == pn2.total_buildings(), "float noise rounds to same buildings");
    PlanResult pt = plan(sample, sp, {{"gear", 1e-9}});
    check(pt.total_buildings() == 0 && !pt.warnings.empty(), "tiny target dropped with warning");
    Amounts nanTarget; nanTarget["gear"] = std::nan("");
    PlanResult pnan = plan(sample, sp, nanTarget);
    check(pnan.total_buildings() == 0 && !pnan.warnings.empty(), "NaN target rejected");
    PlanResult pneg = plan(sample, sp, {{"gear", -5}});
    check(pneg.total_buildings() == 0, "negative target ignored");

    Recipes multi = multi_pack();
    Producers mp = build_producers(multi);
    check(choose_producer(multi, mp, "Y").unit == "fast", "choose higher output for same input kinds");
    PlanResult pm = plan_best(multi, mp, {{"Y", 100}});
    check(pm.builds.at("fast") == 34 && pm.builds.size() == 1, "plan_best keeps fast 34");

    Recipes by = multi_pack();
    by.clear(); by["U"] = Recipe{{{"ore", 3}}, {{"A", 1}, {"B", 2}}, {}, 0};
    Producers bp = build_producers(by);
    PlanResult pb = plan(by, bp, {{"B", 4}});
    check(pb.builds.at("U") == 2 && pb.byproducts.at("A") == 2, "byproduct recorded but not supply");
    PlanResult pa = plan(by, bp, {{"A", 2}});
    check(pa.builds.at("U") == 2 && pa.byproducts.at("B") == 4, "target A yields B byproduct 4");

    Recipes fr; fr["F"] = Recipe{{{"ore", 1}}, {{"half", 0.5}}, {}, 0};
    Producers fp = build_producers(fr);
    check(plan(fr, fp, {{"half", 1}}).builds.at("F") == 2, "fractional output rounds up");
    check(plan(fr, fp, {{"half", 40}}).builds.at("F") == 80, "large fractional plan");

    Recipes cyc;
    cyc["A"] = Recipe{{{"B", 1}}, {{"A", 1}}, {}, 0};
    cyc["B"] = Recipe{{{"A", 1}}, {{"B", 1}}, {}, 0};
    Producers cp = build_producers(cyc);
    PlanResult pc = plan(cyc, cp, {{"A", 1}});
    check(pc.builds.count("A") || pc.builds.count("B"), "cycle terminates with a plan");
    PlanResult pcb = plan_best(cyc, cp, {{"A", 1}});
    check(pcb.total_buildings() >= 0, "plan_best cycle terminates");

    std::cout << (failures ? "FAILED " : "ALL PASS ") << failures << " failure(s)\n";
    return failures ? 1 : 0;
}
