"""Trial-anchored treatment-response models (Phase 10, Milestone 2, WP2-WP3).

Estimand: every effect is a POPULATION-AVERAGE expected change from trials, conditioned only on the
patient's baseline level (Law 2003 meta-regression). Applying it to an individual assumes the
individual effect equals that conditional average (label ``ITE_EQUALS_CONDITIONAL_AVERAGE``);
no individual treatment effect is estimated. Research software - NOT for clinical use.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping, Optional

from sec_care.knowledge.ontology import BP_STATES, CLASS_LETTER

from .parameters import get, load_parameters

LIPID_SOURCES = ("stellar", "label")
# Spec tier -> regimen mapping (action_space_combinatorics.md Sec. 2.2)
TIER_REGIMENS: dict[int, tuple[str, ...]] = {
    0: (),
    1: ("atorvastatin_10", "atorvastatin_20", "rosuvastatin_10"),
    2: ("atorvastatin_40", "atorvastatin_80", "rosuvastatin_20", "rosuvastatin_40"),
}


@dataclass(frozen=True)
class Interval:
    point: float
    low: float
    high: float

    def __post_init__(self):
        if not (self.low <= self.point <= self.high):
            raise ValueError(f"invalid interval {self}")

    @classmethod
    def of(cls, point: float, a: float, b: float) -> "Interval":
        """Build an interval from a point and two bound candidates (ordered; always contains the point)."""
        return cls(point, min(a, b, point), max(a, b, point))

    def __sub__(self, other: "Interval") -> "Interval":
        # difference of two effect envelopes evaluated under the same parameter extremes
        return Interval.of(self.point - other.point, self.low - other.low, self.high - other.high)


ZERO = Interval(0.0, 0.0, 0.0)


@dataclass
class Effect:
    sbp: Interval = ZERO      # fall in SBP (mmHg, positive = reduction)
    dbp: Interval = ZERO
    params: set[str] = field(default_factory=set)
    flags: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class _Fixed:
    """A registry parameter fixed at an override value for one call (M5 hook; degenerate interval)."""
    param_id: str
    value: float

    @property
    def interval(self) -> tuple[float, float, float]:
        return (self.value, self.value, self.value)


def _check_overrides(overrides: Optional[Mapping[str, float]]) -> Optional[Mapping[str, float]]:
    """M5 override hook (phase10_m5_plan.md §7). None/empty -> the unchanged default code path."""
    if not overrides:
        return None
    reg = load_parameters()
    for pid, v in overrides.items():
        if pid not in reg:
            raise ValueError(f"override for unknown parameter {pid!r}")
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"override for {pid} must be a finite number")
    return overrides


def _p(param_id: str, overrides: Optional[Mapping[str, float]]):
    if overrides is not None and param_id in overrides:
        return _Fixed(param_id, float(overrides[param_id]))
    return get(param_id)


def components(state: str) -> list[tuple[str, str]]:
    """(class letter, dose) components of a BP state, e.g. 'AD' -> [('A','standard'),('D','standard')]."""
    st = BP_STATES[state]
    if st.tier == "untreated":
        return []
    letters = state.rstrip("2")
    return [(c, st.dose) for c in letters]


def _component_fall(c: str, dose: str, q: str, base: float, extreme: str,
                    overrides: Optional[Mapping[str, float]] = None) -> tuple[float, set[str], set[str]]:
    """Fall for one drug component. extreme in {'point','low','high'} selects parameter bounds that
    minimise ('low') or maximise ('high') the fall."""
    t = _p(f"LAW-{q}-{c}-{dose.upper()}", overrides)
    slope = _p(f"LAW-SLOPE-{q}", overrides)
    centre = _p(f"LAW-CENTRE-{q}", overrides).value
    v, tlo, thi = t.interval
    s, slo, shi = slope.interval
    dev = base - centre
    if extreme == "point":
        tv, sv = v, s
    elif extreme == "low":
        tv, sv = tlo, (slo if dev >= 0 else shi)
    else:
        tv, sv = thi, (shi if dev >= 0 else slo)
    fall = tv + sv * dev
    flags: set[str] = set()
    lo_rng, hi_rng = ((139, 170) if q == "SBP" else (87, 106))
    if not (lo_rng <= base <= hi_rng):
        flags.add(f"{q}0_OUTSIDE_LAW_90PCT_RANGE")
    if fall < 0:
        fall = 0.0
        flags.add("NEGATIVE_FALL_CLAMPED_TO_ZERO")
    return fall, {t.param_id, slope.param_id, f"LAW-CENTRE-{q}"}, flags


def _combine(falls: list[float], extreme: str,
             overrides: Optional[Mapping[str, float]] = None) -> tuple[float, set[str]]:
    if not falls:
        return 0.0, set()
    if len(falls) == 1:
        return falls[0], set()
    r = _p("WALD-ADDITIVITY", overrides)
    rv, rlo, rhi = r.interval
    rr = {"point": rv, "low": rlo, "high": rhi}[extreme]
    if len(falls) == 2:
        return (falls[0] + falls[1]) * (1 + rr) / 2, {r.param_id}
    g = _p("TRIPLE-GAMMA", overrides)
    gv, glo, ghi = g.interval
    gg = {"point": gv, "low": glo, "high": ghi}[extreme]
    srt = sorted(falls, reverse=True)
    dual = (srt[0] + srt[1]) * (1 + rr) / 2
    return dual + gg * srt[2], {r.param_id, g.param_id}


def bp_effect(state: str, sbp_ref: float, dbp_ref: float,
              overrides: Optional[Mapping[str, float]] = None) -> Effect:
    """Steady-state fall in SBP/DBP for a BP state, centred on the reference (pretreatment) BP.
    ``overrides`` (M5): registry values fixed for this call; None = default behaviour."""
    overrides = _check_overrides(overrides)
    comps = components(state)
    eff = Effect()
    if not comps:
        return eff
    for q, base in (("SBP", sbp_ref), ("DBP", dbp_ref)):
        vals = {}
        for ext in ("point", "low", "high"):
            falls = []
            for c, dose in comps:
                f, ps, fl = _component_fall(c, dose, q, base, ext, overrides)
                falls.append(f)
                eff.params |= ps
                eff.flags |= fl
            total, ps2 = _combine(falls, ext, overrides)
            eff.params |= ps2
            vals[ext] = total
        iv = Interval(vals["point"], vals["low"], vals["high"])
        if q == "SBP":
            eff.sbp = iv
        else:
            eff.dbp = iv
    if len(comps) == 3:
        eff.flags.add("TRIPLE_GAMMA_MODEL_ASSUMPTION")
    if len(comps) >= 2:
        eff.flags.add("WALD_ADDITIVITY_SYMMETRIC_ASSUMPTION")
    eff.flags |= {"CLASS_EFFECT_APPLIED_TO_AGENT", "ITE_EQUALS_CONDITIONAL_AVERAGE"}
    return eff


@dataclass
class LipidEffect:
    tc_pct: Interval = ZERO     # % change of baseline (negative = reduction)
    hdl_pct: Interval = ZERO
    params: set[str] = field(default_factory=set)
    flags: set[str] = field(default_factory=set)


def lipid_effect(tier: int, source: str = "stellar",
                 overrides: Optional[Mapping[str, float]] = None) -> LipidEffect:
    """Steady-state % change in TC/HDL for a statin tier. Point = mean over the tier's regimens in the
    chosen source (MODEL ASSUMPTION: unspecified agent/dose within tier); envelope = min/max over the
    tier's regimens across BOTH sources (source disagreement + within-tier spread)."""
    overrides = _check_overrides(overrides)
    if source not in LIPID_SOURCES:
        raise ValueError(f"lipid source must be one of {LIPID_SOURCES}")
    if tier not in TIER_REGIMENS:
        raise ValueError(f"unknown statin tier {tier}")
    eff = LipidEffect()
    regs = TIER_REGIMENS[tier]
    if not regs:
        return eff
    prefix = "STELLAR" if source == "stellar" else "LABEL"
    for q, attr in (("TC", "tc_pct"), ("HDL", "hdl_pct")):
        chosen = [_p(f"{prefix}-{q}-{r}", overrides) for r in regs]
        allv = [_p(f"{p}-{q}-{r}", overrides) for p in ("STELLAR", "LABEL") for r in regs]
        point = sum(p.value for p in chosen) / len(chosen)
        setattr(eff, attr, Interval(point, min(p.value for p in allv), max(p.value for p in allv)))
        eff.params |= {p.param_id for p in allv}
    eff.flags |= {"TIER_MEAN_REGIMEN_ASSUMPTION", "ITE_EQUALS_CONDITIONAL_AVERAGE", "STATIN_STEADY_STATE_BY_STAGE"}
    if source == "stellar":
        eff.flags.add("LIPID_TC_SPEC_REPORTED_UNVERIFIED")
    return eff


__all__ = ["Interval", "Effect", "LipidEffect", "components", "bp_effect", "lipid_effect", "TIER_REGIMENS",
           "LIPID_SOURCES", "CLASS_LETTER"]
