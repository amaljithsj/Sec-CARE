"""Milestone 5: uncertainty propagation and robustness (plan phase10_m5_plan.md rev 3.1)."""
from __future__ import annotations

import math
import random
from dataclasses import replace

import pytest

from sec_care.planner import PlannerConfig, plan
from sec_care.planner import m1_bridge as M1
from sec_care.scm import Baseline, simulate
from sec_care.scm.parameters import get as m2get
from sec_care.uncertainty import (Distribution, MonteCarloSpec, UncertaintyConfig, analyse, latent_bp,
                                  load_uncertainty_parameters, m1_bp_thresholds, trajectory_from_plan, uget)
from sec_care.uncertainty import propagation as P
from sec_care.uncertainty.registry import load_sources
from sec_care.verification import Trajectory, verify

from conftest import make

B = Baseline(150, 95, 220, 45)
NOG, NOL = ("none",) * 3, ((), (), ())


def T(bp, statin=(0, 0, 0), remediation=None):
    return Trajectory(tuple(bp), tuple(statin), NOG, NOL, remediation=remediation)


def naive(**kw):
    return make(sbp0=150, dbp0=95, **kw)


def preg_on_A():
    return make(sbp0=None, dbp0=None, risk10_percent=None, risk10_unit=None, target_sbp=None, pregnant=True,
                baseline_bp_state="A")


# =========================================================================== registry and evidence
def test_registry_valid_and_provenance_complete():
    reg, src = load_uncertainty_parameters(), load_sources()
    assert all(p.source_id in src for p in reg.values() if p.use != "sensitivity_range")
    assert all(p.verification_status == "verified_primary_text" for p in reg.values() if p.use == "anchor")
    for pid in ("SIGMA_U_SBP", "SIGMA_U_DBP", "RHO_U_AB", "RHO_U_CD"):
        assert reg[pid].use == "sensitivity_anchor" and reg[pid].verification_status == "abstract_only"
    for pid in ("LIPID_DRIFT_G", "STATIN_RESPONSE_H"):
        assert reg[pid].use == "sensitivity_range" and reg[pid].value is None
        with pytest.raises(ValueError):
            reg[pid].bounds
    assert src["bell2010monitoring"].access == "abstract_only"


def test_retired_handoff_values_and_change_score_sd_are_not_used():
    reg = load_uncertainty_parameters()
    sds = {round(math.sqrt(reg[p].value), 2) for p in ("SIGMA2_W_SBP", "SIGMA2_W_DBP")}
    assert sds == {9.66, 5.76}                                  # Keenan short-term SDs (9.7 / 5.8)
    assert not ({3.5, 3.0, 1.8, 2.5} & {p.value for p in reg.values() if p.value is not None})
    assert 14.9 not in sds and "short term variance" in reg["SIGMA2_W_SBP"].locator    # N3


def test_m1_thresholds_read_from_rules_and_agree_with_m1_solver():
    thr = m1_bp_thresholds()
    assert thr == {"R-BP-FLOOR-S": 90.0, "R-BP-FLOOR-D": 60.0, "R-VEL-SBP": 25.0, "R-VEL-DBP": 15.0}
    base = make().to_facts()
    assert M1.bound_violations(base, ("0", "0", "0"), {0: 120, 1: 89.999, 2: 95, 3: 95}, {k: 80 for k in range(4)}) \
        == ["R-BP-FLOOR-S@k1"]
    assert M1.bound_violations(base, ("0", "0", "0"), {0: 120, 1: 95, 2: 95, 3: 95}, {k: 80 for k in range(4)}) == []
    assert M1.bound_violations(base, ("0", "0", "0"), {0: 150, 1: 124.999, 2: 125, 3: 125}, {k: 80 for k in range(4)}) \
        == ["R-VEL-SBP@k1"]


def test_dbp_and_sbp_drift_values_and_brackets_no_interpolation():
    assert P.drift_variances("sbp") == [(14.4, 14.4), (37.6, 37.6), (84.3, 97.0)]
    assert P.drift_variances("dbp") == [(7.2, 7.2), (13.3, 13.3), (24.5, 26.7)]
    assert P.drift_sd_stage("dbp", 3) == math.sqrt(26.7)               # worst case within the bracket
    assert P.drift_sd_increment("dbp", 3) == math.sqrt(26.7 - 13.3)
    assert P.drift_sd_increment("sbp", 1) == math.sqrt(14.4)
    # consistency with Keenan's own tables (not an input): Var(Y1 - Y0) = tau2(3 mo) + 2 sigma_w^2
    assert 14.4 + 2 * uget("SIGMA2_W_SBP").value == pytest.approx(201.0)
    assert 7.2 + 2 * uget("SIGMA2_W_DBP").value == pytest.approx(73.6)


