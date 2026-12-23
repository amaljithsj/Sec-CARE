"""Correction pass: tri-state missing-data contract (D-M1-MISSING-TRISTATE, D-M1-D2, D-M1-D4, D-M1-D5; CR-3/4/5/12).

Unknown values must never silently become "normal" or "contraindicated": they require an explicit
branch (labelled in every model) or produce INSUFFICIENT_INFORMATION. Contradictory / illegal branches
are rejected.
"""
from __future__ import annotations

import pytest

from sec_care.knowledge.guidelines import UNKNOWN, InsufficientInformation, PatientProfile

from conftest import PROGRAM, atoms, bp_breakdown, count, make, satisfiable, solve

# --------------------------------------------------------------------------- RT-MD-1: not provided -> contract violation
ALWAYS = ["potassium", "pregnant", "diabetes_dx", "fibrate", "alt", "acute_hepatic_failure", "dialysis", "egfr",
          "baseline_bp_state", "baseline_statin_tier"]


@pytest.mark.parametrize("field", ALWAYS)
def test_always_required_field_omitted_is_error(field):
    with pytest.raises(ValueError):
        make(**{field: None}).to_facts()


@pytest.mark.parametrize("overrides,field", [
    (dict(egfr=20), "loop_dose_feq_mg"), (dict(egfr=20), "aki_flag"),           # CLICK band inputs
    ({}, "sbp0"), ({}, "dbp0"), ({}, "risk10_percent"), ({}, "target_sbp"),       # escalation inputs (baseline '0')
    (dict(diabetes_dx=True, egfr=40), "on_metformin"),                         # NOINIT vs CONT
    ({}, "alt_uln"),                                                             # ALT known -> ULN required (D-M1-D3)
    (dict(bb_use=((1, "bisoprolol"),)), "compelling_cardiac_indication"),
    (dict(bb_use=((1, "bisoprolol"),)), "asthma"),
    (dict(bb_use=((1, "bisoprolol"),), asthma=True, compelling_cardiac_indication=True), "asthma_uncontrolled"),
])
def test_conditionally_required_field_omitted_is_error(overrides, field):
    with pytest.raises(ValueError):
        make(**{**overrides, field: None}).to_facts()


def test_omitted_value_never_yields_normal_result():
    """Audit probe regression: omitted K+/eGFR/loop dose used to be treated as normal (110 paths)."""
    for kw in (dict(potassium=None), dict(egfr=None), dict(egfr=20, loop_dose_feq_mg=None)):
        with pytest.raises(ValueError):
            count(make(**kw))


def test_irrelevant_fields_may_be_omitted():
    # treated baseline: escalation inputs irrelevant; eGFR >= 45: CLICK inputs and metformin status irrelevant
    prof = make(baseline_bp_state="A", sbp0=None, dbp0=None, risk10_percent=None, risk10_unit=None, target_sbp=None,
                loop_dose_feq_mg=None, aki_flag=None, on_metformin=None)
    assert prof.readiness().ready
    assert count(prof) == 24


# --------------------------------------------------------------------------- RT-MD-2: unknown without branch -> insufficient
@pytest.mark.parametrize("overrides,key", [
    (dict(potassium=UNKNOWN), "branch:k_band"),
    (dict(egfr=UNKNOWN), "branch:egfr_band"),
    (dict(egfr=20, loop_dose_feq_mg=UNKNOWN), "branch:click_loop"),
    (dict(egfr=20, aki_flag=UNKNOWN), "branch:aki"),
    (dict(dialysis=UNKNOWN), "branch:dialysis"),
    (dict(fibrate=UNKNOWN), "branch:fibrate"),
    (dict(alt=UNKNOWN), "branch:alt3x"),
    (dict(alt_uln=UNKNOWN), "branch:alt3x"),
    (dict(acute_hepatic_failure=UNKNOWN), "branch:hepatic_failure"),
    (dict(pregnant=UNKNOWN), "branch:pregnant"),
    (dict(dbp0=UNKNOWN), "branch:stage2"),
    (dict(sbp0=UNKNOWN), "branch:combo"),
    (dict(sbp0=150, target_sbp=UNKNOWN), "branch:combo"),
    (dict(diabetes_dx=UNKNOWN), "branch:diabetic"),
    (dict(diabetes_dx=True, egfr=40, on_metformin=UNKNOWN), "branch:metformin_status"),
    (dict(bb_use=((1, "bisoprolol"),), asthma=True, compelling_cardiac_indication=True,
          asthma_uncontrolled=UNKNOWN), "branch:asthma_control"),
])
def test_unknown_without_branch_is_insufficient(overrides, key):
    prof = make(**overrides)
    r = prof.readiness()
    assert r.status == "INSUFFICIENT_INFORMATION" and key in r.missing
    with pytest.raises(InsufficientInformation):
        prof.to_facts()


