"""Milestone 2: parameter registry, BP/lipid effect models, SCM kinetics, provenance, uncertainty and the
M1 interface. Expected values are hand-derived from the verified sources (Law 2003 Table 2 / text,
Wald 2009 abstract) and from the declared model assumptions."""
from __future__ import annotations

import csv

import pytest

from sec_care.knowledge.guidelines import UNKNOWN, InsufficientInformation, load_references
from sec_care.scm import Baseline, bp_effect, lipid_effect, load_parameters, simulate, to_m1_stage_values
from sec_care.scm.effects import Interval, components
from sec_care.scm.parameters import PARAMS_PATH

from conftest import make, satisfiable

B154 = Baseline(sbp0=154, dbp0=97, tc0=200, hdl0=50)
approx = lambda v: pytest.approx(v, abs=1e-9)


# --------------------------------------------------------------------------- WP0/WP1 registry & provenance
def test_registry_loads_with_provenance():
    params = load_parameters()
    refs = load_references()
    assert len(params) == 61
    for p in params.values():
        assert p.units and p.estimand and p.evidence_type
        if p.verification_status != "model_assumption":
            assert p.source_id in refs and p.locator
        lo, hi = p.ci_low, p.ci_high
        if lo is not None and hi is not None:
            assert lo <= p.value <= hi


@pytest.mark.parametrize("pid,value,lo,hi", [
    ("LAW-SBP-D-STANDARD", 8.8, 8.3, 9.4), ("LAW-SBP-D-DOUBLE", 10.3, 9.4, 11.2), ("LAW-DBP-D-HALF", 3.7, 3.2, 4.2),
    ("LAW-SBP-A-STANDARD", 8.5, 7.9, 9.0), ("LAW-DBP-A-DOUBLE", 5.7, 5.4, 6.0),
    ("LAW-SBP-B-DOUBLE", 12.3, 11.7, 12.8), ("LAW-SBP-C-HALF", 5.9, 5.2, 6.6), ("LAW-SBP-C-DOUBLE", 11.7, 11.0, 12.3),
    ("LAW-SLOPE-SBP", 0.10, 0.07, 0.12), ("LAW-SLOPE-DBP", 0.11, 0.08, 0.14), ("WALD-ADDITIVITY", 1.01, 0.90, 1.12),
])
def test_verified_values_match_primary_source(pid, value, lo, hi):
    p = load_parameters()[pid]
    assert p.verification_status == "verified_primary_text"
    assert (p.value, p.ci_low, p.ci_high) == (value, lo, hi)


def test_law_table2_internal_consistency():
    """Half-vs-standard proportional differences reported in Law Table 2 (thiazide SBP 16 %, CCB SBP 33 %,
    ARB SBP 24 %, thiazide DBP 16 %) are reproduced by the stored values (guards against transcription error)."""
    P = load_parameters()
    for c, q, pct in (("D", "SBP", 16), ("C", "SBP", 33), ("B", "SBP", 24), ("D", "DBP", 16), ("A", "DBP", 21)):
        half, std = P[f"LAW-{q}-{c}-HALF"].value, P[f"LAW-{q}-{c}-STANDARD"].value
        assert round(100 * (std - half) / std) == pct


def test_unverified_and_assumed_parameters_are_labelled():
    P = load_parameters()
    assert P["TRIPLE-GAMMA"].verification_status == "model_assumption"
    assert P["BP-STEADY-STATE"].verification_status == "model_assumption"
    assert all(P[k].verification_status == "spec_reported_unverified" for k in P if k.startswith("STELLAR-TC-"))
    assert not P["STELLAR-TC-atorvastatin_10"].is_trial_anchored
    assert P["CLICK-SBP-AMB"].used_by_model == "no"
    # unverifiable VOYAGER citation is not used by any parameter (rosuvastatin 5 mg excluded)
    assert all(p.source_id != "voyager2010_spec" for p in P.values())
    assert not any("rosuvastatin_5" in k for k in P)


