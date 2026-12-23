"""Milestone 4: independent temporal verifier (check-mode M1/M3 rules, transitions, remediation, conflicts,
tampering, planner integration). Trajectories below are built BY HAND unless stated otherwise."""
from __future__ import annotations

from dataclasses import replace
from itertools import product

import clingo
import pytest

from sec_care.knowledge.guidelines import UNKNOWN
from sec_care.knowledge.ontology import BP_ADJACENCY
from sec_care.planner import PlannerConfig, plan
from sec_care.planner import m1_bridge as M1
from sec_care.scm import Baseline
from sec_care.verification import (BOUND_RULES, REQUIREMENT_RULES, Trajectory, VerifierConfig, check_program,
                                   diagnose_conflict, verify)
import sys
import sec_care.verification.verifier  # noqa: F401,E402  (load submodules; the package re-exports a same-named function)
CPmod = sys.modules["sec_care.verification.check_program"]
Vmod = sys.modules["sec_care.verification.verifier"]

from conftest import make

B = Baseline(sbp0=150, dbp0=95, tc0=220, hdl0=45)
B200 = Baseline(200, 110, 220, 45)
NOG = ("none", "none", "none")
NOL = ((), (), ())


def T(bp, statin=(0, 0, 0), glyc=NOG, life=NOL, remediation=None, **kw):
    return Trajectory(tuple(bp), tuple(statin), tuple(glyc), tuple(life), remediation=remediation, **kw)


def naive(**kw):
    return make(sbp0=150, dbp0=95, **kw)


def treated(**kw):
    return make(sbp0=None, dbp0=None, risk10_percent=None, risk10_unit=None, target_sbp=None, **kw)


def rules_at(rep):
    return {(v.rule_id, v.where()) for v in rep.violations}


# =========================================================================== check-mode compilation (AST rewrite)
def test_every_integrity_constraint_is_rewritten_and_mapped():
    cp = check_program()
    m1_text = M1.program()
    n_src = sum(1 for line in m1_text.splitlines() if line.lstrip().startswith(":-"))
    assert len(cp.constraints) == n_src == 35
    assert len(cp.dropped_choice_rules) == 5                       # bp, statin, life, glyc (M1) + remediation (M3)
    assert not any(l.lstrip().startswith(("#false", ":-")) for l in cp.text.splitlines())  # no hard constraint left
    assert all(c.text in CPmod.CONSTRAINT_MAP for c in cp.constraints)
    assert {c.file for c in cp.constraints} == {"rules_temporal.lp", "rules_m3_extensions.lp"}
    # variables carried in the violation atom are exactly the positive-body variables (stage K where present)
    vel = next(c for c in cp.constraints if c.rule_id == "R-VEL-SBP")
    assert set(vel.variables) == {"P", "K", "V", "U"} and vel.scope == "transition"


def test_unmapped_constraint_fails_loudly(monkeypatch):
    key = next(iter(CPmod.CONSTRAINT_MAP))
    monkeypatch.delitem(CPmod.CONSTRAINT_MAP, key)
    CPmod.check_program.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="unmapped integrity constraint"):
            CPmod.check_program()
    finally:
        monkeypatch.undo()
        CPmod.check_program.cache_clear()


def test_stale_mapping_fails_loudly(monkeypatch):
    monkeypatch.setitem(CPmod.CONSTRAINT_MAP, "#false :- not_in_rules(P).", ("X", "structural", "patient"))
    CPmod.check_program.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="not present in the rules"):
            CPmod.check_program()
    finally:
        monkeypatch.undo()
        CPmod.check_program.cache_clear()


def _bp_isomorphism(prof):
    """Verifier rule violations (value-bound rules excluded, since the M1 solver call has no stage values) vs the
    M1 solver's admissible set, over all 110 structural BP paths with the other domains fixed."""
    admissible = M1.admissible_bp_paths(prof.to_facts() + M1.mode_facts(True, False))
    for b1 in BP_ADJACENCY["0"]:
        for b2 in BP_ADJACENCY[b1]:
            for b3 in BP_ADJACENCY[b2]:
                ev = Vmod._evaluate(prof, Baseline(prof.sbp0, prof.dbp0, 220, 45), T((b1, b2, b3)), VerifierConfig())
                rule_v = {v.rule_id for v in ev.violations} - BOUND_RULES
                assert (not rule_v) == ((b1, b2, b3) in admissible), ((b1, b2, b3), rule_v)


