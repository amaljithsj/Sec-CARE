"""M6.3-1: Wilson intervals (checked against an independent quadratic derivation) and overall-cohort estimands."""
from __future__ import annotations

import math

import pytest

from sec_care.eval import status as S
from sec_care.eval.estimands import Z95, method_summary, stratum_summary, wilson
from sec_care.eval.records import MethodOutcome, PatientResult


def _wilson_by_quadratic(k, n, z=Z95):
    """Independent derivation: solve (k/n - pi)^2 = z^2 pi (1 - pi) / n for pi."""
    p = k / n
    a = 1 + z * z / n
    b = -(2 * p + z * z / n)
    c = p * p
    d = math.sqrt(b * b - 4 * a * c)
    return (-b - d) / (2 * a), (-b + d) / (2 * a)


@pytest.mark.parametrize("k,n", [(81, 263), (15, 148), (0, 20), (1, 29), (20, 20), (5, 10), (1, 1)])
def test_wilson_matches_independent_derivation(k, n):
    p, lo, hi = wilson(k, n)
    qlo, qhi = _wilson_by_quadratic(k, n)
    assert p == k / n
    assert lo == pytest.approx(max(0.0, qlo), abs=1e-12) and hi == pytest.approx(min(1.0, qhi), abs=1e-12)
    assert 0.0 <= lo <= p <= hi <= 1.0


def test_wilson_edges_and_symmetry():
    assert wilson(0, 20)[1] == 0.0 and wilson(20, 20)[2] == 1.0
    _, lo, hi = wilson(3, 10)
    _, lo2, hi2 = wilson(7, 10)
    assert lo == pytest.approx(1 - hi2) and hi == pytest.approx(1 - lo2)
    for bad in ((1, 0), (-1, 5), (6, 5)):
        with pytest.raises(ValueError):
            wilson(*bad)


def _pr(pid, status, e1, e1_any, stratum="BP_UNTREATED"):
    return PatientResult(pid, True, "S1", 1, 1, status == S.INCOMPLETE, stratum,
                         {"B0": MethodOutcome(status, e1, e1_any, 0 if status == S.INCOMPLETE else 1)})


def test_method_summary_partitions_n_elig():
    pts = [_pr("a", S.TARGET_MET, True, True), _pr("b", S.SCENARIO_DEPENDENT, False, True),
           _pr("c", S.INCOMPLETE, False, False, "BP_TREATED"), _pr("d", S.NO_ADMISSIBLE, False, False, "BP_TREATED")]
    s = method_summary(pts, "B0")
    assert s["n_elig"] == 4 and sum(s["status_counts"].values()) == 4
    assert (s["e1_k"], s["e1_any_k"]) == (1, 2) and s["e1"][0] == 0.25 and s["e1_any"][0] == 0.5
    assert s["status_counts"][S.INCOMPLETE] == 1
    strata = stratum_summary(pts, "B0", "bp_treatment_stratum")
    assert strata["BP_TREATED"]["e1_k"] == 0 and strata["BP_UNTREATED"]["n_elig"] == 2


def test_inconsistent_records_are_rejected():
    with pytest.raises(AssertionError):
        method_summary([_pr("a", S.TARGET_NOT_MET, True, False)], "B0")     # E1 without E1-any
    with pytest.raises(ValueError):
        method_summary([], "B0")
