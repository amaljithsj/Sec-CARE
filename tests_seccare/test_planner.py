"""Milestone 3: action space, M3 extensions, sequential planner, M1/M2 integration, reproducibility.
Expected counts are hand-derived from the canonical graph and the week-0 remediation definition."""
from __future__ import annotations

import pytest

from sec_care.knowledge.guidelines import UNKNOWN
from sec_care.knowledge.ontology import DrugClass as DC
from sec_care.planner import PlannerConfig, plan
from sec_care.planner import m1_bridge as M1
from sec_care.planner.action_space import (classify_bp, classify_glyc, classify_statin, remediation_targets,
                                           structural_bp_paths, structural_bp_plans)
from sec_care.planner.planner import attribute_rule_rejection, classify_infeasibility
from sec_care.scm import Baseline, simulate
from sec_care.scm.effects import bp_effect

from conftest import make

B = Baseline(sbp0=150, dbp0=95, tc0=220, hdl0=45)


def facts(prof, remediate=True, ext=False):
    return prof.to_facts() + M1.mode_facts(remediate, ext)


def treated(**kw):
    """Profile with a treated baseline (escalation inputs irrelevant)."""
    return make(sbp0=None, dbp0=None, risk10_percent=None, risk10_unit=None, target_sbp=None, **kw)


# --------------------------------------------------------------------------- action types
@pytest.mark.parametrize("src,dst,t", [
    ("0", "0", "maintain"), ("0", "A", "initiate"), ("0", "AC", "initiate_dual"), ("A", "A2", "titrate_up"),
    ("A", "AC", "add_class"), ("A2", "AC", "add_class_with_dose_reduction"), ("AC", "ACD", "add_class"),
    ("A", "C", "switch"), ("A", "0", "discontinue"), ("AC", "CD", "switch"),
])
def test_bp_action_types(src, dst, t):
    assert classify_bp(src, dst) == t


def test_statin_and_glycemic_action_types():
    assert [classify_statin(*x) for x in ((0, 0), (0, 1), (1, 2), (2, 1), (1, 0))] == \
        ["maintain", "initiate", "escalate", "step_down", "stop"]
    assert [classify_glyc(*x) for x in (("none", "met"), ("met", "met_sglt2i"), ("met", "met"))] == \
        ["initiate", "add_agent", "maintain"]


# --------------------------------------------------------------------------- week-0 baseline remediation (CAND-6) Python == ASP
REMEDIATION_CASES = [
    (dict(pregnant=True, baseline_bp_state="A"), {"0", "C", "D"}),
    (dict(pregnant=True, baseline_bp_state="AC"), {"C", "CD"}),
    (dict(pregnant=True, baseline_bp_state="BD"), {"D", "CD"}),
    (dict(potassium=5.5, egfr=60, baseline_bp_state="ACD"), {"CD"}),
    (dict(potassium=5.5, egfr=60, baseline_bp_state="A2"), {"0", "C", "D"}),
    (dict(egfr=20, loop_dose_feq_mg=250, baseline_bp_state="D"), {"0", "A", "B", "C"}),
    (dict(baseline_bp_state="A"), set()),                                      # baseline not forbidden
]


@pytest.mark.parametrize("kw,expected", REMEDIATION_CASES)
def test_remediation_targets_python_equals_asp(kw, expected):
    prof = treated(**kw)
    derived = M1.derived_facts(facts(prof))
    forb = frozenset(c for c in DC if f"forbidden_class(p,{c.value})" in derived)
    pre = f'remediation_target(p,"{prof.baseline_bp_state}","'
    asp = {a[len(pre):-2] for a in derived if a.startswith(pre)}
    assert remediation_targets(prof.baseline_bp_state, forb) == asp == expected