@pytest.mark.parametrize("kw", [dict(sbp0=145, dbp0=90), dict(sbp0=145, dbp0=90, potassium=5.5, egfr=60)])
def test_rule_isomorphism_bp_paths(kw):
    _bp_isomorphism(make(**kw))


@pytest.mark.slow
@pytest.mark.parametrize("kw", [dict(sbp0=165, dbp0=95), dict(sbp0=150, dbp0=95, egfr=20, loop_dose_feq_mg=250),
                                dict(sbp0=150, dbp0=95, pregnant=True), dict(sbp0=150, dbp0=95, dialysis=True)])
def test_rule_isomorphism_bp_paths_more_profiles(kw):
    _bp_isomorphism(make(**kw))


@pytest.mark.parametrize("kw", [dict(fibrate="gemfibrozil"), dict(fibrate="fenofibrate", baseline_statin_tier=1),
                                dict(baseline_statin_tier=2)])
def test_rule_isomorphism_statin_paths(kw):
    prof = naive(**kw)
    adm = M1.admissible_statin_paths(prof.to_facts())
    for s in product(range(3), repeat=3):
        ev = Vmod._evaluate(prof, B, T(("AC", "ACD", "ACD"), statin=s), VerifierConfig())
        assert (not ev.violations) == (s in adm), (s, ev.violations)


@pytest.mark.parametrize("kw,ext", [(dict(diabetes_dx=True, egfr=40), True), (dict(diabetes_dx=True, egfr=60), False),
                                    (dict(diabetes_dx=True, egfr=60), True)])
def test_rule_isomorphism_glycemic_sequences(kw, ext):
    prof = naive(**kw)
    adm = M1.admissible_glyc_paths(prof.to_facts() + M1.mode_facts(True, ext))
    for g in product(("none", "met", "met_sglt2i", "met_glp1ra"), repeat=3):
        ev = Vmod._evaluate(prof, B, T(("AC", "ACD", "ACD"), glyc=g), VerifierConfig(glyc_extended=ext))
        assert (not ev.violations) == (g in adm), (g, ev.violations)


def test_check_program_reports_missing_inputs_when_readiness_is_bypassed():
    """Raw facts without the tri-state status atoms (bypassing PatientProfile): M1's fail-closed constraints
    surface as named missing-information violations instead of UNSAT."""
    cp = check_program()
    ctl = clingo.Control(["0"], logger=lambda c, m: None)
    ctl.add("base", [], cp.text + 'patient(p). baseline_bp_state(p,"0"). baseline_statin_tier(p,0).\n'
            + T(("A", "A", "A")).facts("p"))
    ctl.ground([("base", [])])
    out = []
    ctl.solve(on_model=lambda m: out.append({str(a) for a in m.symbols(shown=True)}))
    assert len(out) == 1
    ids = {cp.constraint(int(a[5:a.index(",")])).rule_id for a in out[0] if a.startswith("m4_v(")}
    assert "M1-INPUT-REQUIRED" in ids


# =========================================================================== valid trajectories
def test_valid_hand_built_trajectory_verified_with_full_report():
    rep = verify(naive(), B, T(("AC", "ACD", "ACD")))
    assert rep.status == "VERIFIED" and rep.verified and rep.violations == ()
    assert [s.stage for s in rep.stages] == ["k0", "k1", "k2", "k3"] and [s.weeks for s in rep.stages] == [0, 12, 24, 52]
    assert [(t.source, t.target) for t in rep.transitions] == [("k0", "k1"), ("k1", "k2"), ("k2", "k3")]
    assert [t.bp[2] for t in rep.transitions] == ["initiate_dual", "add_class", "maintain"]
    assert all(s.status == "PASS" for s in rep.stages) and all(t.status == "PASS" for t in rep.transitions)
    assert rep.stages[1].sbp is not None and rep.m2_parameters
    assert any("ITE_EQUALS_CONDITIONAL_AVERAGE" in a for a in rep.unresolved_assumptions)
    assert 'warning(p,1,"COMBO-DBP-CRITERION-NOT-EVALUATED")' in rep.warnings
    assert "not a clinical validation" in rep.disclaimer