# =========================================================================== units and scaling
def test_baseline_occasion_scaling_only_under_independence_assumption():
    from sec_care.uncertainty.robustness import _baseline_sd
    sw = math.sqrt(93.3)
    assert _baseline_sd(UncertaintyConfig())[0]["sbp"] == sw
    s, notes = _baseline_sd(UncertaintyConfig(m_occasions=4))
    assert s["sbp"] == sw and "no sqrt(m) scaling" in notes[0]
    s, notes = _baseline_sd(UncertaintyConfig(m_occasions=4, assume_occasion_independence=True))
    assert s["sbp"] == pytest.approx(sw / 2) and "A-MU-IND" in notes[0]


def test_lipid_cv_combination_and_scaling():
    from sec_care.uncertainty.robustness import _cv_t
    assert _cv_t("TC", UncertaintyConfig())[0] == pytest.approx(math.sqrt(5.18 ** 2 + 0.98 ** 2) / 100)
    assert _cv_t("HDL", UncertaintyConfig())[0] == pytest.approx(math.sqrt(5.67 ** 2 + 0.56 ** 2) / 100)
    assert _cv_t("TC", UncertaintyConfig(n_analytical=2))[0] == pytest.approx(math.sqrt(5.18 ** 2 + 0.98 ** 2 / 2) / 100)
    assert _cv_t("TC", UncertaintyConfig(m_samples=3))[0] == _cv_t("TC", UncertaintyConfig())[0]
    assert _cv_t("TC", UncertaintyConfig(m_samples=3, assume_sample_independence=True))[0] == \
        pytest.approx(_cv_t("TC", UncertaintyConfig())[0] / math.sqrt(3))


# =========================================================================== latent model, anchoring, double counting
@pytest.mark.parametrize("path", [("AC", "ACD", "ACD"), ("C", "C", "C"), ("A", "A2", "AC"), ("0", "C", "CD")])
def test_nominal_latent_path_equals_m2_exactly(path):
    lat = latent_bp(path, "0", None, 150, 95)
    st = simulate(B, path, (0, 0, 0))
    assert lat["sbp"]["L"] == [s.sbp.point for s in st] and lat["dbp"]["L"] == [s.dbp.point for s in st]


@pytest.mark.parametrize("b0,r,path", [("A", "C", ("CD", "CD", "CD")), ("A", "0", ("C", "CD", "CD")),
                                       ("ACD", "CD", ("CD", "CD", "CD")), ("D", "A", ("AC", "AC", "AC"))])
def test_remediation_anchoring_equals_telescoped_m2(b0, r, path):
    from sec_care.knowledge.ontology import BP_ADJACENCY
    lat = latent_bp(path, b0, r, 150, 95)
    st = simulate(B, path, (0, 0, 0), baseline_bp_state=b0, extra_first_edges=frozenset(BP_ADJACENCY[r]))
    for q in ("sbp", "dbp"):
        assert lat[q]["L"] == pytest.approx([getattr(s, q).point for s in st], abs=1e-9)
    F = P.bp_falls([b0, r], 150, 95, None)
    assert lat["sbp"]["L0r"] == pytest.approx(150 - (F[r][0] - F[b0][0]), abs=1e-12)


def test_plan_worked_examples():
    lat = latent_bp(("AC", "AC", "AC"), "0", None, 150, 95)
    assert lat["sbp"]["L"] == [pytest.approx(133.42, abs=0.005)] * 3          # F(AC) applied once, not per stage
    lat = latent_bp(("CD", "CD", "CD"), "A", "C", 150, 95)
    assert round(lat["sbp"]["L0r"], 1) == 149.7 and round(lat["sbp"]["L"][0], 1) == 141.2


def test_heterogeneity_not_double_counted_under_remediation():
    U = {"A": (5.0, 1.0), "C": (7.0, 2.0), "CD": (11.0, 3.0)}
    lat = latent_bp(("CD", "CD", "CD"), "A", "C", 150, 95, U=U)
    F = P.bp_falls(["A", "CD"], 150, 95, None)
    tele = 150 - (F["CD"][0] - F["A"][0]) - (11.0 - 5.0)                      # U(C) cancels
    assert lat["sbp"]["L"][0] == pytest.approx(tele, abs=1e-9)
    assert lat["sbp"]["L"][1] == lat["sbp"]["L"][2] == lat["sbp"]["L"][0]   # maintained: no new deviation (N1)


