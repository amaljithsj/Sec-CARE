"""Result records (JSON-serialisable). Deterministic content only: no timestamps, paths or timings here."""
from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import Any, Optional

Assignment = tuple[tuple[str, str], ...]     # sorted (("branch:<key>", value) | ("scenario:<name>", value), ...)


def _plain(v: Any) -> Any:
    if isinstance(v, tuple) or isinstance(v, list):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if hasattr(v, "to_dict"):
        return v.to_dict()
    return v


def _tup(v: Any) -> Any:
    if isinstance(v, list):
        return tuple(_tup(x) for x in v)
    return v


class _Rec:
    def to_dict(self) -> dict:
        return {f.name: _plain(getattr(self, f.name)) for f in fields(self)}


@dataclass(frozen=True)
class M5Record(_Rec):
    """Verbatim copy of the M5 RobustnessReport fields used for RQ4 (no re-classification, no merging)."""
    m4_status: str
    nominal_class: Optional[str]
    bp_class_overall: str                                 # RobustnessReport.bp_class() (BP only; no combined status)
    population: tuple[dict, ...]                          # per c: c, bp_class, bp_goal_class, violated, not_established
    individual: tuple[dict, ...]                          # scenario, tipping values, sensitive_to, flags
    lipid: Optional[dict]                                 # tc_goal_class + evidence grades
    evidence_grade_population: str
    evidence_grade_individual: str
    assumptions: tuple[str, ...]
    flags: tuple[str, ...]

    @classmethod
    def from_dict(cls, d: dict) -> "M5Record":
        return cls(**{k: _tup(v) if k not in ("lipid",) else v for k, v in d.items()})


@dataclass(frozen=True)
class ScenarioResult(_Rec):
    method: str
    assignment: Assignment
    m6_status: str                      # M6.1 §6 status, or EVALUATION_ERROR (harness defect)
    planner_status: Optional[str] = None
    planner_verified: Optional[bool] = None
    recheck_status: Optional[str] = None  # independent M4 verify() of the selected trajectory
    error: Optional[str] = None
    bp_path: Optional[tuple[str, ...]] = None
    statin_path: Optional[tuple[int, ...]] = None
    glycemic_path: Optional[tuple[str, ...]] = None
    remediation: Optional[str] = None
    stages: tuple[dict, ...] = ()       # k, sbp/dbp/tc/hdl as [point, low, high]
    attainment_stage: Optional[int] = None
    burden_k3: Optional[tuple[int, int]] = None
    cumulative_burden: Optional[int] = None
    changes: Optional[int] = None
    violated_rules: tuple[str, ...] = ()
    review_flags: tuple[str, ...] = ()
    assumed_branches: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    m5: Optional[M5Record] = None

    @classmethod
    def from_dict(cls, d: dict) -> "ScenarioResult":
        kw = {k: _tup(v) for k, v in d.items() if k != "m5"}
        kw["stages"] = tuple(d.get("stages", ()))
        kw["m5"] = M5Record.from_dict(d["m5"]) if d.get("m5") else None
        return cls(**kw)


@dataclass(frozen=True)
class MethodOutcome(_Rec):
    patient_status: str
    e1_success: bool
    e1_any_success: bool
    n_evaluated: int
    scenarios: tuple[ScenarioResult, ...] = ()

    @classmethod
    def from_dict(cls, d: dict) -> "MethodOutcome":
        return cls(d["patient_status"], d["e1_success"], d["e1_any_success"], d["n_evaluated"],
                   tuple(ScenarioResult.from_dict(s) for s in d["scenarios"]))


@dataclass(frozen=True)
class PatientResult(_Rec):
    pid: str
    synthetic: bool
    analysis_set: str                   # "S0" | "S1"
    n_raw_leaves: int                   # DFS leaves before de-duplication
    n_scenarios: int                    # unique admissible assignments
    budget_exceeded: bool
    bp_treatment_stratum: str           # "BP_UNTREATED" (baseline state "0") | "BP_TREATED" (D-M6-08 breakdown)
    outcomes: dict = field(default_factory=dict)   # method -> MethodOutcome

    @classmethod
    def from_dict(cls, d: dict) -> "PatientResult":
        return cls(d["pid"], d["synthetic"], d["analysis_set"], d["n_raw_leaves"], d["n_scenarios"],
                   d["budget_exceeded"], d["bp_treatment_stratum"],
                   {m: MethodOutcome.from_dict(o) for m, o in d["outcomes"].items()})
