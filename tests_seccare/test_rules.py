"""Milestone 1 - temporal ASP rule tests (rules_temporal.lp via clingo).

Expected counts marked SPEC come from RECONCILIATION_REPORT.md Sec. 2.2 /
action_space_combinatorics.md. Counts marked DERIVED are not stated in the spec; they are
asserted here as regression values of the encoded rules and reported as such.
"""
from __future__ import annotations

import clingo
import pytest

from sec_care.knowledge import ontology as O
from sec_care.knowledge.guidelines import UNKNOWN

from conftest import PROGRAM, atoms, bp_breakdown, count, satisfiable, solve
from conftest import make as P  # explicit complete profile (tri-state contract)


# --------------------------------------------------------------------------- Clingo-Python isomorphism
def _ground_domain():
    ctl = clingo.Control(logger=lambda c, m: None)
    ctl.add("base", [], PROGRAM + "\npatient(p).")
    ctl.ground([("base", [])])
    return ctl  # keep the Control alive while its symbolic_atoms are iterated


def test_lp_adjacency_identical_to_python():
    ctl = _ground_domain()
    sa = ctl.symbolic_atoms
    lp_edges = {(a.symbol.arguments[0].string, a.symbol.arguments[1].string)
                for a in sa.by_signature("valid_bp_transition", 2)}
    py_edges = {(s, t) for s, ts in O.BP_ADJACENCY.items() for t in ts}
    assert lp_edges == py_edges
    assert len(lp_edges) == 55


def test_lp_class_membership_identical_to_python():
    ctl = _ground_domain()
    sa = ctl.symbolic_atoms
    lp = {}
    for a in sa.by_signature("contains_class", 2):
        lp.setdefault(a.symbol.arguments[0].string, set()).add(a.symbol.arguments[1].name)
    py = {s: {c.value for c in st.classes} for s, st in O.BP_STATES.items() if st.classes}
    assert lp == py
    lp_states = {a.symbol.arguments[0].string for a in sa.by_signature("bp_state", 1)}
    assert lp_states == set(O.BP_STATES)


def test_lp_glycemic_menu_identical_to_python():
    ctl = _ground_domain()
    sa = ctl.symbolic_atoms
    lp = {}
    for a in sa.by_signature("glyc_seq", 3):
        i, k, g = a.symbol.arguments
        lp.setdefault(i.number, {})[k.number] = g.name
    assert {i: tuple(d[k] for k in (1, 2, 3)) for i, d in lp.items()} == dict(O.GLYC_SEQUENCES)


# --------------------------------------------------------------------------- 16-state BP transitions
def test_untreated_baseline_110_paths_SPEC():
    assert count() == 110


def test_untreated_breakdown_by_stage1_SPEC():
    assert bp_breakdown() == {"0": 39, "A": 11, "B": 11, "C": 16, "D": 16,
                              "AC": 3, "AD": 3, "BC": 3, "BD": 3, "CD": 5}


def test_baseline_ace_monotherapy_24_paths_SPEC():
    prof = P(baseline_bp_state="A")
    assert count(prof) == 24
    assert bp_breakdown(prof) == {"A": 11, "A2": 7, "AC": 3, "AD": 3}


@pytest.mark.parametrize("forbidden", ["A2", "B2", "C2", "D2", "ACD", "BCD"])
def test_no_double_or_triple_at_stage1_from_untreated(forbidden):
    assert not satisfiable(extra=f':- not bp_action(p,1,"{forbidden}").')


def test_invalid_transition_rejected():
    # ACD -> A would drop classes; not an edge
    assert not satisfiable(P(baseline_bp_state="ACD"), ':- not bp_action(p,1,"A").')


# --------------------------------------------------------------------------- dual RAS
def test_dual_ras_never_in_any_model():
    for m in solve():
        states = {a.arguments[2].string for a in m if a.name == "bp_action"}
        for s in states:
            assert not {O.DrugClass.ACE_INHIBITOR, O.DrugClass.ARB} <= O.classes_of(s)


def test_dual_ras_constraint_blocks_injected_state():
    """Defence in depth: even if an A+B node and edge were added, the integrity constraint fires."""
    inj = ('bp_state("AB"). contains_class("AB",ace_inhibitor). contains_class("AB",arb). '
           'valid_bp_transition("0","AB"). valid_bp_transition("AB","AB").')
    assert satisfiable(extra=inj)  # other paths still exist
    assert not satisfiable(extra=inj + ':- not bp_action(p,1,"AB").')