def test_drift_enters_latent_path_additively_and_w_never_does():
    D = {1: (1.0, 0.5), 2: (-2.0, 0.0), 3: (3.0, -1.0)}
    a, b = latent_bp(("C", "C", "C"), "0", None, 150, 95), latent_bp(("C", "C", "C"), "0", None, 150, 95, D=D)
    assert [y - x for x, y in zip(a["sbp"]["L"], b["sbp"]["L"])] == pytest.approx([1.0, -2.0, 3.0])
    assert a["sbp"]["L0"] == b["sbp"]["L0"]                                     # D_0 = 0


def test_parameter_shared_across_stages_maintained_velocity_is_zero_in_population_set():
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")))
    for p in rep.population:
        k3 = {c.name: c for c in p.criteria}
        assert k3["R-VEL-SBP@k3"].worst == 0.0 and k3["R-VEL-DBP@k3"].worst == 0.0      # one theta per world (N2)


# =========================================================================== set-based propagation
def test_population_extremes_contain_random_interior_samples():
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(c_values=(1.0,)))
    crit = {c.name: c for c in rep.population[0].criteria}
    states = ["0", "AC", "ACD"]
    pids = P.theta_params(states, "sbp")
    rng = random.Random(7)
    s0 = math.sqrt(93.3)
    for _ in range(300):
        ov = {p: rng.uniform(m2get(p).interval[1], m2get(p).interval[2]) for p in pids}
        ov["TRIPLE-GAMMA"] = rng.choice([0.8, 0.85, 1.0])
        L0 = 150 + rng.uniform(-s0, s0)
        lat = latent_bp(("AC", "ACD", "ACD"), "0", None, L0, 95, ov)["sbp"]
        for k in range(3):
            assert lat["L"][k] >= crit[f"R-BP-FLOOR-S@k{k + 1}"].worst - 1e-9
        assert abs(lat["L"][0] - L0) <= crit["R-VEL-SBP@k1"].worst + 1e-9
        assert lat["L"][2] <= crit["GOAL-SBP@k3"].worst + 1e-9


def test_vertex_count_and_interior_check():
    rep = analyse(naive(), B, T(("C", "C", "C")), UncertaintyConfig(c_values=(1.0,)))
    p = rep.population[0]
    assert p.interior_exceeded == ()
    # per quantity: 4 vertices (C value x slope) x 3 reference points (B0 endpoints + Law centre 154/97, inside B0)
    assert p.n_evaluations == 2 * (4 * 3 + P.N_INTERIOR)


def test_larger_baseline_multiplier_only_widens():
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")))
    c1, c2 = ({x.name: x for x in p.criteria} for p in rep.population)
    for n in c1:
        if n.startswith("R-BP-FLOOR"):
            assert c2[n].worst <= c1[n].worst
        else:
            assert c2[n].worst >= c1[n].worst


# =========================================================================== classification
def test_robustly_verified_and_goal_classes():
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(target_sbp=145))
    assert rep.m4_status == "VERIFIED" and rep.nominal_class == "NOMINALLY_VERIFIED"
    assert rep.bp_class() == "ROBUSTLY_VERIFIED" and {p.bp_goal_class for p in rep.population} == {"GOAL_ROBUST"}
    rep2 = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(target_sbp=130))
    assert {p.bp_goal_class for p in rep2.population} == {"GOAL_NOMINAL_ONLY"}
    rep3 = analyse(preg_on_A(), B, T(("CD", "CD", "CD"), remediation="C"), UncertaintyConfig(target_sbp=140))
    assert {p.bp_goal_class for p in rep3.population} == {"GOAL_NOT_MET"}


def test_uncertainty_sensitive_near_velocity_cap_names_the_component():
    prof = make(sbp0=185, dbp0=100)
    rep = analyse(prof, Baseline(185, 100, 220, 45), T(("CD", "CD", "CD")))
    assert rep.m4_status == "VERIFIED"                                          # M4 verdict unchanged
    assert rep.bp_class() == "UNCERTAINTY_SENSITIVE"
    p2 = [p for p in rep.population if p.c == 2.0][0]
    assert "R-VEL-SBP@k1" in p2.violated
    c = {x.name: x for x in p2.criteria}["R-VEL-SBP@k1"]
    assert c.holds_nominal and not c.holds_robust and {"theta", "gamma", "L0"} <= set(c.worst_element)