@pytest.mark.parametrize("kw,cfg", [
    (dict(sbp0=150, dbp0=95), PlannerConfig(target_sbp=130)),
    (dict(sbp0=150, dbp0=95, potassium=5.5, egfr=60), PlannerConfig(target_sbp=130)),
    (dict(sbp0=150, dbp0=95, egfr=20, loop_dose_feq_mg=100), PlannerConfig(target_sbp=130)),
    (dict(sbp0=150, dbp0=95, dialysis=True), PlannerConfig(target_sbp=130)),
    (dict(sbp0=150, dbp0=95, diabetes_dx=True, egfr=60, on_metformin=True), PlannerConfig(target_sbp=130)),
    (dict(sbp0=150, dbp0=95), PlannerConfig(target_sbp=130, lipid_mode="target", tc_target_pct=-30)),
])
def test_planner_trajectories_pass_independent_reverification(kw, cfg):
    p = plan(make(**kw), B, cfg)
    assert p.verified and p.verification.status == "VERIFIED" and p.verification.producer == "planner"
    rep = verify(make(**kw), B, T(p.bp_path, p.statin_path, p.glycemic_path, p.lifestyle_path,
                                  remediation=p.remediation.to_state if p.remediation else None))
    assert rep.status == "VERIFIED"
    assert tuple(s.sbp for s in rep.stages[1:]) == tuple(s.sbp for s in p.stages)


# =========================================================================== the three transitions
@pytest.mark.parametrize("bp,rule,where", [
    (("A2", "A2", "A2"), "R-STAGE1-ENTRY", "k0->k1"),          # 0 -> double dose
    (("ACD", "ACD", "ACD"), "R-STAGE1-ENTRY", "k0->k1"),        # 0 -> triple
    (("AC", "C", "C"), "R-CLASS-PERSIST", "k1->k2"),            # drops ACEi
    (("A", "ACD", "ACD"), "ST-BP-ADJACENCY", "k1->k2"),         # two steps in one stage
    (("AC", "ACD", "AC"), "R-CLASS-PERSIST", "k2->k3"),         # drops thiazide
    (("C", "C", "BCD"), "ST-BP-ADJACENCY", "k2->k3"),
])
def test_invalid_bp_transitions_localised(bp, rule, where):
    rep = verify(naive(), B, T(bp))
    assert rep.status == "VERIFICATION_FAILED"
    assert (rule, where) in rules_at(rep)
    tr = {f"{t.source}->{t.target}": t for t in rep.transitions}
    assert tr[where].status == "FAIL" and any(rule in x for x in tr[where].violations)
    assert all(t.status == "PASS" for k, t in tr.items() if k != where)


@pytest.mark.parametrize("statin,life,rule,where", [
    ((1, 0, 0), NOL, "R-STAT-MONO", "k1->k2"),
    ((1, 1, 0), NOL, "R-STAT-MONO", "k2->k3"),
    ((0, 0, 0), (("diet",), (), ()), "R-LIFE-PERSIST", "k1->k2"),
    ((0, 0, 0), (("diet",), ("diet",), ()), "R-LIFE-PERSIST", "k2->k3"),
])
def test_invalid_lipid_and_lifestyle_transitions(statin, life, rule, where):
    rep = verify(naive(), B, T(("AC", "ACD", "ACD"), statin=statin, life=life))
    assert rep.status == "VERIFICATION_FAILED" and rules_at(rep) == {(rule, where)}


def test_lifestyle_abandoned_from_baseline_is_a_k0_k1_transition():
    rep = verify(naive(baseline_lifestyle=("exercise",)), B, T(("AC", "ACD", "ACD")))
    assert rules_at(rep) == {("R-LIFE-PERSIST", "k0->k1")}


def test_glycemic_sequence_outside_menu():
    rep = verify(naive(diabetes_dx=True, egfr=60), B, T(("AC", "ACD", "ACD"), glyc=("met", "none", "met")))
    assert "ST-GLYC-MENU" in rep.violated_rules


