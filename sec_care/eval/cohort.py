"""M6.3-2: frozen M6.1 §4.3 cohort rules on synthetic raw records, then input mapping (`mapping.py`).

Ordered flow (each record gets exactly one outcome; counts reconcile):
  1 source -> 2 MEC-examined (RIDSTATR = 2) -> 3 age 40-79 (RIDAGEYR; 80 = top-coded, excluded)
  -> 4 BP relevance (mean exam SBP >= 130, or currently taking a BP-lowering drug of any class)
  -> 5 core-input exclusions (no valid SBP/DBP reading; TC missing; HDL missing) -> N_elig.
Eligible records are never excluded afterwards: they are EVALUABLE, NON_REPRESENTABLE or
INSUFFICIENT_INFORMATION and all stay in N_elig.

D-M6.3-10 (resolved 2026-12-29; operationalisation of the frozen "(RXQ_RX / BPQ)" criterion): "currently taking a
BP-lowering drug" = a drug of an established antihypertensive class in the prescription list (RXQ_RX;
`mapping.BP_ELIGIBILITY_CLASSES`, D-M6.3-18) OR BPQ050A = 1 ("now taking prescribed medicine" for high blood
pressure). BPQ050A = 2 / missing is not evidence of absence (other indications). If
SBP < 130 (or no valid SBP) and no source shows a BP-lowering drug while medication use is unknown, eligibility
is ELIGIBILITY_UNDETERMINED: counted and reported, never silently included or excluded. BPQ050A = 1 with a known
prescription list lacking any BP-lowering drug is eligible but INSUFFICIENT_INFORMATION (sources discordant).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .mapping import (MAPPING_TABLE_VERSION, MappingInputError, MappingRecord, code, map_profile, mean, number,
                      bp_readings, bpq_now_taking, parse_medications)

SBP_RELEVANCE = 130.0          # frozen §4.3 (equals the primary target; not the configurable target)
AGE_MIN, AGE_MAX = 40, 79      # frozen §4.3

ELIGIBLE, EXCLUDED, UNDETERMINED = "ELIGIBLE", "EXCLUDED", "ELIGIBILITY_UNDETERMINED"
BP_INDICATION_UNDETERMINED = "BP_RELEVANCE_UNDETERMINED_INDICATION"   # D-M6.3-18
FLOW_STEPS = ("NOT_EXAMINED", "AGE_MISSING", "AGE_OUT_OF_RANGE", "NOT_BP_RELEVANT", "BP_RELEVANCE_UNDETERMINED",
              BP_INDICATION_UNDETERMINED, "NO_VALID_BP", "MISSING_TC", "MISSING_HDL")


@dataclass(frozen=True)
class Processed:
    record: MappingRecord
    profile: Optional[dict]        # PatientProfile kwargs (pid excluded; added by the runner) if EVALUABLE
    baseline: Optional[dict]


def eligibility(raw: dict, meds) -> tuple[str, Optional[str], list[float], list[float]]:
    sbp, dbp = bp_readings(raw)
    if code(raw, "DEMO", "RIDSTATR") != 2:
        return EXCLUDED, "NOT_EXAMINED", sbp, dbp
    age = number(raw, "DEMO", "RIDAGEYR", None)
    if age is None:
        return EXCLUDED, "AGE_MISSING", sbp, dbp
    if not AGE_MIN <= age <= AGE_MAX:
        return EXCLUDED, "AGE_OUT_OF_RANGE", sbp, dbp
    msbp = mean(sbp)
    on_bp_drug = meds.any_bp_lowering or bpq_now_taking(raw)
    if not (msbp is not None and msbp >= SBP_RELEVANCE) and not on_bp_drug:
        if meds.bp_effect_unestablished:
            # D-M6.3-18: the only BP-affecting drug sits in a mechanism category that does not establish an
            # antihypertensive indication. Neither included nor excluded; counted and reported.
            return UNDETERMINED, BP_INDICATION_UNDETERMINED, sbp, dbp
        if not meds.known or msbp is None:
            return UNDETERMINED, "BP_RELEVANCE_UNDETERMINED", sbp, dbp
        return EXCLUDED, "NOT_BP_RELEVANT", sbp, dbp
    if not sbp or not dbp:
        return EXCLUDED, "NO_VALID_BP", sbp, dbp
    if number(raw, "TCHOL", "LBXTC", None) is None:
        return EXCLUDED, "MISSING_TC", sbp, dbp
    if number(raw, "HDL", "LBDHDD", None) is None:
        return EXCLUDED, "MISSING_HDL", sbp, dbp
    return ELIGIBLE, None, sbp, dbp


def process(raw: dict, target_sbp: float) -> Processed:
    rid = raw.get("record_id")
    if not isinstance(rid, str) or not rid:
        raise MappingInputError("record_id must be a non-empty string")
    meds = parse_medications(raw)
    status, reason, sbp, dbp = eligibility(raw, meds)
    common = dict(record_id=rid, synthetic=raw.get("synthetic") is True, mapping_table_version=MAPPING_TABLE_VERSION,
                  cohort_status=status, cohort_reason=reason, medications=tuple(meds.rows))
    if status != ELIGIBLE:
        # D-M6.3-18 was resolved by the project lead's approval of DL-01a (2026-12-29): membership of a Multum
        # mechanism category does not establish an antihypertensive indication. No decision is pending any more, so
        # BP_RELEVANCE_UNDETERMINED_INDICATION is a reported undetermined outcome, not a fail-closed hold.
        return Processed(MappingRecord(mapping_status=None, pending=(), **common), None, None)
    mstatus, reasons, labels, prof, base, prov = map_profile(raw, meds, sbp, dbp, target_sbp)
    rec = MappingRecord(mapping_status=mstatus, reasons=reasons, labels=labels, pending=tuple(sorted(meds.pending)),
                        inputs=prov, **common)
    return Processed(rec, prof, base)


def flow_table(records: list[MappingRecord]) -> list[str]:
    """Cohort-flow CSV rows (step, n). Counts reconcile: source = excluded + undetermined + eligible."""
    n = len(records)
    rows = ["step,n", f"source,{n}"]
    for s in FLOW_STEPS:
        rows.append(f"{s},{sum(1 for r in records if r.cohort_reason == s)}")
    elig = [r for r in records if r.cohort_status == ELIGIBLE]
    rows.append(f"N_elig,{len(elig)}")
    for m in ("EVALUABLE", "NON_REPRESENTABLE", "INSUFFICIENT_INFORMATION"):
        rows.append(f"eligible_{m},{sum(1 for r in elig if r.mapping_status == m)}")
    if sum(1 for r in records if r.cohort_reason in FLOW_STEPS) + len(elig) != n:
        raise AssertionError("cohort flow does not reconcile")
    return rows
