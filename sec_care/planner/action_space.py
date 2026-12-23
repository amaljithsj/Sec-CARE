"""Treatment action space for the sequential planner (Phase 10, Milestone 3).

Defines, per domain and stage, the action TYPE implied by a state transition (initiate, add, titrate,
switch, discontinue, maintain, ...), the week-0 remediation targets for a contraindicated baseline (Python mirror of
rules_m3_extensions.lp, checked for equality by tests), and structural path enumeration.
Admissibility is NEVER decided here: it is decided by the M1 rules via planner.m1_bridge.
Research software - NOT for clinical use.
"""
from __future__ import annotations

from itertools import product

from sec_care.knowledge.ontology import BP_ADJACENCY, BP_STATES, CLASS_LETTER, GLYC_SEQUENCES, DrugClass

GLYC_ORDER = {"none": 0, "met": 1, "met_sglt2i": 2, "met_glp1ra": 2}
# Extended (D1 sensitivity) sequences: mirror of ext_glyc/4 in rules_m3_extensions.lp
GLYC_EXTENDED = {7: ("met", "met", "met_sglt2i"), 8: ("met", "met", "met_glp1ra"),
                 9: ("met", "met_sglt2i", "met_sglt2i"), 10: ("met", "met_glp1ra", "met_glp1ra")}


def classes(state: str) -> frozenset[DrugClass]:
    return BP_STATES[state].classes


def n_double(state: str) -> int:
    return 1 if BP_STATES[state].dose == "double" else 0


def classify_bp(src: str, dst: str) -> str:
    """Action type for one BP stage transition."""
    cs, cd = classes(src), classes(dst)
    if src == dst:
        return "maintain"
    if src == "0":
        return "initiate_dual" if len(cd) == 2 else "initiate"
    if dst == "0":
        return "discontinue"
    if cs == cd:
        return "titrate_up" if n_double(dst) > n_double(src) else "titrate_down"
    if cs < cd:
        return "add_class_with_dose_reduction" if n_double(src) > n_double(dst) else "add_class"
    return "switch"


def classify_statin(a: int, b: int) -> str:
    if a == b:
        return "maintain"
    if a == 0:
        return "initiate"
    if b == 0:
        return "stop"
    return "escalate" if b > a else "step_down"


def classify_glyc(a: str, b: str) -> str:
    if a == b:
        return "maintain"
    if a == "none":
        return "initiate"
    return "add_agent" if GLYC_ORDER[b] > GLYC_ORDER[a] else "de_escalate"


def remediation_targets(baseline: str, forbidden: frozenset[DrugClass]) -> set[str]:
    """Week-0 remediation targets (R-M3-BASELINE-REMEDIATION), only if the baseline state is forbidden.
    Python mirror of remediation_target/3 in rules_m3_extensions.lp (equality is tested)."""
    if not (classes(baseline) & forbidden):
        return set()
    retained = classes(baseline) - forbidden
    n_base = len(classes(baseline))
    out = set()
    for t, st in BP_STATES.items():
        if st.classes & forbidden or not retained <= st.classes or st.dose == "double":
            continue
        if len(st.classes) <= n_base:
            out.add(t)
    return out


def structural_bp_paths(baseline: str) -> list[tuple[str, str, str]]:
    """All 3-stage paths through the canonical stepped-care graph from ``baseline``."""
    out = []
    for b1 in BP_ADJACENCY[baseline]:
        for b2 in BP_ADJACENCY[b1]:
            for b3 in BP_ADJACENCY[b2]:
                out.append((b1, b2, b3))
    return sorted(out)


def structural_bp_plans(baseline: str, targets: set[str] = frozenset()) -> list[tuple]:
    """Structural BP plans as (remediation, b1, b2, b3). Without remediation targets: (None, *canonical path).
    With targets (contraindicated baseline): the regimen is remediated to R at week 0 and stages 1-3 follow the
    canonical graph from R, so each plan is (R, *path from R). The unremediated canonical paths from the
    contraindicated baseline stay in the structural space so that M1 rejects them with named reasons."""
    plain = [(None, *p) for p in structural_bp_paths(baseline)]
    return plain + sorted((r, *p) for r in targets for p in structural_bp_paths(r))


def statin_paths(baseline_tier: int) -> list[tuple[int, int, int]]:
    """Structural statin sequences (any tier per stage); M1 decides monotonicity/prohibitions/scenarios."""
    return sorted(product(range(3), repeat=3))


def glyc_sequences(extended: bool) -> dict[int, tuple[str, str, str]]:
    seqs = dict(GLYC_SEQUENCES)
    if extended:
        seqs.update(GLYC_EXTENDED)
    return seqs


def bp_burden(state: str) -> tuple[int, int]:
    return (len(classes(state)), n_double(state))


__all__ = ["classify_bp", "classify_statin", "classify_glyc", "remediation_targets", "structural_bp_paths",
           "structural_bp_plans", "statin_paths",
           "glyc_sequences", "bp_burden", "classes", "n_double", "GLYC_EXTENDED", "CLASS_LETTER"]
