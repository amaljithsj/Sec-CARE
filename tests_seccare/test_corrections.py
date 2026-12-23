"""Correction pass: ALT / fibrate scenarios, metformin boundary, CLICK, dialysis, escalation, validation,
registry (CR-1, CR-2, CR-6..CR-12; D-M1-ALT-SENS, D-M1-STATFIB-L3, D-M1-MET-45, D-M1-D5, D-M1-HCTZ-RECLASS)."""
from __future__ import annotations

import pytest

from sec_care.knowledge.guidelines import UNKNOWN, load_rules

from conftest import atoms, bp_breakdown, count, lipid_paths, make, satisfiable, solve

# --------------------------------------------------------------------------- ALT (CR-2)
def test_alt_exact_integer_boundary():
    assert count(make(alt=120, alt_uln=40), project="statin_at/3") == 10          # 3.000x: not triggered
    r = make(alt=120.001, alt_uln=40).readiness()                                  # just above 3x
    assert "scenario:alt" in r.missing


def test_alt_scenario_hard_and_warn():
    hard = make(alt=150, alt_uln=40, scenarios={"alt": "hard"})
    warn = make(alt=150, alt_uln=40, scenarios={"alt": "warn"})
    assert lipid_paths(hard) == {(0, 0, 0)}
    assert count(warn, project="statin_at/3") == 10
    assert 'review(p,0,"R-STAT-ALT3X")' in atoms(solve(warn, limit=1), "review")


def test_alt_requires_patient_specific_uln():
    with pytest.raises(ValueError):
        make(alt=150, alt_uln=None).to_facts()
    r = make(alt=150, alt_uln=UNKNOWN).readiness()
    assert "branch:alt3x" in r.missing


def test_k72_dominates_alt_warn_scenario():
    prof = make(alt=150, alt_uln=40, scenarios={"alt": "warn"}, acute_hepatic_failure=True)
    assert lipid_paths(prof) == {(0, 0, 0)}


def test_asp_alt3x_without_scenario_is_unsat():
    facts = make(alt=150, alt_uln=40, scenarios={"alt": "warn"}).to_facts().replace("scenario(p,alt,warn).", "")
    assert not satisfiable(facts)


# --------------------------------------------------------------------------- statin / fibrate (CR-1)
def test_statfib_maintain_scenario():
    prof = make(baseline_statin_tier=2, fibrate="fenofibrate", scenarios={"statfib": "maintain"})
    assert lipid_paths(prof) == {(2, 2, 2)}
    assert any("R-STAT-FENO" in r for r in atoms(solve(prof, limit=1), "review"))


def test_statfib_stepdown_scenario():
    prof = make(baseline_statin_tier=2, fibrate="fenofibrate", scenarios={"statfib": "stepdown"})
    assert lipid_paths(prof) == {(1, 1, 1)}
    assert any("R-STAT-FENO" in r for r in atoms(solve(prof, limit=1), "review"))


def test_statfib_scenarios_are_disjoint_and_cover_former_unsat():
    a = lipid_paths(make(baseline_statin_tier=2, fibrate="fenofibrate", scenarios={"statfib": "maintain"}))
    b = lipid_paths(make(baseline_statin_tier=2, fibrate="fenofibrate", scenarios={"statfib": "stepdown"}))
    assert a and b and not (a & b)


def test_statfib_scenario_required():
    r = make(baseline_statin_tier=2, fibrate="fenofibrate").readiness()
    assert "scenario:statfib" in r.missing


def test_fenofibrate_untreated_and_tier1():
    assert lipid_paths(make(fibrate="fenofibrate")) == {(0, 0, 0), (0, 0, 1), (0, 1, 1), (1, 1, 1)}
    assert lipid_paths(make(baseline_statin_tier=1, fibrate="fenofibrate")) == {(1, 1, 1)}


@pytest.mark.parametrize("tier", [0, 1, 2])
def test_gemfibrozil_any_baseline(tier):
    prof = make(baseline_statin_tier=tier, fibrate="gemfibrozil")
    assert prof.readiness().ready                       # no statfib scenario needed: prohibition dominates
    assert lipid_paths(prof) == {(0, 0, 0)}


def test_unknown_fibrate_tier2_branches():
    feno = make(baseline_statin_tier=2, fibrate=UNKNOWN, branches={"fibrate": "fenofibrate"},
                scenarios={"statfib": "maintain"})
    gem = make(baseline_statin_tier=2, fibrate=UNKNOWN, branches={"fibrate": "gemfibrozil"})
    assert lipid_paths(feno) == {(2, 2, 2)}
    assert lipid_paths(gem) == {(0, 0, 0)}


