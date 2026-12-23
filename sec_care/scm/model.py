"""Initial clinical Structural Causal Model (Phase 10, Milestone 2, WP4-WP6).

Structural equations (deterministic, discrete stages k = 1, 2, 3 at 12/24/52 weeks):

    SBP_k = SBP_0 - [F_SBP(b_k; SBP_ref) - F_SBP(b_0; SBP_ref)]
    DBP_k = DBP_0 - [F_DBP(b_k; DBP_ref) - F_DBP(b_0; DBP_ref)]
    TC_k  = TC_0  * (1 + p_TC(s_k)/100) / (1 + p_TC(s_0)/100)
    HDL_k = HDL_0 * (1 + p_HDL(s_k)/100) / (1 + p_HDL(s_0)/100)

where b_k is the BP state, s_k the statin tier, F the steady-state fall (effects.bp_effect) and p the
steady-state % change (effects.lipid_effect). Each stage uses the steady state of the CURRENT regimen
relative to the baseline regimen, so a maintained regimen contributes exactly 0 incremental change
(non-double-counting) and a titration contributes the difference of steady states.

Causal reading: the exogenous inputs are the baseline biomarkers and the action sequence; there is no
noise term here (uncertainty propagation is M5). Effects are population averages conditional on baseline
level; using them for one patient is the explicit assumption ITE_EQUALS_CONDITIONAL_AVERAGE.
The SCM never decides admissibility: action sequences must be checked by the M1 rules
(sec_care/rules/rules_temporal.lp). Research software - NOT for clinical use.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any, Mapping, Optional, Sequence

from sec_care.knowledge.guidelines import RANGES, UNKNOWN, InsufficientInformation
from sec_care.knowledge.ontology import BP_ADJACENCY, BP_STATES, GLYC_TIERS, LIFESTYLE_COMPONENTS, STAGE_WEEKS, STATIN_TIERS

from .effects import Interval, bp_effect, components, lipid_effect

LIPID_RANGES = {"tc0": (50, 1000), "hdl0": (5, 200)}   # engineering plausibility bounds (mg/dL)
GLOBAL_FLAGS = frozenset({"POPULATION_AVERAGE_EFFECT", "ITE_EQUALS_CONDITIONAL_AVERAGE", "NO_STOCHASTIC_TERM_M5",
                          "BP_STEADY_STATE_BY_STAGE_ASSUMPTION"})


@dataclass(frozen=True)
class Baseline:
    """Measured baseline biomarkers (on the baseline regimen). UNKNOWN or None -> insufficient information."""
    sbp0: Any
    dbp0: Any
    tc0: Any            # mg/dL
    hdl0: Any           # mg/dL

    def validate(self) -> None:
        missing = [n for n in ("sbp0", "dbp0", "tc0", "hdl0") if getattr(self, n) is None or getattr(self, n) is UNKNOWN]
        if missing:
            raise InsufficientInformation([f"baseline:{m}" for m in missing])
        for n, rng in (("sbp0", RANGES["sbp"]), ("dbp0", RANGES["dbp"]), ("tc0", LIPID_RANGES["tc0"]),
                       ("hdl0", LIPID_RANGES["hdl0"])):
            v = getattr(self, n)
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError(f"{n} must be numeric")
            if not (rng[0] <= v <= rng[1]):
                raise ValueError(f"{n}={v} outside plausibility bounds {rng}")


@dataclass
class StageState:
    k: int
    weeks: int
    bp_state: str
    statin_tier: int
    sbp: Interval
    dbp: Interval
    tc: Interval
    hdl: Interval
    params: set[str] = field(default_factory=set)
    flags: set[str] = field(default_factory=set)


def _apply_bp(base: float, eff_k: Interval, eff_0: Interval) -> Interval:
    inc = eff_k - eff_0                         # incremental steady-state fall vs baseline regimen
    # larger fall -> lower biomarker: bounds swap
    return Interval.of(base - inc.point, base - inc.high, base - inc.low)


def _apply_lipid(base: float, pk: Interval, p0: Interval) -> Interval:
    def val(a: float, b: float) -> float:
        return base * (1 + a / 100.0) / (1 + b / 100.0)
    return Interval.of(val(pk.point, p0.point), val(pk.low, p0.low), val(pk.high, p0.high))


def validate_trajectory(baseline_bp_state: str, bp_path: Sequence[str], baseline_statin_tier: int,
                        statin_path: Sequence[int], extra_first_edges: frozenset = frozenset()) -> None:
    """Structural checks only (vocabulary, 3 stages, graph adjacency). Clinical admissibility is M1's job.
    ``extra_first_edges``: additional baseline->stage-1 targets supplied by the M3 planner (contraindication
    switch edges, already admitted by M1 + rules_m3_extensions.lp). Default: canonical graph only."""
    if baseline_bp_state not in BP_STATES or any(s not in BP_STATES for s in bp_path):
        raise ValueError("unknown BP state in trajectory")
    if len(bp_path) != 3 or len(statin_path) != 3:
        raise ValueError("trajectories must have exactly 3 stages (k = 1..3)")
    prev = baseline_bp_state
    for k, s in enumerate(bp_path, start=1):
        if s not in BP_ADJACENCY[prev] and not (k == 1 and s in extra_first_edges):
            raise ValueError(f"BP transition {prev}->{s} is not a stepped-care edge")
        prev = s
    if baseline_statin_tier not in STATIN_TIERS or any(t not in STATIN_TIERS for t in statin_path):
        raise ValueError("unknown statin tier in trajectory")


def simulate(baseline: Baseline, bp_path: Sequence[str], statin_path: Sequence[int], *,
             baseline_bp_state: str = "0", baseline_statin_tier: int = 0,
             lifestyle_path: Optional[Sequence[Sequence[str]]] = None,
             glycemic_path: Optional[Sequence[str]] = None,
             lipid_source: str = "stellar", ckd_lt30: bool = False, dialysis: bool = False,
             extra_first_edges: frozenset = frozenset(),
             overrides: Optional[Mapping[str, float]] = None) -> list[StageState]:
    """Deterministic stage-wise biomarker trajectory with provenance and parameter-uncertainty envelopes.
    ``overrides`` (M5 hook): registry parameter values fixed for this call; None/empty = default behaviour."""
    baseline.validate()
    validate_trajectory(baseline_bp_state, bp_path, baseline_statin_tier, statin_path, frozenset(extra_first_edges))
    flags_all: set[str] = set(GLOBAL_FLAGS)
    if baseline_bp_state != "0":
        flags_all.add("PRETREATMENT_BP_APPROXIMATED_BY_ON_TREATMENT_BASELINE")
    if lifestyle_path is not None:
        for stage in lifestyle_path:
            if any(m not in LIFESTYLE_COMPONENTS for m in stage):
                raise ValueError("unknown lifestyle component")
        if any(stage for stage in lifestyle_path):
            flags_all.add("LIFESTYLE_NO_EFFECT_MODEL")       # no sourced effect sizes (original N8)
    if glycemic_path is not None:
        if any(g not in GLYC_TIERS for g in glycemic_path):
            raise ValueError("unknown glycemic tier")
        if any(g != "none" for g in glycemic_path):
            flags_all.add("GLYCEMIC_NO_EFFECT_MODEL")        # no sourced effect sizes; HbA1c not a PCE input

    sbp_ref, dbp_ref = float(baseline.sbp0), float(baseline.dbp0)
    e0 = bp_effect(baseline_bp_state, sbp_ref, dbp_ref, overrides)
    l0 = lipid_effect(baseline_statin_tier, lipid_source, overrides)
    out: list[StageState] = []
    if extra_first_edges and bp_path[0] in extra_first_edges and bp_path[0] not in BP_ADJACENCY[baseline_bp_state]:
        flags_all.add("CONTRA_SWITCH_EFFECT_FROM_CLASS_TABLE")
    for k, (b, s) in enumerate(zip(bp_path, statin_path), start=1):
        ek = bp_effect(b, sbp_ref, dbp_ref, overrides)
        lk = lipid_effect(s, lipid_source, overrides)
        st = StageState(
            k=k, weeks=STAGE_WEEKS[k], bp_state=b, statin_tier=s,
            sbp=_apply_bp(sbp_ref, ek.sbp, e0.sbp), dbp=_apply_bp(dbp_ref, ek.dbp, e0.dbp),
            tc=_apply_lipid(float(baseline.tc0), lk.tc_pct, l0.tc_pct),
            hdl=_apply_lipid(float(baseline.hdl0), lk.hdl_pct, l0.hdl_pct),
            params=ek.params | e0.params | lk.params | l0.params,
            flags=set(flags_all) | ek.flags | e0.flags | lk.flags | l0.flags,
        )
        has_d = any(c == "D" for c, _ in components(b))
        if has_d and ckd_lt30:
            st.flags.add("CKD4_THIAZIDE_EFFECT_EXTRAPOLATED")      # Law office-BP class effect; CLICK not applied
        if has_d and dialysis:
            st.flags.add("DIALYSIS_THIAZIDE_EFFECT_UNSUPPORTED")
        out.append(st)
    return out


def _q3(x: float) -> float:
    """Model-output precision for M1 interchange: exactly 3 decimals (round-half-even), so that
    guidelines.to_scaled accepts it. Applies to computed outputs only, never to input data."""
    return float(Decimal(str(x)).quantize(Decimal("0.001"), rounding=ROUND_HALF_EVEN))


def to_m1_stage_values(baseline: Baseline, states: list[StageState], which: str = "point") -> dict[str, dict[int, float]]:
    """Stage values for M1 model-assumption bounds (PatientProfile.sbp_stages / dbp_stages; k = 0..3)."""
    pick = {"point": lambda iv: iv.point, "low": lambda iv: iv.low, "high": lambda iv: iv.high}[which]
    sbp = {0: _q3(baseline.sbp0)} | {s.k: _q3(pick(s.sbp)) for s in states}
    dbp = {0: _q3(baseline.dbp0)} | {s.k: _q3(pick(s.dbp)) for s in states}
    return {"sbp_stages": sbp, "dbp_stages": dbp}


__all__ = ["Baseline", "StageState", "simulate", "validate_trajectory", "to_m1_stage_values", "GLOBAL_FLAGS"]
