"""Exhaustive enumeration of admissible branch / scenario assignments (M6.1 §4.4; architecture §6).

Needs reported by ``PatientProfile.readiness()`` are conditional (e.g. ``dialysis=yes`` removes the need for
``egfr_band``; the hepatic branch changes whether ``scenario:statfib`` is needed). The enumeration:
  * assigns one currently-missing key at a time (sorted order), over all allowed values;
  * assigns a scenario only when readiness lists it (M1 does not reject superfluous scenarios);
  * drops a branch that a later assignment made unnecessary (readiness raises for such branches);
  * de-duplicates leaves and re-verifies every leaf (READY, scenario keys necessary).
No truncation: every leaf is returned; the budget rule is applied separately to the unique count.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Optional

from ..knowledge.guidelines import BRANCH_VALUES, SCENARIO_VALUES, PatientProfile
from .records import Assignment

_LEGALITY = re.compile(r"branch '([a-z0-9_]+)' given without a corresponding outcome-relevant UNKNOWN")


class EnumerationError(RuntimeError):
    """A generated assignment failed re-verification (never expected; a harness defect)."""


@dataclass(frozen=True)
class Enumeration:
    assignments: tuple[Assignment, ...]   # unique, sorted
    n_raw: int                            # leaves reached by the DFS before de-duplication

    @property
    def n_unique(self) -> int:
        return len(self.assignments)


def profile_with(profile: PatientProfile, assignment: Assignment) -> PatientProfile:
    br = {k.split(":", 1)[1]: v for k, v in assignment if k.startswith("branch:")}
    sc = {k.split(":", 1)[1]: v for k, v in assignment if k.startswith("scenario:")}
    return replace(profile, branches=br, scenarios=sc)


def _ready(profile: PatientProfile, a: frozenset) -> tuple[bool, frozenset, tuple[str, ...]]:
    """Readiness of ``a``, dropping branches made unnecessary. Returns (ready, possibly-reduced a, missing)."""
    while True:
        try:
            r = profile_with(profile, tuple(sorted(a))).readiness()
            return r.ready, a, r.missing
        except ValueError as e:
            m = _LEGALITY.search(str(e))
            if not m:
                raise
            a = frozenset(x for x in a if x[0] != "branch:" + m.group(1))


def _values(item: str) -> tuple[str, tuple[str, ...]]:
    kind, key = item.split(":", 1)
    if kind == "branch":
        return "branch:" + key, BRANCH_VALUES[key]
    if kind == "scenario":
        return "scenario:" + key, SCENARIO_VALUES[key]
    raise EnumerationError(f"unrecognised readiness item {item!r}")


def _verify_leaf(profile: PatientProfile, a: Assignment) -> None:
    r = profile_with(profile, a).readiness()          # raises if a branch is unnecessary
    if not r.ready:
        raise EnumerationError(f"leaf {a} not READY: {r.missing}")
    for x in a:
        if x[0].startswith("scenario:"):
            reduced = tuple(y for y in a if y != x)
            if profile_with(profile, reduced).readiness().ready:
                raise EnumerationError(f"leaf {a} carries an unnecessary scenario key {x}")


def enumerate_assignments(profile: PatientProfile) -> Enumeration:
    if profile.branches or profile.scenarios:
        raise ValueError("enumerate_assignments expects a profile without branches or scenarios")
    leaves: set[Assignment] = set()
    n_raw = 0
    stack: list[frozenset] = [frozenset()]
    while stack:
        ready, a, missing = _ready(profile, stack.pop())
        if ready:
            n_raw += 1
            leaves.add(tuple(sorted(a)))
            continue
        key, vals = _values(sorted(missing)[0])
        for v in vals:
            stack.append(a | {(key, v)})
    out = tuple(sorted(leaves))
    for a in out:
        _verify_leaf(profile, a)
    return Enumeration(out, n_raw)


def analysis_set(enum: Enumeration) -> str:
    """S0: no branch or scenario needed (the single empty assignment); otherwise S1."""
    return "S0" if enum.assignments == ((),) else "S1"


APPROVED_SCENARIO_BUDGET = 256
"""D-M6-16 / D-M6.3-03: scenario-count budget APPROVED by the project lead at 256 on 2026-12-29 (G7).

Evidence: `phase10_m6_3_6_scenario_budget_recommendation.md`. The cohort-wide enumeration found a maximum of 216
scenarios over all 1,570 EVALUABLE records, so at 256 every patient is evaluated exhaustively and none is
SCENARIO_EVALUATION_INCOMPLETE. The value is a resource ceiling, never a sampling device: enumeration stays
exhaustive, and an over-budget patient has ZERO scenarios evaluated (never truncated or partially evaluated).
"""


def budget_exceeded(n_unique: int, budget: Optional[int]) -> bool:
    """Deterministic scenario-count rule (Decision 3). None = no budget (synthetic / pilot mode only).

    Compares the DE-DUPLICATED admissible count before any method call, so an over-budget patient is classified
    without evaluating a single scenario (frozen §4.4: never summarized from a partial set)."""
    return budget is not None and n_unique > budget