def test_statin_deescalation_still_forbidden_without_fibrate():
    assert not satisfiable(make(baseline_statin_tier=2), ":- not statin_at(p,1,1).")


# --------------------------------------------------------------------------- metformin boundaries (D-M1-MET-45)
@pytest.mark.parametrize("egfr,expected", [(29.999, 1), (30, 1), (44.999, 1), (45, 1), (45.001, 6)])
def test_metformin_initiation_boundaries(egfr, expected):
    assert count(make(diabetes_dx=True, egfr=egfr), project="glyc_at/3") == expected


def test_metformin_continuation_boundaries():
    m_in = solve(make(diabetes_dx=True, egfr=44.999, on_metformin=True), ':- not glyc_at(p,1,met).', limit=1)
    m_45 = solve(make(diabetes_dx=True, egfr=45, on_metformin=True), ':- not glyc_at(p,1,met).', limit=1)
    assert any("R-MET-CKD-CONT" in r for r in atoms(m_in, "review"))
    assert m_45 and not any("R-MET-CKD-CONT" in r for r in atoms(m_45, "review"))
    assert count(make(diabetes_dx=True, egfr=29.999, on_metformin=True), project="glyc_at/3") == 1


def test_no_metformin_review_at_egfr_ge45():
    m = solve(make(diabetes_dx=True, egfr=60, on_metformin=True), ':- not glyc_at(p,1,met).', limit=1)
    assert not any("R-MET-CKD-CONT" in r for r in atoms(m, "review"))


# --------------------------------------------------------------------------- CLICK (D-M1-D5)
@pytest.mark.parametrize("kw_ok,kw_bad", [
    (dict(egfr=15), dict(egfr=14.999)),
    (dict(loop_dose_feq_mg=200), dict(loop_dose_feq_mg=200.001)),
    (dict(potassium=3.5), dict(potassium=3.499)),
])
def test_click_boundaries(kw_ok, kw_bad):
    base = dict(egfr=20, potassium=4.5, loop_dose_feq_mg=0, aki_flag=False)
    assert count(make(**{**base, **kw_ok})) == 110
    assert count(make(**{**base, **kw_bad})) == 41


def test_click_initiation_extrapolation_flag():
    m = solve(make(egfr=20), ':- not bp_action(p,1,"D").', limit=1)
    assert 'assumption(p,1,"CLICK-INITIATION-EXTRAPOLATION")' in atoms(m, "assumption")
    m2 = solve(make(egfr=20, baseline_bp_state="C"), ':- not bp_action(p,1,"CD").', limit=1)
    assert 'assumption(p,1,"CLICK-INITIATION-EXTRAPOLATION")' not in atoms(m2, "assumption")


# --------------------------------------------------------------------------- dialysis (CR-8)
def test_dialysis_blocks_metformin_independently_of_egfr():
    assert count(make(dialysis=True, egfr=90, diabetes_dx=True), project="glyc_at/3") == 1
    assert count(make(dialysis=True, egfr=None, diabetes_dx=True), project="glyc_at/3") == 1   # eGFR not required


@pytest.mark.parametrize("k,expected", [(4.5, 110), (5.5, 24)])
def test_dialysis_does_not_prohibit_thiazides(k, expected):
    """Targeted correction 2026-12-05: dialysis alone prohibits no thiazide agent (recalculated counts:
    K+ <= 5 -> full 110-path graph; K+ > 5 -> 24, from C-RAS-HYPERK only)."""
    assert count(make(dialysis=True, potassium=k)) == expected


def _agents(prof):
    return atoms(solve(prof, limit=1), "admissible_d_agent")


@pytest.mark.parametrize("kw,expected", [
    (dict(egfr=60), {"hctz", "chlorthalidone"}),                                   # no eGFR restriction
    (dict(egfr=20, loop_dose_feq_mg=0), {"chlorthalidone"}),                       # CLICK-eligible; HCTZ model rule
    (dict(egfr=20, loop_dose_feq_mg=250), set()),                                  # CLICK-excluded; HCTZ model rule
    (dict(dialysis=True, egfr=90), {"hctz", "chlorthalidone"}),                    # dialysis: no agent prohibited
    (dict(dialysis=True, egfr=20, loop_dose_feq_mg=None, aki_flag=None), {"hctz", "chlorthalidone"}),  # recorded eGFR ignored
])
def test_thiazide_agent_admissibility(kw, expected):
    got = {a.split(",")[1].rstrip(")") for a in _agents(make(**kw))}
    assert got == expected


