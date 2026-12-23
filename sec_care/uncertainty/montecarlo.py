"""Optional Monte Carlo layer (Phase 10, Milestone 5, WP6; plan §5.5 item 2, D-M5-09). OFF by default.

Runs only when a MonteCarloSpec is passed AND every enabled component carries an explicit distributional
justification. Components not enabled are held at their nominal value (theta-hat, L0 = Y0, H0, D = 0, no visit
noise). Results are model probabilities under the declared distributions, with Monte Carlo standard errors;
they are not clinical probabilities. Pure Python, fixed seed. Research software - NOT for clinical use.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from sec_care.scm.parameters import get as m2get

from . import propagation as P
from .registry import uget

ALLOWED = {"theta": ("normal_ci", "uniform_ci"), "baseline_w": ("normal",), "drift": ("normal",),
           "heterogeneity": ("normal",), "visit_noise": ("normal",)}


@dataclass(frozen=True)
class Distribution:
    kind: str
    justification: str


@dataclass(frozen=True)
class MonteCarloSpec:
    components: dict = field(default_factory=dict)     # component -> Distribution
    n: int = 2000
    seed: int = 20261206
    scenario: str = "H1"                               # heterogeneity structure if 'heterogeneity' is enabled

    def validate(self) -> None:
        if not self.components:
            raise ValueError("Monte Carlo requires at least one explicitly justified component")
        for name, d in self.components.items():
            if name not in ALLOWED or not isinstance(d, Distribution) or d.kind not in ALLOWED[name]:
                raise ValueError(f"component {name!r}: allowed kinds {ALLOWED.get(name)}")
            if not d.justification or len(d.justification.strip()) < 20:
                raise ValueError(f"component {name!r}: an explicit distributional justification is required")
        if self.n < 100:
            raise ValueError("n >= 100 required")
        if self.scenario not in ("H1", "H2", "H3"):
            raise ValueError("scenario must be H1, H2 or H3")


@dataclass(frozen=True)
class MonteCarloResult:
    n: int
    seed: int
    components: tuple[tuple[str, str, str], ...]       # (component, kind, justification)
    p_latent_safety: float
    se_latent_safety: float
    p_latent_goal: float | None
    se_latent_goal: float | None
    p_observed_sbp3_le_target: float | None            # reading-level, only with visit_noise
    flags: tuple[str, ...] = ()
    label: str = "model probability under the declared distributions; not a clinical probability"


def _draw_theta(rng, pid, kind):
    v, lo, hi = m2get(pid).interval
    if kind == "uniform_ci":
        return rng.uniform(lo, hi)
    z = rng.gauss(0.0, 1.0)                            # split normal from the CI (asymptotic normality)
    return v + z * ((hi - v) if z > 0 else (v - lo)) / 1.959964


def run_monte_carlo(profile, baseline, traj, cfg, spec: MonteCarloSpec, target):
    spec.validate()
    rng = random.Random(spec.seed)
    b0, rem, path = profile.baseline_bp_state, traj.remediation, tuple(traj.bp_path)
    states = [b0, *path] + ([rem] if rem else [])
    pids = sorted(set(P.theta_params(states, "sbp") + P.theta_params(states, "dbp")))
    thr = P.thresholds()
    comp = spec.components
    sw = {q: math.sqrt(uget(f"SIGMA2_W_{q.upper()}").value) for q in P.Q}
    su = {"sbp": uget("SIGMA_U_SBP").value, "dbp": uget("SIGMA_U_DBP").value}
    ok_s = ok_g = ok_obs = 0
    for _ in range(spec.n):
        ov = {p: _draw_theta(rng, p, comp["theta"].kind) for p in pids} if "theta" in comp else None
        L0 = {q: float(getattr(baseline, f"{q}0")) - (rng.gauss(0, sw[q]) if "baseline_w" in comp else 0.0)
              for q in P.Q}
        U = None
        if "heterogeneity" in comp:
            if spec.scenario == "H1":
                z = rng.gauss(0, 1)
                U = {s: (su["sbp"] * z, su["dbp"] * z) for s in states if s != "0"}
            else:
                x = [rng.gauss(0, 1) for _ in range(4)]
                if spec.scenario == "H3":
                    ab, cd = uget("RHO_U_AB").value, uget("RHO_U_CD").value
                    x = [x[0], ab * x[0] + math.sqrt(1 - ab * ab) * x[1], x[2], cd * x[2] + math.sqrt(1 - cd * cd) * x[3]]
                U = {s: tuple(su[q] * sum(v * w for v, w in zip(P.class_vector(s), x)) for q in P.Q)
                     for s in states if s != "0"}
        D = None
        if "drift" in comp:
            D, acc = {}, [0.0, 0.0]
            for k in (1, 2, 3):
                for i, q in enumerate(P.Q):
                    acc[i] += rng.gauss(0, P.drift_sd_increment(q, k))
                D[k] = (acc[0], acc[1])
        lat = P.latent_bp(path, b0, rem, L0["sbp"], L0["dbp"], ov, U, D)
        safe = True
        for q, fl, vl in (("sbp", "R-BP-FLOOR-S", "R-VEL-SBP"), ("dbp", "R-BP-FLOOR-D", "R-VEL-DBP")):
            prev = lat[q]["L0"]
            for Lk in lat[q]["L"]:
                safe &= Lk >= thr[fl] and abs(Lk - prev) <= thr[vl]
                prev = Lk
        ok_s += safe
        if target is not None:
            ok_g += lat["sbp"]["L"][2] <= target
            if "visit_noise" in comp:
                ok_obs += lat["sbp"]["L"][2] + rng.gauss(0, sw["sbp"]) <= target
    n = spec.n
    se = lambda p: math.sqrt(p * (1 - p) / n)
    ps = ok_s / n
    pg = ok_g / n if target is not None else None
    po = ok_obs / n if (target is not None and "visit_noise" in comp) else None
    fl = ()
    if "heterogeneity" in comp:
        fl = ("RESPONSE_HETEROGENEITY_SENSITIVITY", "BELL_ABSTRACT_ONLY")
        if spec.scenario == "H3":
            fl += ("H3_AB_CORRELATION_FROM_ACEI_BETABLOCKER_PAIR", "TRANSFER_DICKERSON_CLASS_MISMATCH")
    return MonteCarloResult(n, spec.seed, tuple((k, d.kind, d.justification) for k, d in sorted(comp.items())),
                            ps, se(ps), pg, se(pg) if pg is not None else None, po, fl)


__all__ = ["MonteCarloSpec", "Distribution", "MonteCarloResult", "run_monte_carlo"]