# Hand derivation: n3(R) = number of 3-stage paths from the remediated regimen R in the subgraph of non-forbidden
# states (stage 1 follows the canonical graph FROM R, including maintaining R).
#  pregnant (no A/B): 0->{0,C,D,CD}, C->{C,C2,CD}, D->{D,D2,CD}, C2->{C2,CD}, D2->{D2,CD}, CD->{CD}:
#    n3(0) = 24, n3(C) = n3(D) = 10, n3(CD) = 1.  Distinct (b1,b2,b3) by inclusion-exclusion: 44 - 7 - 7 - 1 + 1 = 30.
#  eGFR<30, thiazide excluded (no D): n3(0) = 41, n3(A) = n3(B) = 10, n3(C) = 16 (77 plans; 52 distinct paths).
@pytest.mark.parametrize("kw,n_plans,n_paths", [
    (dict(pregnant=True, baseline_bp_state="A"), 44, 30),     # R in {0,C,D}: 24 + 10 + 10
    (dict(pregnant=True, baseline_bp_state="AC"), 11, 10),    # R in {C,CD}: 10 + 1
    (dict(potassium=5.5, egfr=60, baseline_bp_state="ACD"), 1, 1),
    (dict(egfr=20, loop_dose_feq_mg=250, baseline_bp_state="D"), 77, 52),   # R in {0,A,B,C}: 41 + 10 + 10 + 16
])
def test_remediation_admissible_counts(kw, n_plans, n_paths):
    adm = M1.admissible_bp_plans(facts(treated(**kw)))
    assert len(adm) == n_plans and len(M1.admissible_bp_paths(facts(treated(**kw)))) == n_paths
    assert all(r is not None for r, *_ in adm)          # M1 + extension: no plan keeps the contraindicated regimen


def test_remediation_off_keeps_m1_unsat():
    assert not M1.admissible_bp_paths(facts(treated(pregnant=True, baseline_bp_state="A"), remediate=False))


def test_stage1_must_follow_the_chosen_remediated_regimen():
    f = facts(treated(pregnant=True, baseline_bp_state="A"))
    assert M1.models(f, M1.force(bp=("C2", "C2", "C2"), remediation="C"), limit=1)      # C -> C2 canonical
    assert not M1.models(f, M1.force(bp=("C2", "C2", "C2"), remediation="0"), limit=1)  # 0 -> C2 not an edge
    assert not M1.models(f, M1.force(bp=("C", "C", "C"), remediation="A"), limit=1)     # A is not a target


# --------------------------------------------------------------------------- extensions leave canonical spaces unchanged
@pytest.mark.parametrize("kw,n", [
    (dict(), 110), (dict(potassium=5.5, egfr=60), 24), (dict(egfr=20, potassium=5.5, loop_dose_feq_mg=250), 7),
    (dict(egfr=20, potassium=4.5, loop_dose_feq_mg=250), 41), (dict(sbp0=145), 71),
    (dict(sbp0=145, potassium=5.5, egfr=60), 13), (dict(sbp0=160), 17), (dict(dialysis=True), 110),
])
def test_canonical_bp_counts_with_extensions_loaded(kw, n):
    assert len(M1.admissible_bp_paths(facts(make(**kw), remediate=True, ext=True))) == n


@pytest.mark.parametrize("kw,ext,n", [
    (dict(diabetes_dx=True, egfr=60), False, 6), (dict(diabetes_dx=True, egfr=60), True, 10),
    (dict(diabetes_dx=True, egfr=40), True, 1), (dict(diabetes_dx=True, egfr=40, on_metformin=True), True, 10),
    (dict(), True, 1),
])
def test_glycemic_menu_modes(kw, ext, n):
    assert len(M1.admissible_glyc_paths(facts(make(**kw), ext=ext))) == n


@pytest.mark.slow
def test_joint_space_unchanged_with_extensions():
    m = M1.models(facts(make()), project="bp_action/3; statin_at/3; life_on/3; glyc_at/3")
    assert len(m) == 70_400


def test_structural_paths():
    assert len(structural_bp_paths("0")) == 110
    assert len(structural_bp_paths("A")) == 24
    assert structural_bp_plans("0") == [(None, *p) for p in structural_bp_paths("0")]
    # baseline A + targets {0,C,D}: 24 unremediated canonical A-paths (kept so M1 rejects them with reasons)
    # + n3 in the full graph from 0 (110), C (38 = 16+11+3+3+5) and D (38, symmetric)
    assert len(structural_bp_plans("A", {"0", "C", "D"})) == 24 + 110 + 38 + 38


