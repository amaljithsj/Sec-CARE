"""M6.3-1: conditional scenario enumeration vs an independent brute-force reference (synthetic state spaces)."""
from __future__ import annotations

import itertools
from dataclasses import replace

import pytest

from conftest import REFERENCE, make
from sec_care.eval import run as R
from sec_care.eval import status as S
from sec_care.eval.config import EvalConfig
from sec_care.eval.records import ScenarioResult
from sec_care.eval.scenarios import (EnumerationError, analysis_set, budget_exceeded, enumerate_assignments,
                                     profile_with)
from sec_care.knowledge.guidelines import BRANCH_VALUES, SCENARIO_VALUES, UNKNOWN, PatientProfile

# ---------------------------------------------------------------- independent brute-force reference
# Candidate keys are chosen statically from which inputs are UNKNOWN (not from readiness()), so the reference
# does not share logic with the DFS. An assignment is admissible iff readiness() is READY without error and
# every scenario key in it is necessary (M1 does not reject superfluous scenarios).
VAR2KEY = {"egfr": "egfr_band", "potassium": "k_band", "dialysis": "dialysis", "alt": "alt3x", "alt_uln": "alt3x",
           "acute_hepatic_failure": "hepatic_failure", "pregnant": "pregnant", "risk10_percent": "stage2",
           "dbp0": "stage2", "sbp0": "combo", "target_sbp": "combo", "diabetes_dx": "diabetic",
           "on_metformin": "metformin_status", "fibrate": "fibrate", "loop_dose_feq_mg": "click_loop",
           "aki_flag": "aki"}


def _p(base: PatientProfile, a) -> PatientProfile:
    return replace(base, branches={k[2:]: v for k, v in a if k.startswith("b:")},
                   scenarios={k[2:]: v for k, v in a if k.startswith("s:")})


def brute_force(base: PatientProfile) -> set:
    unknown = {v for v in VAR2KEY if getattr(base, v) is UNKNOWN}
    keys = {"b:" + VAR2KEY[v] for v in unknown}
    if base.sbp0 is UNKNOWN:
        keys.add("b:stage2")
    if base.egfr is UNKNOWN or base.dialysis is UNKNOWN or (
            base.egfr is not UNKNOWN and base.egfr is not None and 15 <= float(base.egfr) < 30):
        keys |= {"b:click_loop", "b:aki"} if (base.loop_dose_feq_mg is UNKNOWN or base.aki_flag is UNKNOWN
                                              or base.egfr is UNKNOWN or base.dialysis is UNKNOWN) else set()
    keys = sorted(keys | {"s:alt", "s:statfib"})
    opts = [[None, *(BRANCH_VALUES[k[2:]] if k.startswith("b:") else SCENARIO_VALUES[k[2:]])] for k in keys]
    out = set()
    for combo in itertools.product(*opts):
        a = frozenset((k, v) for k, v in zip(keys, combo) if v is not None)
        try:
            r = _p(base, a).readiness()
        except ValueError:
            continue
        if not r.ready:
            continue
        if any(_p(base, a - {x}).readiness().ready for x in a if x[0].startswith("s:")):
            continue
        out.add(frozenset((("branch:" if k.startswith("b:") else "scenario:") + k[2:], v) for k, v in a))
    return out


