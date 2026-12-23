"""Evaluation method interface. Every method receives the identical scenario-specific profile and baseline
(M6.1 §5.2). Only B0 is authorized in M6.3-1; B5 and the other comparators are not implemented."""
from __future__ import annotations

from typing import Protocol

from ...knowledge.guidelines import PatientProfile
from ...scm.model import Baseline
from ..config import EvalConfig
from ..records import Assignment, ScenarioResult


class Method(Protocol):
    name: str

    def evaluate(self, profile: PatientProfile, baseline: Baseline, cfg: EvalConfig,
                 assignment: Assignment) -> ScenarioResult: ...


def get_method(name: str) -> Method:
    from .b0 import B0Method
    registry = {"B0": B0Method}
    if name not in registry:
        raise ValueError(f"method {name!r} is not implemented / not authorized (M6.3-1 provides B0 only)")
    return registry[name]()


__all__ = ["Method", "get_method"]
