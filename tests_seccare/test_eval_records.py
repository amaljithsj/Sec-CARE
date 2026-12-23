"""M6.3-1: result records serialise to JSON and back without loss."""
from __future__ import annotations

import json

from sec_care.eval import status as S
from sec_care.eval.config import canonical_json
from sec_care.eval.records import M5Record, MethodOutcome, PatientResult, ScenarioResult


def _example() -> PatientResult:
    m5 = M5Record("VERIFIED", "NOMINALLY_VERIFIED", "ROBUSTLY_VERIFIED",
                  ({"c": 1.0, "bp_class": "ROBUSTLY_VERIFIED", "bp_goal_class": "GOAL_NOMINAL_ONLY",
                    "violated": [], "not_established": []},),
                  ({"scenario": "H0", "tipping_sigma_u_safety": None, "tipping_sigma_u_goal": 2.5,
                    "sensitive_to": ["goal"], "flags": []},),
                  {"tc_goal_class": "GOAL_NOT_CONFIGURED", "tc_goal_evidence_grade": "",
                   "tc_absolute_evidence_grade": "", "hdl_absolute_evidence_grade": ""},
                  "partially_verified", "", ("A1",), ("F1",))
    sr = ScenarioResult("B0", (("branch:hepatic_failure", "no"),), S.TARGET_MET, planner_status="PLANNED",
                        planner_verified=True, recheck_status="VERIFIED", bp_path=("A", "AC", "AC"),
                        statin_path=(1, 1, 1), glycemic_path=("none",) * 3, stages=({"k": 1, "sbp": [140.0, 138.0, 142.0]},),
                        attainment_stage=2, burden_k3=(2, 0), cumulative_burden=5, changes=1, m5=m5)
    err = ScenarioResult("B0", (("branch:hepatic_failure", "yes"),), S.EVALUATION_ERROR, error="X: y")
    return PatientResult("syn99", True, "S1", 2, 2, False, "BP_TREATED",
                         {"B0": MethodOutcome(S.EVALUATION_ERROR, False, False, 2, (sr, err))})


def test_round_trip():
    p = _example()
    d = json.loads(canonical_json(p.to_dict()))
    assert PatientResult.from_dict(d) == p
    assert canonical_json(PatientResult.from_dict(d).to_dict()) == canonical_json(p.to_dict())


FORBIDDEN_KEYS = {"started_utc", "finished_utc", "wall_seconds", "scenario_seconds", "runtime_s", "timestamp",
                  "config_path", "patients_path", "out_dir", "platform"}


def _keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _keys(v)


def test_records_carry_no_timing_or_path_fields():
    keys = set(_keys(json.loads(canonical_json(_example().to_dict()))))
    assert not keys & FORBIDDEN_KEYS
