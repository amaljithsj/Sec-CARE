"""M6.3-2: frozen §4.3 cohort rules, cohort flow, record identity and raw-mode integration (synthetic only)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from sec_care.eval import cohort as C
from sec_care.eval import run as R
from sec_care.eval import status as S
from sec_care.eval.config import EvalConfig

from test_eval_mapping import drug, raw

FIX = Path(__file__).parent / "fixtures"
RAW = FIX / "eval_synthetic_raw_records.json"


def cohort(**kw):
    r = C.process(raw(**kw), 130.0).record
    return r.cohort_status, r.cohort_reason


@pytest.mark.parametrize("age,expected", [(39, "AGE_OUT_OF_RANGE"), (40, None), (79, None), (80, "AGE_OUT_OF_RANGE"),
                                          (None, "AGE_MISSING")])
def test_age_boundaries(age, expected):
    assert cohort(age=age)[1] == expected


def test_examination_status():
    assert cohort(stat=1) == (C.EXCLUDED, "NOT_EXAMINED")
    assert cohort(stat=None) == (C.EXCLUDED, "NOT_EXAMINED")


def test_bp_relevance_boundary_and_medication_route():
    assert cohort(sbp=(130, 130, 130)) == (C.ELIGIBLE, None)
    assert cohort(sbp=(130, 129, 130)) == (C.EXCLUDED, "NOT_BP_RELEVANT")              # mean 129.667
    assert cohort(sbp=(120, 120, 120), meds=[drug("l", ("lisinopril", "ACE_INHIBITOR"))]) == (C.ELIGIBLE, None)
    assert cohort(sbp=(120, 120, 120), meds=[drug("s", ("sertraline", "OTHER"))]) == (C.EXCLUDED, "NOT_BP_RELEVANT")


@pytest.mark.parametrize("cat", ["BETA_BLOCKER", "LOOP_DIURETIC", "POTASSIUM_SPARING_DIURETIC",
                                 "BP_EFFECT_NOT_ESTABLISHED"])
def test_unestablished_indication_never_confers_eligibility(cat):
    """D-M6.3-18: a mechanism category does not establish an antihypertensive indication."""
    assert cohort(sbp=(120, 120, 120), meds=[drug("x", ("agent", cat))]) == \
        (C.UNDETERMINED, C.BP_INDICATION_UNDETERMINED)
    assert cohort(sbp=(145, 145, 145), meds=[drug("x", ("agent", cat))]) == (C.ELIGIBLE, None)   # SBP route
    assert cohort(sbp=(120, 120, 120), bpq=1, meds=[drug("x", ("agent", cat))]) == (C.ELIGIBLE, None)


def test_unestablished_indication_still_blocks_representability():
    p = C.process(raw(sbp=(145, 145, 145), meds=[drug("tamsulosin", ("tamsulosin", "BP_EFFECT_NOT_ESTABLISHED"))]),
                  130.0)
    from sec_care.eval import mapping as M
    assert p.record.mapping_status == "NON_REPRESENTABLE"
    assert p.record.reasons == (M.NR_BP_INDICATION_NOT_ESTABLISHED,) and p.profile is None
    assert M.L_BP_EFFECT_UNESTABLISHED in p.record.labels


def test_established_classes_are_exactly_the_four_m1_classes():
    from sec_care.eval import mapping as M
    assert M.BP_ELIGIBILITY_CLASSES == frozenset({"ACE_INHIBITOR", "ARB", "CCB", "THIAZIDE"})


def test_undetermined_bp_relevance_is_counted_not_guessed():
    assert cohort(sbp=(120, 120, 120), use=9) == (C.UNDETERMINED, "BP_RELEVANCE_UNDETERMINED")
    assert cohort(sbp=(None, None, None), dbp=(None, None, None)) == (C.UNDETERMINED, "BP_RELEVANCE_UNDETERMINED")
    assert cohort(sbp=(145, 145, 145), use=9) == (C.ELIGIBLE, None)                    # SBP alone suffices


def test_core_input_exclusions_are_the_only_exclusions():
    assert cohort(dbp=(None, None, None)) == (C.EXCLUDED, "NO_VALID_BP")
    assert cohort(sbp=(None, None, None), dbp=(None, None, None), meds=[drug("l", ("lisinopril", "ACE_INHIBITOR"))]) == \
        (C.EXCLUDED, "NO_VALID_BP")
    assert cohort(tc=None) == (C.EXCLUDED, "MISSING_TC")
    assert cohort(hdl=None) == (C.EXCLUDED, "MISSING_HDL")
    # missing safety inputs never exclude
    assert cohort(k=None, alt=None, scr=None, a1c=None, diq=None, k22=None, k25=None) == (C.ELIGIBLE, None)


def test_flow_table_reconciles_on_fixture():
    recs = [C.process(r, 130.0).record for r in json.loads(RAW.read_text())["records"]]
    rows = dict(x.split(",") for x in C.flow_table(recs)[1:])
    assert int(rows["source"]) == 21 and int(rows["N_elig"]) == 13
    assert (rows["eligible_EVALUABLE"], rows["eligible_NON_REPRESENTABLE"],
            rows["eligible_INSUFFICIENT_INFORMATION"]) == ("5", "5", "3")
    assert int(rows[C.BP_INDICATION_UNDETERMINED]) == 1
    assert sum(int(rows[s]) for s in C.FLOW_STEPS) + int(rows["N_elig"]) == int(rows["source"])
    assert sum(int(rows[f"eligible_{m}"]) for m in ("EVALUABLE", "NON_REPRESENTABLE", "INSUFFICIENT_INFORMATION")) \
        == int(rows["N_elig"])


# ------------------------------------------------------------------ identity and run integration
def _subset(tmp: Path, ids) -> tuple[Path, Path]:
    data = json.loads(RAW.read_text(encoding="utf-8"))
    data["records"] = [r for r in data["records"] if r["record_id"] in ids]
    pat, cfg = tmp / "raw.json", tmp / "cfg.json"
    pat.write_text(json.dumps(data), encoding="utf-8")
    cfg.write_text((FIX / "eval_synthetic_config.json").read_text(encoding="utf-8"), encoding="utf-8")
    return cfg, pat


def test_duplicate_and_unlabelled_records_refused(tmp_path):
    data = json.loads(RAW.read_text())
    data["records"] = [data["records"][0], dict(data["records"][0])]
    (tmp_path / "d.json").write_text(json.dumps(data))
    with pytest.raises(ValueError):
        R.load_raw_records(tmp_path / "d.json", EvalConfig())
    data["records"] = [dict(data["records"][0], synthetic=False)]
    (tmp_path / "u.json").write_text(json.dumps(data))
    with pytest.raises(ValueError):
        R.load_raw_records(tmp_path / "u.json", EvalConfig())


def test_pending_decision_refused_outside_synthetic_mode(monkeypatch):
    """The fail-closed mechanism stays in force for any FUTURE open decision.

    D-M6.3-18 itself was resolved by the project lead's approval of DL-01a (2026-12-29), so nothing is pending on
    the fixture any more; the gate is exercised with an injected decision instead."""
    import dataclasses
    recs = [r for r in json.loads(RAW.read_text())["records"] if r["record_id"] == "syn-r14"]
    real = C.process

    def with_pending(raw, target):
        p = real(raw, target)
        return dataclasses.replace(p, record=dataclasses.replace(p.record, pending=("D-TEST",)))
    monkeypatch.setattr(C, "process", with_pending)
    with pytest.raises(ValueError, match="D-TEST"):
        R.evaluate_raw(recs, EvalConfig(mode="main", scenario_budget=10))


def test_no_decision_is_pending_after_dl_01a_approval():
    """DL-01a APPROVED 2026-12-29: BP_RELEVANCE_UNDETERMINED_INDICATION is reported, not held fail-closed."""
    recs = json.loads(RAW.read_text())["records"]
    assert {d for r in recs for d in C.process(r, 130.0).record.pending} == set()
    r14 = next(r for r in recs if r["record_id"] == "syn-r14")
    p = C.process(r14, 130.0)
    assert (p.record.cohort_status, p.record.cohort_reason, p.record.pending) ==         (C.UNDETERMINED, C.BP_INDICATION_UNDETERMINED, ())        # still outside N_elig, still reported
    _, pts = R.evaluate_raw([r14], EvalConfig(mode="main", scenario_budget=256))
    assert pts == []                                              # not eligible -> no patient, and no refusal


def test_non_representable_records_stay_in_n_elig():
    """An eligible record is never dropped, whatever its mapping status."""
    recs = [C.process(r, 130.0).record for r in json.loads(RAW.read_text())["records"]]
    elig = [m for m in recs if m.cohort_status == C.ELIGIBLE]
    assert all(m.mapping_status in ("EVALUABLE", "NON_REPRESENTABLE", "INSUFFICIENT_INFORMATION") for m in elig)
    assert len(elig) == 13


def test_bpq050a_route_to_eligibility():
    assert cohort(sbp=(120, 120, 120), use=9, bpq=1) == (C.ELIGIBLE, None)          # BPQ shows a BP drug
    assert cohort(sbp=(120, 120, 120), use=9, bpq=2) == (C.UNDETERMINED, "BP_RELEVANCE_UNDETERMINED")
    assert cohort(sbp=(120, 120, 120), bpq=2) == (C.EXCLUDED, "NOT_BP_RELEVANT")     # list known, no BP drug


def test_raw_mode_end_to_end(tmp_path):
    ids = {"syn-r01", "syn-r03", "syn-r07", "syn-r09"}
    cfg, pat = _subset(tmp_path, ids)
    out = tmp_path / "o"
    assert R.run(cfg, pat, out) == 0
    pts = {x["pid"]: x for x in map(json.loads, (out / "patients.jsonl").read_text().splitlines())}
    assert set(pts) == {"syn-r01", "syn-r03", "syn-r07"}                 # N_elig only; ids preserved; never "p"
    nr, ins = pts["syn-r03"]["outcomes"]["B0"], pts["syn-r07"]["outcomes"]["B0"]
    assert (nr["patient_status"], nr["e1_success"], nr["e1_any_success"], nr["n_evaluated"]) == \
        (S.NON_REPRESENTABLE, False, False, 0)
    assert (ins["patient_status"], ins["n_evaluated"]) == (S.INSUFFICIENT, 0)
    assert pts["syn-r01"]["outcomes"]["B0"]["n_evaluated"] == 6          # real B0 over 6 scenarios
    maps = [json.loads(x) for x in (out / "mapping_records.jsonl").read_text().splitlines()]
    assert [m["record_id"] for m in maps] == sorted(ids)
    m = json.loads((out / "manifest.json").read_text())
    assert m["milestone"] == "M6.3-2" and m["n_records"] == 4 and m["n_patients"] == 3
    assert {"mapping_records.jsonl", "tables/cohort_flow.csv"} <= set(m["outputs_sha256"])
    assert "sec_care/eval/mapping.py" in m["code_sha256"] and "sec_care/eval/cohort.py" in m["code_sha256"]
    out2 = tmp_path / "o2"
    assert R.run(cfg, pat, out2) == 0
    for f in ("patients.jsonl", "mapping_records.jsonl", "manifest.json", "tables/cohort_flow.csv"):
        assert (out / f).read_bytes() == (out2 / f).read_bytes()


def test_main_mode_manifest_is_labelled_m6_3_7_not_synthetic(tmp_path):
    """DL-05: the executed G8 manifest inherited milestone M6.3-2 and the M6.3-1 synthetic-conformance disclaimer.
    Scientific content was unaffected (input_kind, hashes and counts were correct), but a main run must label
    itself M6.3-7 and must not describe itself as synthetic. The executed artefact is preserved unaltered and
    corrected by an addendum; this test pins the corrected behaviour for any future main run."""
    cfg, pat = _subset(tmp_path, {"syn-r01", "syn-r03"})
    c = json.loads(cfg.read_text(encoding="utf-8"))
    c.update(mode="main", scenario_budget=256)
    cfg.write_text(json.dumps(c), encoding="utf-8")
    out = tmp_path / "m"
    assert R.run(cfg, pat, out) == 0
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["milestone"] == "M6.3-7"
    assert m["input_kind"] == "real_raw_records"
    assert "Synthetic" not in m["disclaimer"] and "NOT for clinical use" in m["disclaimer"]