def test_dialysis_thiazide_states_flagged_and_click_not_applied():
    m = solve(make(dialysis=True, egfr=20, loop_dose_feq_mg=None, aki_flag=None),
              ':- not bp_action(p,1,"D").', limit=1)
    assert m, "D state must be admissible on dialysis"
    assert 'review(p,1,"R-DIALYSIS-GATE")' in atoms(m, "review")
    assert 'assumption(p,1,"DIALYSIS-THIAZIDE-NO-TRIAL-EVIDENCE")' in atoms(m, "assumption")
    assert not any("R-CHLOR-CLICK" in r for r in atoms(m, "review"))                 # CLICK not evaluated
    assert not any("CLICK" in a for a in atoms(m, "assumption"))
    assert not atoms(m, "required_d_agent")
    assert make(dialysis=True, egfr=20, loop_dose_feq_mg=None, aki_flag=None).readiness().ready  # no CLICK inputs needed


def test_dialysis_versus_non_dialysis_same_recorded_egfr():
    """No eGFR inference in either direction: the same recorded eGFR 20 restricts thiazides only off dialysis."""
    assert count(make(egfr=20, loop_dose_feq_mg=250)) == 41
    assert count(make(dialysis=True, egfr=20, loop_dose_feq_mg=250)) == 110


def test_dialysis_does_not_infer_egfr_band():
    """No eGFR inference: a dialysis patient with eGFR 90 is not treated as eGFR<30 by eGFR rules
    (no CLICK review, no CLICK assumptions), only by the explicit dialysis gate."""
    m = solve(make(dialysis=True, egfr=90), ':- not bp_action(p,1,"A").', limit=1)
    assert any("FLAG-RAS-CKD-MONITOR" in r for r in atoms(m, "review"))
    assert not any("R-CHLOR-CLICK" in r for r in atoms(m, "review"))


def test_dialysis_with_egfr_ge30_warns():
    prof = make(dialysis=True, egfr=35)
    assert any("DIALYSIS-EGFR-NOT-USED" in w for w in prof.readiness().warnings)
    assert 'warning(p,0,"DIALYSIS-EGFR-NOT-USED")' in atoms(solve(prof, limit=1), "warning")


# --------------------------------------------------------------------------- escalation (CR-11, m1)
def test_combo_relaxation_rule_exercised_with_low_target():
    """RT-ESC-5: kills the former surviving mutant of the combo->monotherapy relaxation constraint."""
    prof = make(target_sbp=115, sbp0=136, dbp0=80, risk10_percent=5, egfr=20, potassium=5.5, loop_dose_feq_mg=250)
    assert bp_breakdown(prof) == {"C": 3}


def test_combo_dbp_warning_emitted_when_combo_evaluated():
    assert 'warning(p,1,"COMBO-DBP-CRITERION-NOT-EVALUATED")' in atoms(solve(make(), limit=1), "warning")
    assert not atoms(solve(make(baseline_bp_state="A"), limit=1), "warning")


# --------------------------------------------------------------------------- validation (CR-6, CR-7, m3, m4)
@pytest.mark.parametrize("kw", [
    dict(egfr=-5), dict(potassium=12), dict(sbp0=400), dict(dbp0=0), dict(bmi_stages={1: 5}),
    dict(risk10_percent=150), dict(alt_uln=0), dict(loop_dose_feq_mg=-1),
])
def test_plausibility_bounds(kw):
    with pytest.raises(ValueError):
        make(**kw).to_facts()


def test_risk_unit_required_no_fraction_heuristic():
    with pytest.raises(ValueError):
        make(risk10_unit=None).to_facts()
    assert make(risk10_percent=0.5).readiness().ready          # genuine sub-1 % risk accepted (CR-6)


def test_stage_values_must_be_contiguous():
    with pytest.raises(ValueError):
        make(sbp_stages={0: 150, 2: 100}).to_facts()


def test_unlisted_beta_blocker_rejected_in_asp():
    facts = make(compelling_cardiac_indication=True).to_facts() + "bb_use(p,1,atenolol).\n"
    assert not satisfiable(facts)


