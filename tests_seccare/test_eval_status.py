"""M6.3-1: §6 status mapping and patient-level aggregation (incl. negative E1 cases)."""
from __future__ import annotations

import pytest

from sec_care.eval import status as S


@pytest.mark.parametrize("planner,verified,recheck,expected", [
    ("PLANNED", True, "VERIFIED", S.TARGET_MET),
    ("PLANNED_GOAL_NOT_MET", True, "VERIFIED", S.TARGET_NOT_MET),
    ("PLANNED", True, "VERIFICATION_FAILED", S.EVALUATION_ERROR),       # disagreement: never a success
    ("PLANNED", False, "VERIFIED", S.EVALUATION_ERROR),
    ("PLANNED", True, None, S.EVALUATION_ERROR),
    ("PLANNED_GOAL_NOT_MET", True, "MODEL_SPECIFICATION_CONFLICT", S.EVALUATION_ERROR),
    ("NO_ADMISSIBLE_TRAJECTORY", False, None, S.NO_ADMISSIBLE),
    ("MODEL_SPECIFICATION_CONFLICT", False, None, S.CONFLICT),
    ("VERIFICATION_FAILED", False, None, S.VERIFICATION_FAILED),
    ("INSUFFICIENT_INFORMATION", False, None, S.INSUFFICIENT),
    ("SOMETHING_NEW", False, None, S.EVALUATION_ERROR),
])
def test_planner_to_m6(planner, verified, recheck, expected):
    assert S.planner_to_m6(planner, verified, recheck) == expected


def test_all_met_is_e1_success():
    assert S.aggregate_patient([S.TARGET_MET] * 6, False) == (S.TARGET_MET, True, True)


def test_mixed_is_scenario_dependent_and_only_e1_any():
    assert S.aggregate_patient([S.TARGET_MET] * 5 + [S.TARGET_NOT_MET], False) == (S.SCENARIO_DEPENDENT, False, True)


def test_invariant_failure_status():
    assert S.aggregate_patient([S.NO_ADMISSIBLE] * 2, False) == (S.NO_ADMISSIBLE, False, False)


def test_incomplete_never_succeeds():
    assert S.aggregate_patient([], True) == (S.INCOMPLETE, False, False)
    with pytest.raises(ValueError):                       # INCOMPLETE with evaluated scenarios is a contract error
        S.aggregate_patient([S.TARGET_MET], True)


def test_zero_scenarios_never_succeed():
    assert S.aggregate_patient([], False) == (S.EVALUATION_ERROR, False, False)


def test_any_evaluation_error_blocks_success():
    assert S.aggregate_patient([S.TARGET_MET, S.EVALUATION_ERROR], False) == (S.EVALUATION_ERROR, False, False)


def test_unknown_status_rejected():
    with pytest.raises(ValueError):
        S.aggregate_patient(["PLANNED"], False)


def test_incomplete_distinct_from_planning_failures():
    assert S.INCOMPLETE not in S.SCENARIO_STATUSES and S.INCOMPLETE in S.PATIENT_STATUSES
    assert len(set(S.PATIENT_STATUSES)) == len(S.PATIENT_STATUSES)
