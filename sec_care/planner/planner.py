"""Sequential stepped-care planner (Phase 10, Milestone 3).

Pipeline (deterministic):
  1. readiness (M1 tri-state contract) -> INSUFFICIENT_INFORMATION if needed;
  2. M1-admissible BP plans (Clingo; M1 rules + M3 extensions) vs structural candidates -> rule-rejected
     alternatives with reasons. A contraindicated BASELINE regimen is remediated at week 0
     (R-M3-BASELINE-REMEDIATION): it never stays active until the 12-week checkpoint; stages 1-3 follow the
     canonical graph from the remediated regimen;
  3. M2 SCM predictions for every admissible BP plan; predicted stage values re-checked by M1 bounds
     (floors / velocity caps) -> bound-rejected alternatives with localised reasons;
  4. explicit lexicographic objective over feasible BP plans; lipid / glycemic / lifestyle selected by
     declared policies; 5. M4: each complete candidate trajectory is submitted to the independent verifier
     (sec_care.verification) in objective order; only VERIFIED trajectories are ranked and returned, with the report.
  If no plan survives, the result is classified: MODEL_SPECIFICATION_CONFLICT when M1's escalation-REQUIREMENT
  rules and M1's model-assumption bounds jointly eliminate every candidate although each alone leaves candidates
  (diagnosed by an explicit ablation probe that never produces a plan); otherwise NO_ADMISSIBLE_TRAJECTORY.

Objective (lexicographic, declared; no weights are invented):
  (i) SBP_3 point estimate <= target, (ii) conservative attainment (upper envelope <= target),
  (iii) if not attained: lowest predicted SBP_3, then lowest cumulative predicted SBP over the remediated
  baseline (if any) and k=1..3 (prevents 'delay treatment' plans when the target is unreachable),
  (iv) fewest drug classes then double doses at k=3, (v) earliest attainment stage, (vi) lowest cumulative
  treatment burden, (vii) fewest regimen changes (the mandatory week-0 remediation itself is not counted; a
  further change at k=1 is), (viii) lowest predicted SBP under the remediated regimen (BP coverage weeks 0-12),
  (ix) lexicographic state labels (tie-break for reproducibility).
Predictions are population-average model outputs, not individual clinical outcomes.
Research software - NOT for clinical use.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from typing import Optional

from sec_care.knowledge.guidelines import UNKNOWN, PatientProfile
from sec_care.knowledge.ontology import (BP_ADJACENCY, CLASS_LETTER, DUAL_STATES, LIFESTYLE_COMPONENTS, STAGE_WEEKS,
                                         STD_MONO, DrugClass)
from sec_care.scm import Baseline, simulate, to_m1_stage_values
from sec_care.scm.effects import Interval, lipid_effect

from . import m1_bridge as M1
from .action_space import (bp_burden, classify_bp, classify_glyc, classify_statin, remediation_targets,
                           structural_bp_plans)
from sec_care.verification import Trajectory, VerificationReport, VerifierConfig, diagnose_conflict, verify
from sec_care.verification.report import ConflictDiagnosis

DISCLAIMER = ("Research model output: population-average predicted biomarker changes under declared assumptions; "
              "not an individual clinical outcome or treatment recommendation.")
CONFLICT_NOTE = ("MODEL_SPECIFICATION_CONFLICT: provisional model-assumption rules contradict each other for this "
                 "input. This is NOT a finding of clinical infeasibility; neither rule was relaxed and no plan is "
                 "produced. The ablation used to identify the conflict is diagnostic only.")
REMEDIATION_FLAGS = ("BASELINE_REMEDIATED_AT_WEEK0", "REMEDIATION_STEADY_STATE_BY_STAGE1_ASSUMPTION")


@dataclass(frozen=True)
class PlannerConfig:
    target_sbp: Optional[float] = None          # default: profile.target_sbp (required for the BP objective)
    lipid_mode: str = "maintain"                # "maintain" | "target"
    tc_target_pct: Optional[float] = None       # e.g. -30.0 (% change of TC by k=3), required if lipid_mode="target"
    lipid_source: str = "stellar"               # M2 lipid source ("stellar" default | "label")
    remediate_baseline: bool = True             # R-M3-BASELINE-REMEDIATION (acts only when baseline BP state is forbidden)
    glyc_extended: bool = False                 # D1 sensitivity mode (10 sequences); default canonical 6
    lifestyle_path: Optional[tuple[tuple[str, ...], ...]] = None   # default: baseline lifestyle maintained
    top_n: int = 5
    verify_all: bool = False                    # M4: verify every candidate (default: in objective order until 1+top_n pass)


@dataclass(frozen=True)
class Remediation:
    """Week-0 replacement of a contraindicated baseline regimen (the corrected baseline)."""
    from_state: str
    to_state: str
    weeks: int                       # 0: executed at plan start, not at the 12-week checkpoint
    action: str
    sbp: Interval                    # predicted steady state under the remediated regimen (M2), before stage 1
    dbp: Interval
    model_flags: tuple[str, ...]


@dataclass(frozen=True)
class StagePlan:
    k: int
    weeks: int
    bp_state: str
    bp_action: str
    statin_tier: int
    statin_action: str
    glycemic: str
    glycemic_action: str
    lifestyle: tuple[str, ...]
    sbp: Interval
    dbp: Interval
    tc: Interval
    hdl: Interval
    model_flags: tuple[str, ...]


@dataclass(frozen=True)
class Candidate:
    bp_path: tuple[str, str, str]
    rank: int
    goal_met_point: bool
    goal_met_conservative: bool
    sbp3: Interval
    attainment_stage: Optional[int]
    burden_k3: tuple[int, int]
    cumulative_burden: int
    changes: int
    remediation: Optional[str] = None


@dataclass(frozen=True)
class Rejected:
    bp_path: tuple[str, str, str]
    stage: str          # "M1_RULES" | "M1_BOUNDS_ON_M2_PREDICTION" | "VERIFICATION_FAILED" (M4)
    reasons: tuple[str, ...]
    remediation: Optional[str] = None


@dataclass(frozen=True)
class ModelConflict:
    """Requirement rules x bound rules that jointly eliminate every candidate."""
    requirement_rules: tuple[str, ...]          # e.g. ("R-ESCAL-COMBO",)
    bound_rules: tuple[str, ...]                # e.g. ("R-VEL-SBP",)
    eliminated_by_bounds: tuple[Rejected, ...]  # every requirement-compliant plan, with localised bound reasons
    within_bounds_blocked_by_requirement: tuple[Rejected, ...]   # plans that satisfy the bounds but not the requirement
    note: str = CONFLICT_NOTE


@dataclass(frozen=True)
class Plan:
    status: str          # PLANNED | PLANNED_GOAL_NOT_MET | NO_ADMISSIBLE_TRAJECTORY | MODEL_SPECIFICATION_CONFLICT
                         # | VERIFICATION_FAILED | INSUFFICIENT_INFORMATION
    missing: tuple[str, ...] = ()
    bp_path: Optional[tuple[str, str, str]] = None
    statin_path: Optional[tuple[int, int, int]] = None
    glycemic_path: Optional[tuple[str, str, str]] = None
    lifestyle_path: Optional[tuple[tuple[str, ...], ...]] = None
    stages: tuple[StagePlan, ...] = ()
    target_sbp: Optional[float] = None
    alternatives: tuple[Candidate, ...] = ()
    rejected: tuple[Rejected, ...] = ()
    n_structural: int = 0
    n_m1_admissible: int = 0
    n_feasible: int = 0
    m1_review: tuple[str, ...] = ()
    m1_warnings: tuple[str, ...] = ()
    m1_assumptions: tuple[str, ...] = ()
    assumed_branches: tuple[str, ...] = ()
    policy_notes: tuple[str, ...] = ()
    remediation: Optional[Remediation] = None
    conflict: Optional[ModelConflict] = None
    verification: Optional[VerificationReport] = None   # M4 report of the selected trajectory
    verified: bool = False                              # True only if the M4 verifier returned VERIFIED
    n_verified: int = 0
    n_verification_failed: int = 0
    verifier_conflict: Optional[ConflictDiagnosis] = None   # M4 independent plan scan (infeasible cases)
    disclaimer: str = DISCLAIMER


# --------------------------------------------------------------------------- helpers
def _num(v) -> Optional[float]:
    return None if v is None or v is UNKNOWN else float(v)


def _forbidden(derived: set[str]) -> frozenset[DrugClass]:
    return frozenset(c for c in DrugClass if f"forbidden_class(p,{c.value})" in derived)


def _targets_from_asp(derived: set[str], baseline: str) -> set[str]:
    pre = f'remediation_target(p,"{baseline}","'
    return {a[len(pre):-2] for a in derived if a.startswith(pre)}


def attribute_rule_rejection(path, derived: set[str], baseline: str) -> tuple[str, ...]:
    """Name the M1 rule(s) that make a structural path inadmissible, from M1's own derived facts."""
    reasons: list[str] = []
    for k, s in enumerate(path, start=1):
        if f'state_forbidden(p,"{s}")' not in derived:
            continue
        for letter in s.rstrip("2"):
            c = CLASS_LETTER[letter]
            if f"forbidden_class(p,{c.value})" not in derived:
                continue
            if c in (DrugClass.ACE_INHIBITOR, DrugClass.ARB):
                if "hyperkalemia(p)" in derived:
                    reasons.append(f"k{k}:{s}:C-RAS-HYPERK")
                if "pregnant(p)" in derived:
                    reasons.append(f"k{k}:{s}:C-ACE-PREG")
            else:
                if "ckd_lt30(p)" in derived:
                    reasons.append(f"k{k}:{s}:C-HCTZ-CKD")
                    if "click_exclusion(p)" in derived:
                        reasons.append(f"k{k}:{s}:R-CHLOR-CLICK(excluded)")
    if path[0] == "0" and "stage2_trigger(p)" in derived:        # M1 rule has no baseline condition
        reasons.append("k1:0:R-ESCAL-STAGE2")
    if baseline == "0" and "combo_indicated(p)" in derived:
        if "dual_available(p)" in derived and path[0] not in DUAL_STATES:
            reasons.append(f"k1:{path[0]}:R-ESCAL-COMBO")
        if "dual_available(p)" not in derived and path[0] not in STD_MONO:
            reasons.append(f"k1:{path[0]}:R-ESCAL-COMBO(relaxed-to-monotherapy)")
    return tuple(dict.fromkeys(reasons)) or ("UNATTRIBUTED_M1_REJECTION",)