# --------------------------------------------------------------------------- branches reproduce canonical counts
@pytest.mark.parametrize("band,expected", [("gt5_0", 24), ("from3_5to5_0", 110), ("lt3_5", 110)])
def test_potassium_branches_egfr90(band, expected):
    prof = make(potassium=UNKNOWN, branches={"k_band": band})
    assert count(prof) == expected
    assert f'assumed(p,k_band,"{band}")' in atoms(solve(prof, limit=1), "assumed")


@pytest.mark.parametrize("band,expected", [("gt5_0", 24), ("from3_5to5_0", 110), ("lt3_5", 41)])
def test_potassium_branches_ckd(band, expected):
    assert count(make(egfr=20, potassium=UNKNOWN, branches={"k_band": band})) == expected


@pytest.mark.parametrize("band,glyc,bp", [("gt45", 6, 110), ("from30to45", 1, 110), ("from15to30", 1, 110), ("lt15", 1, 41)])
def test_egfr_branches(band, glyc, bp):
    prof = make(egfr=UNKNOWN, diabetes_dx=True, branches={"egfr_band": band})
    assert count(prof, project="glyc_at/3") == glyc
    assert count(prof) == bp


@pytest.mark.parametrize("branch,expected", [("eligible", 110), ("excluded", 41)])
def test_loop_dose_branches(branch, expected):
    assert count(make(egfr=20, loop_dose_feq_mg=UNKNOWN, branches={"click_loop": branch})) == expected


@pytest.mark.parametrize("branch,expected", [("yes", 41), ("no", 110)])
def test_aki_branches(branch, expected):
    assert count(make(egfr=20, aki_flag=UNKNOWN, branches={"aki": branch})) == expected


@pytest.mark.parametrize("branch,bp,glyc", [("yes", 110, 1), ("no", 110, 6)])  # recalculated 2026-12-05
def test_dialysis_branches(branch, bp, glyc):
    prof = make(dialysis=UNKNOWN, diabetes_dx=True, branches={"dialysis": branch})
    assert count(prof) == bp
    assert count(prof, project="glyc_at/3") == glyc


@pytest.mark.parametrize("branch,expected", [("yes", 24), ("no", 110)])
def test_pregnancy_branches(branch, expected):
    assert count(make(pregnant=UNKNOWN, branches={"pregnant": branch})) == expected


@pytest.mark.parametrize("branch,expected", [("gemfibrozil", 1), ("fenofibrate", 4)])
def test_fibrate_branches(branch, expected):
    assert count(make(fibrate=UNKNOWN, branches={"fibrate": branch}), project="statin_at/3") == expected


@pytest.mark.parametrize("branch,expected", [("yes", 1), ("no", 10)])
def test_hepatic_failure_branches(branch, expected):
    assert count(make(acute_hepatic_failure=UNKNOWN, branches={"hepatic_failure": branch}),
                 project="statin_at/3") == expected