# --------------------------------------------------------------------------- planner: feasibility, objective, rejections
def test_plan_meets_target_with_minimal_burden():
    p = plan(make(sbp0=150, dbp0=95), B, PlannerConfig(target_sbp=130))
    assert p.status == "PLANNED"
    assert p.n_structural == 110 and p.n_m1_admissible == 71 and p.n_feasible == 71
    assert p.stages[2].sbp.point <= 130
    # no dual state reaches 130 from 150 (AC: 150 - 16.58 = 133.4), so a triple is the least burden
    assert p.alternatives and all(not a.goal_met_point or a.burden_k3 >= (3, 0) for a in p.alternatives)
    assert p.bp_path == ("AC", "ACD", "ACD")          # lexicographic tie-break among equal-burden triples


def test_partition_and_attribution_complete():
    p = plan(make(sbp0=150, dbp0=95), B, PlannerConfig(target_sbp=130))
    rule_rej = [r for r in p.rejected if r.stage == "M1_RULES"]
    assert len(rule_rej) == 110 - 71
    assert all(r.reasons == ("k1:0:R-ESCAL-STAGE2",) for r in rule_rej)
    for r in p.rejected:
        assert "UNATTRIBUTED_M1_REJECTION" not in r.reasons and "UNATTRIBUTED_M1_BOUND_REJECTION" not in r.reasons


def test_hyperkalemia_rejections_named():
    p = plan(make(sbp0=150, dbp0=95, potassium=5.5, egfr=60), B, PlannerConfig(target_sbp=130))
    rule_rej = [r for r in p.rejected if r.stage == "M1_RULES"]
    assert len(rule_rej) == 110 - 13                    # SBP0 150 also triggers R-ESCAL-STAGE2 (13 admissible)
    assert all(any("C-RAS-HYPERK" in x or "R-ESCAL-STAGE2" in x for x in r.reasons) for r in rule_rej)
    assert sum(any("C-RAS-HYPERK" in x for x in r.reasons) for r in rule_rej) == 110 - 24
    assert not ({"A", "B"} & set("".join(p.bp_path)))


# --------------------------------------------------------------------------- model-specification conflict (requirement x bounds)
CONFLICT_CASES = [
    # (sbp0, dbp0, target, bound rule): duals drop SBP by 18.6 + 0.2*(SBP0-160) per M2 -> > 25 above SBP0 192
    (200, 110, 130, "R-VEL-SBP"),
    (195, 100, 130, "R-VEL-SBP"),
    (165, 125, 130, "R-VEL-DBP"),        # every dual drops DBP by >= 15.3 mmHg at DBP0 125 (cap 15)
    (155, 125, 130, "R-VEL-DBP"),        # combo triggered by SBP0 > target + 20, not by SBP0 >= 160
]


@pytest.mark.parametrize("sbp0,dbp0,target,bound", CONFLICT_CASES)
def test_requirement_and_velocity_conflict_is_reported_as_model_specification_conflict(sbp0, dbp0, target, bound):
    p = plan(make(sbp0=sbp0, dbp0=dbp0), Baseline(sbp0, dbp0, 220, 45), PlannerConfig(target_sbp=target))
    assert p.status == "MODEL_SPECIFICATION_CONFLICT" and p.n_feasible == 0
    assert p.bp_path is None and p.stages == () and p.remediation is None          # no plan, nothing relaxed
    c = p.conflict
    assert "R-ESCAL-COMBO" in c.requirement_rules and c.bound_rules == (bound,)
    assert len(c.eliminated_by_bounds) == p.n_m1_admissible > 0
    assert all(f"{bound}@k1" in r.reasons for r in c.eliminated_by_bounds)
    assert c.within_bounds_blocked_by_requirement
    assert all(any("R-ESCAL-" in x for x in r.reasons) for r in c.within_bounds_blocked_by_requirement)
    assert "NOT a finding of clinical infeasibility" in c.note and any(c.note == n for n in p.policy_notes)
    assert not any("infeasib" in n.lower() and "not" not in n.lower() for n in p.policy_notes)


