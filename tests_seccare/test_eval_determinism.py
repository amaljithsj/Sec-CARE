"""M6.3-1: runner determinism, manifest completeness and synthetic-only input guards."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from sec_care.eval import run as R
from sec_care.eval.config import EvalConfig

FIX = Path(__file__).parent / "fixtures"
SUBSET = ("syn01", "syn04", "syn10")       # S0 / S1 with 2 scenarios / budget-exceeded (fast)


def _write_inputs(tmp: Path) -> tuple[Path, Path]:
    data = json.loads((FIX / "eval_synthetic_patients.json").read_text(encoding="utf-8"))
    data["patients"] = [p for p in data["patients"] if p["pid"] in SUBSET]
    pat = tmp / "patients.json"
    pat.write_text(json.dumps(data), encoding="utf-8")
    cfg = tmp / "config.json"
    cfg.write_text((FIX / "eval_synthetic_config.json").read_text(encoding="utf-8"), encoding="utf-8")
    return cfg, pat


def _deterministic_files(out: Path) -> dict[str, bytes]:
    files = [out / "patients.jsonl", out / "manifest.json", *sorted((out / "tables").glob("*.csv"))]
    return {f.relative_to(out).as_posix(): f.read_bytes() for f in files}


def test_two_runs_are_byte_identical(tmp_path):
    cfg, pat = _write_inputs(tmp_path)
    assert R.run(cfg, pat, tmp_path / "a") == 0
    assert R.run(cfg, pat, tmp_path / "b") == 0
    a, b = _deterministic_files(tmp_path / "a"), _deterministic_files(tmp_path / "b")
    assert a.keys() == b.keys() and len(a) == 6
    assert a == b
    for out in (tmp_path / "a", tmp_path / "b"):               # variable metadata only in run_info.json
        assert (out / "run_info.json").exists()
        det = b"".join(_deterministic_files(out).values()).decode("utf-8")
        assert str(tmp_path) not in det and str(tmp_path).replace("\\", "/") not in det
        assert not re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", det)            # no ISO timestamps
        for key in ("started_utc", "finished_utc", "wall_seconds", "scenario_seconds", "platform"):
            assert f'"{key}"' not in det


def test_manifest_contents(tmp_path):
    cfg, pat = _write_inputs(tmp_path)
    R.run(cfg, pat, tmp_path / "o")
    m = json.loads((tmp_path / "o" / "manifest.json").read_text(encoding="utf-8"))
    assert m["config_sha256"] == EvalConfig.from_dict(json.loads(cfg.read_text())).snapshot()[1]
    assert m["n_patients"] == 3 and m["n_evaluation_errors"] == 0
    assert "sec_care/rules/rules_temporal.lp" in m["code_sha256"] and "sec_care/eval/run.py" in m["code_sha256"]
    assert set(m["outputs_sha256"]) == {"patients.jsonl", "tables/e1.csv", "tables/status_distribution.csv",
                                        "tables/scenario_counts.csv",
                                        "tables/e1_by_bp_treatment_stratum_exploratory.csv"}
    rows = (tmp_path / "o" / "tables" / "scenario_counts.csv").read_text().splitlines()
    assert "syn10,S1,48,48,true" in rows                        # never truncated; budget flag recorded
    lines = [json.loads(x) for x in (tmp_path / "o" / "patients.jsonl").read_text().splitlines()]
    assert [x["pid"] for x in lines] == sorted(SUBSET)          # record ids preserved (M1 uses constant "p")
    assert next(x for x in lines if x["pid"] == "syn10")["outcomes"]["B0"]["patient_status"] == \
        "SCENARIO_EVALUATION_INCOMPLETE"


def test_unlabelled_data_is_refused(tmp_path):
    cfg, pat = _write_inputs(tmp_path)
    data = json.loads(pat.read_text())
    data["synthetic_dataset"] = False
    pat.write_text(json.dumps(data))
    assert R.main(["--config", str(cfg), "--patients", str(pat), "--out", str(tmp_path / "x")]) == 1
    data["synthetic_dataset"] = True
    data["patients"][0]["synthetic"] = False
    pat.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        R.load_patients(pat, EvalConfig())


def test_profile_target_must_match_config():
    rec = json.loads((FIX / "eval_synthetic_patients.json").read_text())["patients"][0]
    rec["profile"]["target_sbp"] = 140
    with pytest.raises(ValueError):
        R.build_inputs(rec, EvalConfig())