@pytest.mark.parametrize("prof,base,traj,status", [
    (naive(), B, T(("AC", "C", "C")), "VERIFICATION_FAILED"),
    (make(sbp0=200, dbp0=110), Baseline(200, 110, 220, 45), T(("AC", "AC", "AC")), "MODEL_SPECIFICATION_CONFLICT"),
    (make(potassium=None), B, T(("AC", "ACD", "ACD")), None),
])
def test_m4_verdict_passthrough_never_relabelled(prof, base, traj, status):
    if status is None:
        from sec_care.knowledge.guidelines import UNKNOWN
        prof = naive(potassium=UNKNOWN)
        status = "INSUFFICIENT_INFORMATION"
    rep = analyse(prof, base, traj)
    assert rep.m4_status == status and rep.bp_class() == status and rep.nominal_class is None
    assert rep.population == () and rep.individual == () and "ROBUSTNESS_NOT_EVALUATED_M4_NOT_VERIFIED" in rep.flags
    assert rep.m4_report == verify(prof, base, traj)


def test_m4_report_identical_to_independent_verification_when_verified():
    traj = T(("AC", "ACD", "ACD"))
    rep = analyse(naive(), B, traj)
    assert rep.m4_report == verify(naive(), B, traj) and rep.m4_report.status == "VERIFIED"


def test_individual_layer_never_changes_classes_and_tipping_is_monotone():
    a = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(c_u=1.0))
    b = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(c_u=10.0, c_D=5.0))
    assert [p.bp_class for p in a.population] == [p.bp_class for p in b.population]
    assert [p.criteria for p in a.population] == [p.criteria for p in b.population]
    for x, y in zip(a.individual, b.individual):
        assert set(x.sensitive_to) <= set(y.sensitive_to)
        if x.tipping_sigma_u_safety and y.tipping_sigma_u_safety:
            assert y.tipping_sigma_u_safety == pytest.approx(x.tipping_sigma_u_safety / 10)
    assert [i.scenario for i in a.individual] == ["H1", "H2", "H3"]
    assert all("BELL_ABSTRACT_ONLY" in i.flags and "POSSIBLE_OVERLAP_U_DRIFT" in i.flags for i in a.individual)
    c = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(include_drift=False))
    assert all("POSSIBLE_OVERLAP_U_DRIFT" not in i.flags for i in c.individual)


def test_heterogeneity_norms():
    assert P.u_norm("H1", "AC", "0") == 1 and P.u_norm("H1", "ACD", "AC") == 0          # persistent single Z
    assert P.u_norm("H2", "ACD", "0") == pytest.approx(math.sqrt(3))
    assert P.u_norm("H2", "ACD", "AC") == 1.0
    assert P.u_norm("H3", "CD", "0") == pytest.approx(math.sqrt(2 + 2 * 0.6))
    assert P.u_norm("H0", "ACD", "0") == 0.0


def test_observed_ranges_are_secondary_and_wider_than_latent():
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")))
    p2 = [p for p in rep.population if p.c == 2.0][0]
    floor = {c.name: c.worst for c in p2.criteria}
    for k, (lo, hi) in enumerate(rep.observed_sbp, 1):
        assert lo < floor[f"R-BP-FLOOR-S@k{k}"]
    assert all(not c.name.startswith("OBS") for c in p2.criteria)


# =========================================================================== cholesterol
def test_tc_percentage_cancels_baseline_and_goal_class_invariant():
    traj = T(("AC", "ACD", "ACD"), statin=(0, 1, 1))
    a = analyse(naive(), Baseline(150, 95, 180, 45), traj, UncertaintyConfig(tc_target_pct=-25))
    b = analyse(naive(), Baseline(150, 95, 300, 45), traj, UncertaintyConfig(tc_target_pct=-25))
    assert a.lipids.tc_pct_range == b.lipids.tc_pct_range and a.lipids.tc_goal_class == b.lipids.tc_goal_class
    assert a.lipids.tc_pct_nominal == pytest.approx(b.lipids.tc_pct_nominal)
    assert b.lipids.tc_abs[2][0] == pytest.approx(a.lipids.tc_abs[2][0] * 300 / 180)       # absolute scales


def test_tc_goal_classes_over_source_and_regimen():
    traj = T(("AC", "ACD", "ACD"), statin=(0, 1, 1))
    get = lambda t: analyse(naive(), B, traj, UncertaintyConfig(tc_target_pct=t)).lipids
    r = get(-25)
    assert r.tc_goal_class == "GOAL_ROBUST" and r.tc_pct_range[1] <= -25
    assert get(-30).tc_goal_class == "GOAL_NOMINAL_ONLY"            # tier-1 regimens span -36.0 ... -28.1 %
    assert get(-35).tc_goal_class == "GOAL_NOT_MET"
    assert get(None).tc_goal_class == "GOAL_NOT_CONFIGURED"