def test_sbp200_conflict_details():
    p = plan(make(sbp0=200, dbp0=110), Baseline(200, 110, 220, 45), PlannerConfig(target_sbp=130))
    c = p.conflict
    assert p.n_m1_admissible == 17 and len(c.eliminated_by_bounds) == 17
    assert c.requirement_rules == ("R-ESCAL-COMBO", "R-ESCAL-STAGE2")    # deferral paths violate both
    blocked = {r.bp_path for r in c.within_bounds_blocked_by_requirement}
    assert ("0", "0", "0") in blocked and ("A", "A", "A") in blocked
    assert not (blocked & {r.bp_path for r in c.eliminated_by_bounds})
    # independent numeric oracle on the M2 predictions (M1 bounds: SBP>=90, DBP>=60, |dSBP|<=25, |dDBP|<=15)
    def within(path):
        st = simulate(Baseline(200, 110, 220, 45), path, (0, 0, 0))
        s, d = [200] + [x.sbp.point for x in st], [110] + [x.dbp.point for x in st]
        return all(v >= 90 for v in s[1:]) and all(v >= 60 for v in d[1:]) and \
            all(abs(s[k] - s[k - 1]) <= 25 for k in (1, 2, 3)) and all(abs(d[k] - d[k - 1]) <= 15 for k in (1, 2, 3))
    assert all(within(bp) for bp in blocked)
    rule_rejected = {r.bp_path for r in p.rejected if r.stage == "M1_RULES"}
    assert len(rule_rejected) == 110 - 17 and all(not within(bp) for bp in rule_rejected - blocked)
    assert len(blocked) == sum(within(bp) for bp in rule_rejected) == 77
    # neither rule was relaxed: the full M1 program still rejects every within-bounds plan
    f = facts(make(sbp0=200, dbp0=110))
    assert not any(M1.models(f, M1.force(bp=bp), limit=1) for bp in sorted(blocked))


def test_conflict_with_coexisting_contraindication_lists_only_requirement_blocked_plans():
    """Hyperkalemia removes A/B; the ablation probe removes only the requirement rules, so plans that are also
    contraindicated never appear among the within-bounds plans."""
    p = plan(make(sbp0=200, dbp0=110, potassium=5.5, egfr=60), Baseline(200, 110, 220, 45), PlannerConfig(target_sbp=130))
    assert p.status == "MODEL_SPECIFICATION_CONFLICT"
    blocked = p.conflict.within_bounds_blocked_by_requirement
    assert blocked and not any(set("AB") & set("".join(r.bp_path)) for r in blocked)
    assert all("C-RAS-HYPERK" not in " ".join(r.reasons) for r in blocked)


def test_no_conflict_just_below_the_velocity_boundary():
    p = plan(make(sbp0=190, dbp0=100), Baseline(190, 100, 220, 45), PlannerConfig(target_sbp=130))
    assert p.status in ("PLANNED", "PLANNED_GOAL_NOT_MET") and p.conflict is None
    assert p.bp_path[0] in {"AC", "AD", "BC", "BD", "CD"}


def test_exhaustion_by_rules_is_not_a_model_conflict():
    p = plan(treated(pregnant=True, baseline_bp_state="A"), B, PlannerConfig(target_sbp=140, remediate_baseline=False))
    assert p.status == "NO_ADMISSIBLE_TRAJECTORY" and p.conflict is None and p.n_m1_admissible == 0


@pytest.mark.parametrize("n_adm,n_blocked,status", [
    (17, 77, "MODEL_SPECIFICATION_CONFLICT"), (0, 5, "NO_ADMISSIBLE_TRAJECTORY"), (5, 0, "NO_ADMISSIBLE_TRAJECTORY"),
    (0, 0, "NO_ADMISSIBLE_TRAJECTORY"),
])
def test_classify_infeasibility(n_adm, n_blocked, status):
    assert classify_infeasibility(n_adm, n_blocked) == status


def test_ablation_is_exact_and_fails_loudly(monkeypatch):
    full, abl = M1.program(), M1.ablated_program(("R-ESCAL-COMBO", "R-ESCAL-STAGE2"))
    assert abl.count("[ablated for diagnosis:") == 3 and len(abl) < len(full)
    f = facts(make(sbp0=145))
    assert len(M1.admissible_bp_paths(f)) == 71
    assert len({tuple(a.arguments[2].string for a in sorted(m, key=str) if a.name == "bp_action")
                for m in M1.models(f, project="bp_action/3", ablate=("R-ESCAL-STAGE2",))}) == 110
    monkeypatch.setitem(M1.REQUIREMENT_RULES, "R-ESCAL-STAGE2", (":- not_in_program(P).",))
    M1.ablated_program.cache_clear()
    try:
        with pytest.raises(RuntimeError):
            M1.ablated_program(("R-ESCAL-STAGE2",))
    finally:
        M1.ablated_program.cache_clear()