def test_velocity_violation_localised_to_transition():
    rep = verify(make(sbp0=200, dbp0=110, potassium=5.5, egfr=60), B200, T(("CD", "CD", "CD")))
    assert ("R-VEL-SBP", "k0->k1") in rules_at(rep)


# =========================================================================== contraindications & interactions
def test_pregnancy_contraindication_every_stage():
    rep = verify(naive(pregnant=True), B, T(("A", "AC", "ACD")))
    assert rules_at(rep) == {("C-ACE-PREG", "k1"), ("C-ACE-PREG", "k2"), ("C-ACE-PREG", "k3")}
    assert dict((r, s) for r, s, _, _ in rep.rule_provenance)["C-ACE-PREG"]       # FDA label sources attached
    assert next(p for p in rep.rule_provenance if p[0] == "C-ACE-PREG")[2] == "verified_primary_text"


def test_hyperkalemia_restriction_and_branch():
    rep = verify(naive(potassium=5.5, egfr=60), B, T(("BC", "BCD", "BCD")))
    assert {r for r, _ in rules_at(rep)} == {"C-RAS-HYPERK"}
    rep2 = verify(naive(potassium=UNKNOWN, branches={"k_band": "gt5_0"}), B, T(("AC", "ACD", "ACD")))
    assert "C-RAS-HYPERK" in rep2.violated_rules and 'assumed(p,k_band,"gt5_0")' in rep2.assumed_branches
    assert any("C-RAS-HYPERK" in a for a in rep.unresolved_assumptions)      # model-assumption rule surfaced


def test_severe_ckd_thiazide_and_metformin():
    rep = verify(naive(egfr=20, loop_dose_feq_mg=250, diabetes_dx=True, on_metformin=True), B,
                 T(("CD", "CD", "CD"), glyc=("met", "met", "met")))
    assert {"C-HCTZ-CKD", "R-CHLOR-CLICK", "C-MET-CKD-CONTRA"} <= set(rep.violated_rules)
    ok = verify(naive(egfr=20, loop_dose_feq_mg=100), B, T(("CD", "CD", "CD")))   # CLICK-eligible: review only
    assert ok.status == "VERIFIED" and any("R-CHLOR-CLICK" in r for r in ok.review_flags)


def test_dialysis_metformin_blocked_thiazide_flagged_not_prohibited():
    rep = verify(naive(dialysis=True, diabetes_dx=True, on_metformin=True), B,
                 T(("AC", "ACD", "ACD"), glyc=("met", "met", "met")))
    assert {r for r, _ in rules_at(rep)} == {"R-MET-DIALYSIS"}
    ok = verify(naive(dialysis=True), B, T(("CD", "CD", "CD")))
    assert ok.status == "VERIFIED"
    assert any("R-DIALYSIS-GATE" in r for r in ok.review_flags)
    assert any("DIALYSIS-THIAZIDE-NO-TRIAL-EVIDENCE" in a for a in ok.unresolved_assumptions)


def test_invalid_drug_combinations():
    rep = verify(naive(), B, T(("AB", "AB", "AB")))                 # ACEi + ARB, outside the 16 states
    assert {"C-DUAL-RAS", "ST-BP-STATE-SPACE"} <= set(rep.violated_rules)
    assert ("C-DUAL-RAS", "k1") in rules_at(rep)
    gem = verify(naive(fibrate="gemfibrozil"), B, T(("AC", "ACD", "ACD"), statin=(1, 1, 1)))
    assert {r for r, _ in rules_at(gem)} == {"DDI-STAT-GEM"}
    feno = verify(naive(fibrate="fenofibrate", baseline_statin_tier=1), B, T(("AC", "ACD", "ACD"), statin=(1, 2, 2)))
    assert {r for r, _ in rules_at(feno)} == {"R-STAT-FENO"}
    bb = verify(naive(asthma=True, compelling_cardiac_indication=True, bb_use=((1, "propranolol"),)), B,
                T(("AC", "ACD", "ACD")))
    assert ("C-BB-NONSEL-ASTHMA", "k1") in rules_at(bb)
    liver = verify(naive(acute_hepatic_failure=True), B, T(("AC", "ACD", "ACD"), statin=(1, 1, 1)))
    assert {r for r, _ in rules_at(liver)} == {"C-STAT-LIVER-K72"}


