"""M6.3-5: deterministic 100-patient pilot selection (PILOT-SEL-1) and the JSONL input adapter.

Frozen M6.1 §4.5: the pilot is a data and software feasibility exercise only — mapping defects, applicability
counts, runtime, the scenario-budget estimate and harness tests. It is explicitly "not representative (patients may
be chosen to cover edge cases)", so the selection rule must be prespecified and deterministic, not random.

PILOT-SEL-1 (approved 2026-12-29; `phase10_m6_3_5_pilot_plan.md` §4):
  pool  = records with cohort_status ELIGIBLE and mapping_status EVALUABLE, in ascending SEQN;
  stage A = for each coverage cell in the fixed order below, the lowest-SEQN pool record not yet selected
            (baseline BP state in ontology.BP_STATES order; observed UNKNOWN-input count, ascending; the two
            mapping-assumption labels present/absent; pregnant / dialysis / diabetes_dx UNKNOWN present/absent);
  stage B = remaining pool records in ascending SEQN until exactly PILOT_N are selected.
No RNG, no input-order dependence, no clock. Selection is a pure function of mapping_records.jsonl.

This module performs NO evaluation: it selects ids and writes the pilot input file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Optional

from ..knowledge.ontology import BP_STATES
from .config import canonical_json, sha256_text

SELECTION_RULE = "PILOT-SEL-1"
PILOT_N = 100
ELIGIBLE, EVALUABLE = "ELIGIBLE", "EVALUABLE"
LABEL_CELLS = ("STANDARD_DOSE_ASSUMED", "STATIN_TIER1_ASSUMED")
UNKNOWN_CELLS = ("pregnant", "dialysis", "diabetes_dx")


class PilotInputError(ValueError):
    """The pilot inputs violate a documented contract (never guessed around)."""


# ------------------------------------------------------------------ JSONL adapter
def load_jsonl(path: Path) -> list[dict]:
    """Validated JSONL reader: one JSON object per line, each with a unique non-empty string record_id."""
    if not path.exists():
        raise PilotInputError(f"{path} does not exist")
    out: list[dict] = []
    seen: set[str] = set()
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as e:
            raise PilotInputError(f"{path.name} line {i}: not valid JSON ({e})") from e
        if not isinstance(rec, dict):
            raise PilotInputError(f"{path.name} line {i}: expected a JSON object")
        rid = rec.get("record_id")
        if not isinstance(rid, str) or not rid:
            raise PilotInputError(f"{path.name} line {i}: record_id must be a non-empty string")
        if rid in seen:
            raise PilotInputError(f"{path.name} line {i}: duplicate record_id {rid!r}")
        seen.add(rid)
        out.append(rec)
    if not out:
        raise PilotInputError(f"{path.name} holds no records")
    return out


def sort_key(record_id: str) -> tuple[int, Any, str]:
    """Ascending SEQN for 'seqn-<digits>' ids; any other id sorts after, by text. Total and stable."""
    if record_id.startswith("seqn-") and record_id[5:].isdigit():
        return (0, int(record_id[5:]), record_id)
    return (1, 0, record_id)


# ------------------------------------------------------------------ coverage cells
def _inputs(rec: dict) -> dict[str, dict]:
    return {str(f.get("name")): f for f in rec.get("inputs") or [] if isinstance(f, dict)}


def unknown_count(rec: dict) -> int:
    return sum(1 for f in rec.get("inputs") or [] if isinstance(f, dict) and f.get("category") == "UNKNOWN")


def bp_state(rec: dict) -> Optional[str]:
    f = _inputs(rec).get("baseline_bp_state")
    return None if f is None else f.get("value")


def record_cells(rec: dict) -> set[tuple[str, str]]:
    """Every coverage cell this record belongs to."""
    ins = _inputs(rec)
    cells = {("bp_state", str(bp_state(rec))), ("n_unknown", str(unknown_count(rec)))}
    labels = set(rec.get("labels") or ())
    for lab in LABEL_CELLS:
        cells.add((lab, "present" if lab in labels else "absent"))
    for name in UNKNOWN_CELLS:
        f = ins.get(name)
        cells.add((name + "_unknown", "present" if f is not None and f.get("category") == "UNKNOWN" else "absent"))
    return cells


def cell_order(pool: list[dict]) -> list[tuple[str, str]]:
    """The fixed visiting order of coverage cells, restricted to those the pool can fill."""
    present = {c for r in pool for c in record_cells(r)}
    order: list[tuple[str, str]] = []
    for s in BP_STATES:                                        # 1. baseline BP state, ontology order
        order.append(("bp_state", s))
    for n in sorted({unknown_count(r) for r in pool}):         # 2. UNKNOWN-input count, ascending
        order.append(("n_unknown", str(n)))
    for lab in LABEL_CELLS:                                    # 3. mapping-assumption labels
        order += [(lab, "present"), (lab, "absent")]
    for name in UNKNOWN_CELLS:                                 # 4. branch-driving UNKNOWN inputs
        order += [(name + "_unknown", "present"), (name + "_unknown", "absent")]
    return [c for c in order if c in present]


# ------------------------------------------------------------------ selection
def pool_records(mapping_records: list[dict]) -> list[dict]:
    pool = [r for r in mapping_records
            if r.get("cohort_status") == ELIGIBLE and r.get("mapping_status") == EVALUABLE]
    return sorted(pool, key=lambda r: sort_key(str(r["record_id"])))


def select(mapping_records: list[dict], n: int = PILOT_N) -> dict:
    """PILOT-SEL-1. Returns the frozen selection payload (ids + coverage report). Pure; no RNG, no clock."""
    if n < 1:
        raise PilotInputError("n must be a positive integer")
    pool = pool_records(mapping_records)
    if len(pool) < n:
        raise PilotInputError(f"pool holds {len(pool)} EVALUABLE records; {n} were requested")
    chosen: list[str] = []
    by_id = {str(r["record_id"]): r for r in pool}
    filled: list[dict] = []
    empty: list[str] = []
    for cell in cell_order(pool):
        if len(chosen) >= n:
            empty.append(f"{cell[0]}={cell[1]}:NOT_VISITED_BUDGET_REACHED")
            continue
        hit = next((str(r["record_id"]) for r in pool
                    if cell in record_cells(r) and str(r["record_id"]) not in chosen), None)
        if hit is None:
            empty.append(f"{cell[0]}={cell[1]}:ALREADY_COVERED_OR_EMPTY")
        else:
            chosen.append(hit)
            filled.append({"cell": f"{cell[0]}={cell[1]}", "record_id": hit})
    n_stage_a = len(chosen)
    for r in pool:                                             # stage B: ascending SEQN fill
        if len(chosen) >= n:
            break
        rid = str(r["record_id"])
        if rid not in chosen:
            chosen.append(rid)
    assert len(chosen) == n and len(set(chosen)) == n, "PILOT-SEL-1 must select n unique ids"
    covered = {c for rid in chosen for c in record_cells(by_id[rid])}
    return {
        "selection_rule": SELECTION_RULE, "n": n, "record_ids": chosen,
        "n_pool": len(pool), "n_stage_a": n_stage_a, "n_stage_b": n - n_stage_a,
        "stage_a_cells": filled, "cells_not_newly_filled": empty,
        "cells_covered": sorted(f"{a}={b}" for a, b in covered),
        "selection_sha256": sha256_text(canonical_json(chosen)),
    }


def freeze(mapping_path: Path, out: Path, n: int = PILOT_N) -> dict:
    """Select and write pilot_selection.json, recording the source file's hash and the selection hash."""
    recs = load_jsonl(mapping_path)
    payload = select(recs, n)
    payload["source_file"] = mapping_path.name
    payload["source_sha256"] = hashlib.sha256(mapping_path.read_bytes()).hexdigest()
    out.mkdir(parents=True, exist_ok=True)
    (out / "pilot_selection.json").write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n",
                                              encoding="utf-8", newline="\n")
    return payload


