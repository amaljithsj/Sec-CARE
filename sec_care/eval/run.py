"""Evaluation runner: synthetic conformance (M6.3-1/-2), the M6.3-5 feasibility pilot, and the main run (G8).

    python -m sec_care.eval.run --config CONFIG.json --patients PATIENTS.json --out OUTDIR

PATIENTS.json holds either ready profiles ("patients", M6.3-1) or synthetic raw NHANES-shaped records
("records", M6.3-2: cohort rules + input mapping, then the same evaluation). Raw mode additionally writes
mapping_records.jsonl and tables/cohort_flow.csv; only ELIGIBLE records enter patients.jsonl (= N_elig).

Deterministic outputs (byte-identical for identical inputs + config + code): patients.jsonl /
pilot_patients.jsonl, mapping_records.jsonl, defects.json, manifest.json and every tables/*.csv EXCEPT
tables/timings.csv. Run-specific metadata (timestamps, absolute paths, platform) goes ONLY to run_info.json.
tables/timings.csv is the pilot's runtime measurement and therefore holds wall times: it is run-specific by design
and is excluded from determinism checks, as is run_info.json. manifest.json embeds output hashes, so it matches
only across runs made with identical code.
Exit codes: 0 ok; 1 invalid input/config; 2 at least one EVALUATION_ERROR (harness defect; never hidden);
3 the M6.3-5 pilot wall-clock stop rule fired (partial results written; a feasibility finding, not a failure).

Pilot mode (M6.3-5, frozen §4.5) writes pilot_patients.jsonl (no E1 field), tables/scenario_counts.csv,
tables/timings.csv, tables/applicability_counts.csv and defects.json. It never calls the estimand layer, so no
E1, E1-any, status proportion or confidence interval exists in a pilot run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import clingo

from ..knowledge.guidelines import UNKNOWN, PatientProfile
from ..scm.model import Baseline
from . import cohort as C
from . import status as S
from .config import EvalConfig, canonical_json, sha256_text
from .estimands import method_summary, stratum_summary
from .methods import get_method
from .methods.b0 import M3_PATIENT_CONSTANT
from .mapping import MAPPING_TABLE_VERSION
from .records import MethodOutcome, PatientResult
from .scenarios import analysis_set, budget_exceeded, enumerate_assignments, profile_with

PKG_ROOT = Path(__file__).resolve().parents[1]          # .../sec_care
REPO_ROOT = PKG_ROOT.parent
DISCLAIMER = ("Synthetic software-conformance run (M6.3-1). Not an evaluation result, not clinical validation; "
              "research software, NOT for clinical use.")
MAIN_DISCLAIMER = (
    "Main full-cohort evaluation (M6.3-7) on real NHANES 2017-2020 records. Model-based planning and verification "
    "results only: NOT clinical validation, NOT evidence of causal clinical effectiveness or of benefit for any "
    "individual. Research software, NOT for clinical use.")
PILOT_DISCLAIMER = (
    "M6.3-5 feasibility pilot (frozen M6.1 §4.5): a data and software feasibility exercise only — mapping defects, "
    "applicability counts, runtime and harness checks. NOT representative (patients are chosen to cover edge "
    "cases), NOT a clinical benchmark, NOT a statistical validation. No hypothesis test, no effect estimate, and "
    "no E1 / E1-any / status proportion / confidence interval is computed or reportable from this run. "
    "Research software, NOT for clinical use.")


class PilotStopped(RuntimeError):
    """The pilot wall-clock stop rule fired. Carries the partial results so they can still be written."""

    def __init__(self, reason: str, mapping_records: list, patients: list):
        super().__init__(reason)
        self.reason = reason
        self.mapping_records = mapping_records
        self.patients = patients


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


def load_raw_records(path: Path, cfg: EvalConfig) -> list[dict]:
    """Synthetic raw records (M6.3-2). Same labelling and identity rules as load_patients."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if cfg.mode == "synthetic" and data.get("synthetic_dataset") is not True:
        raise ValueError("synthetic mode requires a dataset labelled synthetic_dataset: true")
    recs = data["records"]
    ids = [r.get("record_id") for r in recs]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate record_id in raw record file")
    for r in recs:
        if cfg.mode == "synthetic" and r.get("synthetic") is not True:
            raise ValueError(f"record {r.get('record_id')} is not labelled synthetic")
    return sorted(recs, key=lambda r: r["record_id"])


