"""M2 golden-master generator/oracle (Phase 10, M5 WP2). Captures the DEFAULT outputs of the M2 SCM over a fixed
grid. The fixture tests_seccare/fixtures/m2_golden_master.json was generated BEFORE the M5 override hook was
added to sec_care/scm; test_m2_golden_master.py asserts exact equality of the current default outputs with it."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from sec_care.knowledge.ontology import BP_ADJACENCY, BP_STATES
from sec_care.scm import Baseline, bp_effect, lipid_effect, simulate
from sec_care.scm.effects import TIER_REGIMENS

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "m2_golden_master.json"
BP_BASELINES = ((120, 75), (154, 97), (180, 105), (200, 110))
REF_BPS = ((120, 75), (154, 97), (190, 110))


def _iv(iv):
    return [iv.point, iv.low, iv.high]


def _digest(items) -> str:
    return hashlib.sha256(json.dumps(sorted(items)).encode()).hexdigest()[:16]


def _stage(s):
    return {"k": s.k, "weeks": s.weeks, "bp": s.bp_state, "statin": s.statin_tier, "sbp": _iv(s.sbp), "dbp": _iv(s.dbp),
            "tc": _iv(s.tc), "hdl": _iv(s.hdl), "params": _digest(s.params), "flags": _digest(s.flags)}


def cases():
    """(name, kwargs for simulate). Every canonical edge is used; treated baselines; remediation-style edges;
    CKD/dialysis flags; all statin paths for both lipid sources."""
    out = []
    for b0 in sorted(BP_STATES):
        for b1 in BP_ADJACENCY[b0]:
            for b2 in BP_ADJACENCY[b1]:
                for sbp0, dbp0 in BP_BASELINES:
                    out.append((f"bp:{b0}:{b1}-{b2}-{b2}:{sbp0}/{dbp0}",
                                dict(bp=(b1, b2, b2), b0=b0, sbp0=sbp0, dbp0=dbp0, statin=(0, 0, 0), t0=0,
                                     source="stellar", extra=(), ckd=False, dial=False)))
    for t0 in (0, 1, 2):
        for s1 in (0, 1, 2):
            for s2 in (0, 1, 2):
                for s3 in (0, 1, 2):
                    for src in ("stellar", "label"):
                        out.append((f"lipid:{t0}:{s1}{s2}{s3}:{src}",
                                    dict(bp=("C", "C", "C"), b0="0", sbp0=150, dbp0=95, statin=(s1, s2, s3), t0=t0,
                                         source=src, extra=(), ckd=False, dial=False)))
    # remediation-style first edges (M3 week-0 remediation targets) and kidney flags
    for b0, r, path in (("A", "C", ("CD", "CD", "CD")), ("A", "0", ("C", "CD", "CD")), ("AC", "C", ("C", "CD", "CD")),
                        ("ACD", "CD", ("CD", "CD", "CD")), ("D", "A", ("AC", "AC", "AC")), ("D", "0", ("B", "BC", "BC"))):
        out.append((f"remed:{b0}->{r}:{'-'.join(path)}",
                    dict(bp=path, b0=b0, sbp0=150, dbp0=95, statin=(0, 0, 0), t0=0, source="stellar",
                         extra=tuple(BP_ADJACENCY[r]), ckd=False, dial=False)))
    for ckd, dial in ((True, False), (False, True)):
        out.append((f"kidney:ckd={ckd}:dial={dial}", dict(bp=("CD", "CD", "ACD"), b0="0", sbp0=160, dbp0=100,
                                                         statin=(1, 1, 1), t0=0, source="label", extra=(), ckd=ckd,
                                                         dial=dial)))
    return out


def run_case(c):
    st = simulate(Baseline(c["sbp0"], c["dbp0"], 220, 45), c["bp"], c["statin"], baseline_bp_state=c["b0"],
                  baseline_statin_tier=c["t0"], lipid_source=c["source"], ckd_lt30=c["ckd"], dialysis=c["dial"],
                  extra_first_edges=frozenset(c["extra"]))
    return [_stage(s) for s in st]


def effects_table():
    out = {}
    for state in sorted(BP_STATES):
        for sbp, dbp in REF_BPS:
            e = bp_effect(state, sbp, dbp)
            out[f"bp_effect:{state}:{sbp}/{dbp}"] = {"sbp": _iv(e.sbp), "dbp": _iv(e.dbp), "params": _digest(e.params),
                                                     "flags": _digest(e.flags)}
    for tier in TIER_REGIMENS:
        for src in ("stellar", "label"):
            e = lipid_effect(tier, src)
            out[f"lipid_effect:{tier}:{src}"] = {"tc": _iv(e.tc_pct), "hdl": _iv(e.hdl_pct),
                                                 "params": _digest(e.params), "flags": _digest(e.flags)}
    return out


def snapshot():
    return {"simulate": {name: run_case(c) for name, c in cases()}, "effects": effects_table()}


if __name__ == "__main__":
    snap = snapshot()
    FIXTURE.write_text(json.dumps(snap, sort_keys=True, indent=0), encoding="utf-8")
    print(len(snap["simulate"]), "simulate cases;", len(snap["effects"]), "effect cases ->", FIXTURE)