def test_alt_unknown_branches():
    assert count(make(alt=UNKNOWN, branches={"alt3x": "no"}), project="statin_at/3") == 10
    r = make(alt=UNKNOWN, branches={"alt3x": "yes"}).readiness()
    assert "scenario:alt" in r.missing                                  # scenario required when alt3x can be true
    assert count(make(alt=UNKNOWN, branches={"alt3x": "yes"}, scenarios={"alt": "hard"}),
                 project="statin_at/3") == 1


@pytest.mark.parametrize("branch,expected", [("yes", 6), ("no", 1)])
def test_diabetes_branches(branch, expected):
    assert count(make(diabetes_dx=UNKNOWN, branches={"diabetic": branch}), project="glyc_at/3") == expected


def test_diabetes_unknown_but_hba1c_diagnostic_is_ready():
    prof = make(diabetes_dx=UNKNOWN, hba1c=7.0)
    assert prof.readiness().ready and count(prof, project="glyc_at/3") == 6


@pytest.mark.parametrize("branch,expected", [("on", 6), ("naive", 1)])
def test_metformin_status_branches(branch, expected):
    assert count(make(diabetes_dx=True, egfr=40, on_metformin=UNKNOWN, branches={"metformin_status": branch}),
                 project="glyc_at/3") == expected


def test_stage2_and_combo_branches():
    assert count(make(dbp0=UNKNOWN, branches={"stage2": "yes"})) == 71
    assert count(make(dbp0=UNKNOWN, branches={"stage2": "no"})) == 110
    assert count(make(sbp0=UNKNOWN, branches={"stage2": "no", "combo": "no"})) == 110
    assert count(make(sbp0=UNKNOWN, branches={"stage2": "yes", "combo": "no"})) == 71
    assert count(make(sbp0=UNKNOWN, branches={"stage2": "yes", "combo": "yes"})) == 17
    assert count(make(sbp0=150, target_sbp=UNKNOWN, branches={"combo": "yes"})) == 17
    assert count(make(sbp0=150, target_sbp=UNKNOWN, branches={"combo": "no"})) == 71


def test_relevance_gating_target_irrelevant_when_sbp_ge_160():
    """RT-ESC-8 (CR-12): SBP0 >= 160 decides the combo trigger; unknown target needs no branch."""
    prof = make(sbp0=165, target_sbp=UNKNOWN)
    assert prof.readiness().ready
    assert count(prof) == 17


def test_relevance_gating_dbp_irrelevant_when_stage2_known():
    prof = make(sbp0=145, dbp0=UNKNOWN)
    assert prof.readiness().ready and count(prof) == 71


@pytest.mark.parametrize("branch,sat", [("controlled", True), ("uncontrolled", False)])
def test_asthma_control_branches(branch, sat):
    prof = make(bb_use=((1, "bisoprolol"),), asthma=True, compelling_cardiac_indication=True,
                asthma_uncontrolled=UNKNOWN, branches={"asthma_control": branch})
    assert satisfiable(prof) is sat


# --------------------------------------------------------------------------- RT-VAL-3/4/5: contradictory / illegal branches
@pytest.mark.parametrize("overrides", [
    dict(branches={"k_band": "gt5_0"}),                                   # branch for a KNOWN value
    dict(egfr=60, branches={"click_loop": "excluded"}),                   # branch for an irrelevant variable
    dict(sbp0=165, target_sbp=UNKNOWN, branches={"combo": "no"}),         # unknown but outcome already determined
    dict(potassium=UNKNOWN, branches={"k_band": "high"}),                 # invalid branch value
    dict(dialysis=True, egfr=UNKNOWN, branches={"egfr_band": "lt15"}),    # eGFR not used on dialysis
    dict(branches={"nonexistent": "yes"}),
])
def test_illegal_branches_rejected(overrides):
    with pytest.raises(ValueError):
        make(**overrides).to_facts()


def test_invalid_tristate_values_rejected():
    for kw in (dict(pregnant="no"), dict(fibrate="bezafibrate"), dict(dialysis=1)):
        with pytest.raises(ValueError):
            make(**kw).to_facts()


# --------------------------------------------------------------------------- ASP-level fail-closed (raw facts)
def _raw(profile: PatientProfile) -> str:
    return profile.to_facts()