def classify_infeasibility(n_admissible: int, n_within_bounds_blocked_by_requirement: int) -> str:
    """No feasible plan: a MODEL_SPECIFICATION_CONFLICT iff requirement rules alone leave candidates
    (n_admissible > 0, all then rejected by bounds) AND bounds alone leave candidates (plans within bounds that
    only the requirement rules reject). Anything else is NO_ADMISSIBLE_TRAJECTORY."""
    return ("MODEL_SPECIFICATION_CONFLICT" if n_admissible > 0 and n_within_bounds_blocked_by_requirement > 0
            else "NO_ADMISSIBLE_TRAJECTORY")


def _bp_key(bp, states, target: float, remed_sbp: Optional[float]):
    r, path = bp[0], tuple(bp[1:])
    sbp3 = states[2].sbp
    met_p, met_c = sbp3.point <= target, sbp3.high <= target
    attain = next((s.k for s in states if s.sbp.point <= target), None)
    burden3 = bp_burden(path[2])
    cum = sum(sum(bp_burden(s)) for s in path)
    changes = sum(1 for a, b in zip(path, path[1:]) if a != b) + (1 if r is not None and r != path[0] else 0)
    exposure = sum(s.sbp.point for s in states) + (remed_sbp or 0.0)   # remediated baseline + k = 1..3
    key = (not met_p, not met_c, 0.0 if met_p else round(sbp3.point, 9), 0.0 if met_p else round(exposure, 9),
           burden3, attain or 4, cum, changes, round(remed_sbp or 0.0, 9), r or "", path)
    return key, Candidate(path, 0, met_p, met_c, sbp3, attain, burden3, cum, changes, r)


