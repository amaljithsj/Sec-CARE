"""M6.3-1: B0 adapter (native planner semantics, independent M4 re-check, verbatim M5) on synthetic fixtures."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from sec_care.eval import status as S
from sec_care.eval.config import EvalConfig
from sec_care.eval.methods import b0 as B0mod
from sec_care.eval.methods.b0 import B0Method, cost_metrics, m5_record
from sec_care.eval.run import build_inputs, load_patients
from sec_care.knowledge.guidelines import UNKNOWN
from sec_care.planner.planner import Plan, PlannerConfig, plan
from sec_care.scm.model import Baseline
from sec_care.uncertainty.robustness import UncertaintyConfig, analyse, trajectory_from_plan

FIX = Path(__file__).parent / "fixtures" / "eval_synthetic_patients.json"
CFG = EvalConfig(scenario_budget=10)


def inputs(pid):
    rec = next(r for r in load_patients(FIX, CFG) if r["pid"] == pid)
    return build_inputs(rec, CFG)


@pytest.mark.parametrize("pid", ["syn01", "syn09", "syn13"])
def test_status_and_path_equal_direct_planner(pid):
    prof, base = inputs(pid)
    r = B0Method().evaluate(prof, base, CFG, ())
    p = plan(prof, base, PlannerConfig(target_sbp=130.0))
    assert r.planner_status == p.status and r.planner_verified == p.verified
    if p.status in ("PLANNED", "PLANNED_GOAL_NOT_MET"):
        assert r.bp_path == p.bp_path and r.recheck_status == "VERIFIED"
        assert r.m6_status == (S.TARGET_MET if p.status == "PLANNED" else S.TARGET_NOT_MET)
        # native semantics: the planner's status agrees with its own SBP3 point prediction (not recomputed by B0)
        assert (r.stages[2]["sbp"][0] <= 130.0) == (p.status == "PLANNED")
    else:
        assert r.m6_status == S.planner_to_m6(p.status, p.verified, None) and r.m5 is None


def test_record_pid_is_separate_from_m3_constant():
    prof, _ = inputs("syn01")
    assert prof.pid == "p"


def test_non_p_pid_is_refused_not_misplanned():
    prof, base = inputs("syn01")
    r = B0Method().evaluate(replace(prof, pid="syn01"), base, CFG, ())
    assert r.m6_status == S.EVALUATION_ERROR and "pid" in r.error


def test_cost_metrics_pinned_to_planner_candidates():
    prof, base = inputs("syn01")
    p = plan(prof, base, PlannerConfig(target_sbp=130.0))
    assert p.alternatives
    for c in p.alternatives:
        assert cost_metrics(c.bp_path, c.remediation) == (c.burden_k3, c.cumulative_burden, c.changes)


def test_planner_verifier_disagreement_is_an_error(monkeypatch):
    prof, base = inputs("syn01")
    fake = SimpleNamespace(status="VERIFICATION_FAILED", violated_rules=("X",), review_flags=())
    monkeypatch.setattr(B0mod, "verify", lambda *a, **k: fake)
    monkeypatch.setattr(B0mod, "analyse", lambda *a, **k: pytest.fail("M5 must not run on a disputed plan"))
    r = B0Method().evaluate(prof, base, CFG, ())
    assert r.m6_status == S.EVALUATION_ERROR and "disagreement" in r.error and r.m5 is None


def test_planner_exception_is_recorded_as_error(monkeypatch):
    prof, base = inputs("syn01")

    def boom(*a, **k):
        raise RuntimeError("isomorphism violated")
    monkeypatch.setattr(B0mod, "plan", boom)
    r = B0Method().evaluate(prof, base, CFG, ())
    assert r.m6_status == S.EVALUATION_ERROR and "isomorphism" in r.error


def test_no_plan_skips_recheck_and_m5(monkeypatch):
    prof, base = inputs("syn01")
    monkeypatch.setattr(B0mod, "plan", lambda *a, **k: Plan(status="NO_ADMISSIBLE_TRAJECTORY"))
    monkeypatch.setattr(B0mod, "analyse", lambda *a, **k: pytest.fail("M5 called without a verified plan"))
    monkeypatch.setattr(B0mod, "verify", lambda *a, **k: pytest.fail("re-check called without a plan"))
    r = B0Method().evaluate(prof, base, CFG, ())
    assert (r.m6_status, r.m5, r.recheck_status) == (S.NO_ADMISSIBLE, None, None)


def test_missing_baseline_is_insufficient_information():
    prof, _ = inputs("syn01")
    r = B0Method().evaluate(prof, Baseline(150, 95, UNKNOWN, 50), CFG, ())
    assert r.m6_status == S.INSUFFICIENT and "baseline:tc0" in r.missing


def test_m5_preserved_verbatim():
    prof, base = inputs("syn01")
    r = B0Method().evaluate(prof, base, CFG, ())
    assert r.m6_status in (S.TARGET_MET, S.TARGET_NOT_MET)
    p = plan(prof, base, PlannerConfig(target_sbp=130.0))
    rep = analyse(prof, base, trajectory_from_plan(p), UncertaintyConfig(target_sbp=130.0, c_values=(1.0, 2.0)))
    assert r.m5 == m5_record(rep)
    assert r.m5.bp_class_overall == rep.bp_class() and r.m5.nominal_class == rep.nominal_class
    assert [d["bp_class"] for d in r.m5.population] == [x.bp_class for x in rep.population]
    assert [d["bp_goal_class"] for d in r.m5.population] == [x.bp_goal_class for x in rep.population]


def test_config_passed_to_planner(monkeypatch):
    prof, base = inputs("syn01")
    seen = {}
    real = B0mod.plan

    def spy(profile, baseline, config):
        seen["cfg"] = config
        return real(profile, baseline, config)
    monkeypatch.setattr(B0mod, "plan", spy)
    B0Method().evaluate(replace(prof, target_sbp=140.0), base, EvalConfig(target_sbp=140.0, run_m5=False), ())
    assert seen["cfg"].target_sbp == 140.0 and seen["cfg"].lipid_mode == "maintain"