def test_lipid_drift_and_statin_heterogeneity_not_evaluated_without_declaration():
    traj = T(("AC", "ACD", "ACD"), statin=(0, 1, 1))
    r = analyse(naive(), B, traj, UncertaintyConfig(tc_target_pct=-25)).lipids
    assert r.drift_and_response.startswith("NOT_EVALUATED")
    s = analyse(naive(), B, traj, UncertaintyConfig(tc_target_pct=-25, lipid_drift_g_max=0.05,
                                                    statin_response_h_max=0.2)).lipids
    assert s.drift_and_response.startswith("SENSITIVITY") and s.tc_goal_class == r.tc_goal_class
    assert "LIPID_DRIFT_OR_RESPONSE_USER_DECLARED" in s.flags


# =========================================================================== Monte Carlo gating
def test_monte_carlo_off_by_default_and_requires_justification():
    assert analyse(naive(), B, T(("AC", "ACD", "ACD"))).monte_carlo is None
    for spec in (MonteCarloSpec(), MonteCarloSpec({"theta": Distribution("normal_ci", "")}),
                 MonteCarloSpec({"theta": Distribution("lognormal", "x" * 40)}),
                 MonteCarloSpec({"bogus": Distribution("normal", "x" * 40)})):
        with pytest.raises(ValueError):
            analyse(naive(), B, T(("AC", "ACD", "ACD")), monte_carlo=spec)


def test_monte_carlo_consistent_with_set_bounds_and_deterministic():
    why = "uniform within the reported 95% CI: deliberately conservative sensitivity variant (D-M5-09)"
    spec = MonteCarloSpec({"theta": Distribution("uniform_ci", why)}, n=300)
    a = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(target_sbp=145), monte_carlo=spec)
    b = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(target_sbp=145), monte_carlo=spec)
    assert a.monte_carlo == b.monte_carlo
    assert a.bp_class() == "ROBUSTLY_VERIFIED" and a.monte_carlo.p_latent_safety == 1.0   # Theta draws inside the box
    assert a.monte_carlo.p_latent_goal == 1.0 and "not a clinical probability" in a.monte_carlo.label


# =========================================================================== integration, labelling, determinism
def test_planner_trajectory_analysis_and_determinism():
    p = plan(naive(), B, PlannerConfig(target_sbp=130))
    traj = trajectory_from_plan(p)
    a, b = analyse(naive(), B, traj), analyse(naive(), B, traj)
    assert a == b and a.m4_status == "VERIFIED"
    assert a.evidence_grade_population == "verified_primary_text" and a.evidence_grade_individual == "abstract_only"


def test_labelling_and_no_prohibited_phrasing():
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")), UncertaintyConfig(tc_target_pct=-25))
    text = repr(rep).lower()
    for bad in ("probability of success for this patient", "individual treatment effect is", "will respond",
                "clinically effective", "clinically infeasible"):
        assert bad not in text
    assert "not a patient-specific causal effect" in rep.disclaimer.lower()
    assert {"POPULATION_AVERAGE_EFFECT", "ITE_EQUALS_CONDITIONAL_AVERAGE"} <= set(rep.flags)
    assert any("LATENT_PATH_VERIFICATION" in a for a in rep.assumptions)


def test_uncertainty_package_does_not_import_the_planner():
    import ast as pyast
    from pathlib import Path
    import sec_care.uncertainty as U
    for f in Path(U.__file__).parent.glob("*.py"):
        tree = pyast.parse(f.read_text(encoding="utf-8"))
        mods = {n.module for n in pyast.walk(tree) if isinstance(n, pyast.ImportFrom) and n.module}
        assert not any("planner" in m for m in mods), f


def test_individual_layer_bounds_are_exact_sums_of_population_heterogeneity_and_drift():
    """Individual worst = population worst -/+ (c_u * sigma_u * ||a||_S + c_D * drift SD) per criterion."""
    cfg = UncertaintyConfig(c_values=(1.0,), c_u=1.5, c_D=0.5)
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")), cfg)
    h1 = [i for i in rep.individual if i.scenario == "H1"][0]
    rows = {r[0]: r for r in h1.criteria}
    # floor at k2: L_2 vs L_0, H1 norm |1 - 0| = 1; drift SD at 24 weeks = sqrt(37.6)
    name, pop, ind, _ = rows["R-BP-FLOOR-S@k2"]
    assert ind == pytest.approx(pop - 1.5 * 2.6 * 1 - 0.5 * math.sqrt(37.6))
    # velocity k3: ACD -> ACD, H1 norm 0; drift increment sqrt(97.0 - 37.6)
    name, pop, ind, _ = rows["R-VEL-SBP@k3"]
    assert ind == pytest.approx(pop + 0.5 * math.sqrt(97.0 - 37.6))
    # DBP floor k1: H1 norm 1, sigma_u DBP 1.0, drift SD sqrt(7.2)
    name, pop, ind, _ = rows["R-BP-FLOOR-D@k1"]
    assert ind == pytest.approx(pop - 1.5 * 1.0 - 0.5 * math.sqrt(7.2))
    no_d = analyse(naive(), B, T(("AC", "ACD", "ACD")), replace(cfg, include_drift=False))
    r2 = {r[0]: r for r in [i for i in no_d.individual if i.scenario == "H1"][0].criteria}
    assert r2["R-VEL-SBP@k3"][2] == pytest.approx(r2["R-VEL-SBP@k3"][1])