def test_bound_violation_localisation():
    base = facts(make())
    assert M1.bound_violations(base, ("0", "0", "0"), {0: 120, 1: 89, 2: 95, 3: 95}, {0: 80, 1: 80, 2: 80, 3: 80}) \
        == ["R-BP-FLOOR-S@k1"]
    assert M1.bound_violations(base, ("0", "0", "0"), {0: 150, 1: 124, 2: 124, 3: 124}, {0: 80, 1: 80, 2: 80, 3: 80}) \
        == ["R-VEL-SBP@k1"]


def test_pregnancy_on_acei_is_remediated_at_week0_not_at_12_weeks():
    p = plan(treated(pregnant=True, baseline_bp_state="A"), B, PlannerConfig(target_sbp=140))
    assert p.status in ("PLANNED", "PLANNED_GOAL_NOT_MET") and p.n_m1_admissible == 44
    rm = p.remediation
    assert rm is not None and rm.weeks == 0 and rm.from_state == "A" and rm.to_state == "C" and rm.action == "switch"
    assert p.bp_path == ("CD", "CD", "CD")
    assert all("A" not in s.bp_state for s in p.stages)                 # ACEi never active from week 0
    assert [s.bp_action for s in p.stages] == ["add_class", "maintain", "maintain"]   # relative to remediated C
    assert 'review(p,0,"R-M3-BASELINE-REMEDIATION")' in p.m1_review
    assert {'assumption(p,0,"BASELINE-REMEDIATION-PROTOCOL-MODEL-ASSUMPTION")',
            'assumption(p,0,"BASELINE-REMEDIATION-WEEK0-TIMING-ASSUMPTION")'} <= set(p.m1_assumptions)
    assert {"BASELINE_REMEDIATED_AT_WEEK0", "REMEDIATION_STEADY_STATE_BY_STAGE1_ASSUMPTION"} <= set(rm.model_flags)
    assert all("BASELINE_REMEDIATED_AT_WEEK0" in s.model_flags for s in p.stages)


def test_remediated_predictions_are_recalculated_from_the_corrected_baseline():
    """Corrected baseline SBP_0r = SBP_0 - [F(R) - F(b0)]; stage values = SBP_0r - [F(b_k) - F(R)] (M2 effects)."""
    p = plan(treated(pregnant=True, baseline_bp_state="A"), B, PlannerConfig(target_sbp=140))
    rm = p.remediation
    fa, fr = bp_effect("A", 150, 95).sbp.point, bp_effect(rm.to_state, 150, 95).sbp.point
    assert rm.sbp.point == pytest.approx(150 - (fr - fa))
    for s in p.stages:
        assert s.sbp.point == pytest.approx(rm.sbp.point - (bp_effect(s.bp_state, 150, 95).sbp.point - fr))
    st = simulate(B, (rm.to_state,) * 3, (0, 0, 0), baseline_bp_state="A", extra_first_edges=frozenset({rm.to_state}))
    assert rm.sbp == st[0].sbp and rm.dbp == st[0].dbp


