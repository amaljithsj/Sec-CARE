"""M5 robustness analysis and classification (Phase 10, Milestone 5, WP4/WP5; plan rev 3.1 §6).

analyse(profile, baseline, trajectory) ->
  1. M4 verify() on the nominal trajectory. Its verdict is authoritative and is copied, never changed: if it is not
     VERIFIED, robustness is not evaluated and the M4 status is returned as the class.
  2. Population layer (BP): ROBUSTLY_VERIFIED iff every M1 safety bound (floors, velocity caps; thresholds read from
     the M1 rules) holds on the latent path for all of U_BP = Theta x B0 x M_BP, else UNCERTAINTY_SENSITIVE. Reported
     for each baseline multiplier c (default 1 and 2). BP goal: GOAL_ROBUST / GOAL_NOMINAL_ONLY / GOAL_NOT_MET.
  3. Cholesterol: no lipid bound exists in M1 and none is introduced. The configured TC % target is evaluated on the
     latent ratio R_3 over U_TC = lipid source x tier regimen (baseline TC cancels). Baseline TC/HDL uncertainty is
     used only for ABSOLUTE ranges.
  4. Individual-variability layer (sensitivity only, never changes a class): H1-H3 heterogeneity, drift D,
     observed-value (reading-level) ranges, tipping points.
  5. Optional Monte Carlo (montecarlo.py) only with explicitly justified distributions.
Every output is a model quantity under declared assumptions with population-average effects; it is not a
patient-specific causal effect, a clinical probability, or a statement of clinical effectiveness or infeasibility.
Research software - NOT for clinical use.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from sec_care.knowledge.guidelines import UNKNOWN, PatientProfile
from sec_care.scm import Baseline, simulate
from sec_care.scm.effects import lipid_effect
from sec_care.scm.parameters import get as m2get
from sec_care.verification import Trajectory, VerificationReport, VerifierConfig, verify

from . import propagation as P
from .registry import GRADE, load_sources, uget

DISCLAIMER = ("M5 uncertainty analysis: model quantities under declared, labelled assumptions; population-average "
              "treatment effects (ITE_EQUALS_CONDITIONAL_AVERAGE). Not a patient-specific causal effect, not a clinical "
              "probability, not a statement of clinical effectiveness or real-world infeasibility. The M4 verdict is "
              "authoritative and is not changed by this analysis.")
SCENARIOS = ("H1", "H2", "H3")


@dataclass(frozen=True)
class UncertaintyConfig:
    c_values: tuple[float, ...] = (1.0, 2.0)          # baseline-set multipliers (D-M5-18)
    m_occasions: int = 1                              # baseline BP occasions averaged (U-2)
    assume_occasion_independence: bool = False        # A-MU-IND: enables sigma_w / sqrt(m)
    target_sbp: Optional[float] = None                # default: profile.target_sbp
    tc_target_pct: Optional[float] = None             # TC % target (planner lipid_mode='target'); None = not configured
    lipid_source: str = "stellar"                     # nominal source (M2 default)
    c_u: float = 1.0                                  # heterogeneity set multiplier (declared, D-M5-18)
    c_D: float = 1.0                                  # drift set multiplier (declared, D-M5-18)
    include_drift: bool = True
    n_analytical: int = 1                             # n_A replicates per lipid sample
    m_samples: int = 1                                # lipid samples averaged
    assume_sample_independence: bool = False          # A-L-IND: enables lipid m_s scaling
    lipid_drift_g_max: Optional[float] = None         # ER-6: no default (sensitivity_range)
    statin_response_h_max: Optional[float] = None     # ER-6: no default (sensitivity_range)
    remediate_baseline: bool = True                   # passed to the M4 verifier (M3 mode)
    glyc_extended: bool = False


@dataclass(frozen=True)
class Criterion:
    name: str               # e.g. "R-BP-FLOOR-S@k2", "R-VEL-SBP@k1", "GOAL-SBP@k3"
    kind: str               # safety | goal
    threshold: float
    nominal: float
    worst: float
    holds_nominal: bool
    holds_robust: bool          # the vertex-search worst value satisfies the criterion
    worst_element: dict
    certified: bool = False     # vertex search proven exhaustive for this criterion (acceptance review R1)
    method: str = ""            # EXHAUSTIVE_VERTEX_CERTIFIED | VERTEX_APPROXIMATION
    certificate: str = ""       # reason


@dataclass(frozen=True)
class PopulationResult:
    c: float
    s0_sbp: float
    s0_dbp: float
    bp_class: str           # ROBUSTLY_VERIFIED | UNCERTAINTY_SENSITIVE | ROBUSTNESS_NOT_ESTABLISHED
    bp_goal_class: str      # GOAL_ROBUST | GOAL_NOMINAL_ONLY | GOAL_NOT_MET | ROBUSTNESS_NOT_ESTABLISHED | GOAL_NOT_CONFIGURED
    criteria: tuple[Criterion, ...]
    violated: tuple[str, ...]
    l0r_range_sbp: Optional[tuple[float, float]]
    n_evaluations: int
    interior_exceeded: tuple[str, ...]          # diagnostic only
    not_established: tuple[str, ...] = ()       # criteria holding at all evaluated points but not certified


@dataclass(frozen=True)
class IndividualResult:
    scenario: str
    sigma_u_sbp: float
    sigma_u_dbp: float
    c_u: float
    c_D: float
    drift_included: bool
    criteria: tuple[tuple[str, float, float, bool], ...]   # (criterion, population worst, individual worst, holds)
    sensitive_to: tuple[str, ...]
    tipping_sigma_u_safety: Optional[float]                # smallest SBP-scale sigma_u at which a safety bound fails
    tipping_sigma_u_goal: Optional[float]
    flags: tuple[str, ...]


@dataclass(frozen=True)
class LipidResult:
    tc_goal_class: str
    tc_pct_nominal: float
    tc_pct_range: tuple[float, float]                       # over U_TC (source x tier regimen)
    tc_pct_worst_element: dict
    cv_t_tc: float
    cv_t_hdl: float
    tc_abs: tuple[tuple[float, float], ...]                 # per stage k = 1..3 at c = max(c_values)
    hdl_abs: tuple[tuple[float, float], ...]
    tc_observed: tuple[tuple[float, float], ...]            # reading-level, secondary
    drift_and_response: str
    flags: tuple[str, ...]
    tc_goal_evidence_grade: str = ""                        # weakest status of the TC % values enumerated (R2)
    tc_absolute_evidence_grade: str = ""                    # + EuBIVAS TC CVs
    hdl_absolute_evidence_grade: str = ""                   # HDL % values + EuBIVAS HDL CVs


@dataclass(frozen=True)
class RobustnessReport:
    m4_status: str
    m4_report: VerificationReport
    nominal_class: Optional[str]                            # NOMINALLY_VERIFIED when M4 VERIFIED
    population: tuple[PopulationResult, ...] = ()
    individual: tuple[IndividualResult, ...] = ()
    observed_sbp: tuple[tuple[float, float], ...] = ()      # reading-level ranges (secondary, H0 + drift + w)
    lipids: Optional[LipidResult] = None
    evidence_grade_population: str = ""
    evidence_grade_individual: str = ""
    assumptions: tuple[str, ...] = ()
    flags: tuple[str, ...] = ()
    monte_carlo: Optional[object] = None
    method_notes: tuple[str, ...] = ()
    disclaimer: str = DISCLAIMER

    def bp_class(self, c: Optional[float] = None) -> str:
        if self.nominal_class is None:
            return self.m4_status
        pop = self.population if c is None else [p for p in self.population if p.c == c]
        classes = {p.bp_class for p in pop}
        for cls in ("UNCERTAINTY_SENSITIVE", "ROBUSTNESS_NOT_ESTABLISHED"):
            if cls in classes:
                return cls
        return "ROBUSTLY_VERIFIED"


# --------------------------------------------------------------------------- helpers
def _num(v) -> Optional[float]:
    return None if v is None or v is UNKNOWN else float(v)


def _grade(statuses) -> str:
    worst = min(statuses, key=lambda s: GRADE.get(s, 0))
    return worst


def _baseline_sd(cfg: UncertaintyConfig) -> tuple[dict, list[str]]:
    notes = []
    sw = {q: math.sqrt(uget(f"SIGMA2_W_{q.upper()}").value) for q in P.Q}
    if cfg.m_occasions < 1:
        raise ValueError("m_occasions must be >= 1")
    if cfg.m_occasions > 1 and cfg.assume_occasion_independence:
        notes.append(f"A-MU-IND assumed: s0 = sigma_w / sqrt({cfg.m_occasions})")
        return {q: v / math.sqrt(cfg.m_occasions) for q, v in sw.items()}, notes
    if cfg.m_occasions > 1:
        notes.append("m_occasions > 1 but A-MU-IND not assumed: no sqrt(m) scaling (s0 = sigma_w)")
    return sw, notes


def _cv_t(analyte: str, cfg: UncertaintyConfig) -> tuple[float, list[str]]:
    cvi, cva = uget(f"CV_I_{analyte}").value, uget(f"CV_A_{analyte}").value
    if cfg.n_analytical < 1 or cfg.m_samples < 1:
        raise ValueError("n_analytical and m_samples must be >= 1")
    var = cvi ** 2 + cva ** 2 / cfg.n_analytical
    notes = []
    if cfg.m_samples > 1 and cfg.assume_sample_independence:
        var /= cfg.m_samples
        notes.append(f"A-L-IND assumed for {analyte}: CV_T / sqrt({cfg.m_samples})")
    elif cfg.m_samples > 1:
        notes.append(f"m_samples > 1 but A-L-IND not assumed: no scaling ({analyte})")
    return math.sqrt(var) / 100.0, notes


# --------------------------------------------------------------------------- main entry
def analyse(profile: PatientProfile, baseline: Baseline, traj: Trajectory,
            config: UncertaintyConfig = UncertaintyConfig(), monte_carlo=None) -> RobustnessReport:
    vcfg = VerifierConfig(remediate_baseline=config.remediate_baseline, glyc_extended=config.glyc_extended,
                          lipid_source=config.lipid_source)
    m4 = verify(profile, baseline, traj, vcfg)
    if m4.status != "VERIFIED":
        return RobustnessReport(m4_status=m4.status, m4_report=m4, nominal_class=None,
                                flags=("ROBUSTNESS_NOT_EVALUATED_M4_NOT_VERIFIED",))
    baseline.validate()
    b0, t0, rem = profile.baseline_bp_state, profile.baseline_statin_tier, traj.remediation
    path = tuple(traj.bp_path)
    thr = P.thresholds()
    target = config.target_sbp if config.target_sbp is not None else _num(profile.target_sbp)
    y0 = {"sbp": float(baseline.sbp0), "dbp": float(baseline.dbp0)}
    s0, notes = _baseline_sd(config)
    nominal = P.latent_bp(path, b0, rem, y0["sbp"], y0["dbp"])
    assumptions = [
        "LATENT_PATH_VERIFICATION (D-M5-03): bounds and goals on latent usual BP; observed values secondary",
        "THETA_CI_BOX (§4.1): parameter uncertainty = CI box, shared by all stages; no joint coverage claim",
        "BASELINE_SET (§4.2): |L0 - Y0| <= c*s0, c a declared multiplier (not a confidence level)",
        "REMEDIATION_ANCHORING (A-REM): stages anchored on r; F referenced to L0; velocity k1 from L0",
        "SET_BASED_DEFAULT (§5.5): no distributions unless the optional Monte Carlo is configured",
    ] + notes
    flags = ["POPULATION_AVERAGE_EFFECT", "ITE_EQUALS_CONDITIONAL_AVERAGE", "TRANSFER_PROGRESS_POPULATION",
             "TRANSFER_MEASUREMENT_PROTOCOL"]
    ref_state = {1: b0, 2: path[0], 3: path[1]}
    interior_key = {"floor": "stage_min", "vel": "vel_max", "goal": "stage_max"}

    # ---- population layer per c
    pops = []
    worst_by_c, layers_by_c = {}, {}
    for c in config.c_values:
        layers = P.population_layer(path, b0, rem, y0, s0, c)
        layers_by_c[c] = layers
        crit = []

        def cert(q, x, y, kind, k, lay=layers):
            lo, hi = y0[q] - c * s0[q], y0[q] + c * s0[q]
            ok, why = P.certify(x, y, q, lo, hi)
            key = f"{q}:{interior_key[kind]}[k{k}]"
            if ok and key in lay[q].interior_exceeded:     # would indicate an implementation defect
                ok, why = False, "certificate contradicted by interior diagnostic"
                flags.append("CERTIFICATE_CONTRADICTED_BY_INTERIOR_DIAGNOSTIC")
            return ok, ("EXHAUSTIVE_VERTEX_CERTIFIED" if ok else "VERTEX_APPROXIMATION"), why

        for q, floor_id, vel_id in (("sbp", "R-BP-FLOOR-S", "R-VEL-SBP"), ("dbp", "R-BP-FLOOR-D", "R-VEL-DBP")):
            lay = layers[q]
            prev = nominal[q]["L0"]
            for k in range(3):
                nk = nominal[q]["L"][k]
                w = lay.stage_min[k]
                crit.append(Criterion(f"{floor_id}@k{k + 1}", "safety", thr[floor_id], nk, w.value,
                                      nk >= thr[floor_id], w.value >= thr[floor_id], w.element,
                                      *cert(q, path[k], b0, "floor", k + 1)))
                v = lay.vel_max[k]
                nv = abs(nk - prev)
                crit.append(Criterion(f"{vel_id}@k{k + 1}", "safety", thr[vel_id], nv, v.value,
                                      nv <= thr[vel_id], v.value <= thr[vel_id], v.element,
                                      *cert(q, path[k], ref_state[k + 1], "vel", k + 1)))
                prev = nk
        if target is not None:
            w = layers["sbp"].stage_max[2]
            n3 = nominal["sbp"]["L"][2]
            gc = Criterion("GOAL-SBP@k3", "goal", target, n3, w.value, n3 <= target, w.value <= target, w.element,
                           *cert("sbp", path[2], b0, "goal", 3))
            crit.append(gc)
            if not gc.holds_nominal:
                goal = "GOAL_NOT_MET"
            elif not gc.holds_robust:
                goal = "GOAL_NOMINAL_ONLY"                       # concrete witness in U_BP
            else:
                goal = "GOAL_ROBUST" if gc.certified else "ROBUSTNESS_NOT_ESTABLISHED"
        else:
            goal = "GOAL_NOT_CONFIGURED"
        safety = [x for x in crit if x.kind == "safety"]
        violated = tuple(x.name for x in safety if not x.holds_robust)          # concrete witnesses
        unproven = tuple(x.name for x in crit if x.holds_robust and not x.certified)
        if violated:
            bp_cls = "UNCERTAINTY_SENSITIVE"
        elif all(x.certified for x in safety):
            bp_cls = "ROBUSTLY_VERIFIED"
        else:
            bp_cls = "ROBUSTNESS_NOT_ESTABLISHED"
        pops.append(PopulationResult(c, s0["sbp"], s0["dbp"], bp_cls, goal,
                                     tuple(crit), violated, layers["sbp"].l0r_range,
                                     sum(l.n_evaluations for l in layers.values()),
                                     tuple(layers["sbp"].interior_exceeded + layers["dbp"].interior_exceeded),
                                     unproven))
        worst_by_c[c] = crit
        if layers["sbp"].interior_exceeded or layers["dbp"].interior_exceeded:
            flags.append("NON_MONOTONE_EXTREME_FOUND_BY_INTERIOR_SAMPLING")

    # ---- individual layer (largest c), H1-H3 + drift
    cmax = max(config.c_values)
    crit = worst_by_c[cmax]
    indiv = []
    su = {"sbp": uget("SIGMA_U_SBP").value, "dbp": uget("SIGMA_U_DBP").value}
    uncertified = [x.name for x in crit if not x.certified]
    for sc in SCENARIOS:
        rows, sens, tip_s, tip_g = [], [], [], []
        for x in crit:
            rid, at = x.name.split("@k")
            k = int(at)
            q = "sbp" if ("-S@" in x.name or "SBP" in rid) else "dbp"
            if x.kind == "goal":
                q = "sbp"
            if rid.startswith("R-VEL"):
                nu = P.u_norm(sc, path[k - 1], ref_state[k])
                dsd = P.drift_sd_increment(q, k)
            else:
                nu = P.u_norm(sc, path[k - 1], b0)       # L_k relative to L0 (telescoped)
                dsd = P.drift_sd_stage(q, k)
            ub = config.c_u * su[q] * nu
            db = config.c_D * dsd if config.include_drift else 0.0
            if rid.startswith("R-BP-FLOOR"):
                ind = x.worst - ub - db
                holds = ind >= x.threshold
                margin = x.worst - x.threshold
            else:
                ind = x.worst + ub + db
                holds = ind <= x.threshold
                margin = x.threshold - x.worst
            rows.append((x.name, x.worst, ind, holds))
            if not holds:
                sens.append(x.name)
            scale = config.c_u * nu * (su[q] / su["sbp"])        # sigma_u on the SBP scale (DBP scaled by anchor ratio)
            tp = (0.0 if margin < 0 else (margin / scale if scale > 0 else math.inf))
            (tip_g if x.kind == "goal" else tip_s).append(tp)
        f = ["RESPONSE_HETEROGENEITY_SENSITIVITY", "BELL_ABSTRACT_ONLY", "EXTRAPOLATED_BEYOND_ACEI"]
        if config.include_drift:
            f += ["POSSIBLE_OVERLAP_U_DRIFT", "DRIFT_TIME_MAPPING_APPROX"]
        if sc == "H3":   # R3: Dickerson's A-B pair is ACEi-BETA-BLOCKER; Sec-CARE's B is an ARB
            f += ["H3_AB_CORRELATION_FROM_ACEI_BETABLOCKER_PAIR", "TRANSFER_DICKERSON_CLASS_MISMATCH"]
        if uncertified:  # individual bounds add to population extremes that are not proven exhaustive
            f += ["POPULATION_EXTREMES_NOT_CERTIFIED:" + ",".join(uncertified)]
        fin = lambda v: None if not v or min(v) == math.inf else min(v)
        indiv.append(IndividualResult(sc, su["sbp"], su["dbp"], config.c_u, config.c_D, config.include_drift,
                                      tuple(rows), tuple(sens), fin(tip_s), fin(tip_g), tuple(f)))

    # ---- observed (reading-level, secondary): latent range +- drift +- visit noise, SBP
    sw = math.sqrt(uget("SIGMA2_W_SBP").value)
    sbp_layer = layers_by_c[cmax]["sbp"]
    observed = tuple((sbp_layer.stage_min[k].value - config.c_D * P.drift_sd_stage("sbp", k + 1) - cmax * sw,
                      sbp_layer.stage_max[k].value + config.c_D * P.drift_sd_stage("sbp", k + 1) + cmax * sw)
                     for k in range(3))

    # ---- lipids
    lip = _lipids(profile, baseline, traj, config, cmax)
    flags += list(lip.flags)

    # ---- evidence grades
    m2_status = [m2get(p).verification_status for s in [b0, *path] + ([rem] if rem else [])
                 for q in P.Q for p in P.theta_params([s], q)]
    m5_pop = [uget("SIGMA2_W_SBP").verification_status, uget("SIGMA2_W_DBP").verification_status]
    m5_ind = m5_pop + [uget(x).verification_status for x in ("SIGMA_U_SBP", "SIGMA_U_DBP", "TAU2_SBP_K1")]
    method_notes = (
        "Population layer: exhaustive CORNER (vertex) enumeration of Theta x {B0 endpoints, Law centre, zero-clamp "
        "kinks} x gamma. A criterion is EXHAUSTIVE_VERTEX_CERTIFIED only if the corner search is proven exact for it "
        "(unchanged regimen; single nonzero regimen effect; or C1 no zero clamp + C2 Wald/gamma ranges contain 1 + a "
        "proven regimen-pair structure; acceptance review §1.3). Otherwise it is VERTEX_APPROXIMATION.",
        "ROBUSTLY_VERIFIED / GOAL_ROBUST require every relevant criterion to be certified; otherwise "
        "ROBUSTNESS_NOT_ESTABLISHED. UNCERTAINTY_SENSITIVE / GOAL_NOMINAL_ONLY rest on a concrete evaluated element "
        "of U_BP that violates the criterion (witness) and need no certificate.",
        f"Interior sampling ({P.N_INTERIOR} deterministic points) is a DIAGNOSTIC only: it never establishes "
        "robustness; an interior value beyond the corner extremes is adopted, flagged and blocks certification.",
        "Limitation: outside the certified conditions the true extreme can lie strictly inside the set (demonstrated: "
        "treated C -> CD, DBP 55, c = 2: corner max 66.6206 vs true max >= 66.6338 mmHg).",
        "Cholesterol: U_TC (source x tier regimen) is finite and fully enumerated (exhaustive by construction).",
    )
    rep = RobustnessReport(
        m4_status=m4.status, m4_report=m4, nominal_class="NOMINALLY_VERIFIED", population=tuple(pops),
        individual=tuple(indiv), observed_sbp=observed, lipids=lip,
        evidence_grade_population=_grade(m2_status + m5_pop or ["verified_primary_text"]),
        evidence_grade_individual=_grade(m2_status + m5_ind),
        assumptions=tuple(assumptions + list(m4.unresolved_assumptions)), flags=tuple(dict.fromkeys(flags)),
        method_notes=method_notes)
    if monte_carlo is not None:
        from .montecarlo import run_monte_carlo
        rep = RobustnessReport(**{**rep.__dict__, "monte_carlo": run_monte_carlo(profile, baseline, traj, config,
                                                                                    monte_carlo, target)})
    return rep


def _lipids(profile, baseline, traj, cfg: UncertaintyConfig, c: float) -> LipidResult:
    b0, t0, rem = profile.baseline_bp_state, profile.baseline_statin_tier, traj.remediation
    from sec_care.knowledge.ontology import BP_ADJACENCY
    edges = frozenset(BP_ADJACENCY[rem]) if rem else frozenset()
    nom = simulate(baseline, tuple(traj.bp_path), tuple(traj.statin_path), baseline_bp_state=b0,
                   baseline_statin_tier=t0, lipid_source=cfg.lipid_source, extra_first_edges=edges)
    r_nom_tc = [s.tc.point / float(baseline.tc0) for s in nom]
    r_nom_hdl = [s.hdl.point / float(baseline.hdl0) for s in nom]
    pct_nom = (r_nom_tc[2] - 1.0) * 100.0
    alts = []
    for src in ("stellar", "label"):
        for regs in P.tier_regimen_alternatives([t0, *traj.statin_path]):
            r = P.lipid_ratios(traj.bp_path, traj.statin_path, b0, t0, src, regs, edges)
            alts.append(({"source": src, "regimens": regs}, r))
    pcts = [((r["tc"][2] - 1.0) * 100.0, el) for el, r in alts]
    lo, hi = min(p for p, _ in pcts), max(p for p, _ in pcts)
    worst_el = max(pcts, key=lambda x: x[0])[1]
    if cfg.tc_target_pct is None:
        goal = "GOAL_NOT_CONFIGURED"
    elif pct_nom > cfg.tc_target_pct:
        goal = "GOAL_NOT_MET"
    else:
        goal = "GOAL_ROBUST" if hi <= cfg.tc_target_pct else "GOAL_NOMINAL_ONLY"
    cvt_tc, n1 = _cv_t("TC", cfg)
    cvt_hdl, n2 = _cv_t("HDL", cfg)
    flags = ["TRANSFER_HEALTHY_ADULTS", "TRANSFER_ANALYTICAL_PLATFORM", "EUBIVAS_PENDING_ER4"] + n1 + n2

    def absolute(y0, cv, which):
        L0 = (y0 / (1 + c * cv), y0 / (1 - c * cv))
        out = []
        for k in range(3):
            rs = [r[which][k] for _, r in alts] + [(r_nom_tc if which == "tc" else r_nom_hdl)[k]]
            out.append((L0[0] * min(rs), L0[1] * max(rs)))
        return tuple(out)
    tc_abs = absolute(float(baseline.tc0), cvt_tc, "tc")
    hdl_abs = absolute(float(baseline.hdl0), cvt_hdl, "hdl")
    tc_obs = tuple((a * (1 - c * cvt_tc), b * (1 + c * cvt_tc)) for a, b in tc_abs)
    if cfg.lipid_drift_g_max is None and cfg.statin_response_h_max is None:
        dr = "NOT_EVALUATED: no sourced lipid drift or statin response heterogeneity (ER-6); declare g_max / h_max"
    else:
        g = cfg.lipid_drift_g_max or 0.0
        h = cfg.statin_response_h_max or 0.0
        if g < 0 or h < 0:
            raise ValueError("g_max and h_max must be >= 0")
        # statin response factor scales the effect magnitude; drift factor scales the latent level
        cand = [(1 + (r["tc"][2] - 1) * (1 + sh * h)) * (1 + sg * g) for _, r in alts for sh in (-1, 1) for sg in (-1, 1)]
        lo3, hi3 = min(cand), max(cand)
        dr = (f"SENSITIVITY (user-declared, unsourced): g_max={g}, h_max={h}; TC % change at k3 in "
              f"[{(lo3 - 1) * 100:.2f}, {(hi3 - 1) * 100:.2f}] (does not change the TC goal class)")
        flags.append("LIPID_DRIFT_OR_RESPONSE_USER_DECLARED")
    from sec_care.scm.effects import TIER_REGIMENS
    tiers = sorted({t for t in [t0, *traj.statin_path] if t > 0})
    pct_status = {q: [m2get(f"{pre}-{q}-{r}").verification_status for pre in ("STELLAR", "LABEL")
                      for t in tiers for r in TIER_REGIMENS[t]] for q in ("TC", "HDL")}
    cv_status = {q: [uget(f"CV_I_{q}").verification_status, uget(f"CV_A_{q}").verification_status] for q in ("TC", "HDL")}
    g_goal = _grade(pct_status["TC"]) if tiers else "NOT_APPLICABLE_NO_STATIN"
    g_tc = _grade(pct_status["TC"] + cv_status["TC"])
    g_hdl = _grade(pct_status["HDL"] + cv_status["HDL"])
    return LipidResult(goal, pct_nom, (lo, hi), worst_el, cvt_tc, cvt_hdl, tc_abs, hdl_abs, tc_obs, dr,
                       tuple(dict.fromkeys(flags)), g_goal, g_tc, g_hdl)


def trajectory_from_plan(plan) -> Trajectory:
    """Build the M4/M5 trajectory from an M3 Plan (planner object duck-typed; no planner import)."""
    return Trajectory(tuple(plan.bp_path), tuple(plan.statin_path), tuple(plan.glycemic_path),
                      tuple(tuple(x) for x in plan.lifestyle_path),
                      remediation=plan.remediation.to_state if plan.remediation else None, producer="planner")


__all__ = ["analyse", "UncertaintyConfig", "RobustnessReport", "PopulationResult", "IndividualResult", "LipidResult",
           "Criterion", "trajectory_from_plan", "DISCLAIMER", "SCENARIOS"]