def test_asp_unresolved_unknown_is_unsat():
    facts = _raw(make(potassium=UNKNOWN, branches={"k_band": "gt5_0"})).replace('assume(p,k_band,"gt5_0").', "")
    assert not satisfiable(facts)


def test_asp_undeclared_required_variable_is_unsat():
    facts = _raw(make()).replace("status(p,potassium,known).", "")
    assert not satisfiable(facts)


def test_asp_missing_baseline_facts_is_unsat():
    """RT-VAL-8: silent defaults removed (kills former L105-107 mutants)."""
    base = _raw(make())
    assert not satisfiable(base.replace('baseline_bp_state(p,"0").', ""))
    assert not satisfiable(base.replace("baseline_statin_tier(p,0).", ""))


def test_asp_ckd_without_click_inputs_is_unsat():
    base = _raw(make(egfr=20))
    assert not satisfiable(base.replace("status(p,loop_dose,known).", ""))
    assert not satisfiable(base.replace("status(p,aki,known).", ""))


# --------------------------------------------------------------------------- mutation-sweep gap closure (ASP branch/guard paths)
@pytest.mark.parametrize("var", ["potassium", "pregnancy", "diabetes", "fibrate", "alt", "hepatic_failure",
                                 "dialysis", "egfr"])
def test_asp_each_required_status_is_enforced(var):
    facts = make().to_facts()
    assert f"status(p,{var},known)." in facts
    assert not satisfiable(facts.replace(f"status(p,{var},known).", ""))


def test_asp_alt_known_uln_unknown_resolved_by_branch():
    prof = make(alt=150, alt_uln=UNKNOWN, branches={"alt3x": "no"})
    assert satisfiable(prof) and count(prof, project="statin_at/3") == 10


def test_asp_risk_unknown_resolved_by_stage2_branch():
    assert count(make(risk10_percent=UNKNOWN, branches={"stage2": "no"})) == 110
    assert count(make(risk10_percent=UNKNOWN, branches={"stage2": "yes"})) == 71


@pytest.mark.parametrize("branch,sat", [("yes", False), ("no", True)])
def test_asp_asthma_unknown_branches_nonselective(branch, sat):
    prof = make(bb_use=((1, "propranolol"),), compelling_cardiac_indication=True, asthma=UNKNOWN,
                branches={"asthma": branch})
    assert satisfiable(prof) is sat


@pytest.mark.parametrize("branch,sat", [("yes", True), ("no", False)])
def test_asp_compelling_indication_unknown_branches(branch, sat):
    prof = make(bb_use=((1, "carvedilol"),), compelling_cardiac_indication=UNKNOWN,
                branches={"compelling_indication": branch})
    assert satisfiable(prof) is sat


def test_asp_egfr_branch_continuation_review():
    prof = make(egfr=UNKNOWN, diabetes_dx=True, on_metformin=True, branches={"egfr_band": "from30to45"})
    m = solve(prof, ':- not glyc_at(p,1,met).', limit=1)
    assert any("R-MET-CKD-CONT" in r for r in atoms(m, "review"))


def test_asp_sbp_unknown_stage2_determined_by_value():
    prof = make(sbp0=UNKNOWN, dbp0=95, branches={"combo": "no"})      # stage-2 known true via DBP
    assert prof.readiness().ready and count(prof) == 71


def test_asp_combo_branch_emits_dbp_warning():
    prof = make(sbp0=UNKNOWN, branches={"stage2": "yes", "combo": "yes"})
    assert 'warning(p,1,"COMBO-DBP-CRITERION-NOT-EVALUATED")' in atoms(solve(prof, limit=1), "warning")


def test_asp_statfib_without_scenario_is_unsat():
    facts = make(baseline_statin_tier=2, fibrate="fenofibrate", scenarios={"statfib": "maintain"}).to_facts()
    assert not satisfiable(facts.replace("scenario(p,statfib,maintain).", ""))