# --------------------------------------------------------------------------- hyperkalemia / pregnancy
def test_hyperkalemia_24_paths_SPEC():
    prof = P(potassium=5.5, egfr=60)
    assert count(prof) == 24
    assert bp_breakdown(prof) == {"0": 11, "C": 6, "D": 6, "CD": 1}


def test_potassium_boundary_scaled_integer():
    assert count(P(potassium=5.0, egfr=60)) == 110     # 5000 is not > 5000
    assert count(P(potassium=5.001, egfr=60)) == 24    # 5001 > 5000


def test_pregnancy_removes_ace_and_arb_DERIVED():
    models = solve(P(pregnant=True), project="bp_action/3")
    used = {a.arguments[2].string for m in models for a in m if a.name == "bp_action"}
    assert not any(O.DrugClass.ACE_INHIBITOR in O.classes_of(s) or O.DrugClass.ARB in O.classes_of(s)
                   for s in used)
    assert len(models) == 24  # same admissible subgraph as hyperkalemia


def test_pregnant_on_baseline_ace_is_unsat():
    """Stepped graph has no de-escalation edges -> formal infeasibility (documented limitation)."""
    assert not satisfiable(P(pregnant=True, baseline_bp_state="A"))


# --------------------------------------------------------------------------- CKD / CLICK
def test_ckd_hyperk_click_eligible_24_SPEC():
    prof = P(egfr=20, potassium=5.5, loop_dose_feq_mg=100)
    assert count(prof) == 24
    assert "required_d_agent(p,chlorthalidone)" in atoms(solve(prof, limit=1), "required_d_agent")


@pytest.mark.parametrize("kwargs", [
    dict(loop_dose_feq_mg=200.001),            # > 200 mg furosemide-eq (CLICK exclusion)
    dict(egfr=14.999),                         # stage 5, outside CLICK
    dict(aki_flag=True),                       # model assumption
    dict(loop_dose_feq_mg=UNKNOWN, branches={"click_loop": "excluded"}),  # D-M1-D5: explicit branch
    # (unknown loop dose WITHOUT a branch is now INSUFFICIENT_INFORMATION: test_missing_data.py)
])
def test_ckd_hyperk_thiazide_excluded_7_SPEC(kwargs):
    base = dict(egfr=20, potassium=5.5)
    base.update(kwargs)
    prof = P(**base)
    assert count(prof) == 7
    assert bp_breakdown(prof) == {"0": 4, "C": 3}


def test_loop_dose_exactly_200_is_eligible():
    assert count(P(egfr=20, potassium=5.5, loop_dose_feq_mg=200)) == 24


def test_click_sensitivity_branch_eligible():
    assert count(P(egfr=20, potassium=5.5, loop_dose_feq_mg=UNKNOWN, branches={"click_loop": "eligible"})) == 24


def test_ckd_normal_k_thiazide_excluded_41_SPEC():
    prof = P(egfr=20, potassium=4.5, loop_dose_feq_mg=250)
    assert count(prof) == 41
    assert bp_breakdown(prof) == {"0": 18, "A": 6, "B": 6, "C": 9, "AC": 1, "BC": 1}
    flags = atoms(solve(prof, ':- not bp_action(p,1,"A").', limit=1), "review")
    assert any("FLAG-RAS-CKD-MONITOR" in f for f in flags)


def test_ckd_hypokalemia_disables_chlorthalidone_model_assumption():
    assert count(P(egfr=20, potassium=3.499, loop_dose_feq_mg=0)) == 41
    assert count(P(egfr=20, potassium=3.5, loop_dose_feq_mg=0)) == 110  # DERIVED: full graph


def test_egfr_30_boundary():
    assert count(P(egfr=30, potassium=5.5)) == 24                         # not severe CKD
    assert count(P(egfr=29.999, potassium=5.5, loop_dose_feq_mg=250)) == 7


def test_click_review_and_horizon_flags():
    prof = P(egfr=20, loop_dose_feq_mg=0)
    m = solve(prof, ':- not bp_action(p,1,"D"). :- not bp_action(p,3,"D").', limit=1)
    assert any("R-CHLOR-CLICK" in r for r in atoms(m, "review"))
    a = atoms(m, "assumption")
    assert 'assumption(p,2,"CLICK-HORIZON-EXTRAPOLATION")' in a
    assert 'assumption(p,1,"CLICK-HORIZON-EXTRAPOLATION")' not in a