def not_evaluated_result(rec, cfg: EvalConfig) -> PatientResult:
    """Eligible patient that cannot be evaluated (mapping-level NON_REPRESENTABLE / INSUFFICIENT_INFORMATION).
    Stays in N_elig with its status; never a success; no method is called."""
    status = S.NON_REPRESENTABLE if rec.mapping_status == "NON_REPRESENTABLE" else S.INSUFFICIENT
    outs = {m: MethodOutcome(status, False, False, 0, ()) for m in cfg.methods}
    return PatientResult(rec.record_id, rec.synthetic, "NOT_EVALUATED", 0, 0, False, "NOT_MAPPED", outs)


def evaluate_raw(raws: list[dict], cfg: EvalConfig, timings: Optional[dict] = None,
                 patient_seconds: Optional[dict] = None):
    """Cohort rules + mapping + evaluation. Returns (mapping records, patient results for N_elig).

    In pilot mode the wall-clock stop rule (cfg.pilot_stop_seconds_patient / _total) raises PilotStopped with the
    results obtained so far; an abort is a feasibility finding, never a hidden truncation."""
    processed = [C.process(r, cfg.target_sbp) for r in raws]
    pending = sorted({d for p in processed for d in p.record.pending})
    if cfg.mode != "synthetic" and pending:
        raise ValueError(f"open mapping decisions {pending} are pending; non-synthetic runs are refused")
    patients = []
    t_start = time.perf_counter()
    for p in processed:
        if p.record.cohort_status != C.ELIGIBLE:
            continue
        if p.record.mapping_status == "EVALUABLE":
            rec = {"pid": p.record.record_id, "synthetic": p.record.synthetic, "profile": p.profile,
                   "baseline": p.baseline}
            t0 = time.perf_counter()
            patients.append(evaluate_patient(rec, cfg, timings))
            dt = time.perf_counter() - t0
            if patient_seconds is not None:
                patient_seconds[p.record.record_id] = round(dt, 3)
            if cfg.mode == "pilot":
                lim_p, lim_t = cfg.pilot_stop_seconds_patient, cfg.pilot_stop_seconds_total
                if lim_p is not None and dt > lim_p:
                    raise PilotStopped(f"patient {p.record.record_id} took {dt:.1f}s > {lim_p}s "
                                       f"(pilot_stop_seconds_patient)", [q.record for q in processed], patients)
                total = time.perf_counter() - t_start
                if lim_t is not None and total > lim_t:
                    raise PilotStopped(f"total evaluation reached {total:.1f}s > {lim_t}s "
                                       f"(pilot_stop_seconds_total)", [q.record for q in processed], patients)
        else:
            patients.append(not_evaluated_result(p.record, cfg))
    return [p.record for p in processed], patients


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


PILOT_FORBIDDEN_TABLES = ("e1.csv", "status_distribution.csv", "e1_by_bp_treatment_stratum_exploratory.csv")


def pilot_patient_view(p: PatientResult) -> dict:
    """Diagnostic projection written by a pilot run: statuses and counts, with every E1 field removed.

    Frozen §4.5 allows mapping defects and applicability counts, not success metrics. e1_success / e1_any_success
    are the per-patient inputs to E1 and E1-any, so they are not written at all."""
    d = p.to_dict()
    d["outcomes"] = {m: {k: v for k, v in o.items() if k not in ("e1_success", "e1_any_success")}
                     for m, o in d["outcomes"].items()}
    d["feasibility_only"] = True
    return d


