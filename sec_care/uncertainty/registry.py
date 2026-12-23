"""M5 uncertainty-component registry and M1 threshold access (Phase 10, Milestone 5, WP1).

Every M5 number comes from ``parameters.csv`` with source, locator, verification status, population and transfer
labels. Usage classes:
  anchor              verified primary-text value used in the default (population-level) analysis
  sensitivity_anchor  sourced value used ONLY in labelled sensitivity layers (e.g. Bell 2010, abstract-only)
  sensitivity_range   no sourced value: the analyst must declare a bound; there is no default
The HANDOFF values (sigma_meas 3.5, sigma_bio 3.0, sigma_ITR 1.8, sigma_adh 2.5 mmHg; TC 8/6 mg/dL) are retired
(D-M5-01) and do not appear. M1 BP thresholds are READ from the M1 rule text, never restated here.
Research software - NOT for clinical use.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
USES = frozenset({"anchor", "sensitivity_anchor", "sensitivity_range"})
STATUSES = frozenset({"verified_primary_text", "partially_verified", "abstract_only", "unsourced"})
GRADE = {"verified_primary_text": 4, "partially_verified": 3, "spec_reported_unverified": 2, "abstract_only": 2,
         "source_exists_claim_unverified": 2, "model_assumption": 1, "unsourced": 0}


@dataclass(frozen=True)
class Source:
    source_id: str
    citation: str
    doi: str
    pmid: str
    pmcid: str
    access: str
    verification_note: str


@dataclass(frozen=True)
class UParam:
    param_id: str
    quantity: str
    value: Optional[float]
    value_high: Optional[float]
    units: str
    source_id: str
    locator: str
    verification_status: str
    population: str
    transfer_labels: tuple[str, ...]
    use: str
    notes: str

    @property
    def bounds(self) -> tuple[float, float]:
        """(low, high); a single value gives a degenerate interval. Brackets are never interpolated."""
        if self.value is None:
            raise ValueError(f"{self.param_id} has no sourced value (sensitivity_range): declare a bound")
        return (self.value, self.value if self.value_high is None else self.value_high)


def _f(s: str) -> Optional[float]:
    s = (s or "").strip()
    return float(s) if s else None


@lru_cache(maxsize=1)
def load_sources() -> dict[str, Source]:
    with open(HERE / "sources.csv", newline="", encoding="utf-8") as fh:
        return {r["source_id"]: Source(**r) for r in csv.DictReader(fh)}


@lru_cache(maxsize=1)
def load_uncertainty_parameters() -> dict[str, UParam]:
    src = load_sources()
    out: dict[str, UParam] = {}
    with open(HERE / "parameters.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            p = UParam(r["param_id"], r["quantity"], _f(r["value"]), _f(r["value_high"]), r["units"], r["source_id"],
                       r["locator"], r["verification_status"], r["population"],
                       tuple(x for x in r["transfer_labels"].split(";") if x), r["use"], r["notes"])
            if p.param_id in out:
                raise ValueError(f"duplicate uncertainty parameter {p.param_id}")
            if p.use not in USES or p.verification_status not in STATUSES:
                raise ValueError(f"{p.param_id}: bad use/status")
            if p.use == "sensitivity_range":
                if p.value is not None or p.value_high is not None or p.source_id:
                    raise ValueError(f"{p.param_id}: a sensitivity_range has no default value and no source")
                if p.verification_status != "unsourced":
                    raise ValueError(f"{p.param_id}: sensitivity_range must be 'unsourced'")
            else:
                if p.value is None or p.source_id not in src or not p.locator.strip():
                    raise ValueError(f"{p.param_id}: sourced value, registered source and locator required")
                if p.use == "anchor" and p.verification_status != "verified_primary_text":
                    raise ValueError(f"{p.param_id}: only primary-text-verified values may be anchors")
                if p.value_high is not None and p.value_high < p.value:
                    raise ValueError(f"{p.param_id}: value_high < value")
            out[p.param_id] = p
    return out


def uget(param_id: str) -> UParam:
    return load_uncertainty_parameters()[param_id]


@lru_cache(maxsize=1)
def m1_bp_thresholds() -> dict[str, float]:
    """M1 floors / velocity caps parsed from the M1 constraint text (single source of truth; mmHg)."""
    from sec_care.verification.check_program import CONSTRAINT_MAP
    want = {"R-BP-FLOOR-S": "<", "R-BP-FLOOR-D": "<", "R-VEL-SBP": ">", "R-VEL-DBP": ">"}
    out: dict[str, float] = {}
    for text, (rid, _, _) in CONSTRAINT_MAP.items():
        if rid in want:
            m = re.search(re.escape(want[rid]) + r"\s*(\d+)\.\s*$", text)
            if not m or rid in out:
                raise RuntimeError(f"cannot read the M1 threshold of {rid}")
            out[rid] = int(m.group(1)) / 1000.0
    if set(out) != set(want):
        raise RuntimeError("M1 BP thresholds not found")
    return out


__all__ = ["UParam", "Source", "load_uncertainty_parameters", "load_sources", "uget", "m1_bp_thresholds", "GRADE"]
