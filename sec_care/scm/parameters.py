"""Provenance-aware parameter registry for the Sec-CARE SCM (Phase 10, Milestone 2, WP1).

Every numeric effect used by the SCM comes from ``parameters.csv`` together with its source,
population, intervention, units, follow-up, estimand, uncertainty and verification status.
No parameter is created in code. Research software - NOT for clinical use.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

from sec_care.knowledge.guidelines import load_references

PARAMS_PATH = Path(__file__).resolve().parent / "parameters.csv"

VERIFICATION_STATUSES = frozenset({
    "verified_primary_text",      # value read in the primary source this project
    "partially_verified",         # consistent with accessible source text, exact value not read
    "spec_reported_unverified",   # value from the approved spec; primary table not accessible
    "model_assumption",           # no external source: explicit modelling choice
})
REQUIRED = ("param_id", "quantity", "value", "units", "estimand", "verification_status", "evidence_type",
            "used_by_model")


@dataclass(frozen=True)
class Parameter:
    param_id: str
    quantity: str
    component: str
    dose_or_regimen: str
    value: float
    ci_low: Optional[float]
    ci_high: Optional[float]
    units: str
    population: str
    intervention: str
    follow_up: str
    estimand: str
    source_id: str
    locator: str
    verification_status: str
    evidence_type: str
    used_by_model: str
    notes: str

    @property
    def interval(self) -> tuple[float, float, float]:
        lo = self.value if self.ci_low is None else self.ci_low
        hi = self.value if self.ci_high is None else self.ci_high
        return (self.value, lo, hi)

    @property
    def is_trial_anchored(self) -> bool:
        return self.verification_status in ("verified_primary_text", "partially_verified")


def _num(s: str) -> Optional[float]:
    s = (s or "").strip()
    return float(s) if s else None


@lru_cache(maxsize=1)
def load_parameters() -> dict[str, Parameter]:
    refs = load_references()
    out: dict[str, Parameter] = {}
    with open(PARAMS_PATH, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for k in REQUIRED:
                if not (row.get(k) or "").strip():
                    raise ValueError(f"{row.get('param_id')}: missing {k}")
            p = Parameter(**{**row, "value": float(row["value"]), "ci_low": _num(row["ci_low"]),
                             "ci_high": _num(row["ci_high"])})
            if p.param_id in out:
                raise ValueError(f"duplicate parameter {p.param_id}")
            if p.verification_status not in VERIFICATION_STATUSES:
                raise ValueError(f"{p.param_id}: bad verification_status {p.verification_status}")
            if p.verification_status != "model_assumption":
                if not p.source_id or p.source_id not in refs:
                    raise ValueError(f"{p.param_id}: non-assumption parameter needs a registered source")
                if not p.locator.strip():
                    raise ValueError(f"{p.param_id}: missing table/text locator")
            if p.ci_low is not None and p.ci_high is not None and not (p.ci_low <= p.value <= p.ci_high):
                raise ValueError(f"{p.param_id}: value outside its uncertainty interval")
            out[p.param_id] = p
    return out


def get(param_id: str) -> Parameter:
    return load_parameters()[param_id]
