"""Overall-cohort descriptive estimands (M6.1 §3, §9.1, §9.3): E1, E1-any, status distribution, Wilson CIs.

Wilson score interval: Wilson EB (1927) JASA 22:209-212; recommended for single proportions by Newcombe RG
(1998) Stat Med 17:857-872. No confirmatory test is implemented (Option A, D-M6-18).
"""
from __future__ import annotations

import math
from typing import Iterable, Optional

from .records import PatientResult
from .status import PATIENT_STATUSES

Z95 = 1.959963984540054          # standard normal 0.975 quantile


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float, float]:
    """(proportion, lower, upper) Wilson score interval. n must be positive."""
    if n <= 0 or k < 0 or k > n:
        raise ValueError("require 0 <= k <= n and n > 0")
    p = k / n
    z2 = z * z
    denom = 1 + z2 / n
    centre = (p + z2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return p, max(0.0, centre - half), min(1.0, centre + half)


def method_summary(patients: Iterable[PatientResult], method: str) -> dict:
    pts = list(patients)
    n = len(pts)
    if n == 0:
        raise ValueError("N_elig must be positive")
    outs = [p.outcomes[method] for p in pts]
    counts = {s: 0 for s in PATIENT_STATUSES}
    for o in outs:
        counts[o.patient_status] += 1
    if sum(counts.values()) != n:
        raise AssertionError("statuses do not partition N_elig")
    e1 = sum(o.e1_success for o in outs)
    e1_any = sum(o.e1_any_success for o in outs)
    if e1 > e1_any:
        raise AssertionError("E1 must not exceed E1-any")
    return {"method": method, "n_elig": n, "e1_k": e1, "e1": wilson(e1, n), "e1_any_k": e1_any,
            "e1_any": wilson(e1_any, n), "status_counts": counts}


def stratum_summary(patients: Iterable[PatientResult], method: str, attr: str) -> dict[str, Optional[dict]]:
    """Descriptive breakdown by an input-defined attribute (e.g. bp_treatment_stratum); exploratory only."""
    groups: dict[str, list[PatientResult]] = {}
    for p in patients:
        groups.setdefault(str(getattr(p, attr)), []).append(p)
    return {g: method_summary(v, method) for g, v in sorted(groups.items())}