@pytest.mark.parametrize("kw,forbidden_letters", [
    (dict(pregnant=True, baseline_bp_state="A"), "AB"),
    (dict(pregnant=True, baseline_bp_state="AC"), "AB"),
    (dict(pregnant=True, baseline_bp_state="BD"), "AB"),
    (dict(potassium=5.5, egfr=60, baseline_bp_state="ACD"), "AB"),
    (dict(potassium=5.5, egfr=60, baseline_bp_state="A2"), "AB"),
    (dict(egfr=20, loop_dose_feq_mg=250, baseline_bp_state="D"), "D"),
])
def test_contraindicated_baselines_are_remediated_at_week0(kw, forbidden_letters):
    prof = treated(**kw)
    p = plan(prof, B, PlannerConfig(target_sbp=140))
    assert p.status in ("PLANNED", "PLANNED_GOAL_NOT_MET")
    rm = p.remediation
    assert rm is not None and rm.weeks == 0 and rm.from_state == prof.baseline_bp_state
    derived = M1.derived_facts(facts(prof))
    forb = frozenset(c for c in DC if f"forbidden_class(p,{c.value})" in derived)
    assert rm.to_state in remediation_targets(prof.baseline_bp_state, forb)
    assert not (set(forbidden_letters) & set(rm.to_state + "".join(p.bp_path)))
    assert p.stages[0].bp_action == classify_bp(rm.to_state, p.stages[0].bp_state)
    assert 'review(p,0,"R-M3-BASELINE-REMEDIATION")' in p.m1_review
    assert all(r.remediation is not None for r in p.alternatives)


def test_remediation_change_counting():
    """The mandatory week-0 remediation is not counted as a change; a further change at k=1 is."""
    p = plan(treated(pregnant=True, baseline_bp_state="A"), B, PlannerConfig(target_sbp=140, top_n=50))
    assert p.remediation.to_state == "C" and p.bp_path[0] == "CD"
    best_changes = 1                                     # C -> CD at k1
    q = plan(treated(pregnant=True, baseline_bp_state="AC"), B, PlannerConfig(target_sbp=140, top_n=50))
    assert q.remediation.to_state == "CD" and q.bp_path == ("CD", "CD", "CD")
    cand = {(c.remediation, c.bp_path): c.changes for c in q.alternatives}
    assert cand[("C", ("CD", "CD", "CD"))] == 1 and cand[("C", ("C", "C", "C"))] == 0
    assert [c.changes for c in p.alternatives if (c.remediation, c.bp_path) == ("D", ("CD", "CD", "CD"))] == [best_changes]


def test_unremediated_paths_rejected_with_named_reasons():
    p = plan(treated(pregnant=True, baseline_bp_state="A"), B, PlannerConfig(target_sbp=140))
    plain = [r for r in p.rejected if r.remediation is None]
    assert len(plain) == 24 and all(any("C-ACE-PREG" in x for x in r.reasons) for r in plain)
    assert p.n_structural == 210


def test_non_contraindicated_baseline_has_no_remediation():
    p = plan(make(sbp0=150, dbp0=95), B, PlannerConfig(target_sbp=130))
    assert p.remediation is None and all(c.remediation is None for c in p.alternatives)
    assert not any("REMEDIATION" in a for a in p.m1_review + p.m1_assumptions)


def test_remediation_disabled_reports_no_trajectory_with_reasons():
    p = plan(treated(pregnant=True, baseline_bp_state="A"), B, PlannerConfig(target_sbp=140, remediate_baseline=False))
    assert p.status == "NO_ADMISSIBLE_TRAJECTORY"
    assert all(any("C-ACE-PREG" in x for x in r.reasons) for r in p.rejected)


# --------------------------------------------------------------------------- M2 integration, provenance, temporal consistency
def test_stage_predictions_equal_scm_and_carry_provenance():
    p = plan(make(sbp0=150, dbp0=95), B, PlannerConfig(target_sbp=130))
    st = simulate(B, p.bp_path, p.statin_path, lifestyle_path=p.lifestyle_path, glycemic_path=p.glycemic_path)
    for a, b in zip(p.stages, st):
        assert a.sbp == b.sbp and a.tc == b.tc
        assert a.sbp.low <= a.sbp.point <= a.sbp.high
        assert {"POPULATION_AVERAGE_EFFECT", "ITE_EQUALS_CONDITIONAL_AVERAGE"} <= set(a.model_flags)
    assert 'warning(p,1,"COMBO-DBP-CRITERION-NOT-EVALUATED")' in p.m1_warnings
    assert "not an individual clinical outcome" in p.disclaimer