def test_registry_rejects_unsourced_non_assumption(tmp_path, monkeypatch):
    rows = list(csv.DictReader(open(PARAMS_PATH, encoding="utf-8", newline="")))
    rows[0]["source_id"] = ""
    bad = tmp_path / "parameters.csv"
    with open(bad, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    import sec_care.scm.parameters as mod
    monkeypatch.setattr(mod, "PARAMS_PATH", bad)
    mod.load_parameters.cache_clear()
    try:
        with pytest.raises(ValueError):
            mod.load_parameters()
    finally:
        mod.load_parameters.cache_clear()


def test_stellar_regimen_titration_difference():
    P = load_parameters()
    assert P["STELLAR-TC-atorvastatin_80"].value - P["STELLAR-TC-atorvastatin_20"].value == approx(-6.6)


# --------------------------------------------------------------------------- WP2 BP effects
@pytest.mark.parametrize("state,sbp,dbp", [
    ("0", 0.0, 0.0), ("A", 8.5, 4.7), ("A2", 10.0, 5.7), ("B", 10.3, 5.7), ("C", 8.8, 5.9), ("D", 8.8, 4.4),
    ("AD", 17.3 * 1.005, 9.1 * 1.005), ("CD", 17.6 * 1.005, 10.3 * 1.005),
    ("ACD", 17.6 * 1.005 + 0.85 * 8.5, (5.9 + 4.7) * 1.005 + 0.85 * 4.4),
])
def test_bp_effect_at_law_centre(state, sbp, dbp):
    e = bp_effect(state, 154, 97)
    assert e.sbp.point == approx(sbp) and e.dbp.point == approx(dbp)


def test_bp_slope_centering():
    assert bp_effect("A", 164, 97).sbp.point == approx(9.5)
    assert bp_effect("A", 144, 97).sbp.point == approx(7.5)
    assert bp_effect("A", 154, 107).dbp.point == approx(4.7 + 1.1)


def test_bp_uncertainty_envelope():
    e = bp_effect("A", 164, 97)
    assert e.sbp.low == approx(7.9 + 0.07 * 10) and e.sbp.high == approx(9.0 + 0.12 * 10)
    e2 = bp_effect("A", 144, 97)
    assert e2.sbp.low == approx(7.9 - 0.12 * 10) and e2.sbp.high == approx(9.0 - 0.07 * 10)
    d = bp_effect("AD", 154, 97)
    assert d.sbp.low == approx((7.9 + 8.3) * 1.90 / 2) and d.sbp.high == approx((9.0 + 9.4) * 2.12 / 2)
    t = bp_effect("ACD", 154, 97)
    assert t.sbp.low <= t.sbp.point <= t.sbp.high


def test_bp_flags_and_extrapolation_bounds():
    assert "SBP0_OUTSIDE_LAW_90PCT_RANGE" not in bp_effect("A", 154, 97).flags
    assert "SBP0_OUTSIDE_LAW_90PCT_RANGE" in bp_effect("A", 175, 97).flags
    low = bp_effect("A", 60, 97)                  # 8.5 + 0.1*(60-154) < 0 -> clamped
    assert low.sbp.point == 0.0 and "NEGATIVE_FALL_CLAMPED_TO_ZERO" in low.flags
    assert "TRIPLE_GAMMA_MODEL_ASSUMPTION" in bp_effect("BCD", 154, 97).flags
    assert "ITE_EQUALS_CONDITIONAL_AVERAGE" in bp_effect("C", 154, 97).flags


def test_components_mapping():
    assert components("A2") == [("A", "double")]
    assert components("BD") == [("B", "standard"), ("D", "standard")]
    assert components("0") == []


# --------------------------------------------------------------------------- WP3 lipid effects
def test_lipid_tier_effects_and_envelope():
    t1 = lipid_effect(1, "stellar")
    assert t1.tc_pct.point == approx((-28.1 - 32.3 - 33.4) / 3)
    assert (t1.tc_pct.low, t1.tc_pct.high) == (-36, -28.1)          # across STELLAR + label regimens
    assert "LIPID_TC_SPEC_REPORTED_UNVERIFIED" in t1.flags
    t1l = lipid_effect(1, "label")
    assert t1l.tc_pct.point == approx((-29 - 33 - 36) / 3) and "LIPID_TC_SPEC_REPORTED_UNVERIFIED" not in t1l.flags
    t2 = lipid_effect(2, "stellar")
    assert t2.tc_pct.point == approx((-36.0 - 38.9 - 37.8 - 40.2) / 4)
    assert lipid_effect(0).tc_pct == Interval(0.0, 0.0, 0.0)
    with pytest.raises(ValueError):
        lipid_effect(1, "voyager")


# --------------------------------------------------------------------------- WP4/WP5 SCM kinetics
def test_maintained_regimen_has_zero_incremental_change():
    st = simulate(B154, ("A", "A", "A"), (1, 1, 1))
    assert [s.sbp.point for s in st] == [approx(145.5)] * 3
    assert st[0].tc.point == st[1].tc.point == st[2].tc.point


def test_titration_is_difference_of_steady_states():
    st = simulate(B154, ("A", "A2", "A2"), (1, 2, 2))
    assert st[0].sbp.point == approx(154 - 8.5)
    assert st[1].sbp.point == approx(154 - 10.0)
    assert st[1].tc.point == approx(200 * (1 + lipid_effect(2).tc_pct.point / 100))


def test_treated_baseline_relative_effects():
    st = simulate(B154, ("A2", "A2", "AC"), (1, 2, 2), baseline_bp_state="A", baseline_statin_tier=1)
    assert st[0].sbp.point == approx(154 - (10.0 - 8.5))
    exp_tc = 200 * (1 + lipid_effect(2).tc_pct.point / 100) / (1 + lipid_effect(1).tc_pct.point / 100)
    assert st[1].tc.point == approx(exp_tc)
    assert "PRETREATMENT_BP_APPROXIMATED_BY_ON_TREATMENT_BASELINE" in st[0].flags


def test_untreated_path_stays_at_baseline():
    st = simulate(B154, ("0", "0", "0"), (0, 0, 0))
    assert all(s.sbp == Interval(154.0, 154.0, 154.0) and s.tc.point == 200 for s in st)


def test_provenance_and_global_assumption_flags():
    st = simulate(B154, ("AD", "AD", "ACD"), (1, 1, 2))
    assert {"LAW-SBP-A-STANDARD", "LAW-SBP-D-STANDARD", "WALD-ADDITIVITY", "LAW-SLOPE-SBP"} <= st[0].params
    assert "TRIPLE-GAMMA" in st[2].params
    for s in st:
        assert {"POPULATION_AVERAGE_EFFECT", "ITE_EQUALS_CONDITIONAL_AVERAGE", "NO_STOCHASTIC_TERM_M5"} <= s.flags
        assert s.sbp.low <= s.sbp.point <= s.sbp.high and s.tc.low <= s.tc.point <= s.tc.high
    assert "CLICK-SBP-AMB" not in set().union(*(s.params for s in st))


def test_missing_evidence_domains_flagged_not_invented():
    st = simulate(B154, ("A", "A", "A"), (0, 0, 0), lifestyle_path=[("diet",), ("diet",), ("diet", "exercise")],
                  glycemic_path=("none", "met", "met"))
    ref = simulate(B154, ("A", "A", "A"), (0, 0, 0))
    assert [s.sbp for s in st] == [s.sbp for s in ref]               # zero effect, not an invented one
    assert {"LIFESTYLE_NO_EFFECT_MODEL", "GLYCEMIC_NO_EFFECT_MODEL"} <= st[0].flags


def test_ckd_and_dialysis_thiazide_flags():
    st = simulate(B154, ("D", "D", "CD"), (0, 0, 0), ckd_lt30=True)
    assert "CKD4_THIAZIDE_EFFECT_EXTRAPOLATED" in st[0].flags
    st2 = simulate(B154, ("D", "D", "CD"), (0, 0, 0), dialysis=True)
    assert "DIALYSIS_THIAZIDE_EFFECT_UNSUPPORTED" in st2[0].flags


# --------------------------------------------------------------------------- validation / missing data
@pytest.mark.parametrize("kw", [dict(sbp0=UNKNOWN), dict(tc0=None), dict(hdl0=UNKNOWN)])
def test_unknown_baseline_is_insufficient(kw):
    b = Baseline(**{**dict(sbp0=154, dbp0=97, tc0=200, hdl0=50), **kw})
    with pytest.raises(InsufficientInformation):
        simulate(b, ("A", "A", "A"), (0, 0, 0))


@pytest.mark.parametrize("kw", [dict(sbp0=400), dict(tc0=20), dict(hdl0=True)])
def test_baseline_bounds_and_types(kw):
    b = Baseline(**{**dict(sbp0=154, dbp0=97, tc0=200, hdl0=50), **kw})
    with pytest.raises(ValueError):
        simulate(b, ("A", "A", "A"), (0, 0, 0))


@pytest.mark.parametrize("args", [
    (("A2", "A2", "A2"), (0, 0, 0), {}),                 # 0 -> A2 not a stepped-care edge
    (("A", "A"), (0, 0), {}),                            # wrong horizon
    (("A", "A", "A"), (0, 0, 3), {}),                    # unknown tier
    (("ACD", "ACD", "A"), (0, 0, 0), {"baseline_bp_state": "ACD"}),   # class dropped
])
def test_structural_trajectory_validation(args):
    bp, stat, kw = args
    with pytest.raises(ValueError):
        simulate(B154, bp, stat, **kw)


# --------------------------------------------------------------------------- WP7 M1 interface (round trip)
def _m1_check(sbp0, dbp0, path):
    b = Baseline(sbp0=sbp0, dbp0=dbp0, tc0=200, hdl0=50)
    st = simulate(b, path, (0, 0, 0))
    vals = to_m1_stage_values(b, st)
    prof = make(sbp0=sbp0, dbp0=dbp0, **vals)
    force = "".join(f':- not bp_action(p,{k},"{s}").' for k, s in enumerate(path, start=1))
    return satisfiable(prof, force)


def test_m1_accepts_plausible_scm_trajectory():
    assert _m1_check(170, 100, ("AC", "AC", "ACD"))


def test_m1_velocity_cap_rejects_implausible_scm_drop():
    """SBP0 200: AC fall = (8.5+4.6 + 8.8+4.6) x 1.005 = 26.6 > 25 mmHg per stage -> M1 R-VEL-SBP rejects."""
    b = Baseline(sbp0=200, dbp0=110, tc0=200, hdl0=50)
    st = simulate(b, ("AC", "AC", "AC"), (0, 0, 0))
    assert 200 - st[0].sbp.point > 25
    assert not _m1_check(200, 110, ("AC", "AC", "AC"))


def test_stage_values_are_exact_three_decimals():
    st = simulate(B154, ("AD", "AD", "ACD"), (0, 0, 0))
    vals = to_m1_stage_values(B154, st)
    for d in vals.values():
        for v in d.values():
            assert round(v, 3) == v
