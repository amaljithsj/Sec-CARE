"""M5 WP2 regression: default M2 outputs must equal the golden master captured BEFORE the override hook was added,
and the override hook must be inert by default and side-effect free (phase10_m5_plan.md §7)."""
from __future__ import annotations

import json

import pytest

from sec_care.knowledge.ontology import BP_STATES
from sec_care.scm import Baseline, bp_effect, lipid_effect, simulate
from sec_care.scm.effects import TIER_REGIMENS
from sec_care.scm.parameters import load_parameters

import m2_golden_master as GM

GOLD = json.loads(GM.FIXTURE.read_text(encoding="utf-8"))
CASES = dict(GM.cases())


def test_fixture_covers_the_declared_grid():
    assert set(GOLD["simulate"]) == set(CASES) and len(CASES) == 762
    assert len(GOLD["effects"]) == 16 * 3 + 3 * 2


@pytest.mark.parametrize("name", sorted(CASES))
def test_default_simulate_equals_golden_master(name):
    assert GM.run_case(CASES[name]) == GOLD["simulate"][name]          # exact float equality + param/flag digests


def test_default_effects_equal_golden_master():
    assert GM.effects_table() == GOLD["effects"]


def _all_outputs(**kw):
    out = []
    for state in sorted(BP_STATES):
        e = bp_effect(state, 170, 100, **kw)
        out.append((e.sbp, e.dbp, frozenset(e.params), frozenset(e.flags)))
    for tier in TIER_REGIMENS:
        for src in ("stellar", "label"):
            e = lipid_effect(tier, src, **kw)
            out.append((e.tc_pct, e.hdl_pct, frozenset(e.params), frozenset(e.flags)))
    st = simulate(Baseline(170, 100, 220, 45), ("AC", "ACD", "ACD"), (1, 2, 2), **kw)
    out.append(tuple((s.sbp, s.dbp, s.tc, s.hdl) for s in st))
    return out


def test_none_and_empty_overrides_are_identical_to_default():
    base = _all_outputs()
    assert _all_outputs(overrides=None) == base
    assert _all_outputs(overrides={}) == base


def test_override_with_registry_values_changes_only_envelopes_not_points():
    """Overriding a parameter with its own registry value fixes it exactly (degenerate interval): point outputs
    are unchanged; envelopes may only narrow."""
    reg = load_parameters()
    ov = {pid: p.value for pid, p in reg.items() if pid.startswith(("LAW-SBP", "LAW-DBP", "LAW-SLOPE", "WALD", "TRIPLE"))}
    for state in sorted(BP_STATES):
        a, b = bp_effect(state, 170, 100), bp_effect(state, 170, 100, overrides=ov)
        for x, y in ((a.sbp, b.sbp), (a.dbp, b.dbp)):
            assert x.point == y.point and x.low <= y.low and y.high <= x.high


def test_override_changes_only_dependent_outputs():
    ov = {"LAW-SBP-C-STANDARD": 12.0}
    for state in sorted(BP_STATES):
        a, b = bp_effect(state, 154, 97), bp_effect(state, 154, 97, overrides=ov)
        if "C" in state.rstrip("2") and state != "C2":
            assert b.sbp.point != a.sbp.point
        else:
            assert b.sbp.point == a.sbp.point and b.dbp == a.dbp
    assert bp_effect("C", 154, 97, overrides=ov).sbp.point == 12.0    # at the Law centre the fall is the table value


@pytest.mark.parametrize("ov", [{"NOT-A-PARAMETER": 1.0}, {"LAW-SBP-C-STANDARD": "x"}, {"LAW-SBP-C-STANDARD": True},
                                {"LAW-SBP-C-STANDARD": float("nan")}])
def test_invalid_overrides_raise(ov):
    with pytest.raises(ValueError):
        bp_effect("C", 154, 97, overrides=ov)


def test_overrides_do_not_mutate_the_cached_registry():
    reg = load_parameters()
    before = {pid: (p.value, p.ci_low, p.ci_high) for pid, p in reg.items()}
    simulate(Baseline(170, 100, 220, 45), ("AC", "ACD", "ACD"), (1, 2, 2),
             overrides={"LAW-SBP-C-STANDARD": 3.0, "STELLAR-TC-atorvastatin_10": -50.0})
    assert load_parameters() is reg
    assert {pid: (p.value, p.ci_low, p.ci_high) for pid, p in reg.items()} == before
    assert _all_outputs() == _all_outputs(overrides=None)
