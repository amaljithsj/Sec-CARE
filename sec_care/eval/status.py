"""M6.1 §6 status mapping and patient-level aggregation over scenarios (§4.4)."""
from __future__ import annotations

from typing import Optional, Sequence

TARGET_MET = "PLANNED_VERIFIED_TARGET_MET"
TARGET_NOT_MET = "PLANNED_VERIFIED_TARGET_NOT_MET"
NO_ADMISSIBLE = "NO_ADMISSIBLE_TRAJECTORY"
CONFLICT = "MODEL_SPECIFICATION_CONFLICT"
VERIFICATION_FAILED = "VERIFICATION_FAILED"
INSUFFICIENT = "INSUFFICIENT_INFORMATION"
NON_REPRESENTABLE = "NON_REPRESENTABLE"
SCENARIO_DEPENDENT = "SCENARIO_DEPENDENT"
INCOMPLETE = "SCENARIO_EVALUATION_INCOMPLETE"
# Harness defect category (not an M6.1 outcome): planner / verifier disagreement, unexpected exception,
# or zero evaluated scenarios. Always non-success; any occurrence is reported and fails the run.
EVALUATION_ERROR = "EVALUATION_ERROR"

SCENARIO_STATUSES = (TARGET_MET, TARGET_NOT_MET, NO_ADMISSIBLE, CONFLICT, VERIFICATION_FAILED, INSUFFICIENT,
                     EVALUATION_ERROR)
PATIENT_STATUSES = SCENARIO_STATUSES + (NON_REPRESENTABLE, SCENARIO_DEPENDENT, INCOMPLETE)

_PLANNER_PASSTHROUGH = {"NO_ADMISSIBLE_TRAJECTORY": NO_ADMISSIBLE, "MODEL_SPECIFICATION_CONFLICT": CONFLICT,
                        "VERIFICATION_FAILED": VERIFICATION_FAILED, "INSUFFICIENT_INFORMATION": INSUFFICIENT}


def planner_to_m6(planner_status: str, planner_verified: bool, recheck_status: Optional[str]) -> str:
    """Map an M3 Plan status to an M6.1 §6 status using the planner's NATIVE target semantics.

    PLANNED / PLANNED_GOAL_NOT_MET count as verified outcomes only if the planner marked the plan verified AND
    the independent M4 re-check returned VERIFIED; any disagreement is an EVALUATION_ERROR (never a success).
    """
    if planner_status in ("PLANNED", "PLANNED_GOAL_NOT_MET"):
        if planner_verified is True and recheck_status == "VERIFIED":
            return TARGET_MET if planner_status == "PLANNED" else TARGET_NOT_MET
        return EVALUATION_ERROR
    if planner_status in _PLANNER_PASSTHROUGH:
        return _PLANNER_PASSTHROUGH[planner_status]
    return EVALUATION_ERROR


def aggregate_patient(statuses: Sequence[str], incomplete: bool) -> tuple[str, bool, bool]:
    """(patient_status, E1 success, E1-any success) for one method.

    - budget exceeded -> SCENARIO_EVALUATION_INCOMPLETE, never a success (no scenario may have been evaluated);
    - zero evaluated scenarios or any EVALUATION_ERROR -> EVALUATION_ERROR, never a success;
    - identical status across scenarios -> that status; otherwise SCENARIO_DEPENDENT;
    - E1: every scenario TARGET_MET; E1-any: at least one scenario TARGET_MET.
    """
    if incomplete:
        if statuses:
            raise ValueError("an INCOMPLETE patient must have no evaluated scenarios")
        return INCOMPLETE, False, False
    unknown = [s for s in statuses if s not in SCENARIO_STATUSES]
    if unknown:
        raise ValueError(f"unknown scenario status(es): {unknown}")
    if not statuses or EVALUATION_ERROR in statuses:
        return EVALUATION_ERROR, False, False
    met = [s == TARGET_MET for s in statuses]
    status = statuses[0] if len(set(statuses)) == 1 else SCENARIO_DEPENDENT
    return status, all(met), any(met)
