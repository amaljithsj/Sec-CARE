"""Trajectory submitted to the M4 verifier (Phase 10, Milestone 4).

A trajectory is the complete sequential recourse plan: optional week-0 remediation of a contraindicated baseline
BP regimen, then the BP state, statin tier, glycemic tier and lifestyle components at weeks 12, 24 and 52
(k = 1, 2, 3). The patient's baseline (k = 0) comes from the PatientProfile. ``claimed_predictions`` are the
biomarker point predictions a producer (e.g. the planner) attaches; the verifier never uses them as inputs, it
recomputes them with the M2 SCM and fails the trajectory if they disagree. Research software - NOT for clinical use.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from sec_care.knowledge.ontology import BP_STATES, GLYC_TIERS, LIFESTYLE_COMPONENTS, STATIN_TIERS

# BP regimens outside the 16 canonical states that a hand-built trajectory may name, written as the sorted set of
# class letters (A ACEi, B ARB, C CCB, D thiazide), e.g. "AB" (ACEi + ARB). They are representable so that the
# verifier can name the violated rules (C-DUAL-RAS, ST-BP-STATE-SPACE) instead of rejecting the input as opaque.
_OFFGRAPH = re.compile(r"^[ABCD]{2,4}$")
LETTER_CLASS = {"A": "ace_inhibitor", "B": "arb", "C": "ccb", "D": "thiazide"}


def is_offgraph(label: str) -> bool:
    return (label not in BP_STATES and bool(_OFFGRAPH.match(label)) and list(label) == sorted(set(label)))


@dataclass(frozen=True)
class Trajectory:
    bp_path: tuple[str, str, str]
    statin_path: tuple[int, int, int]
    glycemic_path: tuple[str, str, str]
    lifestyle_path: tuple[tuple[str, ...], ...]
    remediation: Optional[str] = None
    claimed_predictions: Optional[tuple[tuple[float, float, float, float], ...]] = None   # (SBP, DBP, TC, HDL), k=1..3
    producer: str = "external"

    def malformed(self) -> list[str]:
        """Input-format problems that make the trajectory unrepresentable (not rule violations)."""
        errs = []
        for name, seq in (("bp_path", self.bp_path), ("statin_path", self.statin_path),
                          ("glycemic_path", self.glycemic_path), ("lifestyle_path", self.lifestyle_path)):
            if not isinstance(seq, tuple) or len(seq) != 3:
                errs.append(f"{name}: exactly 3 stages (weeks 12, 24, 52) required")
        if errs:
            return errs
        for k, s in enumerate(self.bp_path, 1):
            if not isinstance(s, str) or not (s in BP_STATES or is_offgraph(s)):
                errs.append(f"bp_path[k{k}]={s!r}: not a BP regimen label")
        if self.remediation is not None and not (self.remediation in BP_STATES or is_offgraph(self.remediation)):
            errs.append(f"remediation={self.remediation!r}: not a BP regimen label")
        for k, t in enumerate(self.statin_path, 1):
            if isinstance(t, bool) or t not in STATIN_TIERS:
                errs.append(f"statin_path[k{k}]={t!r}: unknown statin tier")
        for k, g in enumerate(self.glycemic_path, 1):
            if g not in GLYC_TIERS:
                errs.append(f"glycemic_path[k{k}]={g!r}: unknown glycemic tier")
        for k, comps in enumerate(self.lifestyle_path, 1):
            if not isinstance(comps, tuple) or any(m not in LIFESTYLE_COMPONENTS for m in comps):
                errs.append(f"lifestyle_path[k{k}]={comps!r}: unknown lifestyle component")
        if self.claimed_predictions is not None and (len(self.claimed_predictions) != 3
                                                     or any(len(x) != 4 for x in self.claimed_predictions)):
            errs.append("claimed_predictions: 3 stages of (SBP, DBP, TC, HDL) required")
        return errs

    def offgraph_states(self) -> set[str]:
        labels = set(self.bp_path) | ({self.remediation} if self.remediation else set())
        return {s for s in labels if isinstance(s, str) and is_offgraph(s)}

    def facts(self, pid: str) -> str:
        out = []
        if self.remediation is not None:
            out.append(f'bp_remediation({pid},"{self.remediation}").')
        for k in (1, 2, 3):
            out.append(f'bp_action({pid},{k},"{self.bp_path[k - 1]}").')
            out.append(f"statin_at({pid},{k},{self.statin_path[k - 1]}).")
            out.append(f"glyc_at({pid},{k},{self.glycemic_path[k - 1]}).")
            out += [f"life_on({pid},{k},{m})." for m in sorted(set(self.lifestyle_path[k - 1]))]
        for s in sorted(self.offgraph_states()):
            out.append(f'm4_offgraph("{s}").')
            out += [f'contains_class("{s}",{LETTER_CLASS[c]}).' for c in s]
        return "\n".join(out) + "\n"


__all__ = ["Trajectory", "is_offgraph", "LETTER_CLASS"]
