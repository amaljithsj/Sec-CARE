"""Structured verification report (Phase 10, Milestone 4). Research software - NOT for clinical use."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sec_care.scm.effects import Interval

VERIFIED = "VERIFIED"
VERIFICATION_FAILED = "VERIFICATION_FAILED"
INSUFFICIENT_INFORMATION = "INSUFFICIENT_INFORMATION"
MODEL_SPECIFICATION_CONFLICT = "MODEL_SPECIFICATION_CONFLICT"
STATUSES = (VERIFIED, VERIFICATION_FAILED, INSUFFICIENT_INFORMATION, MODEL_SPECIFICATION_CONFLICT)

DISCLAIMER = ("Formal check of a model trajectory against the encoded M1 rules, M3 extensions and M2 model outputs. "
              "VERIFIED means consistent with the encoded research rules and model assumptions; it is not a "
              "clinical validation, a recommendation, or a prediction of an individual patient's outcome.")
CONFLICT_NOTE = ("MODEL_SPECIFICATION_CONFLICT: provisional model-assumption rules contradict each other for this "
                 "input. This is NOT a finding of clinical infeasibility; no rule was relaxed.")


@dataclass(frozen=True)
class Violation:
    rule_id: str
    kind: str
    stage: Optional[str]                    # "k0", "k0r", "k1", "k2", "k3" or None (patient level)
    transition: Optional[tuple[str, str]]   # e.g. ("k1", "k2"); None for stage / patient-level checks
    detail: str
    constraint: str                         # source location of the evaluated constraint, e.g. rules_temporal.lp:345
    sources: tuple[str, ...] = ()           # evidence ids from the M1 registry (references.csv keys)
    verification_status: str = ""
    decision_id: str = ""

    def where(self) -> str:
        if self.transition:
            return f"{self.transition[0]}->{self.transition[1]}"
        return self.stage or "patient"


@dataclass(frozen=True)
class StageCheck:
    stage: str                     # k0 | k0r | k1 | k2 | k3
    weeks: int
    bp_state: str
    statin_tier: Optional[int]
    glycemic: Optional[str]
    lifestyle: tuple[str, ...]
    sbp: Optional[Interval]
    dbp: Optional[Interval]
    tc: Optional[Interval]
    hdl: Optional[Interval]
    status: str                    # PASS | FAIL
    violations: tuple[str, ...]
    review_flags: tuple[str, ...]
    assumptions: tuple[str, ...]
    m2_parameters: tuple[str, ...]
    model_flags: tuple[str, ...]


@dataclass(frozen=True)
class TransitionCheck:
    source: str
    target: str
    bp: tuple[str, str, str]       # (from, to, action type)
    statin: Optional[tuple[int, int, str]]
    glycemic: Optional[tuple[str, str, str]]
    lifestyle: Optional[tuple[tuple[str, ...], tuple[str, ...]]]
    status: str
    violations: tuple[str, ...]


@dataclass(frozen=True)
class ConflictDiagnosis:
    conflict: bool
    requirement_rules: tuple[str, ...]
    bound_rules: tuple[str, ...]
    n_bp_plans: int
    requirement_compliant_bound_violating: tuple[tuple, ...]    # (remediation, b1, b2, b3)
    bound_compliant_requirement_violating: tuple[tuple, ...]
    n_verified_plans: int = 0                                   # plans with no violation at all
    note: str = CONFLICT_NOTE


@dataclass(frozen=True)
class VerificationReport:
    status: str
    stages: tuple[StageCheck, ...] = ()
    transitions: tuple[TransitionCheck, ...] = ()
    violations: tuple[Violation, ...] = ()
    violated_rules: tuple[str, ...] = ()
    rule_provenance: tuple[tuple[str, tuple[str, ...], str, str], ...] = ()   # (rule, sources, status, decision)
    m2_parameters: tuple[str, ...] = ()
    unresolved_assumptions: tuple[str, ...] = ()
    review_flags: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    assumed_branches: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    explanation: tuple[str, ...] = ()
    conflict: Optional[ConflictDiagnosis] = None
    producer: str = "external"
    disclaimer: str = DISCLAIMER

    @property
    def verified(self) -> bool:
        return self.status == VERIFIED


__all__ = ["Violation", "StageCheck", "TransitionCheck", "ConflictDiagnosis", "VerificationReport", "STATUSES",
           "VERIFIED", "VERIFICATION_FAILED", "INSUFFICIENT_INFORMATION", "MODEL_SPECIFICATION_CONFLICT",
           "DISCLAIMER", "CONFLICT_NOTE"]