# =========================================================================== acceptance-review corrections (R1-R3)
def treated(**kw):
    return make(sbp0=None, dbp0=None, risk10_percent=None, risk10_unit=None, target_sbp=None, **kw)


def test_exactness_conditions_unit():
    assert P.c2_holds()
    # C1: D-standard DBP fall min = 4.0 + 0.14*(L0 - 97) > 0  <=>  L0 > 68.43
    assert P.c1_holds(["CD", "C"], "dbp", 72.24, 83.76)[0]
    ok, why = P.c1_holds(["CD", "C"], "dbp", 66.48, 89.52)
    assert not ok and "D-standard" in why
    assert P.certify("CD", "CD", "dbp", 40, 60) == (True, P.certify("CD", "CD", "dbp", 40, 60)[1])     # unchanged
    assert P.certify("CD", "0", "dbp", 40, 60)[0]                       # single effect: exact even with clamping
    assert not P.certify("CD", "C", "dbp", 40, 60)[0]                   # two effects + clamp reachable
    assert P.certify("ACD", "A", "sbp", 130, 170)[0]                    # mono subset of triple, C1 + C2
    assert P.pair_structure_ok("ACD", "A") and P.pair_structure_ok("ACD", "B") and P.pair_structure_ok("ACD", "A2")
    assert P.pair_structure_ok("CD", "BD") and not P.pair_structure_ok("ACD", "BC")
    assert not P.pair_structure_ok("ACD", "BCD")
    ok, why = P.certify("ACD", "BC", "sbp", 130, 170)
    assert not ok and "outside the proven structures" in why


def test_c2_failure_blocks_two_effect_certificates(monkeypatch):
    real = P.m2get

    class G:
        def __init__(self, p):
            self.p = p

        @property
        def interval(self):
            v, lo, hi = self.p.interval
            return (v, lo, 0.95) if self.p.param_id == "TRIPLE-GAMMA" else (v, lo, hi)

        def __getattr__(self, a):
            return getattr(self.p, a)
    monkeypatch.setattr(P, "m2get", lambda pid: G(real(pid)))
    assert not P.c2_holds()
    ok, why = P.certify("ACD", "A", "sbp", 130, 170)
    assert not ok and why.startswith("C2 failed")
    assert P.certify("ACD", "0", "sbp", 130, 170)[0]                    # single effect does not need C2


def test_counterexample_dbp55_corner_search_not_exhaustive_and_not_certified():
    """Acceptance review §1.4: treated C -> CD, Y0 = 140/55, c = 2. The true max of the k1 DBP latent value lies
    strictly inside the set (zero clamp of the thiazide fall at slope 0.1313); the corner search misses it."""
    y0, s0 = {"sbp": 140.0, "dbp": 55.0}, {"sbp": math.sqrt(93.3), "dbp": math.sqrt(33.2)}
    lay = P.population_layer(("CD", "CD", "CD"), "C", None, y0, s0, 2.0)["dbp"]
    interior = latent_bp(("CD", "CD", "CD"), "C", None, 140, 66.523888,
                         {"LAW-DBP-C-STANDARD": 6.2, "LAW-DBP-D-STANDARD": 4.0, "LAW-SLOPE-DBP": 0.1313,
                          "WALD-ADDITIVITY": 0.9})["dbp"]["L"][0]
    assert lay.stage_max[0].value == pytest.approx(66.620555, abs=1e-5)
    assert interior == pytest.approx(66.633813, abs=1e-5) and interior > lay.stage_max[0].value + 0.01
    assert not P.certify("CD", "C", "dbp", 55 - 2 * s0["dbp"], 55 + 2 * s0["dbp"])[0]