# =========================================================================== missing information
def test_unknown_inputs_insufficient_information():
    rep = verify(naive(potassium=UNKNOWN), B, T(("AC", "ACD", "ACD")))
    assert rep.status == "INSUFFICIENT_INFORMATION" and "branch:k_band" in rep.missing and not rep.verified
    rep2 = verify(naive(), Baseline(150, 95, UNKNOWN, 45), T(("AC", "ACD", "ACD")))
    assert rep2.status == "INSUFFICIENT_INFORMATION" and "baseline:tc0" in rep2.missing


def test_missing_scenario_is_insufficient_information():
    rep = verify(naive(alt=150, alt_uln=40), B, T(("AC", "ACD", "ACD")))        # ALT > 3x ULN, no alt scenario
    assert rep.status == "INSUFFICIENT_INFORMATION"


# =========================================================================== week-0 remediation
PREG_A = dict(pregnant=True, baseline_bp_state="A")


def test_valid_week0_remediation():
    rep = verify(treated(**PREG_A), B, T(("CD", "CD", "CD"), remediation="C"))
    assert rep.status == "VERIFIED"
    assert [s.stage for s in rep.stages] == ["k0", "k0r", "k1", "k2", "k3"]
    assert [(t.source, t.target, t.bp[2]) for t in rep.transitions][:2] == [("k0", "k0r", "switch"),
                                                                             ("k0r", "k1", "add_class")]
    assert 'review(p,0,"R-M3-BASELINE-REMEDIATION")' in rep.review_flags
    assert rep.stages[1].sbp is not None


@pytest.mark.parametrize("prof_kw,traj,rule,where", [
    (PREG_A, T(("A", "A", "A")), "R-M3-BASELINE-REMEDIATION", "k0"),               # contraindicated kept
    (PREG_A, T(("A", "A", "A")), "C-ACE-PREG", "k1"),
    (PREG_A, T(("C", "CD", "CD")), "R-M3-BASELINE-REMEDIATION", "k0"),             # switched only at week 12
    (PREG_A, T(("C2", "C2", "C2"), remediation="0"), "R-M3-BASELINE-REMEDIATION", "k0r->k1"),
    (PREG_A, T(("B", "B", "B"), remediation="B"), "C-ACE-PREG", "k0->k0r"),       # remediation to ARB
    (PREG_A, T(("C", "AC", "AC"), remediation="C"), "C-ACE-PREG", "k2"),          # ACEi re-introduced
    (dict(baseline_bp_state="A"), T(("C", "C", "C"), remediation="C"), "R-M3-BASELINE-REMEDIATION", "k0->k0r"),
    (dict(potassium=5.5, egfr=60, baseline_bp_state="ACD"), T(("CD", "CD", "CD"), remediation="C"),
     "R-M3-BASELINE-REMEDIATION", "k0->k0r"),                                    # drops retained thiazide
])
def test_remediation_violations(prof_kw, traj, rule, where):
    rep = verify(treated(**prof_kw), B, traj)
    assert rep.status == "VERIFICATION_FAILED" and (rule, where) in rules_at(rep), rules_at(rep)


def test_remediation_mode_off_rejects_supplied_remediation():
    rep = verify(treated(**PREG_A), B, T(("CD", "CD", "CD"), remediation="C"), VerifierConfig(remediate_baseline=False))
    assert rep.status == "VERIFICATION_FAILED" and "R-M3-BASELINE-REMEDIATION" in rep.violated_rules


# =========================================================================== model-specification conflicts
def test_sbp200_conflict_not_clinical_infeasibility():
    rep = verify(make(sbp0=200, dbp0=110), B200, T(("AC", "AC", "AC")))
    assert rep.status == "MODEL_SPECIFICATION_CONFLICT" and not rep.verified
    assert rep.violated_rules == ("R-VEL-SBP",)
    c = rep.conflict
    assert c.conflict and c.n_verified_plans == 0 and c.n_bp_plans == 110
    assert c.requirement_rules == ("R-ESCAL-COMBO", "R-ESCAL-STAGE2") and c.bound_rules == ("R-VEL-SBP",)
    assert len(c.requirement_compliant_bound_violating) == 17 and len(c.bound_compliant_requirement_violating) == 77
    assert "NOT a finding of clinical infeasibility" in " ".join(rep.explanation)
    mono = verify(make(sbp0=200, dbp0=110), B200, T(("A", "A", "A")))           # violates only the requirement
    assert mono.status == "MODEL_SPECIFICATION_CONFLICT" and mono.violated_rules == ("R-ESCAL-COMBO",)