def write_feasibility_tables(patients: list[PatientResult], tdir: Path, patient_seconds: dict,
                             timings: dict) -> None:
    """Pilot tables: applicability / scenario counts and runtime. No proportion, no CI, no success metric."""
    tdir.mkdir(parents=True, exist_ok=True)
    rows_sc = ["pid,analysis_set,n_raw_leaves,n_scenarios,budget_exceeded"] + [
        f"{p.pid},{p.analysis_set},{p.n_raw_leaves},{p.n_scenarios},{str(p.budget_exceeded).lower()}"
        for p in patients]
    rows_t = ["pid,n_scenarios,patient_seconds,scenario_seconds_total,scenario_seconds_max"]
    for p in patients:
        sc = timings.get(p.pid, [])
        rows_t.append(f"{p.pid},{p.n_scenarios},{patient_seconds.get(p.pid, '')},"
                      f"{round(sum(sc), 3) if sc else ''},{max(sc) if sc else ''}")
    rows_app = ["analysis_set,n_patients"]
    for s in ("S0", "S1", "NOT_EVALUATED"):
        rows_app.append(f"{s},{sum(1 for p in patients if p.analysis_set == s)}")
    for name, rows in (("scenario_counts.csv", rows_sc), ("timings.csv", rows_t),
                       ("applicability_counts.csv", rows_app)):
        (tdir / name).write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