def test_robustly_verified_vs_not_established_branches():
    rep = analyse(treated(baseline_bp_state="C"), Baseline(140, 78, 220, 45), T(("CD", "CD", "CD")))
    by_c = {p.c: p for p in rep.population}
    assert by_c[1.0].bp_class == "ROBUSTLY_VERIFIED" and by_c[1.0].not_established == ()
    p2 = by_c[2.0]
    assert p2.bp_class == "ROBUSTNESS_NOT_ESTABLISHED" and p2.violated == ()
    assert "R-BP-FLOOR-D@k1" in p2.not_established
    c = {x.name: x for x in p2.criteria}["R-BP-FLOOR-D@k1"]
    assert c.holds_robust and not c.certified and c.method == "VERTEX_APPROXIMATION" and "C1 failed" in c.certificate
    assert rep.bp_class() == "ROBUSTNESS_NOT_ESTABLISHED" and rep.m4_status == "VERIFIED"


def test_witness_based_sensitivity_preserved_without_certificate():
    rep = analyse(treated(baseline_bp_state="C"), Baseline(140, 72, 220, 45), T(("CD", "CD", "CD")))
    p2 = [p for p in rep.population if p.c == 2.0][0]
    c = {x.name: x for x in p2.criteria}["R-BP-FLOOR-D@k1"]
    assert p2.bp_class == "UNCERTAINTY_SENSITIVE" and not c.certified and not c.holds_robust and c.worst < 60
    # the witness is a concrete element of U_BP: re-evaluating it reproduces the violating value
    assert latent_bp(("CD", "CD", "CD"), "C", None, 140, c.worst_element["L0"],
                     c.worst_element["theta"])["dbp"]["L"][0] == pytest.approx(c.worst)
    assert rep.bp_class() == "UNCERTAINTY_SENSITIVE"


def test_goal_classes_including_not_established():
    rep = analyse(treated(baseline_bp_state="A"), Baseline(100, 80, 220, 45), T(("AC", "ACD", "ACD")),
                  UncertaintyConfig(target_sbp=125))
    by_c = {p.c: p for p in rep.population}
    assert by_c[1.0].bp_goal_class == "GOAL_ROBUST"
    g1 = {x.name: x for x in by_c[1.0].criteria}["GOAL-SBP@k3"]
    assert g1.certified and g1.method == "EXHAUSTIVE_VERTEX_CERTIFIED"
    assert by_c[2.0].bp_goal_class == "ROBUSTNESS_NOT_ESTABLISHED" and "GOAL-SBP@k3" in by_c[2.0].not_established


@pytest.mark.parametrize("prof,base,path,cfg", [
    (naive(), B, ("AC", "ACD", "ACD"), UncertaintyConfig(target_sbp=145)),
    (make(sbp0=185, dbp0=100), Baseline(185, 100, 220, 45), ("CD", "CD", "CD"), UncertaintyConfig(target_sbp=170)),
    (make(sbp0=150, dbp0=75), Baseline(150, 75, 220, 45), ("AC", "ACD", "ACD"), UncertaintyConfig(target_sbp=150)),
    (treated(baseline_bp_state="C"), Baseline(140, 78, 220, 45), ("CD", "CD", "CD"), UncertaintyConfig(target_sbp=150)),
    (treated(baseline_bp_state="A"), Baseline(100, 80, 220, 45), ("AC", "ACD", "ACD"), UncertaintyConfig(target_sbp=125)),
    (treated(baseline_bp_state="A"), Baseline(112, 85, 220, 45), ("AC", "ACD", "ACD"), UncertaintyConfig(target_sbp=130)),
    (preg_on_A(), B, ("CD", "CD", "CD"), UncertaintyConfig(target_sbp=145)),
])
def test_no_unsupported_robust_or_goal_robust_labels(prof, base, path, cfg):
    rem = "C" if prof.baseline_bp_state == "A" and prof.pregnant else None
    rep = analyse(prof, base, T(path, remediation=rem), cfg)
    assert rep.m4_status == "VERIFIED"
    for p in rep.population:
        safety = [x for x in p.criteria if x.kind == "safety"]
        goal = [x for x in p.criteria if x.kind == "goal"]
        if p.bp_class == "ROBUSTLY_VERIFIED":
            assert all(x.certified and x.holds_robust for x in safety)
        if p.bp_class == "UNCERTAINTY_SENSITIVE":
            assert any(not x.holds_robust for x in safety)                 # concrete witness
        if p.bp_goal_class == "GOAL_ROBUST":
            assert goal[0].certified and goal[0].holds_robust
        if p.bp_class == "ROBUSTNESS_NOT_ESTABLISHED":
            assert all(x.holds_robust for x in safety) and not all(x.certified for x in safety)
        for x in p.criteria:
            assert x.method == ("EXHAUSTIVE_VERTEX_CERTIFIED" if x.certified else "VERTEX_APPROXIMATION")