# --------------------------------------------------------------------------- conditional escalation
@pytest.mark.parametrize("kwargs", [dict(sbp0=140), dict(dbp0=90), dict(risk10_percent=10)])
def test_escal_stage2_71_SPEC(kwargs):
    assert count(P(**kwargs)) == 71


def test_escal_stage2_boundaries():
    assert count(P(sbp0=139.999, dbp0=89.999, risk10_percent=9.999)) == 110


def test_escal_stage2_hyperk_13_SPEC():
    prof = P(sbp0=150, potassium=5.5, egfr=60)
    assert count(prof) == 13
    assert bp_breakdown(prof) == {"C": 6, "D": 6, "CD": 1}


def test_escal_combo_17_SPEC():
    prof = P(sbp0=160)
    assert count(prof) == 17
    assert bp_breakdown(prof) == {"AC": 3, "AD": 3, "BC": 3, "BD": 3, "CD": 5}


def test_escal_combo_target_plus_20():
    assert count(P(sbp0=150.001, target_sbp=130)) == 17
    assert count(P(sbp0=150, target_sbp=130)) == 71  # = target+20 is not "> target+20"; stage-2 rule applies


def test_escal_combo_with_hyperk_only_cd_DERIVED():
    assert bp_breakdown(P(sbp0=165, potassium=5.5, egfr=60)) == {"CD": 1}


def test_escal_combo_relaxes_to_monotherapy_DERIVED():
    # eGFR<30 + hyperK + thiazide excluded leaves only class C -> no admissible dual state
    assert bp_breakdown(P(sbp0=170, egfr=20, potassium=5.5, loop_dose_feq_mg=250)) == {"C": 3}


def test_escal_combo_not_applied_to_treated_baseline():
    assert count(P(sbp0=170, baseline_bp_state="A")) == 24


# --------------------------------------------------------------------------- beta-blockers
def test_nonselective_bb_forbidden_in_asthma():
    assert not satisfiable(P(asthma=True, compelling_cardiac_indication=True, bb_use=((1, "propranolol"),)))


def test_cardioselective_bb_conditionally_allowed_in_asthma():
    prof = P(asthma=True, compelling_cardiac_indication=True, bb_use=((1, "bisoprolol"),))
    m = solve(prof, limit=1)
    assert m and 'review(p,1,"R-BB-CARDIOSEL-ASTHMA")' in atoms(m, "review")


def test_cardioselective_bb_forbidden_if_asthma_uncontrolled():
    assert not satisfiable(P(asthma=True, asthma_uncontrolled=True, compelling_cardiac_indication=True,
                             bb_use=((1, "bisoprolol"),)))


def test_bb_requires_compelling_indication():
    assert not satisfiable(P(bb_use=((1, "bisoprolol"),)))
    assert satisfiable(P(compelling_cardiac_indication=True, bb_use=((1, "carvedilol"),)))


# --------------------------------------------------------------------------- lipid
def test_lipid_10_sequences_SPEC():
    assert count(project="statin_at/3") == 10


def test_lipid_baseline_moderate_4_SPEC():
    assert count(P(baseline_statin_tier=1), project="statin_at/3") == 4


@pytest.mark.parametrize("kwargs", [dict(fibrate="gemfibrozil"), dict(acute_hepatic_failure=True),
                                    dict(alt=120.04, alt_uln=40, scenarios={"alt": "hard"}),  # D-M1-ALT-SENS hard scenario
                                    dict(fibrate="gemfibrozil", baseline_statin_tier=1)])
def test_statin_prohibited_1_sequence_SPEC(kwargs):
    models = solve(P(**kwargs), project="statin_at/3")
    assert len(models) == 1
    assert all(a.arguments[2].number == 0 for a in models[0] if a.name == "statin_at" and a.arguments[1].number > 0)


def test_alt_boundary():
    assert count(P(alt=120, alt_uln=40), project="statin_at/3") == 10   # exactly 3x ULN: not > 3x (D-M1-D3)


@pytest.mark.parametrize("kwargs", [dict(fibrate="fenofibrate"),
                                    dict(fibrate=UNKNOWN, branches={"fibrate": "fenofibrate"})])  # D-M1-D2
