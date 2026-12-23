"""Set-based uncertainty propagation (Phase 10, Milestone 5, WP3/WP4; plan phase10_m5_plan.md rev 3.1 §§4-5).

Latent usual BP (plan §5.1), one patient, quantity q in {sbp, dbp}:
    anchor a = b0, L_a = L0                       (no remediation)
    anchor a = r,  L_a = L0r = L0 - [F(r) - F(b0)] - [U(r) - U(b0)]   (week-0 remediation)
    L_k = L_a - [F(b_k) - F(a)] - [U(b_k) - U(a)] + D_k,   k = 1, 2, 3
with F(b) = M2 bp_effect(b; theta, reference L0) (the M2 code path, via the M5 override hook).
Observed values Y_k = L_k + w_k are secondary outputs only and never enter a verification criterion.

Population layer (robust verification set U_BP = Theta x B0 x M_BP; U = D = 0):
  * Theta: CI box of the Law class x dose values, Law slope and Wald ratio used by the trajectory (one theta per
    evaluated world, shared by all stages: rule N2);
  * B0: |L0 - Y0| <= c * s0, s0 = sigma_w (sqrt(m) scaling only under the explicit A-MU-IND assumption);
  * M_BP: gamma in {CI low, point, CI high} when a triple state occurs.
  Extremes: corner (vertex) enumeration of Theta x {B0 endpoints, Law centre, clamp kinks} x M_BP. Exhaustiveness is
  certified per criterion by certify() (acceptance review R1); deterministic interior sampling is a DIAGNOSTIC only
  (a larger interior value is adopted and flagged, and blocks certification) and never establishes robustness.
Individual layer (sensitivity only; never changes a class): heterogeneity scenarios H1-H3 and drift D as
ellipsoidal sets {z' S^-1 z <= c^2}; for a linear functional with coefficient vector a the extreme is
c * sqrt(a' S a). For D (independent increments) this gives |D_k| <= c_D tau(t_k) (plan §5.5) and
|D_k - D_{k-1}| <= c_D sqrt(tau^2(t_k) - tau^2(t_{k-1})).
Research software - NOT for clinical use.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import product
from typing import Optional

from sec_care.knowledge.ontology import BP_STATES
from sec_care.scm import Baseline, bp_effect, simulate
from sec_care.scm.effects import TIER_REGIMENS, components
from sec_care.scm.parameters import get as m2get

from .registry import m1_bp_thresholds, uget

Q = ("sbp", "dbp")
LAW_CENTRE = {"sbp": "LAW-CENTRE-SBP", "dbp": "LAW-CENTRE-DBP"}
N_INTERIOR = 48                       # deterministic interior samples for the monotonicity check


# --------------------------------------------------------------------------- latent model
def bp_falls(states, L0s: float, L0d: float, overrides: Optional[dict]) -> dict[str, tuple[float, float]]:
    """M2 steady-state falls (point) for each state at reference (L0s, L0d) under parameter overrides."""
    out = {}
    for s in set(states):
        e = bp_effect(s, L0s, L0d, overrides or None)
        out[s] = (e.sbp.point, e.dbp.point)
    return out


def latent_bp(bp_path, b0: str, remediation: Optional[str], L0s: float, L0d: float,
              overrides: Optional[dict] = None, U: Optional[dict] = None,
              D: Optional[dict] = None) -> dict[str, dict]:
    """Anchored latent path (plan §5.1). U: {state: (u_sbp, u_dbp)} persistent per regimen (U(0) = 0);
    D: {k: (d_sbp, d_dbp)}. Returns {'sbp': {'L0':..,'L0r':..|None,'L':[L1,L2,L3]}, 'dbp': {...}}."""
    a = remediation if remediation is not None else b0
    F = bp_falls([b0, a, *bp_path], L0s, L0d, overrides)
    u = (lambda s: (0.0, 0.0) if (U is None or s == "0") else U.get(s, (0.0, 0.0)))
    out = {}
    for i, (q, L0) in enumerate((("sbp", L0s), ("dbp", L0d))):
        La = L0 if remediation is None else L0 - (F[a][i] - F[b0][i]) - (u(a)[i] - u(b0)[i])
        L = [La - (F[b][i] - F[a][i]) - (u(b)[i] - u(a)[i]) + (D[k][i] if D else 0.0)
             for k, b in enumerate(bp_path, 1)]
        out[q] = {"L0": L0, "L0r": None if remediation is None else La, "L": L}
    return out


# --------------------------------------------------------------------------- parameter set Theta
def theta_params(states, q: str) -> list[str]:
    qq = q.upper()
    comps = {(c, d) for s in states for c, d in components(s)}
    pids = sorted(f"LAW-{qq}-{c}-{d.upper()}" for c, d in comps)
    if comps:
        pids.append(f"LAW-SLOPE-{qq}")
    if any(len(components(s)) >= 2 for s in states):
        pids.append("WALD-ADDITIVITY")
    return pids


def gamma_alternatives(states) -> list[Optional[float]]:
    if not any(len(components(s)) == 3 for s in states):
        return [None]
    g = m2get("TRIPLE-GAMMA")
    v, lo, hi = g.interval
    return sorted({lo, v, hi})


def _clamp_kinks(states, q: str, ov: dict) -> list[float]:
    """Reference values at which a component fall crosses zero (piecewise-linear kink of the clamp)."""
    qq = q.upper()
    c = m2get(LAW_CENTRE[q]).value
    s = ov.get(f"LAW-SLOPE-{qq}", m2get(f"LAW-SLOPE-{qq}").value)
    out = []
    for st in states:
        for comp, dose in components(st):
            pid = f"LAW-{qq}-{comp}-{dose.upper()}"
            t = ov.get(pid, m2get(pid).value)
            if s > 0:
                out.append(c - t / s)
    return out


@dataclass
class Extreme:
    value: float
    element: dict


@dataclass
class QuantityLayer:
    q: str
    n_evaluations: int
    stage_min: list[Extreme]
    stage_max: list[Extreme]
    vel_max: list[Extreme]                 # max |L_k - L_{k-1}|, k = 1..3 (k = 1 from L0)
    l0r_range: Optional[tuple[float, float]]
    interior_exceeded: list[str] = field(default_factory=list)


def _evaluate_q(bp_path, b0, rem, q, L0_points, ov_list, gammas, other_ref):
    stage_min = [Extreme(math.inf, {}) for _ in range(3)]
    stage_max = [Extreme(-math.inf, {}) for _ in range(3)]
    vel_max = [Extreme(-math.inf, {}) for _ in range(3)]
    l0r = [math.inf, -math.inf]
    n = 0
    i = 0 if q == "sbp" else 1
    for ov in ov_list:
        for g in gammas:
            full = dict(ov)
            if g is not None:
                full["TRIPLE-GAMMA"] = g
            pts = list(L0_points(full))
            for L0 in pts:
                L0s, L0d = (L0, other_ref) if q == "sbp" else (other_ref, L0)
                path = latent_bp(bp_path, b0, rem, L0s, L0d, full)[q]
                n += 1
                el = {"theta": dict(ov), "gamma": g, "L0": L0}
                prev = path["L0"]
                for k, Lk in enumerate(path["L"]):
                    if Lk < stage_min[k].value:
                        stage_min[k] = Extreme(Lk, el)
                    if Lk > stage_max[k].value:
                        stage_max[k] = Extreme(Lk, el)
                    dv = abs(Lk - prev)
                    if dv > vel_max[k].value:
                        vel_max[k] = Extreme(dv, el)
                    prev = Lk
                if path["L0r"] is not None:
                    l0r = [min(l0r[0], path["L0r"]), max(l0r[1], path["L0r"])]
    return stage_min, stage_max, vel_max, (None if rem is None else (l0r[0], l0r[1])), n


def population_layer(bp_path, b0: str, rem: Optional[str], y0: dict, s0: dict, c: float) -> dict[str, QuantityLayer]:
    """Extremes over U_BP = Theta x B0 x M_BP for SBP and DBP separately (each criterion depends on one q)."""
    states = [b0, *bp_path] + ([rem] if rem else [])
    out = {}
    for q in Q:
        pids = theta_params(states, q)
        boxes = [(m2get(p).interval[1], m2get(p).interval[2]) for p in pids]
        vertices = [dict(zip(pids, v)) for v in product(*boxes)] if pids else [{}]
        lo, hi = y0[q] - c * s0[q], y0[q] + c * s0[q]
        centre = m2get(LAW_CENTRE[q]).value

        def L0_points(ov, lo=lo, hi=hi, centre=centre, q=q):
            pts = {lo, hi}
            if lo < centre < hi:
                pts.add(centre)
            pts |= {x for x in _clamp_kinks(states, q, ov) if lo < x < hi}
            return sorted(pts)
        gammas = gamma_alternatives(states)
        other = y0["dbp" if q == "sbp" else "sbp"]
        smin, smax, vmax, l0r, n = _evaluate_q(bp_path, b0, rem, q, L0_points, vertices, gammas, other)
        layer = QuantityLayer(q, n, smin, smax, vmax, l0r)
        # deterministic interior check (golden-ratio sequence): any interior value beyond the vertex extremes is
        # adopted and flagged (exactness of vertex enumeration is not assumed silently)
        phi = (math.sqrt(5) - 1) / 2
        for j in range(1, N_INTERIOR + 1):
            fr = [((j * (m + 1) * phi) % 1.0) for m in range(len(pids) + 2)]
            ov = {p: b[0] + fr[m] * (b[1] - b[0]) for m, (p, b) in enumerate(zip(pids, boxes))}
            L0 = lo + fr[-1] * (hi - lo)
            g = gammas[int(fr[-2] * len(gammas)) % len(gammas)]
            s2 = _evaluate_q(bp_path, b0, rem, q, lambda _ov, L0=L0: [L0], [ov], [g], other)
            for k in range(3):
                for name, mine, theirs, better in (("stage_min", layer.stage_min, s2[0], lambda a, b: a < b - 1e-9),
                                                    ("stage_max", layer.stage_max, s2[1], lambda a, b: a > b + 1e-9),
                                                    ("vel_max", layer.vel_max, s2[2], lambda a, b: a > b + 1e-9)):
                    if better(theirs[k].value, mine[k].value):
                        mine[k] = theirs[k]
                        layer.interior_exceeded.append(f"{q}:{name}[k{k + 1}]")
            layer.n_evaluations += 1
        out[q] = layer
    return out


# --------------------------------------------------------------------------- exactness certificate (acceptance review R1)
# The vertex (corner) search is EXHAUSTIVE for a criterion functional g only under the conditions below
# (phase10_m5_acceptance_review.md §1.3). Interior sampling is a diagnostic and never establishes exhaustiveness.
#   * unchanged regimen (b_k == b_ref): g does not depend on treatment parameters;
#   * single nonzero regimen effect (the other state is "0"): F is non-decreasing in every Law value, Wald ratio and
#     gamma, monotone in the slope at fixed reference BP (also with the zero clamp), and g is monotone in L0;
#   * two nonzero effects: (C1) no component fall can reach zero anywhere in Theta x B0, (C2) r_lo <= 1 <= r_hi and
#     gamma_lo <= 1 <= gamma_hi, and a proven pair structure (no triple; or the other state's components are a subset
#     of, or disjoint from, the triple's components).
def _comps(state: str) -> frozenset:
    return frozenset(components(state))


def c2_holds() -> bool:
    _, rlo, rhi = m2get("WALD-ADDITIVITY").interval
    _, glo, ghi = m2get("TRIPLE-GAMMA").interval
    return rlo <= 1.0 <= rhi and glo <= 1.0 <= ghi


def c1_holds(states, q: str, L0_lo: float, L0_hi: float) -> tuple[bool, str]:
    """Exact check that no component fall t + s(L0 - centre) can reach zero on Theta x [L0_lo, L0_hi] (the fall is
    linear in t and bilinear in (s, L0), so its minimum over the box is at a vertex)."""
    qq = q.upper()
    centre = m2get(LAW_CENTRE[q]).value
    _, slo, shi = m2get(f"LAW-SLOPE-{qq}").interval
    for st in states:
        for comp, dose in components(st):
            _, tlo, _ = m2get(f"LAW-{qq}-{comp}-{dose.upper()}").interval
            m = min(tlo + s * (L0 - centre) for s in (slo, shi) for L0 in (L0_lo, L0_hi))
            if m <= 0.0:
                return False, f"{comp}-{dose} fall can reach zero (min {m:.3f} mmHg) within the baseline set"
    return True, "no component fall reaches zero"


def pair_structure_ok(x: str, y: str) -> bool:
    tx, ty = len(components(x)) == 3, len(components(y)) == 3
    if tx and ty:
        return x == y
    if not (tx or ty):
        return True
    t, o = (x, y) if tx else (y, x)
    return _comps(o) <= _comps(t) or not (_comps(o) & _comps(t))


def certify(x: str, y: str, q: str, L0_lo: float, L0_hi: float) -> tuple[bool, str]:
    """Is the vertex search exhaustive for the functional built from regimens x (stage k) and y (reference)?"""
    if x == y:
        return True, "regimen unchanged: functional independent of treatment parameters"
    if sum(s != "0" for s in (x, y)) <= 1:
        return True, "single nonzero regimen effect: coordinate-monotone, vertex-exact (also with zero clamp)"
    if not pair_structure_ok(x, y):
        return False, f"regimen pair {y}->{x} outside the proven structures"
    if not c2_holds():
        return False, "C2 failed: Wald or gamma range does not contain 1"
    ok, det = c1_holds([x, y], q, L0_lo, L0_hi)
    if not ok:
        return False, f"C1 failed: {det}"
    return True, "C1 (no zero clamp) and C2 hold: piecewise-multilinear, vertex-exact"


# --------------------------------------------------------------------------- individual layer (sensitivity only)
LETTERS = ("A", "B", "C", "D")


def class_vector(state: str) -> tuple[int, ...]:
    if state == "0":
        return (0, 0, 0, 0)
    ls = set(state.rstrip("2"))
    return tuple(1 if x in ls else 0 for x in LETTERS)


def heterogeneity_cov(scenario: str) -> list[list[float]]:
    if scenario == "H2":
        return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
    if scenario == "H3":
        ab, cd = uget("RHO_U_AB").value, uget("RHO_U_CD").value
        m = [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]
        m[0][1] = m[1][0] = ab
        m[2][3] = m[3][2] = cd
        return m
    raise ValueError(scenario)


def u_norm(scenario: str, state_k: str, state_ref: str) -> float:
    """sqrt(a' S a) for the U-coefficient of L(b_k) relative to L(b_ref) (telescoped; anchoring cancels)."""
    if scenario == "H0":
        return 0.0
    if scenario == "H1":                        # one persistent Z for any active regimen
        return abs((state_k != "0") - (state_ref != "0"))
    a = [x - y for x, y in zip(class_vector(state_k), class_vector(state_ref))]
    S = heterogeneity_cov(scenario)
    return math.sqrt(max(0.0, sum(a[i] * S[i][j] * a[j] for i in range(4) for j in range(4))))


def drift_variances(q: str) -> list[tuple[float, float]]:
    """[(tau2_low, tau2_high)] for k = 1..3 (the 52-week value is a bracket; never interpolated)."""
    qq = q.upper()
    return [uget(f"TAU2_{qq}_K{k}").bounds for k in (1, 2, 3)]


def drift_sd_stage(q: str, k: int) -> float:
    return math.sqrt(drift_variances(q)[k - 1][1])                  # worst case within the bracket


def drift_sd_increment(q: str, k: int) -> float:
    tv = drift_variances(q)
    hi_k = tv[k - 1][1]
    lo_prev = 0.0 if k == 1 else tv[k - 2][0]
    return math.sqrt(max(0.0, hi_k - lo_prev))                       # widest increment consistent with brackets


# --------------------------------------------------------------------------- lipids
def tier_regimen_alternatives(tiers) -> list[dict[int, str]]:
    used = sorted({t for t in tiers if t > 0})
    return [dict(zip(used, combo)) for combo in product(*[TIER_REGIMENS[t] for t in used])] if used else [{}]


def lipid_ratios(bp_path, statin_path, b0, t0, source: str, regimen_by_tier: dict[int, str],
                 extra_first_edges=frozenset()) -> dict[str, list[float]]:
    """Latent ratios R_k = L_k / L_0 for TC and HDL via the M2 code path; a tier's regimen alternative is selected by
    fixing all of that tier's regimen values (chosen source) to the selected regimen's value (M5 override hook)."""
    pre = "STELLAR" if source == "stellar" else "LABEL"
    ov = {}
    for tier, reg in regimen_by_tier.items():
        for q in ("TC", "HDL"):
            v = m2get(f"{pre}-{q}-{reg}").value
            for r in TIER_REGIMENS[tier]:
                ov[f"{pre}-{q}-{r}"] = v
    st = simulate(Baseline(150, 95, 100.0, 100.0), tuple(bp_path), tuple(statin_path), baseline_bp_state=b0,
                  baseline_statin_tier=t0, lipid_source=source, extra_first_edges=frozenset(extra_first_edges),
                  overrides=ov or None)
    return {"tc": [s.tc.point / 100.0 for s in st], "hdl": [s.hdl.point / 100.0 for s in st]}


def thresholds() -> dict[str, float]:
    return m1_bp_thresholds()


__all__ = ["certify", "c1_holds", "c2_holds", "pair_structure_ok",
           "latent_bp", "bp_falls", "theta_params", "gamma_alternatives", "population_layer", "QuantityLayer",
           "Extreme", "u_norm", "class_vector", "heterogeneity_cov", "drift_variances", "drift_sd_stage",
           "drift_sd_increment", "tier_regimen_alternatives", "lipid_ratios", "thresholds", "BP_STATES"]