def _changes(seq, start) -> int:
    prev, n = start, 0
    for x in seq:
        n += x != prev
        prev = x
    return n


def _edges(r: Optional[str]) -> frozenset:
    """Stage-1 targets that M2 must accept beyond the canonical baseline edges (successors of the remediated regimen)."""
    return frozenset(BP_ADJACENCY[r]) if r is not None else frozenset()


def _sorted_bp(items):
    return sorted(items, key=lambda bp: (bp[0] or "", bp[1:]))


# --------------------------------------------------------------------------- planner
def plan(profile: PatientProfile, baseline: Baseline, config: PlannerConfig = PlannerConfig()) -> Plan:
    r = profile.readiness()
    if not r.ready:
        return Plan(status="INSUFFICIENT_INFORMATION", missing=r.missing)
    baseline.validate()
    if profile.baseline_bp_state == "0":
        for name, pv, bv in (("sbp0", profile.sbp0, baseline.sbp0), ("dbp0", profile.dbp0, baseline.dbp0)):
            if _num(pv) is not None and _num(pv) != float(bv):
                raise ValueError(f"{name}: PatientProfile ({pv}) and SCM Baseline ({bv}) disagree")
    target = config.target_sbp if config.target_sbp is not None else _num(profile.target_sbp)
    if target is None:
        raise ValueError("target_sbp is required for the planning objective (config or profile)")
    if config.lipid_mode not in ("maintain", "target"):
        raise ValueError("lipid_mode must be 'maintain' or 'target'")
    if config.lipid_mode == "target" and config.tc_target_pct is None:
        raise ValueError("tc_target_pct required when lipid_mode='target'")
    if profile.sbp_stages or profile.dbp_stages:
        raise ValueError("profile must not carry stage values: they are produced by the M2 SCM")

    modes = M1.mode_facts(config.remediate_baseline, config.glyc_extended)
    facts = profile.to_facts() + modes
    derived = M1.derived_facts(facts)
    b0, t0 = profile.baseline_bp_state, profile.baseline_statin_tier
    targets = remediation_targets(b0, _forbidden(derived)) if config.remediate_baseline else set()
    if targets != _targets_from_asp(derived, b0):
        raise RuntimeError("action-space isomorphism violated: Python and ASP remediation targets differ")

    structural = structural_bp_plans(b0, targets)
    admissible = M1.admissible_bp_plans(facts)
    if not admissible <= set(structural):
        raise RuntimeError("M1 admitted a plan outside the structural action space")
    rule_rejected = [bp for bp in structural if bp not in admissible]
    rejected: list[Rejected] = [Rejected(tuple(bp[1:]), "M1_RULES", attribute_rule_rejection(bp[1:], derived, b0), bp[0])
                                for bp in rule_rejected]

    def sim(bp, statin=None, **kw):
        return simulate(baseline, tuple(bp[1:]), statin or (t0,) * 3, baseline_bp_state=b0, baseline_statin_tier=t0,
                        lipid_source=config.lipid_source, extra_first_edges=_edges(bp[0]), **kw)

    remed_state = {}            # remediated regimen -> M2 steady state under it (the corrected baseline)
    for rt in sorted(targets):
        remed_state[rt] = sim((rt, rt, rt, rt))[0]

    keyed, sim_cache, bound_rej = [], {}, []
    for bp in _sorted_bp(admissible):
        st = sim(bp)
        vals = to_m1_stage_values(baseline, st)
        prof_v = M1.with_stage_values(profile, vals["sbp_stages"], vals["dbp_stages"])
        pin = M1.force(bp=bp[1:], remediation=bp[0])
        if not M1.models(prof_v.to_facts() + modes, pin, limit=1):
            rj = Rejected(tuple(bp[1:]), "M1_BOUNDS_ON_M2_PREDICTION",
                          tuple(M1.bound_violations(facts, bp[1:], vals["sbp_stages"], vals["dbp_stages"],
                                                    remediation=bp[0])) or ("UNATTRIBUTED_M1_BOUND_REJECTION",), bp[0])
            rejected.append(rj)
            bound_rej.append(rj)
            continue
        sim_cache[bp] = (st, vals)
        keyed.append(_bp_key(bp, st, target, remed_state[bp[0]].sbp.point if bp[0] else None))

    notes = ["glycemic: not optimised (no sourced effect model); least-change admissible sequence selected",
             "lifestyle: not optimised (no sourced effect model); baseline lifestyle maintained unless configured",
             f"objective: lexicographic BP objective vs target SBP {target} mmHg (no weights invented)"]
    if config.glyc_extended:
        notes.append("glycemic menu: EXTENDED 10-sequence sensitivity mode (model assumption, D1)")
    if targets:
        notes.append(f"contraindicated baseline BP regimen {b0}: remediated at WEEK 0 (not at the 12-week checkpoint) "
                     f"to one of {sorted(targets)}; stages 1-3 follow the canonical graph from the remediated regimen; "
                     "remediation steady state assumed reached by stage 1 (model assumptions)")
    rejected.sort(key=lambda x: (x.stage, x.remediation or "", x.bp_path))
    n_counts = dict(n_structural=len(structural), n_m1_admissible=len(admissible))

    # ---- lipid / glycemic / lifestyle domains (declared policies; independent of the BP choice)
    statin, glyc, life, g0 = _domain_policies(profile, facts, config, notes)
    vcfg = VerifierConfig(remediate_baseline=config.remediate_baseline, glyc_extended=config.glyc_extended,
                          lipid_source=config.lipid_source)

    def trajectory(bp, claimed=True):
        st = sim(bp, statin, lifestyle_path=life, glycemic_path=glyc)
        pred = tuple((s.sbp.point, s.dbp.point, s.tc.point, s.hdl.point) for s in st) if claimed else None
        return Trajectory(tuple(bp[1:]), statin, glyc, life, remediation=bp[0], claimed_predictions=pred,
                          producer="planner"), st

    if not keyed:
        return _infeasible(profile, baseline, facts, modes, derived, b0, rule_rejected, bound_rej, rejected, sim,
                           target, notes, n_counts, trajectory, vcfg)
    keyed.sort(key=lambda kc: kc[0])

    # ---- M4: every candidate is submitted to the independent verifier, in objective order; only verified
    #      candidates are ranked (filtering preserves the order, so lazy verification selects the same plan)
    verified: list[tuple[Candidate, object, VerificationReport]] = []
    n_failed = 0
    need = None if config.verify_all else 1 + config.top_n
    for _, c in keyed:
        if need is not None and len(verified) >= need:
            break
        bp = (c.remediation, *c.bp_path)
        traj, st = trajectory(bp)
        rep = verify(profile, baseline, traj, vcfg)
        if rep.status == "VERIFIED":
            verified.append((c, st, rep))
        else:
            n_failed += 1
            rejected.append(Rejected(c.bp_path, "VERIFICATION_FAILED",
                                     tuple(f"{v.where()}:{v.rule_id}" for v in rep.violations) or (rep.status,),
                                     c.remediation))
    n_unverified = len(keyed) - len(verified) - n_failed
    if config.verify_all:
        notes.append(f"verification: all {len(keyed)} candidates verified independently (M4)")
    else:
        notes.append(f"verification: candidates verified in objective order until {need} passed (M4); "
                     f"{n_unverified} lower-ranked candidates not submitted and not ranked")
    if not verified:
        return Plan(status="VERIFICATION_FAILED", target_sbp=target, rejected=tuple(rejected), n_feasible=len(keyed),
                    **n_counts, n_verification_failed=n_failed,
                    policy_notes=tuple(notes + ["no candidate passed independent verification; nothing was relaxed"]))
    ranked = [replace(c, rank=i + 1) for i, (c, _, _) in enumerate(verified)]
    best_c, st_final, report = ranked[0], verified[0][1], verified[0][2]
    best = best_c.bp_path

    remediation = None
    start_bp = b0
    if best_c.remediation is not None:
        rs = remed_state[best_c.remediation]
        remediation = Remediation(from_state=b0, to_state=best_c.remediation, weeks=0,
                                  action=classify_bp(b0, best_c.remediation), sbp=rs.sbp, dbp=rs.dbp,
                                  model_flags=tuple(sorted(set(rs.flags) | set(REMEDIATION_FLAGS))))
        start_bp = best_c.remediation
    stages = []
    prev = (start_bp, t0, g0)
    for s, gk, lk in zip(st_final, glyc, life):
        flags = set(s.flags) | (set(REMEDIATION_FLAGS) if remediation else set())
        stages.append(StagePlan(
            k=s.k, weeks=STAGE_WEEKS[s.k], bp_state=s.bp_state, bp_action=classify_bp(prev[0], s.bp_state),
            statin_tier=s.statin_tier, statin_action=classify_statin(prev[1], s.statin_tier),
            glycemic=gk, glycemic_action=classify_glyc(prev[2], gk), lifestyle=tuple(lk),
            sbp=s.sbp, dbp=s.dbp, tc=s.tc, hdl=s.hdl, model_flags=tuple(sorted(flags))))
        prev = (s.bp_state, s.statin_tier, gk)
    return Plan(
        status="PLANNED" if best_c.goal_met_point else "PLANNED_GOAL_NOT_MET",
        bp_path=best, statin_path=statin, glycemic_path=glyc, lifestyle_path=life, stages=tuple(stages),
        target_sbp=target, alternatives=tuple(ranked[1:1 + config.top_n]), rejected=tuple(rejected),
        n_feasible=len(keyed), **n_counts,
        m1_review=report.review_flags, m1_warnings=report.warnings,
        m1_assumptions=tuple(a for a in report.unresolved_assumptions if a.startswith("assumption(")),
        assumed_branches=report.assumed_branches, policy_notes=tuple(notes), remediation=remediation,
        verification=report, verified=True, n_verified=len(verified), n_verification_failed=n_failed)


