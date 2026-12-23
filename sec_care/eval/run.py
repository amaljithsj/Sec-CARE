"""Minimal M6.3-1 runner (synthetic records only).

    python -m sec_care.eval.run --config CONFIG.json --patients PATIENTS.json --out OUTDIR

Deterministic outputs (byte-identical for identical inputs + config + code): patients.jsonl, tables/*.csv,
manifest.json. Run-specific metadata (timestamps, wall times, absolute paths, platform) goes ONLY to
run_info.json, which is excluded from determinism checks.
Exit codes: 0 ok; 1 invalid input/config; 2 at least one EVALUATION_ERROR (harness defect; never hidden).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import clingo

from ..knowledge.guidelines import UNKNOWN, PatientProfile
from ..scm.model import Baseline
from . import status as S
from .config import EvalConfig, canonical_json, sha256_text
from .estimands import method_summary, stratum_summary
from .methods import get_method
from .methods.b0 import M3_PATIENT_CONSTANT
from .records import MethodOutcome, PatientResult
from .scenarios import analysis_set, budget_exceeded, enumerate_assignments, profile_with

PKG_ROOT = Path(__file__).resolve().parents[1]          # .../sec_care
REPO_ROOT = PKG_ROOT.parent
DISCLAIMER = ("Synthetic software-conformance run (M6.3-1). Not an evaluation result, not clinical validation; "
              "research software, NOT for clinical use.")


def _decode(v: Any) -> Any:
    return UNKNOWN if v == "UNKNOWN" else v


def load_patients(path: Path, cfg: EvalConfig) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if cfg.mode == "synthetic" and data.get("synthetic_dataset") is not True:
        raise ValueError("synthetic mode requires a dataset labelled synthetic_dataset: true")
    pts = data["patients"]
    pids = [p["pid"] for p in pts]
    if len(set(pids)) != len(pids):
        raise ValueError("duplicate pid in patient file")
    for p in pts:
        if cfg.mode == "synthetic" and p.get("synthetic") is not True:
            raise ValueError(f"patient {p['pid']} is not labelled synthetic")
    return sorted(pts, key=lambda p: p["pid"])


def build_inputs(rec: dict, cfg: EvalConfig) -> tuple[PatientProfile, Baseline]:
    prof = {k: _decode(v) for k, v in rec["profile"].items()}
    if "branches" in prof or "scenarios" in prof:
        raise ValueError(f"{rec['pid']}: input profiles must not carry branches/scenarios (enumerated here)")
    if prof.get("target_sbp") not in (None, cfg.target_sbp):
        raise ValueError(f"{rec['pid']}: profile target_sbp {prof['target_sbp']} != config target {cfg.target_sbp}")
    prof["target_sbp"] = cfg.target_sbp           # D-M6-09: target is a protocol setting, applied uniformly
    b = rec["baseline"]
    # The M3 planner / m1_bridge match derived atoms with the hard-coded ASP patient constant "p"
    # (planner.py lines 167-200; m1_bridge.force). The record id is kept in PatientResult.pid only.
    return PatientProfile(pid=M3_PATIENT_CONSTANT, **prof), Baseline(b["sbp0"], b["dbp0"], b["tc0"], b["hdl0"])


def evaluate_patient(rec: dict, cfg: EvalConfig, timings: Optional[dict] = None) -> PatientResult:
    profile, baseline = build_inputs(rec, cfg)
    enum = enumerate_assignments(profile)
    over = budget_exceeded(enum.n_unique, cfg.scenario_budget)
    outcomes = {}
    for mname in cfg.methods:
        method = get_method(mname)
        results = []
        if not over:                               # budget rule precedes evaluation: no partial summaries
            for a in enum.assignments:
                t0 = time.perf_counter()
                results.append(method.evaluate(profile_with(profile, a), baseline, cfg, a))
                if timings is not None:
                    timings.setdefault(rec["pid"], []).append(round(time.perf_counter() - t0, 3))
        st, e1, e1_any = S.aggregate_patient([r.m6_status for r in results], over)
        outcomes[mname] = MethodOutcome(st, e1, e1_any, len(results), tuple(results))
    return PatientResult(rec["pid"], bool(rec.get("synthetic")), analysis_set(enum), enum.n_raw, enum.n_unique,
                         over, "BP_UNTREATED" if profile.baseline_bp_state == "0" else "BP_TREATED", outcomes)


def _fmt(x: float) -> str:
    return f"{x:.6f}"


def write_tables(patients: list[PatientResult], cfg: EvalConfig, tdir: Path) -> None:
    tdir.mkdir(parents=True, exist_ok=True)
    rows_e1 = ["method,n_elig,e1_k,e1,e1_lo,e1_hi,e1_any_k,e1_any,e1_any_lo,e1_any_hi"]
    rows_st = ["method,status,count,proportion"]
    rows_strat = ["method,bp_treatment_stratum,n,e1_k,e1,e1_lo,e1_hi,e1_any_k,e1_any,e1_any_lo,e1_any_hi"]
    for m in cfg.methods:
        s = method_summary(patients, m)
        rows_e1.append(",".join([m, str(s["n_elig"]), str(s["e1_k"]), *map(_fmt, s["e1"]), str(s["e1_any_k"]),
                                 *map(_fmt, s["e1_any"])]))
        for st, c in s["status_counts"].items():
            rows_st.append(f"{m},{st},{c},{_fmt(c / s['n_elig'])}")
        for g, gs in stratum_summary(patients, m, "bp_treatment_stratum").items():
            rows_strat.append(",".join([m, g, str(gs["n_elig"]), str(gs["e1_k"]), *map(_fmt, gs["e1"]),
                                        str(gs["e1_any_k"]), *map(_fmt, gs["e1_any"])]))
    rows_sc = ["pid,analysis_set,n_raw_leaves,n_scenarios,budget_exceeded"] + [
        f"{p.pid},{p.analysis_set},{p.n_raw_leaves},{p.n_scenarios},{str(p.budget_exceeded).lower()}" for p in patients]
    for name, rows in (("e1.csv", rows_e1), ("status_distribution.csv", rows_st),
                       ("e1_by_bp_treatment_stratum_exploratory.csv", rows_strat), ("scenario_counts.csv", rows_sc)):
        (tdir / name).write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def code_hashes() -> dict[str, str]:
    """SHA-256 of every source / rule / parameter file under sec_care/ (relative POSIX paths; no root Git)."""
    out = {}
    for p in sorted(PKG_ROOT.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix in (".py", ".lp", ".csv", ".bib"):
            out[p.relative_to(REPO_ROOT).as_posix()] = _sha_file(p)
    return out


def run(config_path: Path, patients_path: Path, out: Path) -> int:
    cfg = EvalConfig.from_dict(json.loads(config_path.read_text(encoding="utf-8")))
    cfg_text, cfg_hash = cfg.snapshot()
    recs = load_patients(patients_path, cfg)
    started = datetime.now(timezone.utc).isoformat()
    t0 = time.perf_counter()
    timings: dict = {}
    patients = [evaluate_patient(r, cfg, timings) for r in recs]
    out.mkdir(parents=True, exist_ok=True)
    jsonl = "".join(canonical_json(p.to_dict()) + "\n" for p in patients)
    (out / "patients.jsonl").write_text(jsonl, encoding="utf-8", newline="\n")
    write_tables(patients, cfg, out / "tables")
    n_err = sum(1 for p in patients for o in p.outcomes.values() if o.patient_status == S.EVALUATION_ERROR)
    outputs = {f.relative_to(out).as_posix(): _sha_file(f)
               for f in sorted([out / "patients.jsonl", *sorted((out / "tables").glob("*.csv"))])}
    lock = REPO_ROOT / "requirements-seccare.lock.txt"
    manifest = {
        "milestone": "M6.3-1", "disclaimer": DISCLAIMER, "config": json.loads(cfg_text), "config_sha256": cfg_hash,
        "input_patients_sha256": _sha_file(patients_path), "n_patients": len(patients),
        "n_evaluation_errors": n_err, "code_sha256": code_hashes(),
        "lockfile_sha256": _sha_file(lock) if lock.exists() else None,
        "versions": {"python": platform.python_version(), "clingo": clingo.__version__},
        "outputs_sha256": outputs,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n", encoding="utf-8",
                                       newline="\n")
    run_info = {"started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
                "wall_seconds": round(time.perf_counter() - t0, 3), "scenario_seconds": timings,
                "config_path": str(config_path.resolve()), "patients_path": str(patients_path.resolve()),
                "out_dir": str(out.resolve()), "platform": platform.platform()}
    (out / "run_info.json").write_text(json.dumps(run_info, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return 2 if n_err else 0


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Sec-CARE M6.3-1 synthetic evaluation runner")
    ap.add_argument("--config", required=True, type=Path)
    ap.add_argument("--patients", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    try:
        return run(a.config, a.patients, a.out)
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"invalid input/config: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