def test_fenofibrate_caution_4_SPEC(kwargs):
    prof = P(**kwargs)
    assert count(prof, project="statin_at/3") == 4
    assert any("R-STAT-FENO" in r for r in atoms(solve(prof, ":- not statin_at(p,1,1).", limit=1), "review"))


def test_statin_no_deescalation():
    assert not satisfiable(P(baseline_statin_tier=2), ":- not statin_at(p,1,1).")


# --------------------------------------------------------------------------- lifestyle
def test_lifestyle_64_SPEC():
    assert count(project="life_on/3") == 64


def test_lifestyle_persistence_DERIVED():
    assert count(P(baseline_lifestyle=("diet",)), project="life_on/3") == 16
    assert not satisfiable(extra=":- not life_on(p,1,diet). :- life_on(p,2,diet).")


# --------------------------------------------------------------------------- glycemic / metformin
def test_nondiabetic_glycemic_1_SPEC():
    assert count(project="glyc_at/3") == 1


def test_diabetic_glycemic_6_SPEC():
    assert count(P(diabetes_dx=True, egfr=60), project="glyc_at/3") == 6
    assert count(P(hba1c=6.5, egfr=60), project="glyc_at/3") == 6
    assert count(P(hba1c=6.499, egfr=60), project="glyc_at/3") == 1


@pytest.mark.parametrize("kwargs", [dict(egfr=29.999), dict(egfr=29.999, on_metformin=True),
                                    dict(egfr=40), dict(egfr=30)])
def test_metformin_ckd_restrictions_1_SPEC(kwargs):
    assert count(P(diabetes_dx=True, **kwargs), project="glyc_at/3") == 1


def test_metformin_noinit_upper_boundary():
    # D-M1-MET-45 (decision-driven change): eGFR 45 is inside the inclusive no-initiation band
    assert count(P(diabetes_dx=True, egfr=45), project="glyc_at/3") == 1
    assert count(P(diabetes_dx=True, egfr=45.001), project="glyc_at/3") == 6


def test_metformin_continuation_review_flag():
    prof = P(diabetes_dx=True, egfr=40, on_metformin=True)
    models = solve(prof, project="glyc_at/3")
    assert len(models) > 1  # continuation sequences retained (exact count: see report open item)
    m = solve(prof, ':- not glyc_at(p,1,met).', limit=1)
    assert any("R-MET-CKD-CONT" in r for r in atoms(m, "review"))


def test_no_hba1c_floor():
    assert satisfiable(P(diabetes_dx=True, hba1c=5.0, egfr=60), ":- not glyc_at(p,3,met_sglt2i).")


# --------------------------------------------------------------------------- model-assumption bounds (scaled)
@pytest.mark.parametrize("stages,ok", [
    ({0: 150, 1: 130, 2: 110, 3: 90}, True),         # SBP floor exactly 90
    ({0: 150, 1: 130, 2: 110, 3: 89.999}, False),    # below floor
    ({0: 150, 1: 125, 2: 120, 3: 115}, True),        # drop exactly 25
    ({0: 150, 1: 124.999, 2: 120, 3: 115}, False),   # drop 25.001
    ({0: 85, 1: 95, 2: 100, 3: 105}, True),          # baseline (k=0) is not floor-constrained
])
def test_sbp_floor_and_velocity(stages, ok):
    assert satisfiable(P(sbp_stages=stages)) is ok


def test_sbp_warning_100():
    m = solve(P(sbp_stages={0: 120, 1: 99.999, 2: 100, 3: 100}), limit=1)
    w = atoms(m, "warning")
    assert 'warning(p,1,"SBP-WARN-100")' in w and 'warning(p,2,"SBP-WARN-100")' not in w


@pytest.mark.parametrize("stages,ok", [
    ({0: 80, 1: 65, 2: 60, 3: 60}, True),
    ({0: 80, 1: 65, 2: 59.999, 3: 60}, False),
    ({0: 80, 1: 64.999, 2: 60, 3: 60}, False),        # drop 15.001
])
def test_dbp_floor_and_velocity(stages, ok):
    assert satisfiable(P(dbp_stages=stages)) is ok


def test_bmi_floor():
    assert satisfiable(P(bmi_stages={1: 18.5}))
    assert not satisfiable(P(bmi_stages={1: 18.499}))