def test_requirement_violation_without_conflict_is_a_failure():
    rep = verify(make(sbp0=190, dbp0=100), Baseline(190, 100, 220, 45), T(("A", "A", "A")))
    assert rep.status == "VERIFICATION_FAILED" and rep.conflict is not None and not rep.conflict.conflict
    assert rep.conflict.n_verified_plans > 0


def test_conflict_plus_other_violation_is_a_failure():
    rep = verify(make(sbp0=200, dbp0=110, potassium=5.5, egfr=60), B200, T(("AC", "AC", "AC")))
    assert rep.status == "VERIFICATION_FAILED" and rep.conflict is None
    assert {"C-RAS-HYPERK", "R-VEL-SBP"} <= set(rep.violated_rules)


@pytest.mark.parametrize("sbp0,dbp0,bound", [(200, 110, "R-VEL-SBP"), (165, 125, "R-VEL-DBP")])
def test_planner_conflict_cross_checked_by_verifier(sbp0, dbp0, bound):
    p = plan(make(sbp0=sbp0, dbp0=dbp0), Baseline(sbp0, dbp0, 220, 45), PlannerConfig(target_sbp=130))
    assert p.status == "MODEL_SPECIFICATION_CONFLICT" and not p.verified and p.verification is None
    v = p.verifier_conflict
    assert v.conflict and v.n_verified_plans == 0 and bound in v.bound_rules
    assert set(v.requirement_rules) == set(p.conflict.requirement_rules)
    assert len(v.requirement_compliant_bound_violating) == p.n_m1_admissible


# =========================================================================== tampering / independence from the planner
def _planned():
    prof = naive()
    p = plan(prof, B, PlannerConfig(target_sbp=130))
    traj = T(p.bp_path, p.statin_path, p.glycemic_path, p.lifestyle_path,
             claimed_predictions=tuple((s.sbp.point, s.dbp.point, s.tc.point, s.hdl.point) for s in p.stages),
             producer="planner")
    return prof, p, traj


def test_tampered_claimed_predictions_detected():
    prof, p, traj = _planned()
    assert verify(prof, B, traj).status == "VERIFIED"
    bad = list(traj.claimed_predictions)
    bad[1] = (bad[1][0] - 5.0,) + bad[1][1:]
    rep = verify(prof, B, replace(traj, claimed_predictions=tuple(bad)))
    assert rep.status == "VERIFICATION_FAILED" and ("V-M2-PREDICTION-MISMATCH", "k2") in rules_at(rep)


def test_tampered_path_detected_even_with_planner_label():
    prof, p, traj = _planned()
    rep = verify(prof, B, replace(traj, bp_path=(p.bp_path[0], p.bp_path[0][:1], p.bp_path[0][:1])))
    assert rep.status == "VERIFICATION_FAILED" and "R-CLASS-PERSIST" in rep.violated_rules
    rep2 = verify(prof, B, replace(traj, statin_path=(1, 0, 0), claimed_predictions=None))
    assert "R-STAT-MONO" in rep2.violated_rules


def test_faked_stage_values_cannot_hide_a_velocity_violation():
    prof = make(sbp0=200, dbp0=110, potassium=5.5, egfr=60)
    fake = replace(prof, sbp_stages={0: 200, 1: 190, 2: 185, 3: 180}, dbp_stages={0: 110, 1: 105, 2: 100, 3: 98})
    rep = verify(fake, B200, T(("CD", "CD", "CD")))
    assert {"V-M2-PREDICTION-MISMATCH", "R-VEL-SBP"} <= set(rep.violated_rules)