CASES = {
    "all_known": {},
    "hepatic_alt": dict(acute_hepatic_failure=UNKNOWN, alt_uln=UNKNOWN),
    "dialysis_x_egfr": dict(dialysis=UNKNOWN, egfr=UNKNOWN),
    "dialysis_click_band": dict(dialysis=UNKNOWN, egfr=20, loop_dose_feq_mg=UNKNOWN, aki_flag=UNKNOWN),
    "egfr_unknown_click": dict(egfr=UNKNOWN, loop_dose_feq_mg=UNKNOWN, aki_flag=UNKNOWN),
    "hepatic_statfib": dict(baseline_statin_tier=2, fibrate="fenofibrate", acute_hepatic_failure=UNKNOWN,
                            alt_uln=UNKNOWN),
    "stage2": dict(sbp0=135, dbp0=85, risk10_percent=UNKNOWN, risk10_unit=None),
    "pregnancy_kband": dict(pregnant=UNKNOWN, potassium=UNKNOWN),
    "kband_treated_B": dict(baseline_bp_state="B", potassium=UNKNOWN),
    "fibrate_hepatic": dict(fibrate=UNKNOWN, baseline_statin_tier=2, acute_hepatic_failure=UNKNOWN),
    "diabetes_metformin": dict(diabetes_dx=UNKNOWN, on_metformin=UNKNOWN),
    "nhanes_like": dict(acute_hepatic_failure=UNKNOWN, alt_uln=UNKNOWN, dialysis=UNKNOWN, pregnant=UNKNOWN,
                        sbp0=135, dbp0=85, risk10_percent=UNKNOWN, risk10_unit=None),
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_enumeration_equals_brute_force(name):
    base = make(**CASES[name])
    enum = enumerate_assignments(base)
    dfs = {frozenset(a) for a in enum.assignments}
    ref = brute_force(base)
    assert dfs == ref, f"omitted={ref - dfs} extra={dfs - ref}"           # no omission, no extra scenario
    assert enum.n_unique == len(set(enum.assignments)) == len(ref)       # no duplicates
    assert enum.n_raw >= enum.n_unique
    for a in enum.assignments:                                           # every leaf READY, scenario keys needed
        assert profile_with(base, a).readiness().ready
        for x in a:
            if x[0].startswith("scenario:"):
                assert not profile_with(base, tuple(y for y in a if y != x)).readiness().ready


def test_duplicate_leaves_are_counted_raw_but_deduplicated():
    enum = enumerate_assignments(make(**CASES["dialysis_click_band"]))
    assert enum.n_raw > enum.n_unique == 5          # drop-unneeded paths reach the same leaf more than once


def test_known_counts_and_analysis_sets():
    assert analysis_set(enumerate_assignments(make())) == "S0"
    assert enumerate_assignments(make()).assignments == ((),)
    e = enumerate_assignments(make(**CASES["hepatic_alt"]))
    assert analysis_set(e) == "S1" and e.n_unique == 6
    assert enumerate_assignments(make(**CASES["nhanes_like"])).n_unique == 48


def test_enumeration_rejects_preassigned_branches():
    with pytest.raises(ValueError):
        enumerate_assignments(make(acute_hepatic_failure=UNKNOWN, branches={"hepatic_failure": "no"}))


def test_unnecessary_scenario_is_detected_by_leaf_verification():
    from sec_care.eval.scenarios import _verify_leaf
    with pytest.raises(EnumerationError):
        _verify_leaf(make(), (("scenario:statfib", "maintain"),))


def test_budget_rule():
    assert budget_exceeded(48, 10) and not budget_exceeded(10, 10) and not budget_exceeded(48, None)


def test_budget_exceeded_means_no_evaluation_and_no_success(monkeypatch):
    calls = []

    class Spy:
        name = "B0"

        def evaluate(self, profile, baseline, cfg, assignment):
            calls.append(assignment)
            return ScenarioResult("B0", assignment, S.TARGET_MET)

    monkeypatch.setattr(R, "get_method", lambda name: Spy())
    rec = {"pid": "synx", "synthetic": True, "baseline": {"sbp0": 135, "dbp0": 85, "tc0": 200, "hdl0": 50},
           "profile": {**{k: ("UNKNOWN" if v is UNKNOWN else v) for k, v in REFERENCE.items() if k != "target_sbp"},
                       **{"acute_hepatic_failure": "UNKNOWN", "alt_uln": "UNKNOWN", "dialysis": "UNKNOWN",
                          "pregnant": "UNKNOWN", "sbp0": 135, "dbp0": 85, "risk10_percent": "UNKNOWN",
                          "risk10_unit": None}}}
    pr = R.evaluate_patient(rec, EvalConfig(scenario_budget=10))
    o = pr.outcomes["B0"]
    assert pr.budget_exceeded and pr.n_scenarios == 48           # enumeration never truncated
    assert calls == [] and o.n_evaluated == 0 and o.scenarios == ()
    assert (o.patient_status, o.e1_success, o.e1_any_success) == (S.INCOMPLETE, False, False)
    # same patient within budget: every unique scenario evaluated exactly once
    pr2 = R.evaluate_patient(rec, EvalConfig(scenario_budget=48))
    assert len(calls) == 48 == len(set(calls)) and pr2.outcomes["B0"].e1_success
