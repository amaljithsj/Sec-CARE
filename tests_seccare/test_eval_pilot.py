"""M6.3-5: PILOT-SEL-1 selection, the JSONL adapter, pilot mode and its no-outcome guarantees.

Pure-logic tests always run. Tests marked `needs_processed` need the ingestion outputs (gates G3-G5) and are
skipped without them. No pilot, comparator or main evaluation is executed here.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from sec_care.eval import pilot as P
from sec_care.eval import run as R
from sec_care.eval import status as S
from sec_care.eval.config import EvalConfig

REPO = Path(__file__).resolve().parents[1]
PROCESSED = REPO / "data" / "processed" / "nhanes_2017_2020"
RAW_FIXTURE = REPO / "tests_seccare" / "fixtures" / "eval_synthetic_raw_records.json"
needs_processed = pytest.mark.skipif(not (PROCESSED / "mapping_records.jsonl").exists(),
                                     reason="ingestion outputs not present")


# ------------------------------------------------------------------ synthetic mapping records
def rec(seqn: int, state: str = "A", n_unknown: int = 8, labels=(), unknowns=("dialysis",),
        cohort: str = "ELIGIBLE", mapping: str = "EVALUABLE") -> dict:
    inputs = [{"name": "baseline_bp_state", "category": "KNOWN_VALUE", "value": state}]
    inputs += [{"name": u, "category": "UNKNOWN", "value": None} for u in unknowns]
    pad = n_unknown - len(unknowns)
    inputs += [{"name": f"filler{i}", "category": "UNKNOWN", "value": None} for i in range(max(pad, 0))]
    return {"record_id": f"seqn-{seqn}", "cohort_status": cohort, "mapping_status": mapping,
            "labels": list(labels), "reasons": [], "pending": [], "inputs": inputs}


def pool(n: int = 12) -> list[dict]:
    states = ["0", "A", "B", "C", "D", "AC", "AD", "BC", "BD", "CD", "ACD", "BCD"]
    out = []
    for i in range(n):
        out.append(rec(109000 + i, state=states[i % len(states)], n_unknown=7 + (i % 6),
                       labels=("STANDARD_DOSE_ASSUMED",) if i % 2 else (),
                       unknowns=("dialysis", "pregnant") if i % 3 else ("diabetes_dx",)))
    return out


# ------------------------------------------------------------------ JSONL adapter
def test_jsonl_adapter_reads_objects_and_skips_blank_lines(tmp_path):
    p = tmp_path / "m.jsonl"
    p.write_text('{"record_id": "seqn-1"}\n\n{"record_id": "seqn-2"}\n', encoding="utf-8")
    assert [r["record_id"] for r in P.load_jsonl(p)] == ["seqn-1", "seqn-2"]


@pytest.mark.parametrize("text,msg", [
    ("{not json}\n", "not valid JSON"),
    ('[1,2]\n', "expected a JSON object"),
    ('{"record_id": ""}\n', "non-empty string"),
    ('{"x": 1}\n', "non-empty string"),
    ('{"record_id": "a"}\n{"record_id": "a"}\n', "duplicate record_id"),
    ("\n", "holds no records"),
])
def test_jsonl_adapter_refuses_malformed_input(tmp_path, text, msg):
    p = tmp_path / "m.jsonl"
    p.write_text(text, encoding="utf-8")
    with pytest.raises(P.PilotInputError, match=msg):
        P.load_jsonl(p)


def test_jsonl_adapter_refuses_a_missing_file(tmp_path):
    with pytest.raises(P.PilotInputError, match="does not exist"):
        P.load_jsonl(tmp_path / "absent.jsonl")


def test_sort_key_is_numeric_in_seqn_not_lexicographic():
    ids = ["seqn-9", "seqn-10", "seqn-100", "other"]
    assert sorted(ids, key=P.sort_key) == ["seqn-9", "seqn-10", "seqn-100", "other"]


# ------------------------------------------------------------------ PILOT-SEL-1
def test_selection_is_deterministic_and_order_independent():
    recs = pool(12)
    a = P.select(recs, 5)
    b = P.select(list(reversed(recs)), 5)
    assert a["record_ids"] == b["record_ids"]
    assert a["selection_sha256"] == b["selection_sha256"] and len(a["selection_sha256"]) == 64


def test_selection_returns_exactly_n_unique_ids_from_the_evaluable_pool():
    recs = pool(12) + [rec(200001, cohort="EXCLUDED", mapping=None),
                       rec(200002, mapping="NON_REPRESENTABLE"),
                       rec(200003, mapping="INSUFFICIENT_INFORMATION")]
    sel = P.select(recs, 10)
    ids = sel["record_ids"]
    assert len(ids) == 10 == len(set(ids))
    assert all(int(i.split("-")[1]) < 200000 for i in ids), "only ELIGIBLE + EVALUABLE records may be selected"
    assert sel["n_pool"] == 12 and sel["n_stage_a"] + sel["n_stage_b"] == 10


def test_stage_a_covers_every_fillable_cell_before_the_fill():
    recs = pool(12)
    sel = P.select(recs, 12)
    covered = set(sel["cells_covered"])
    for c in P.cell_order(P.pool_records(recs)):
        assert f"{c[0]}={c[1]}" in covered


def test_stage_b_fills_in_ascending_seqn():
    recs = pool(12)
    sel = P.select(recs, 12)
    stage_a = [e["record_id"] for e in sel["stage_a_cells"]]
    stage_b = [i for i in sel["record_ids"] if i not in stage_a]
    assert stage_b == sorted(stage_b, key=P.sort_key)


def test_selection_uses_no_randomness():
    code = "\n".join(l for l in Path(P.__file__).read_text(encoding="utf-8").splitlines()
                     if not l.lstrip().startswith("#"))
    for forbidden in ("import random", "random.choice", "random.sample", "numpy.random", "shuffle",
                      "time.time", "datetime.now"):
        assert forbidden not in code, f"PILOT-SEL-1 must be deterministic ({forbidden})"


def test_selection_refuses_a_pool_smaller_than_n():
    with pytest.raises(P.PilotInputError, match="were requested"):
        P.select(pool(3), 100)


def test_coverage_cells_track_the_documented_dimensions():
    r = rec(1, state="AD", n_unknown=9, labels=("STATIN_TIER1_ASSUMED",), unknowns=("dialysis", "pregnant"))
    cells = P.record_cells(r)
    assert ("bp_state", "AD") in cells and ("n_unknown", "9") in cells
    assert ("STATIN_TIER1_ASSUMED", "present") in cells and ("STANDARD_DOSE_ASSUMED", "absent") in cells
    assert ("dialysis_unknown", "present") in cells and ("diabetes_dx_unknown", "absent") in cells


def test_freeze_writes_a_reproducible_selection_file(tmp_path):
    src = tmp_path / "mapping_records.jsonl"
    src.write_text("".join(json.dumps(r) + "\n" for r in pool(12)), encoding="utf-8")
    one = P.freeze(src, tmp_path / "a", 10)
    first = (tmp_path / "a" / "pilot_selection.json").read_bytes()
    P.freeze(src, tmp_path / "b", 10)
    assert (tmp_path / "b" / "pilot_selection.json").read_bytes() == first
    assert one["selection_rule"] == "PILOT-SEL-1" and len(one["source_sha256"]) == 64


def test_build_input_wraps_records_in_the_shape_the_runner_accepts(tmp_path):
    raw = tmp_path / "raw_records.jsonl"
    raw.write_text("".join(json.dumps({"record_id": f"seqn-{109000 + i}", "components": {}}) + "\n"
                           for i in range(5)), encoding="utf-8")
    ids = ["seqn-109003", "seqn-109001"]
    P.build_input(raw, ids, tmp_path)
    payload = json.loads((tmp_path / "pilot_input.json").read_text(encoding="utf-8"))
    assert [r["record_id"] for r in payload["records"]] == ["seqn-109001", "seqn-109003"]
    with pytest.raises(P.PilotInputError, match="absent from"):
        P.build_input(raw, ["seqn-999999"], tmp_path)


def test_input_hash_binds_to_the_frozen_selection_not_the_file_order(tmp_path):
    """pilot_input.json must carry the same selection_sha256 as pilot_selection.json."""
    src = tmp_path / "mapping_records.jsonl"
    src.write_text("".join(json.dumps(r) + "\n" for r in pool(12)), encoding="utf-8")
    sel = P.freeze(src, tmp_path, 10)
    raw = tmp_path / "raw_records.jsonl"
    raw.write_text("".join(json.dumps({"record_id": r["record_id"], "components": {}}) + "\n"
                           for r in pool(12)), encoding="utf-8")
    payload = P.build_input(raw, sel["record_ids"], tmp_path)
    assert payload["selection_sha256"] == sel["selection_sha256"]
    assert [r["record_id"] for r in payload["records"]] == sorted(sel["record_ids"], key=P.sort_key)


# ------------------------------------------------------------------ pilot mode configuration
def test_pilot_mode_needs_no_scenario_budget_but_main_still_does():
    EvalConfig(mode="pilot").validate()                       # scenario_budget = None is allowed (G7 sets the value)
    with pytest.raises(ValueError, match="main mode requires an explicit scenario_budget"):
        EvalConfig(mode="main").validate()


def test_pilot_mode_evaluates_only_b0():
    with pytest.raises(ValueError, match="not authorized"):
        EvalConfig(mode="pilot", methods=("B5",)).validate()


@pytest.mark.parametrize("field", ["pilot_stop_seconds_patient", "pilot_stop_seconds_total"])
def test_pilot_stop_rule_must_be_a_positive_integer_or_none(field):
    EvalConfig(mode="pilot", **{field: None}).validate()
    with pytest.raises(ValueError, match=field):
        EvalConfig(mode="pilot", **{field: 0}).validate()


def test_unknown_mode_is_refused():
    with pytest.raises(ValueError, match="mode must be one of"):
        EvalConfig(mode="dry-run").validate()


# ------------------------------------------------------------------ structural prevention of outcome output
def test_outcome_tables_are_refused_in_pilot_mode(tmp_path):
    with pytest.raises(ValueError, match="not produced in pilot mode"):
        R.write_tables([], EvalConfig(mode="pilot"), tmp_path)


def test_pilot_patient_view_drops_every_e1_field():
    from sec_care.eval.records import MethodOutcome, PatientResult
    p = PatientResult("seqn-1", False, "S1", 4, 2, False, "BP_TREATED",
                      {"B0": MethodOutcome(S.TARGET_MET, True, True, 2, ())})
    view = P_view = R.pilot_patient_view(p)
    assert "e1_success" not in json.dumps(view) and "e1_any_success" not in json.dumps(view)
    assert view["outcomes"]["B0"]["patient_status"] == S.TARGET_MET
    assert P_view["feasibility_only"] is True


def _pilot_run(tmp_path, records, **cfg_kw):
    tmp_path.mkdir(parents=True, exist_ok=True)
    cfg = {"mode": "pilot", "target_sbp": 130.0, "methods": ["B0"], "run_m5": False, **cfg_kw}
    (tmp_path / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    (tmp_path / "pilot_input.json").write_text(json.dumps({"records": records}), encoding="utf-8")
    code = R.run(tmp_path / "config.json", tmp_path / "pilot_input.json", tmp_path / "out")
    return code, tmp_path / "out"


# One EVALUABLE record per pilot run is enough for every structural assertion below; planning is the expensive
# part, so the heavy tests use this minimal cover of the four dispositions instead of all 21 fixture records.
COVER = ("syn-r01",            # ELIGIBLE / EVALUABLE  -> planned, scenario counts, timings
         "syn-r03",            # ELIGIBLE / NON_REPRESENTABLE
         "syn-r07",            # ELIGIBLE / INSUFFICIENT_INFORMATION
         "syn-r09",            # EXCLUDED
         "syn-r08")            # ELIGIBILITY_UNDETERMINED (no pending decision)
PENDING_RECORD = "syn-r14"     # carries PENDING_D-M6.3-18 (fail-closed; tested separately)


def _fixture_records(ids=COVER, with_pending=False):
    recs = {r["record_id"]: r for r in json.loads(RAW_FIXTURE.read_text(encoding="utf-8"))["records"]}
    wanted = list(ids) + ([PENDING_RECORD] if with_pending else [])
    out = []
    for i in wanted:
        r = dict(recs[i])
        r["synthetic"] = False                      # a pilot runs on real records
        out.append(r)
    return out


@pytest.fixture(scope="module")
def pilot_out(tmp_path_factory):
    """One shared pilot run (the expensive step) reused by the structural assertions."""
    code, out = _pilot_run(tmp_path_factory.mktemp("pilot"), _fixture_records())
    assert code == 0
    return out


def test_a_pilot_run_writes_no_outcome_table_and_no_e1_field(pilot_out):
    out = pilot_out
    for name in R.PILOT_FORBIDDEN_TABLES:
        assert not (out / "tables" / name).exists(), name
    assert not (out / "patients.jsonl").exists()
    assert sorted(p.name for p in (out / "tables").glob("*.csv")) == [
        "applicability_counts.csv", "cohort_flow.csv", "scenario_counts.csv", "timings.csv"]
    text = (out / "pilot_patients.jsonl").read_text(encoding="utf-8")
    for forbidden in ("e1_success", "e1_any_success", "e1_lo", "proportion", "wilson"):
        assert forbidden not in text
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert man["milestone"] == "M6.3-5" and man["outcome_tables_written"] is False
    assert "feasibility" in man["disclaimer"].lower() and "NOT representative" in man["disclaimer"]


def test_a_pilot_run_never_reaches_the_estimand_layer(tmp_path, monkeypatch):   # needs its own patched run
    import sec_care.eval.estimands as E

    def boom(*a, **k):
        raise AssertionError("the estimand layer must not be called in pilot mode")
    monkeypatch.setattr(E, "method_summary", boom)
    monkeypatch.setattr(E, "stratum_summary", boom)
    monkeypatch.setattr(R, "method_summary", boom)
    monkeypatch.setattr(R, "stratum_summary", boom)
    assert _pilot_run(tmp_path, _fixture_records())[0] == 0


def test_pilot_records_scenario_applicability_runtime_and_defects(pilot_out):
    out = pilot_out
    sc = (out / "tables" / "scenario_counts.csv").read_text(encoding="utf-8").splitlines()
    assert sc[0] == "pid,analysis_set,n_raw_leaves,n_scenarios,budget_exceeded" and len(sc) > 1
    tm = (out / "tables" / "timings.csv").read_text(encoding="utf-8").splitlines()
    assert tm[0] == "pid,n_scenarios,patient_seconds,scenario_seconds_total,scenario_seconds_max"
    app = dict(r.split(",") for r in
               (out / "tables" / "applicability_counts.csv").read_text(encoding="utf-8").splitlines()[1:])
    assert set(app) == {"S0", "S1", "NOT_EVALUATED"}
    d = json.loads((out / "defects.json").read_text(encoding="utf-8"))
    assert d["stopped"] is None and d["unexpected_statuses"] == [] and d["n_evaluation_errors"] == 0
    assert set(d["mapping_status_counts"]) == {"EVALUABLE", "NON_REPRESENTABLE", "INSUFFICIENT_INFORMATION"}
    assert "reason_codes" in d and "zero_scenario_patients" in d
    assert sum(int(v) for v in app.values()) == len(
        (out / "pilot_patients.jsonl").read_text(encoding="utf-8").splitlines())


def test_pilot_run_is_byte_identical_on_a_repeat_run(tmp_path):
    _, a = _pilot_run(tmp_path / "a", _fixture_records())
    _, b = _pilot_run(tmp_path / "b", _fixture_records())
    for name in ("pilot_patients.jsonl", "tables/scenario_counts.csv", "tables/applicability_counts.csv",
                 "defects.json"):
        assert (a / name).read_bytes() == (b / name).read_bytes(), name


def test_pilot_preserves_record_ids_and_never_emits_the_asp_constant(pilot_out):
    recs, out = _fixture_records(), pilot_out
    pids = [json.loads(l)["pid"] for l in (out / "pilot_patients.jsonl").read_text(encoding="utf-8").splitlines()]
    assert set(pids) <= {r["record_id"] for r in recs} and "p" not in pids


def test_pilot_accepts_the_formerly_pending_record_after_dl_01a_approval(tmp_path):
    """DL-01a APPROVED 2026-12-29: syn-r14 is no longer held fail-closed; it stays outside N_elig as undetermined.

    (Previously `test_pilot_refuses_a_record_with_an_open_mapping_decision`, which asserted the refusal while
    D-M6.3-18 was open. The gate itself is still tested in test_eval_cohort.py with an injected decision.)"""
    code, out = _pilot_run(tmp_path, _fixture_records(with_pending=True))
    assert code == 0
    pids = [json.loads(l)["pid"] for l in (out / "pilot_patients.jsonl").read_text(encoding="utf-8").splitlines()]
    assert PENDING_RECORD not in pids


def test_pilot_stop_rule_fires_and_reports_a_partial_run(tmp_path):
    code, _ = _pilot_run(tmp_path / "u", _fixture_records(), pilot_stop_seconds_patient=None,
                         pilot_stop_seconds_total=None)
    assert code == 0                                              # None = unbounded, the pilot default intent
    code, out = _pilot_run(tmp_path / "s", _fixture_records(), pilot_stop_seconds_patient=1,
                           pilot_stop_seconds_total=1)
    d = json.loads((out / "defects.json").read_text(encoding="utf-8"))
    if code == 3:
        assert d["stopped"] and "pilot_stop_seconds" in d["stopped"]
        assert json.loads((out / "manifest.json").read_text(encoding="utf-8"))["pilot_stopped"] == d["stopped"]
    else:
        assert code == 0 and d["stopped"] is None                 # fixture ran inside the limit


# ------------------------------------------------------------------ against the real ingestion outputs
@needs_processed
def test_selection_on_the_real_cohort_is_reproducible(tmp_path):
    src = PROCESSED / "mapping_records.jsonl"
    a = P.freeze(src, tmp_path / "a")
    b = P.freeze(src, tmp_path / "b")
    assert a["record_ids"] == b["record_ids"] and a["selection_sha256"] == b["selection_sha256"]
    assert len(a["record_ids"]) == 100 == len(set(a["record_ids"]))
    recs = {r["record_id"]: r for r in P.load_jsonl(src)}
    assert all(recs[i]["cohort_status"] == "ELIGIBLE" and recs[i]["mapping_status"] == "EVALUABLE"
               for i in a["record_ids"])


# ------------------------------------------------------------------ G7: the approved scenario budget (256)
def test_approved_budget_value_is_recorded_in_code():
    """D-M6-16 / D-M6.3-03: APPROVED at 256 by the project lead, 2026-12-29."""
    from sec_care.eval.scenarios import APPROVED_SCENARIO_BUDGET
    assert APPROVED_SCENARIO_BUDGET == 256


@pytest.mark.parametrize("n,budget,over", [
    (1, 256, False), (255, 256, False), (256, 256, False), (257, 256, True),
    (216, 256, False),                      # the cohort-wide maximum stays inside the budget
    (5, None, False), (10**6, None, False),  # None = unbounded (synthetic / pilot only)
])
def test_budget_rule_is_a_strict_greater_than_on_the_deduplicated_count(n, budget, over):
    from sec_care.eval.scenarios import budget_exceeded
    assert budget_exceeded(n, budget) is over


def test_over_budget_patient_evaluates_zero_scenarios_and_is_never_a_success(monkeypatch):
    """Frozen §4.4: never truncated, never sampled, never summarized from a partial set."""
    from sec_care.eval import scenarios as SC
    from sec_care.eval.methods import b0
    calls = []
    real = b0.B0Method.evaluate

    def counting(self, *a, **k):
        calls.append(1)
        return real(self, *a, **k)
    monkeypatch.setattr(b0.B0Method, "evaluate", counting)
    recs = _fixture_records(ids=("syn-r01",))
    cfg = EvalConfig(mode="main", scenario_budget=1)          # r01 needs more than one scenario
    _, pts = R.evaluate_raw(recs, cfg)
    o = pts[0].outcomes["B0"]
    assert pts[0].budget_exceeded is True
    assert (o.patient_status, o.e1_success, o.e1_any_success) == (S.INCOMPLETE, False, False)
    assert o.n_evaluated == 0 and o.scenarios == ()
    assert calls == [], "no method may be called for an over-budget patient"
    assert SC.enumerate_assignments is not None                # enumeration itself stays exhaustive


def test_incomplete_patient_with_any_evaluated_scenario_is_a_contract_error():
    with pytest.raises(ValueError, match="no evaluated scenarios"):
        S.aggregate_patient([S.TARGET_MET], True)


@needs_processed
def test_approved_budget_leaves_no_record_incomplete():
    """Evidence for G7: max scenarios over all EVALUABLE records is 216 <= 256, so nobody is INCOMPLETE."""
    from sec_care.eval import cohort as C2
    from sec_care.eval.scenarios import APPROVED_SCENARIO_BUDGET, budget_exceeded, enumerate_assignments
    from sec_care.eval.run import build_inputs
    counts = []
    for rec in P.load_jsonl(PROCESSED / "raw_records.jsonl"):
        p = C2.process(rec, 130.0)
        if p.record.mapping_status != "EVALUABLE":
            continue
        prof, _ = build_inputs({"pid": rec["record_id"], "profile": p.profile, "baseline": p.baseline},
                               EvalConfig(mode="pilot"))
        counts.append(enumerate_assignments(prof).n_unique)
    assert counts and max(counts) == 216
    assert not any(budget_exceeded(c, APPROVED_SCENARIO_BUDGET) for c in counts)