def test_malformed_trajectory_rejected_not_crashed():
    rep = verify(naive(), B, T(("AC", "XYZ", "ACD")))
    assert rep.status == "VERIFICATION_FAILED" and rep.violated_rules == ("V-INPUT-MALFORMED",)
    rep2 = verify(naive(), B, T(("AC", "ACD")))
    assert rep2.violated_rules == ("V-INPUT-MALFORMED",)


def test_baseline_mismatch_detected():
    rep = verify(make(sbp0=151, dbp0=95), B, T(("AC", "ACD", "ACD")))
    assert "V-BASELINE-MISMATCH" in rep.violated_rules


# =========================================================================== planner integration
def test_planner_returns_verification_report_and_ranks_only_verified():
    p = plan(naive(), B, PlannerConfig(target_sbp=130))
    assert p.verified and p.verification.verified and p.n_verified == 1 + 5
    assert len(p.alternatives) == 5 and [a.rank for a in p.alternatives] == [2, 3, 4, 5, 6]
    assert p.m1_review == p.verification.review_flags
    assert any("verification:" in n for n in p.policy_notes)


def test_planner_rejects_candidates_failing_verification(monkeypatch):
    import sec_care.planner.planner as P
    real = P.verify
    first = {}

    def fake(profile, baseline, traj, cfg):
        rep = real(profile, baseline, traj, cfg)
        if not first:
            first["bp"] = traj.bp_path
            return replace(rep, status="VERIFICATION_FAILED", violations=())
        return rep
    monkeypatch.setattr(P, "verify", fake)
    p = plan(naive(), B, PlannerConfig(target_sbp=130))
    assert p.verified and p.bp_path != first["bp"]
    assert any(r.stage == "VERIFICATION_FAILED" and r.bp_path == first["bp"] for r in p.rejected)
    assert p.n_verification_failed == 1


def test_planner_never_labels_unverified_as_verified(monkeypatch):
    import sec_care.planner.planner as P
    real = P.verify
    monkeypatch.setattr(P, "verify", lambda *a: replace(real(*a), status="VERIFICATION_FAILED"))
    p = plan(naive(), B, PlannerConfig(target_sbp=130))
    assert p.status == "VERIFICATION_FAILED" and not p.verified and p.bp_path is None and p.verification is None
    assert p.n_verification_failed == p.n_feasible


def test_lazy_and_exhaustive_verification_select_the_same_plan():
    a = plan(naive(), B, PlannerConfig(target_sbp=130))
    b = plan(naive(), B, PlannerConfig(target_sbp=130, verify_all=True))
    assert a.bp_path == b.bp_path and a.alternatives == b.alternatives and b.n_verified == b.n_feasible


def test_verifier_is_deterministic():
    traj = T(("AC", "ACD", "ACD"))
    assert verify(naive(), B, traj) == verify(naive(), B, traj)


def test_verifier_does_not_import_the_planner():
    import ast as pyast
    from pathlib import Path
    for f in Path(Vmod.__file__).parent.glob("*.py"):
        tree = pyast.parse(f.read_text(encoding="utf-8"))
        mods = {n.module for n in pyast.walk(tree) if isinstance(n, pyast.ImportFrom) and n.module} | \
            {a.name for n in pyast.walk(tree) if isinstance(n, pyast.Import) for a in n.names}
        assert not any(m and "planner" in m for m in mods), f


# =========================================================================== mutation-driven assertions (M4 §mutation)
def test_requirement_violation_is_located_at_stage1():
    rep = verify(make(sbp0=200, dbp0=110), B200, T(("A", "A", "A")))
    assert rules_at(rep) == {("R-ESCAL-COMBO", "k1")}
    assert next(s for s in rep.stages if s.stage == "k1").status == "FAIL"


def test_offgraph_regimen_reported_at_each_stage_it_occurs():
    rep = verify(naive(), B, T(("AC", "ACD", "ABCD")))
    assert ("ST-BP-STATE-SPACE", "k3") in rules_at(rep) and ("C-DUAL-RAS", "k3") in rules_at(rep)
    assert not any(v.stage in ("k1", "k2") and v.transition is None for v in rep.violations)