def _domain_policies(profile, facts, config, notes):
    t0 = profile.baseline_statin_tier
    on_met = profile.on_metformin is True or profile.branches.get("metformin_status") == "on"
    g0 = "met" if on_met else "none"
    life = config.lifestyle_path or tuple(tuple(sorted(profile.baseline_lifestyle)) for _ in range(3))
    if len(life) != 3 or any(m not in LIFESTYLE_COMPONENTS for st in life for m in st):
        raise ValueError("lifestyle_path must give 3 stages of known components")
    life = tuple(tuple(x) for x in life)
    stat_adm = M1.admissible_statin_paths(facts)
    glyc_adm = M1.admissible_glyc_paths(facts)
    if not stat_adm or not glyc_adm:
        # the M1 program has no model at all (e.g. a contraindicated baseline without remediation): the
        # infeasibility cross-check then probes with the baseline lipid/glycemic regimen held constant
        notes.append("lipid/glycemic: no M1-admissible sequence (whole program unsatisfiable); infeasibility "
                     "cross-check uses the baseline regimens held constant")
        return (t0,) * 3, (g0,) * 3, life, g0
    if config.lipid_mode == "maintain":
        statin = min(stat_adm, key=lambda s: (_changes(s, t0), sum(s), s))
        notes.append("lipid: maintain policy (risk-based statin indication not encoded); least-change admissible "
                     "sequence")
    else:
        p0 = lipid_effect(t0, config.lipid_source).tc_pct
        rel = lambda a, b: ((1 + a / 100) / (1 + b / 100) - 1) * 100

        def lkey(s):
            pts = [rel(lipid_effect(t, config.lipid_source).tc_pct.point, p0.point) for t in s]
            hi3 = rel(lipid_effect(s[2], config.lipid_source).tc_pct.high, p0.high)
            met_p, met_c = pts[2] <= config.tc_target_pct, hi3 <= config.tc_target_pct
            attain = next((k for k, v in enumerate(pts, 1) if v <= config.tc_target_pct), 4)
            return (not met_p, not met_c, 0.0 if met_p else round(pts[2], 9), attain, sum(s), _changes(s, t0), s)
        statin = min(stat_adm, key=lkey)
        notes.append(f"lipid: target policy (TC change <= {config.tc_target_pct}% by k=3), lowest intensity first")
    glyc = min(glyc_adm, key=lambda g: (_changes(g, g0), sum({"none": 0, "met": 1}.get(x, 2) for x in g), g))
    return statin, glyc, life, g0


