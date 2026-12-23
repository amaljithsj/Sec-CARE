"""M6.3-1 acceptance review: end-to-end SCENARIO_DEPENDENT, the four non-success status cases, and record-id
integrity under the M3 patient-constant workaround. Synthetic records only (software conformance, not clinical
validation)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from sec_care.eval import run as R
from sec_care.eval import status as S
from sec_care.eval.config import EvalConfig
from sec_care.eval.estimands import method_summary
from sec_care.eval.methods import b0 as B0mod
from sec_care.eval.records import ScenarioResult
from sec_care.planner.planner import Plan

FIX = Path(__file__).parent / "fixtures"
CFG = EvalConfig(scenario_budget=10)


def recs():
    return {r["pid"]: r for r in R.load_patients(FIX / "eval_synthetic_patients.json", CFG)}


def write_subset(tmp: Path, pids) -> tuple[Path, Path]:
    data = json.loads((FIX / "eval_synthetic_patients.json").read_text(encoding="utf-8"))
    data["patients"] = [p for p in data["patients"] if p["pid"] in pids]
    pat, cfg = tmp / "patients.json", tmp / "config.json"
    pat.write_text(json.dumps(data), encoding="utf-8")
    cfg.write_text((FIX / "eval_synthetic_config.json").read_text(encoding="utf-8"), encoding="utf-8")
    return cfg, pat


# ------------------------------------------------------------------ 1. end-to-end SCENARIO_DEPENDENT (real B0)
def test_end_to_end_scenario_dependent():
    pr = R.evaluate_patient(recs()["syn14"], CFG)
    o = pr.outcomes["B0"]
    by = {dict(s.assignment)["branch:pregnant"]: s.m6_status for s in o.scenarios}
    assert pr.analysis_set == "S1" and pr.n_scenarios == o.n_evaluated == 2
    assert by == {"no": S.TARGET_MET, "yes": S.TARGET_NOT_MET}          # differs by scenario (real M1-M5 run)
    assert all(s.recheck_status == "VERIFIED" and s.m5 is not None for s in o.scenarios)
    assert (o.patient_status, o.e1_success, o.e1_any_success) == (S.SCENARIO_DEPENDENT, False, True)


def test_scenario_dependent_through_cli_tables(tmp_path):
    cfg, pat = write_subset(tmp_path, {"syn14", "syn10"})
    assert R.run(cfg, pat, tmp_path / "o") == 0
    rows = (tmp_path / "o" / "tables" / "status_distribution.csv").read_text().splitlines()
    assert "B0,SCENARIO_DEPENDENT,1,0.500000" in rows and "B0,SCENARIO_EVALUATION_INCOMPLETE,1,0.500000" in rows
    e1 = (tmp_path / "o" / "tables" / "e1.csv").read_text().splitlines()[1].split(",")
    assert e1[2] == "0" and e1[6] == "1"          # E1 k = 0 (dependent is not E1); E1-any k = 1 (syn14 only)


# ------------------------------------------------------------------ 2-3. four distinct non-success cases
class AlwaysMet:
    """Spy that would report success for every scenario if it were ever called."""
    name = "B0"

    def __init__(self):
        self.calls = 0

    def evaluate(self, profile, baseline, cfg, assignment):
        self.calls += 1
        return ScenarioResult("B0", assignment, S.TARGET_MET)


def test_incomplete_never_succeeds_even_if_every_scenario_would_be_met(monkeypatch):
    spy = AlwaysMet()
    monkeypatch.setattr(R, "get_method", lambda name: spy)
    o = R.evaluate_patient(recs()["syn10"], CFG).outcomes["B0"]
    assert spy.calls == 0 and o.n_evaluated == 0
    assert (o.patient_status, o.e1_success, o.e1_any_success) == (S.INCOMPLETE, False, False)
    o2 = R.evaluate_patient(recs()["syn10"], EvalConfig(scenario_budget=48)).outcomes["B0"]
    assert spy.calls == 48 and o2.e1_success and o2.e1_any_success        # same patient, within budget


def test_evaluation_error_is_distinct_and_fails_the_run(monkeypatch, tmp_path):
    fake = type("Rep", (), {"status": "VERIFICATION_FAILED", "violated_rules": (), "review_flags": ()})()
    monkeypatch.setattr(B0mod, "verify", lambda *a, **k: fake)
    o = R.evaluate_patient(recs()["syn01"], CFG).outcomes["B0"]
    assert (o.patient_status, o.e1_success, o.e1_any_success) == (S.EVALUATION_ERROR, False, False)
    assert o.n_evaluated == 1 and "disagreement" in o.scenarios[0].error
    cfg, pat = write_subset(tmp_path, {"syn01"})
    assert R.run(cfg, pat, tmp_path / "o") == 2                          # harness defect -> exit code 2
    assert json.loads((tmp_path / "o" / "manifest.json").read_text())["n_evaluation_errors"] == 1


def test_no_admissible_trajectory_is_an_evaluated_outcome_not_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(B0mod, "plan", lambda *a, **k: Plan(status="NO_ADMISSIBLE_TRAJECTORY"))
    o = R.evaluate_patient(recs()["syn01"], CFG).outcomes["B0"]
    assert (o.patient_status, o.e1_success, o.e1_any_success) == (S.NO_ADMISSIBLE, False, False)
    assert o.n_evaluated == 1 and o.scenarios[0].error is None and o.scenarios[0].recheck_status is None
    cfg, pat = write_subset(tmp_path, {"syn01"})
    assert R.run(cfg, pat, tmp_path / "o") == 0


def test_ordinary_planning_failure_real_target_not_met():
    o = R.evaluate_patient(recs()["syn13"], CFG).outcomes["B0"]       # planner completed, verified, goal not met
    s = o.scenarios[0]
    assert s.planner_status == "PLANNED_GOAL_NOT_MET" and s.recheck_status == "VERIFIED" and s.error is None
    assert (o.patient_status, o.e1_success, o.e1_any_success) == (S.TARGET_NOT_MET, False, False)


@pytest.mark.parametrize("planner_status,expected", [("VERIFICATION_FAILED", S.VERIFICATION_FAILED),
                                                     ("MODEL_SPECIFICATION_CONFLICT", S.CONFLICT),
                                                     ("INSUFFICIENT_INFORMATION", S.INSUFFICIENT)])
def test_other_planning_failures_pass_through(monkeypatch, planner_status, expected):
    monkeypatch.setattr(B0mod, "plan", lambda *a, **k: Plan(status=planner_status))
    o = R.evaluate_patient(recs()["syn01"], CFG).outcomes["B0"]
    assert (o.patient_status, o.e1_success, o.e1_any_success) == (expected, False, False)
    assert o.scenarios[0].error is None


def test_four_cases_are_counted_separately():
    def outcome(status):
        return S.aggregate_patient([] if status == S.INCOMPLETE else [status], status == S.INCOMPLETE)
    from sec_care.eval.records import MethodOutcome, PatientResult
    pts = [PatientResult(f"x{i}", True, "S1", 1, 1, st == S.INCOMPLETE, "BP_UNTREATED",
                         {"B0": MethodOutcome(*outcome(st), 0 if st == S.INCOMPLETE else 1)})
           for i, st in enumerate([S.INCOMPLETE, S.EVALUATION_ERROR, S.NO_ADMISSIBLE, S.TARGET_NOT_MET])]
    s = method_summary(pts, "B0")
    assert s["e1_k"] == 0 and s["e1_any_k"] == 0
    assert [s["status_counts"][x] for x in (S.INCOMPLETE, S.EVALUATION_ERROR, S.NO_ADMISSIBLE, S.TARGET_NOT_MET)] \
        == [1, 1, 1, 1]


# ------------------------------------------------------------------ 4. record-id integrity (M3 constant "p")
def test_record_ids_preserved_in_every_output(tmp_path):
    pids = {"syn01", "syn04", "syn10", "syn14"}
    cfg, pat = write_subset(tmp_path, pids)
    R.run(cfg, pat, tmp_path / "o")
    out = tmp_path / "o"
    lines = [json.loads(x) for x in (out / "patients.jsonl").read_text().splitlines()]
    assert [x["pid"] for x in lines] == sorted(pids) and "p" not in {x["pid"] for x in lines}
    sc = [r.split(",")[0] for r in (out / "tables" / "scenario_counts.csv").read_text().splitlines()[1:]]
    assert sc == sorted(pids)
    for x in lines:                                    # scenario results carry no patient id of their own
        for sr in x["outcomes"]["B0"]["scenarios"]:
            assert "pid" not in sr


def test_patients_are_evaluated_independently_of_batch_order():
    r = recs()
    order_a = {p: R.evaluate_patient(r[p], CFG).to_dict() for p in ("syn01", "syn04", "syn14")}
    order_b = {p: R.evaluate_patient(r[p], CFG).to_dict() for p in ("syn14", "syn04", "syn01")}
    assert order_a == order_b                          # no state carried between patients sharing M1 pid "p"
    assert len({json.dumps(v, sort_keys=True) for v in order_a.values()}) == 3


def test_m1_receives_constant_while_record_keeps_its_id(monkeypatch):
    seen = []
    real = B0mod.B0Method.evaluate

    def spy(self, profile, baseline, cfg, assignment):
        seen.append(profile.pid)
        return real(self, profile, baseline, cfg, assignment)
    monkeypatch.setattr(B0mod.B0Method, "evaluate", spy)
    pr = R.evaluate_patient(recs()["syn04"], EvalConfig(run_m5=False))
    assert pr.pid == "syn04" and seen == ["p", "p"]


def test_duplicate_record_ids_rejected(tmp_path):
    data = json.loads((FIX / "eval_synthetic_patients.json").read_text(encoding="utf-8"))
    data["patients"] = [data["patients"][0], dict(data["patients"][0])]
    pat = tmp_path / "dup.json"
    pat.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        R.load_patients(pat, CFG)