def build_input(raw_path: Path, ids: list[str], out: Path) -> dict:
    """Write pilot_input.json ({"records": [...]}, the shape run.load_raw_records already accepts)."""
    raws = {str(r["record_id"]): r for r in load_jsonl(raw_path)}
    missing = [i for i in ids if i not in raws]
    if missing:
        raise PilotInputError(f"{len(missing)} selected ids are absent from {raw_path.name}: {missing[:5]}")
    recs = [raws[i] for i in sorted(ids, key=sort_key)]      # deterministic record order in the file
    # The hash binds the input to the FROZEN selection, so it is taken over ids in selection order (as select()
    # computes it), not over the file's record order.
    payload = {"records": recs, "selection_rule": SELECTION_RULE,
               "selection_sha256": sha256_text(canonical_json(list(ids)))}
    out.mkdir(parents=True, exist_ok=True)
    (out / "pilot_input.json").write_text(canonical_json(payload) + "\n", encoding="utf-8", newline="\n")
    return payload


def build_full_input(raw_path: Path, out: Path) -> dict:
    """M6.3-7 (G8): the WHOLE ingested cohort as {"records": [...]}, so the run recomputes the cohort flow from
    source rather than inheriting it. No selection and no filtering: every ingested record is included."""
    raws = load_jsonl(raw_path)
    recs = sorted(raws, key=lambda r: sort_key(str(r["record_id"])))
    payload = {"records": recs, "selection_rule": "ALL_INGESTED_RECORDS",
               "source_sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest()}
    out.mkdir(parents=True, exist_ok=True)
    (out / "main_input.json").write_text(canonical_json(payload) + "\n", encoding="utf-8", newline="\n")
    return payload


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Sec-CARE M6.3-5 pilot selection (PILOT-SEL-1); no evaluation")
    ap.add_argument("--processed", required=True, type=Path, help="directory holding the ingestion outputs")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--n", type=int, default=PILOT_N)
    ap.add_argument("--all", action="store_true",
                    help="G8: write main_input.json holding every ingested record (no selection)")
    a = ap.parse_args(argv)
    try:
        if a.all:
            full = build_full_input(a.processed / "raw_records.jsonl", a.out)
            print(f"wrote main_input.json with {len(full['records'])} records "
                  f"(source_sha256 {full['source_sha256']})")
            return 0
        payload = freeze(a.processed / "mapping_records.jsonl", a.out, a.n)
        build_input(a.processed / "raw_records.jsonl", payload["record_ids"], a.out)
    except PilotInputError as e:
        print(f"pilot selection failed: {e}", file=sys.stderr)
        return 1
    print(f"selected {payload['n']} ids (stage A {payload['n_stage_a']}, stage B {payload['n_stage_b']}); "
          f"selection_sha256 {payload['selection_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