def _infeasible(profile, baseline, facts, modes, derived, b0, rule_rejected, bound_rej, rejected, sim, target, notes,
                n_counts, trajectory, vcfg) -> Plan:
    """No plan survives: separate a model-specification conflict (requirement rules x bounds) from genuine
    exhaustion of the admissible space. The ablation probe removes ONLY M1's escalation-requirement constraints,
    and only to test whether the bounds alone would leave candidates; it never yields a plan. The classification
    is then cross-checked by the M4 verifier's independent plan scan; a disagreement raises."""
    req = tuple(sorted(M1.REQUIREMENT_RULES))
    blocked_ok: list[Rejected] = []
    if bound_rej:                          # requirement-compliant plans exist and all fail the bounds
        for bp in rule_rejected:
            pin = M1.force(bp=bp[1:], remediation=bp[0])
            if not M1.models(facts, pin, limit=1, ablate=req):
                continue                   # rejected by some non-requirement rule as well
            vals = to_m1_stage_values(baseline, sim(bp))
            prof_v = M1.with_stage_values(profile, vals["sbp_stages"], vals["dbp_stages"])
            if M1.models(prof_v.to_facts() + modes, pin, limit=1, ablate=req):
                blocked_ok.append(Rejected(tuple(bp[1:]), "M1_RULES",
                                           attribute_rule_rejection(bp[1:], derived, b0), bp[0]))
    status = classify_infeasibility(n_counts["n_m1_admissible"], len(blocked_ok))
    probe = rule_rejected[0] if rule_rejected else None
    vdiag = diagnose_conflict(profile, baseline, trajectory(probe, claimed=False)[0], vcfg) if probe else None
    if vdiag is not None:
        if vdiag.n_verified_plans:
            raise RuntimeError("planner/verifier disagreement: the verifier found verified BP plans the planner missed")
        if vdiag.conflict != (status == "MODEL_SPECIFICATION_CONFLICT"):
            raise RuntimeError("planner/verifier disagreement on the model-specification conflict classification")
    conflict = None
    if status == "MODEL_SPECIFICATION_CONFLICT":
        rid = re.compile(r"R-ESCAL-[A-Z0-9]+")
        req_named = sorted({m for rj in blocked_ok for x in rj.reasons for m in rid.findall(x)})
        bound_named = sorted({x.split("@")[0] for rj in bound_rej for x in rj.reasons})
        conflict = ModelConflict(requirement_rules=tuple(req_named), bound_rules=tuple(bound_named),
                                 eliminated_by_bounds=tuple(bound_rej), within_bounds_blocked_by_requirement=tuple(blocked_ok))
        notes = notes + [CONFLICT_NOTE,
                         f"conflicting rules: requirement {req_named} vs model-assumption bounds {bound_named}; "
                         f"{len(bound_rej)} requirement-compliant plans violate the bounds on M2 predictions, "
                         f"{len(blocked_ok)} plans within the bounds violate only the requirement",
                         "M4 verifier plan scan agrees (independent classification)"]
    else:
        notes = notes + ["no BP plan is both M1-admissible and within M1 bounds on M2 predictions"]
        if vdiag is not None:
            notes.append("M4 verifier plan scan agrees: no BP plan verifies")
    return Plan(status=status, target_sbp=target, rejected=tuple(rejected), n_feasible=0, **n_counts,
                policy_notes=tuple(notes), conflict=conflict, verifier_conflict=vdiag)


__all__ = ["PlannerConfig", "Plan", "StagePlan", "Candidate", "Rejected", "Remediation", "ModelConflict", "plan",
           "attribute_rule_rejection", "classify_infeasibility", "DISCLAIMER", "CONFLICT_NOTE"]