def test_temporal_consistency():
    p = plan(make(sbp0=150, dbp0=95, baseline_lifestyle=("diet",)), B, PlannerConfig(target_sbp=130))
    assert [s.k for s in p.stages] == [1, 2, 3] and [s.weeks for s in p.stages] == [12, 24, 52]
    prev = "0"
    for s in p.stages:
        assert s.bp_action == classify_bp(prev, s.bp_state)
        prev = s.bp_state
    assert all("diet" in s.lifestyle for s in p.stages)                     # lifestyle persistence
    assert list(p.statin_path) == sorted(p.statin_path)                     # statin monotone


def test_branch_labels_propagate_to_plan():
    p = plan(make(sbp0=150, dbp0=95, potassium=UNKNOWN, branches={"k_band": "gt5_0"}), B, PlannerConfig(target_sbp=130))
    assert 'assumed(p,k_band,"gt5_0")' in p.assumed_branches
    assert not ({"A", "B"} & set("".join(p.bp_path)))


def test_insufficient_information_short_circuits():
    p = plan(make(potassium=UNKNOWN), B, PlannerConfig(target_sbp=130))
    assert p.status == "INSUFFICIENT_INFORMATION" and "branch:k_band" in p.missing and p.bp_path is None


# --------------------------------------------------------------------------- lipid / glycemic policies
def test_lipid_maintain_and_prohibition():
    assert plan(make(sbp0=150, dbp0=95, baseline_statin_tier=1), B, PlannerConfig(target_sbp=130)).statin_path == (1, 1, 1)
    assert plan(make(sbp0=150, dbp0=95, baseline_statin_tier=1, fibrate="gemfibrozil"), B,
                PlannerConfig(target_sbp=130)).statin_path == (0, 0, 0)


def test_lipid_target_policy():
    """Target -30 %: tier 1 meets the point target (-31.3 %) but its upper envelope (-28.1 %) does not; tier 2
    meets both. Earliest point attainment (k1 needs tier >= 1) then lowest total intensity -> (1, 1, 2)."""
    p = plan(make(sbp0=150, dbp0=95), B, PlannerConfig(target_sbp=130, lipid_mode="target", tc_target_pct=-30))
    assert p.statin_path == (1, 1, 2)


def test_glycemic_least_change_and_extended_label():
    p = plan(make(sbp0=150, dbp0=95, diabetes_dx=True, egfr=60, on_metformin=True), B, PlannerConfig(target_sbp=130))
    assert p.glycemic_path == ("met", "met", "met")
    q = plan(make(sbp0=150, dbp0=95, diabetes_dx=True, egfr=60), B, PlannerConfig(target_sbp=130, glyc_extended=True))
    assert q.glycemic_path == ("none", "none", "none")
    assert 'assumption(p,0,"GLYC-EXTENDED-MENU-MODEL-ASSUMPTION")' in q.m1_assumptions


def test_dialysis_plan_flags_thiazide():
    p = plan(make(dialysis=True, sbp0=150, dbp0=95), B, PlannerConfig(target_sbp=130))
    assert p.status == "PLANNED"
    if any("D" in s for s in p.bp_path):
        assert any("R-DIALYSIS-GATE" in r for r in p.m1_review)


# --------------------------------------------------------------------------- configuration errors & reproducibility
@pytest.mark.parametrize("prof,cfg", [
    (make(target_sbp=UNKNOWN, sbp0=165), PlannerConfig()),                       # no target anywhere
    (make(sbp0=150, sbp_stages={0: 150, 1: 140}), PlannerConfig(target_sbp=130)),  # stage values are M2's job
    (make(sbp0=151, dbp0=95), PlannerConfig(target_sbp=130)),                     # profile/baseline mismatch
    (make(sbp0=150, dbp0=95), PlannerConfig(target_sbp=130, lipid_mode="target")),
])
def test_configuration_errors(prof, cfg):
    with pytest.raises(ValueError):
        plan(prof, B, cfg)


def test_deterministic_reproducibility():
    a = plan(make(sbp0=150, dbp0=95, potassium=5.5, egfr=60), B, PlannerConfig(target_sbp=130))
    b = plan(make(sbp0=150, dbp0=95, potassium=5.5, egfr=60), B, PlannerConfig(target_sbp=130))
    assert a == b


def test_rule_attribution_helper_unattributed_marker():
    assert attribute_rule_rejection(("C", "C", "C"), set(), "0") == ("UNATTRIBUTED_M1_REJECTION",)