# --------------------------------------------------------------------------- registry (RT-REG-1/2/5)
def test_registry_reclassifications():
    r = load_rules()
    assert r["C-HCTZ-CKD"].category == "conditional_restriction+model_assumption"
    assert r["C-RAS-HYPERK"].category == "model_assumption"
    assert r["R-STAT-ALT3X"].category == "model_assumption"
    assert r["C-STAT-LIVER-K72"].category == "clinical_contraindication"
    assert r["C-STAT-LIVER"].is_superseded
    assert r["C-BB-NONSEL-ASTHMA"].verification_status == "partially_verified"
    assert r["C-MET-CKD-NOINIT"].verification_status == "partially_verified"
    for rule in r.values():
        if rule.category == "clinical_contraindication":
            assert rule.verification_status in ("verified_primary_text", "partially_verified"), rule.rule_id
        assert rule.decision_id


# --------------------------------------------------------------------------- RT-REG-3: rule -> toggling test coverage table
COVERAGE = {
    "C-DUAL-RAS": "test_rules::test_dual_ras_constraint_blocks_injected_state",
    "C-ACE-PREG": "test_rules::test_pregnancy_removes_ace_and_arb_DERIVED",
    "C-RAS-HYPERK": "test_rules::test_potassium_boundary_scaled_integer",
    "C-HCTZ-CKD": "test_rules::test_ckd_normal_k_thiazide_excluded_41_SPEC",
    "R-CHLOR-CLICK": "test_corrections::test_click_boundaries",
    "R-DIALYSIS-GATE": "test_corrections::test_dialysis_thiazide_states_flagged_and_click_not_applied",
    "C-BB-NONSEL-ASTHMA": "test_rules::test_nonselective_bb_forbidden_in_asthma",
    "R-BB-CARDIOSEL-ASTHMA": "test_rules::test_cardioselective_bb_forbidden_if_asthma_uncontrolled",
    "R-BB-FIRSTLINE": "test_rules::test_bb_requires_compelling_indication",
    "C-MET-CKD-CONTRA": "test_corrections::test_metformin_initiation_boundaries",
    "C-MET-CKD-NOINIT": "test_corrections::test_metformin_initiation_boundaries",
    "R-MET-CKD-CONT": "test_corrections::test_metformin_continuation_boundaries",
    "R-MET-DIALYSIS": "test_corrections::test_dialysis_blocks_metformin_independently_of_egfr",
    "R-GLYC-NONDIAB": "test_rules::test_diabetic_glycemic_6_SPEC",
    "C-STAT-LIVER-K72": "test_corrections::test_k72_dominates_alt_warn_scenario",
    "R-STAT-ALT3X": "test_corrections::test_alt_scenario_hard_and_warn",
    "DDI-STAT-GEM": "test_corrections::test_gemfibrozil_any_baseline",
    "R-STAT-FENO": "test_corrections::test_fenofibrate_untreated_and_tier1",
    "R-STAT-MONO": "test_corrections::test_statin_deescalation_still_forbidden_without_fibrate",
    "R-ESCAL-STAGE2": "test_rules::test_escal_stage2_boundaries",
    "R-ESCAL-COMBO": "test_corrections::test_combo_relaxation_rule_exercised_with_low_target",
    "R-LIFE-PERSIST": "test_rules::test_lifestyle_persistence_DERIVED",
    "R-STAGE1-ENTRY": "test_rules::test_no_double_or_triple_at_stage1_from_untreated",
    "R-CLASS-PERSIST": "test_rules::test_invalid_transition_rejected",
    "FLAG-RAS-CKD-MONITOR": "test_rules::test_ckd_normal_k_thiazide_excluded_41_SPEC",
    "R-BP-FLOOR-S": "test_rules::test_sbp_floor_and_velocity",
    "SBP-WARN-100": "test_rules::test_sbp_warning_100",
    "R-BP-FLOOR-D": "test_rules::test_dbp_floor_and_velocity",
    "R-VEL-SBP": "test_rules::test_sbp_floor_and_velocity",
    "R-VEL-DBP": "test_rules::test_dbp_floor_and_velocity",
    "R-BMI-FLOOR": "test_rules::test_bmi_floor",
    "R-HBA1C-NOFLOOR": "test_rules::test_no_hba1c_floor",
}


def test_every_active_rule_has_a_toggling_test():
    import importlib
    rules = {k for k, v in load_rules().items() if not v.is_superseded}
    assert rules == set(COVERAGE), rules ^ set(COVERAGE)
    for ref in COVERAGE.values():
        mod, fn = ref.split("::")
        assert hasattr(importlib.import_module(mod), fn), ref