def test_remediation_for_non_contraindicated_baseline_has_specific_detail():
    rep = verify(treated(baseline_bp_state="A"), B, T(("C", "C", "C"), remediation="C"))
    kinds = {v.detail.split(":")[0] for v in rep.violations if v.rule_id == "R-M3-BASELINE-REMEDIATION"}
    assert "remediation_without_contraindicated_baseline" in kinds


def test_stage1_transition_measured_from_the_remediated_regimen():
    """Hyperkalemic on ACD, remediated to CD, then C at k1: the dropped class is reported against the remediated
    regimen CD on the k0r->k1 transition (not against the contraindicated baseline)."""
    rep = verify(treated(potassium=5.5, egfr=60, baseline_bp_state="ACD"), B, T(("C", "C", "C"), remediation="CD"))
    assert ("R-CLASS-PERSIST", "k0r->k1") in rules_at(rep)
    v = next(v for v in rep.violations if v.rule_id == "R-CLASS-PERSIST")
    assert "CD->C" in v.detail
    tr = {(t.source, t.target): t for t in rep.transitions}
    assert tr[("k0r", "k1")].status == "FAIL" and tr[("k0", "k0r")].status == "PASS"


def test_bounds_alone_eliminating_every_plan_is_not_a_model_conflict():
    """Hyperkalemic on ACD with DBP0 52: in the only rule-compliant plan (week-0 remediation to CD, maintained) the
    predicted DBP stays below the 60 mmHg floor (removing the ACEi raises DBP by less than 8 mmHg). Bounds alone
    eliminate every plan and no escalation requirement is involved -> VERIFICATION_FAILED, not a conflict."""
    prof = treated(potassium=5.5, egfr=60, baseline_bp_state="ACD")
    rep = verify(prof, Baseline(100, 52, 220, 45), T(("CD", "CD", "CD"), remediation="CD"))
    assert rep.violated_rules == ("R-BP-FLOOR-D",)
    assert rep.status == "VERIFICATION_FAILED"
    assert rep.conflict is not None and not rep.conflict.conflict
    assert rep.conflict.requirement_rules == () and rep.conflict.bound_compliant_requirement_violating == ()


def test_conflict_scan_counts_only_requirement_only_plans():
    rep = verify(make(sbp0=200, dbp0=110, potassium=5.5, egfr=60), B200, T(("CD", "CD", "CD")))
    c = rep.conflict
    assert rep.status == "MODEL_SPECIFICATION_CONFLICT" and c.conflict
    assert c.bound_compliant_requirement_violating
    assert not any(set("AB") & set("".join(p[1:])) for p in c.bound_compliant_requirement_violating)
    assert not any(set("AB") & set("".join(p[1:])) for p in c.requirement_compliant_bound_violating)


@pytest.mark.parametrize("fake", [dict(conflict=False), dict(n_verified_plans=1)])
def test_planner_raises_on_planner_verifier_disagreement(monkeypatch, fake):
    import sec_care.planner.planner as P
    real = P.diagnose_conflict
    monkeypatch.setattr(P, "diagnose_conflict", lambda *a, **k: replace(real(*a, **k), **fake))
    with pytest.raises(RuntimeError, match="planner/verifier disagreement"):
        plan(make(sbp0=200, dbp0=110), B200, PlannerConfig(target_sbp=130))


def test_no_verified_result_without_m2_predictions(monkeypatch):
    """Defensive guard: if M2 cannot evaluate a trajectory that the rules accept (not reachable with the current
    rules and SCM), the verifier must not return VERIFIED."""
    def boom(*a, **k):
        raise ValueError("forced M2 failure")
    monkeypatch.setattr(Vmod, "simulate", boom)
    rep = verify(naive(), B, T(("AC", "ACD", "ACD")))
    assert rep.status == "VERIFICATION_FAILED" and rep.violated_rules == ("V-M2-NOT-EVALUABLE",)


def test_every_stage_or_transition_constraint_carries_its_stage_variable():
    for c in check_program().constraints:
        if c.scope in ("stage", "transition"):
            assert "K" in c.variables, c.location
        if c.scope == "transition":
            assert "(K-1)" in c.text, c.location            # genuinely relates stage K-1 to stage K
        if c.scope == "remediation":
            assert {"R", "T"} <= set(c.variables)