def test_method_statement_distinguishes_exhaustive_search_from_diagnostic_sampling():
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")))
    text = " ".join(rep.method_notes)
    assert "CORNER" in text and "DIAGNOSTIC only" in text and "never establishes robustness" in text
    assert "ROBUSTNESS_NOT_ESTABLISHED" in text and "66.6206" in text
    assert all(x.certified for p in rep.population for x in p.criteria)


def test_individual_layer_flags_uncertified_population_extremes():
    rep = analyse(treated(baseline_bp_state="C"), Baseline(140, 78, 220, 45), T(("CD", "CD", "CD")))
    assert all(any(f.startswith("POPULATION_EXTREMES_NOT_CERTIFIED:") for f in i.flags) for i in rep.individual)


def test_lipid_evidence_grades_not_upgraded():
    r = analyse(naive(), B, T(("AC", "ACD", "ACD"), statin=(0, 1, 1)), UncertaintyConfig(tc_target_pct=-25)).lipids
    assert r.tc_goal_evidence_grade == "spec_reported_unverified"          # STELLAR TC values enumerated
    assert r.tc_absolute_evidence_grade == "spec_reported_unverified"
    assert r.hdl_absolute_evidence_grade == "partially_verified"           # STELLAR HDL + EuBIVAS
    n = analyse(naive(), B, T(("AC", "ACD", "ACD"))).lipids
    assert n.tc_goal_evidence_grade == "NOT_APPLICABLE_NO_STATIN"
    assert n.tc_absolute_evidence_grade == "partially_verified"            # EuBIVAS CVs only


def test_h3_flags_dickerson_class_mismatch():
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")))
    fl = {i.scenario: i.flags for i in rep.individual}
    assert "H3_AB_CORRELATION_FROM_ACEI_BETABLOCKER_PAIR" in fl["H3"]
    assert all("H3_AB_CORRELATION_FROM_ACEI_BETABLOCKER_PAIR" not in fl[s] for s in ("H1", "H2"))
    why = "normal heterogeneity Z: labelled sensitivity assumption only (D-M5-09), Bell abstract anchor"
    mc = analyse(naive(), B, T(("AC", "ACD", "ACD")),
                 monte_carlo=MonteCarloSpec({"heterogeneity": Distribution("normal", why)}, n=200, scenario="H3"))
    assert "H3_AB_CORRELATION_FROM_ACEI_BETABLOCKER_PAIR" in mc.monte_carlo.flags


def test_keenan_15_month_rounding_documented_and_variance_column_kept():
    p = uget("TAU2_DBP_K3")
    assert p.bounds == (24.5, 26.7) and "5.17" in p.notes and "93.1 - 2*33.2" in p.notes
    assert 93.1 - 2 * 33.2 == pytest.approx(26.7) and round(math.sqrt(26.7), 2) == 5.17


def test_velocity_certificate_uses_the_previous_regimen():
    rep = analyse(treated(baseline_bp_state="C"), Baseline(140, 78, 220, 45), T(("CD", "CD", "CD")))
    p2 = {x.name: x for x in [p for p in rep.population if p.c == 2.0][0].criteria}
    assert not p2["R-VEL-DBP@k1"].certified and "C1 failed" in p2["R-VEL-DBP@k1"].certificate   # C -> CD
    assert p2["R-VEL-DBP@k2"].certified and "unchanged" in p2["R-VEL-DBP@k2"].certificate       # CD -> CD


def test_interior_diagnostic_contradiction_blocks_certification(monkeypatch):
    """Defensive guard: if the interior diagnostic ever exceeded a certified corner extreme (an implementation defect),
    the criterion is not certified and the report is flagged."""
    import sec_care.uncertainty.robustness as R
    real = R.P.population_layer

    def fake(*a, **k):
        out = real(*a, **k)
        out["sbp"].interior_exceeded.append("sbp:stage_min[k1]")
        return out
    monkeypatch.setattr(R.P, "population_layer", fake)
    rep = analyse(naive(), B, T(("AC", "ACD", "ACD")))
    c = {x.name: x for x in rep.population[0].criteria}["R-BP-FLOOR-S@k1"]
    assert not c.certified and "contradicted" in c.certificate
    assert "CERTIFICATE_CONTRADICTED_BY_INTERIOR_DIAGNOSTIC" in rep.flags
    assert rep.bp_class() == "ROBUSTNESS_NOT_ESTABLISHED"