def write_tables(patients: list[PatientResult], cfg: EvalConfig, tdir: Path) -> None:
    """Main / synthetic outcome tables (E1, E1-any, status distribution, exploratory stratum)."""
    if cfg.mode == "pilot":          # structural guard: a pilot run must never reach the estimand layer
        raise ValueError("outcome tables are not produced in pilot mode (frozen §4.5)")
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
    raw_mode = "records" in json.loads(patients_path.read_text(encoding="utf-8"))
    started = datetime.now(timezone.utc).isoformat()
    t0 = time.perf_counter()
    timings: dict = {}
    patient_seconds: dict = {}
    mapping_records = None
    stopped = None
    if raw_mode:
        try:
            mapping_records, patients = evaluate_raw(load_raw_records(patients_path, cfg), cfg, timings,
                                                     patient_seconds)
        except PilotStopped as e:
            stopped, mapping_records, patients = e.reason, e.mapping_records, e.patients
    else:
        patients = [evaluate_patient(r, cfg, timings) for r in load_patients(patients_path, cfg)]
    out.mkdir(parents=True, exist_ok=True)
    if raw_mode:
        (out / "mapping_records.jsonl").write_text("".join(canonical_json(m.to_dict()) + "\n"
                                                           for m in mapping_records), encoding="utf-8", newline="\n")
        (out / "tables").mkdir(parents=True, exist_ok=True)
        (out / "tables" / "cohort_flow.csv").write_text("\n".join(C.flow_table(mapping_records)) + "\n",
                                                        encoding="utf-8", newline="\n")
    pilot = cfg.mode == "pilot"
    if pilot:
        (out / "pilot_patients.jsonl").write_text(
            "".join(canonical_json(pilot_patient_view(p)) + "\n" for p in patients), encoding="utf-8", newline="\n")
        write_feasibility_tables(patients, out / "tables", patient_seconds, timings)
    else:
        (out / "patients.jsonl").write_text("".join(canonical_json(p.to_dict()) + "\n" for p in patients),
                                            encoding="utf-8", newline="\n")
        write_tables(patients, cfg, out / "tables")
    n_err = sum(1 for p in patients for o in p.outcomes.values() if o.patient_status == S.EVALUATION_ERROR)
    if pilot:
        defects = {
            "stopped": stopped, "n_patients_completed": len(patients),
            "n_evaluation_errors": n_err,
            "evaluation_errors": sorted(p.pid for p in patients
                                        for o in p.outcomes.values() if o.patient_status == S.EVALUATION_ERROR),
            "unexpected_statuses": sorted({o.patient_status for p in patients for o in p.outcomes.values()}
                                          - set(S.PATIENT_STATUSES) - {"NOT_EVALUATED"}),
            "mapping_status_counts": {k: sum(1 for m in (mapping_records or []) if m.mapping_status == k)
                                      for k in ("EVALUABLE", "NON_REPRESENTABLE", "INSUFFICIENT_INFORMATION")},
            "reason_codes": {k: v for k, v in sorted(Counter(
                x for m in (mapping_records or []) for x in m.reasons).items())},
            "pending_decisions": sorted({d for m in (mapping_records or []) for d in m.pending}),
            "zero_scenario_patients": sorted(p.pid for p in patients if p.n_scenarios == 0),
        }
        (out / "defects.json").write_text(json.dumps(defects, indent=1, sort_keys=True) + "\n",
                                          encoding="utf-8", newline="\n")
    outputs = {f.relative_to(out).as_posix(): _sha_file(f)
               for f in sorted([out / ("pilot_patients.jsonl" if pilot else "patients.jsonl"),
                                *sorted((out / "tables").glob("*.csv")),
                                *([out / "mapping_records.jsonl"] if raw_mode else [])])}
    lock = REPO_ROOT / "requirements-seccare.lock.txt"
    manifest = {
        "milestone": "M6.3-1", "disclaimer": DISCLAIMER, "config": json.loads(cfg_text), "config_sha256": cfg_hash,
        "input_patients_sha256": _sha_file(patients_path), "n_patients": len(patients),
        "n_evaluation_errors": n_err, "code_sha256": code_hashes(),
        "lockfile_sha256": _sha_file(lock) if lock.exists() else None,
        "versions": {"python": platform.python_version(), "clingo": clingo.__version__},
        "outputs_sha256": outputs,
    }
    if pilot:
        sel = patients_path.parent / "pilot_selection.json"
        manifest.update({"milestone": "M6.3-5", "disclaimer": PILOT_DISCLAIMER, "pilot_stopped": stopped,
                         "selection_rule": json.loads(sel.read_text(encoding="utf-8"))["selection_rule"]
                         if sel.exists() else None,
                         "selection_sha256": json.loads(sel.read_text(encoding="utf-8"))["selection_sha256"]
                         if sel.exists() else None,
                         "outcome_tables_written": False})
    if cfg.mode == "main":
        # DL-05: the main run is milestone M6.3-7 and must not inherit the M6.3-1 synthetic-conformance disclaimer.
        manifest.update({"milestone": "M6.3-7", "disclaimer": MAIN_DISCLAIMER})
    if raw_mode:
        manifest.update({"milestone": "M6.3-5" if pilot else ("M6.3-7" if cfg.mode == "main" else "M6.3-2"),
                         "input_kind": "real_raw_records" if cfg.mode in ("pilot", "main")
                         else "synthetic_raw_records",
                         "mapping_table_version": MAPPING_TABLE_VERSION, "n_records": len(mapping_records),
                         "pending_decisions": sorted({d for m in mapping_records for d in m.pending})})
    (out / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n", encoding="utf-8",
                                       newline="\n")
    run_info = {"started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
                "wall_seconds": round(time.perf_counter() - t0, 3), "scenario_seconds": timings,
                "config_path": str(config_path.resolve()), "patients_path": str(patients_path.resolve()),
                "out_dir": str(out.resolve()), "platform": platform.platform()}
    run_info["patient_seconds"] = patient_seconds
    (out / "run_info.json").write_text(json.dumps(run_info, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    if stopped:
        print(f"pilot stop rule fired: {stopped}", file=sys.stderr)
        return 3
    return 2 if n_err else 0


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Sec-CARE evaluation runner (synthetic / pilot / main)")
    ap.add_argument("--config", required=True, type=Path)
    ap.add_argument("--patients", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    try:
        return run(a.config, a.patients, a.out)
    except (ValueError, KeyError, json.JSONDecodeError) as e:       # incl. mapping.MappingInputError
        print(f"invalid input/config: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
