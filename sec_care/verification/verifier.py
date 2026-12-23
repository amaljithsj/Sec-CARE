"""Independent temporal verifier for complete Sec-CARE trajectories (Phase 10, Milestone 4).

verify(profile, baseline, trajectory) evaluates ONE complete trajectory (week-0 remediation, if any, and weeks
12 / 24 / 52 in every domain) without using any planner result:

  1. input form (representable labels, 3 stages) and the M1 tri-state readiness contract;
  2. M2 SCM predictions recomputed from the baseline and the trajectory (claimed predictions are compared, never
     trusted);
  3. the M1 rules and M3 extensions in check mode (check_program.py): every integrity constraint becomes a named
     violation atom carrying its bindings, so a failure is reported with the rule id, the stage or transition and
     the offending states / values. Generic prohibitions are attributed to the causing M1 rule;
  4. status: INSUFFICIENT_INFORMATION (missing / unresolved inputs) > VERIFICATION_FAILED > VERIFIED, except that a
     trajectory whose only violations are escalation-requirement rules and model-assumption bounds is reported as
     MODEL_SPECIFICATION_CONFLICT when an independent scan of all BP plans (same other domains) shows that those
     two rule groups jointly eliminate every plan although each alone leaves plans. This is not a statement of
     clinical infeasibility and no rule is relaxed.

The verifier does not import the planner. Research software - NOT for clinical use.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Optional

import clingo

from sec_care.knowledge.guidelines import InsufficientInformation, PatientProfile, UNKNOWN, load_rules
from sec_care.knowledge.ontology import BP_ADJACENCY, BP_STATES, STAGE_WEEKS
from sec_care.scm import Baseline, simulate, to_m1_stage_values

from .check_program import BOUND, MISSING, REQUIREMENT, check_program
from .report import (CONFLICT_NOTE, INSUFFICIENT_INFORMATION, MODEL_SPECIFICATION_CONFLICT, VERIFICATION_FAILED,
                     VERIFIED, ConflictDiagnosis, StageCheck, TransitionCheck, VerificationReport, Violation)
from .trajectory import LETTER_CLASS, Trajectory, is_offgraph

REQUIREMENT_RULES = frozenset({"R-ESCAL-STAGE2", "R-ESCAL-COMBO"})
BOUND_RULES = frozenset({"R-BP-FLOOR-S", "R-BP-FLOOR-D", "R-VEL-SBP", "R-VEL-DBP", "R-BMI-FLOOR"})
VERIFIER_ASSUMPTIONS = (
    "VERIFY-BOUNDS-ON-M2-POINT-PREDICTIONS (M1 bounds evaluated on M2 point predictions; envelopes reported, not "
    "bound-checked; M5)",
    "VERIFY-POPULATION-AVERAGE-EFFECTS (M2 effects are population averages; ITE_EQUALS_CONDITIONAL_AVERAGE)",
)


@dataclass(frozen=True)
class VerifierConfig:
    remediate_baseline: bool = True     # M3 mode R-M3-BASELINE-REMEDIATION (model assumption)
    glyc_extended: bool = False         # M3 mode R-M3-GLYC-EXTENDED (model assumption)
    lipid_source: str = "stellar"
    tolerance: float = 1e-9             # claimed vs recomputed M2 predictions
    diagnose_conflicts: bool = True


@dataclass
class _Eval:
    violations: list[Violation] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    atoms: set[str] = field(default_factory=set)
    sims: Optional[list] = None
    remed_sim: Optional[object] = None
    targets: set[str] = field(default_factory=set)
    notes: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- helpers
def _classes(label: str) -> set[str]:
    if label in BP_STATES:
        return {c.value for c in BP_STATES[label].classes}
    return {LETTER_CLASS[c] for c in label} if is_offgraph(label) else set()


def _bp_action_type(src: str, dst: str) -> str:
    cs, cd = _classes(src), _classes(dst)
    dbl = lambda s: s in BP_STATES and BP_STATES[s].dose == "double"
    if src == dst:
        return "maintain"
    if not cs:
        return "initiate_dual" if len(cd) == 2 else "initiate"
    if not cd:
        return "discontinue"
    if cs == cd:
        return "titrate_up" if dbl(dst) and not dbl(src) else "titrate_down"
    if cs < cd:
        return "add_class_with_dose_reduction" if dbl(src) and not dbl(dst) else "add_class"
    return "switch"


def _num(v) -> Optional[float]:
    return None if v is None or v is UNKNOWN else float(v)


def _mode_facts(cfg: VerifierConfig) -> str:
    return ("planner_mode(remediate_baseline).\n" if cfg.remediate_baseline else "") + \
           ("planner_mode(glyc_extended).\n" if cfg.glyc_extended else "")


def _registry():
    return load_rules()


def _violation(rule_id: str, kind: str, stage, transition, detail: str, constraint: str) -> Violation:
    r = _registry().get(rule_id)
    if r is None:
        return Violation(rule_id, kind, stage, transition, detail, constraint)
    return Violation(rule_id, kind, stage, transition, detail, constraint, r.source_ids, r.verification_status,
                     r.decision_id)


def _sym(x: clingo.Symbol):
    if x.type == clingo.SymbolType.Number:
        return x.number
    if x.type == clingo.SymbolType.String:
        return x.string
    return str(x)


# --------------------------------------------------------------------------- core evaluation (no status logic)
def _evaluate(profile: PatientProfile, baseline: Baseline, traj: Trajectory, cfg: VerifierConfig) -> _Eval:
    ev = _Eval()
    errs = traj.malformed()
    if errs:
        ev.violations.append(Violation("V-INPUT-MALFORMED", "input", None, None, "; ".join(errs), "verifier"))
        return ev
    r = profile.readiness()                         # raises ValueError on a contract violation (bad profile)
    if not r.ready:
        ev.missing = list(r.missing)
        return ev
    try:
        baseline.validate()
    except InsufficientInformation as e:
        ev.missing = list(getattr(e, "missing", None) or ["baseline"])
        return ev
    if profile.baseline_bp_state == "0":
        for name, pv, bv in (("sbp0", profile.sbp0, baseline.sbp0), ("dbp0", profile.dbp0, baseline.dbp0)):
            if _num(pv) is not None and _num(pv) != float(bv):
                ev.violations.append(Violation("V-BASELINE-MISMATCH", "input_integrity", "k0", None,
                                               f"{name}: profile {pv} vs SCM baseline {bv}", "verifier"))
    b0, t0 = profile.baseline_bp_state, profile.baseline_statin_tier
    rem = traj.remediation

    # ---- M2 recomputation (independent of any producer's numbers)
    if not traj.offgraph_states():
        edges = frozenset(BP_ADJACENCY[rem]) if rem in BP_STATES else frozenset()
        try:
            ev.sims = simulate(baseline, traj.bp_path, traj.statin_path, baseline_bp_state=b0,
                               baseline_statin_tier=t0, lifestyle_path=traj.lifestyle_path,
                               glycemic_path=traj.glycemic_path, lipid_source=cfg.lipid_source,
                               extra_first_edges=edges)
            if rem is not None and rem in BP_STATES:
                ev.remed_sim = simulate(baseline, (rem,) * 3, (t0,) * 3, baseline_bp_state=b0,
                                        baseline_statin_tier=t0, lipid_source=cfg.lipid_source,
                                        extra_first_edges=frozenset({rem}))[0]
        except ValueError as e:
            ev.notes.append(f"M2 predictions not computed (trajectory outside the M2 structural domain: {e}); "
                            "value bounds not evaluated")
            ev.sims = None
    else:
        ev.notes.append("M2 predictions not computed (regimen outside the canonical state space); value bounds "
                        "not evaluated")

    # ---- claimed predictions: compared, never used
    if ev.sims is not None:
        claims = list(traj.claimed_predictions or ())
        for k, s in enumerate(ev.sims, 1):
            got = (s.sbp.point, s.dbp.point, s.tc.point, s.hdl.point)
            if claims and any(abs(a - b) > cfg.tolerance for a, b in zip(claims[k - 1], got)):
                ev.violations.append(Violation(
                    "V-M2-PREDICTION-MISMATCH", "input_integrity", f"k{k}", None,
                    f"claimed (SBP,DBP,TC,HDL)={tuple(round(x, 3) for x in claims[k - 1])} vs M2 "
                    f"{tuple(round(x, 3) for x in got)}", "sec_care/scm/model.py:simulate"))
        for name, d in (("sbp", profile.sbp_stages), ("dbp", profile.dbp_stages)):
            for k, v in d.items():
                ref = float(baseline.sbp0 if name == "sbp" else baseline.dbp0) if k == 0 else \
                    getattr(ev.sims[k - 1], name).point
                if abs(float(v) - ref) > 1e-3:
                    ev.violations.append(Violation("V-M2-PREDICTION-MISMATCH", "input_integrity", f"k{k}", None,
                                                   f"profile {name}_stages[{k}]={v} vs M2 {ref:.3f}",
                                                   "sec_care/scm/model.py:simulate"))

    # ---- M1 + M3 rules in check mode
    prof = replace(profile, sbp_stages={}, dbp_stages={})
    if ev.sims is not None:
        vals = to_m1_stage_values(baseline, ev.sims)
        prof = replace(prof, sbp_stages=vals["sbp_stages"], dbp_stages=vals["dbp_stages"])
    cp = check_program()
    ctl = clingo.Control(["2"], logger=lambda c, m: None)
    ctl.add("base", [], cp.text + "\n" + prof.to_facts() + traj.facts(profile.pid) + _mode_facts(cfg)
            + "#show ckd_lt30/1.\n#show dialysis/1.\n")
    ctl.ground([("base", [])])
    found: list[list[clingo.Symbol]] = []
    ctl.solve(on_model=lambda m: found.append(list(m.symbols(shown=True))))
    if len(found) != 1:
        raise RuntimeError(f"verifier: check program must have exactly one model for a fixed trajectory, got "
                           f"{len(found)}")
    syms = found[0]
    ev.atoms = {str(a) for a in syms}
    forbidden = {str(a.arguments[1]) for a in syms if a.name == "forbidden_class"}
    forbid_cause: dict[str, list[str]] = {}
    for a in syms:
        if a.name == "m4_forbid_cause":
            forbid_cause.setdefault(str(a.arguments[1]), []).append(a.arguments[2].string)
    statin_cause = sorted(a.arguments[1].string for a in syms if a.name == "m4_statin_cause")
    ev.targets = {a.arguments[2].string for a in syms if a.name == "remediation_target"}

    for a in sorted(syms, key=str):
        if a.name == "m4_v":
            c = cp.constraint(a.arguments[0].number)
            b = dict(zip(c.variables, (_sym(x) for x in a.arguments[1].arguments)))
            k = b.get("K")
            stage, trans = None, None
            if c.scope == "stage":
                stage = f"k{k}"
            elif c.scope == "stage1":
                stage = "k1"
            elif c.scope == "transition":
                src = "k0r" if (k == 1 and rem is not None and c.rule_id == "ST-BP-TRANSITION") else f"k{k - 1}"
                stage, trans = f"k{k}", (src, f"k{k}")
            elif c.scope == "remediation":
                stage, trans = "k1", ("k0r", "k1")
            for rid, detail in _refine(c, b, forbidden, forbid_cause, statin_cause, rem):
                ev.violations.append(_violation(rid, c.kind if rid == c.rule_id or c.kind == MISSING else
                                                _kind_of(rid, c.kind), stage, trans, detail, c.location))
        elif a.name == "m4_extra":
            rid, kind, st, det = a.arguments[0].string, _sym(a.arguments[1]), a.arguments[2], _sym(a.arguments[3])
            if st.type == clingo.SymbolType.Number:
                if st.number == 0 and rid == "R-M3-BASELINE-REMEDIATION":
                    stage, trans = ("k0r", ("k0", "k0r")) if rem is not None else ("k0", None)
                else:
                    stage, trans = f"k{st.number}", None
            else:
                stage, trans = None, None
            if rid == "ST-BP-STATE-SPACE" and st.type == clingo.SymbolType.Number and st.number == 0:
                stage, trans = "k0r", ("k0", "k0r")
            ev.violations.append(_violation(rid, kind, stage, trans, f"{kind}: {det}", "rules_m4_verifier.lp"))
            if kind == "remediation_target_forbidden":          # name the prohibition that makes R forbidden
                for cls in sorted(_classes(det) & forbidden):
                    for cause in sorted(forbid_cause.get(cls, ["M4-UNATTRIBUTED-PROHIBITION"])):
                        ev.violations.append(_violation(cause, _kind_of(cause, "clinical_contraindication"), stage,
                                                        trans, f"remediated regimen {det} contains {cls}, "
                                                        "prohibited for this patient", "rules_m4_verifier.lp"))
    if ev.sims is None and not ev.violations:
        ev.violations.append(Violation("V-M2-NOT-EVALUABLE", "input_integrity", None, None,
                                       "; ".join(ev.notes) or "M2 predictions unavailable", "verifier"))
    ev.violations = list(dict.fromkeys(ev.violations))
    return ev


def _kind_of(rule_id: str, default: str) -> str:
    r = _registry().get(rule_id)
    return r.category if r is not None else default


def _refine(c, b: dict, forbidden: set[str], forbid_cause: dict, statin_cause: list[str], rem) -> list[tuple[str, str]]:
    """Map a generic constraint binding to the specific rule(s) with a human-readable detail."""
    rid = c.rule_id
    if rid == "CLASS-FORBIDDEN":
        s = b["S"]
        out = []
        for cls in sorted(_classes(s) & forbidden):
            for cause in sorted(forbid_cause.get(cls, ["M4-UNATTRIBUTED-PROHIBITION"])):
                out.append((cause, f"regimen {s} contains {cls}, prohibited for this patient"))
        return out or [("M4-UNATTRIBUTED-PROHIBITION", f"regimen {s} forbidden without attributable class")]
    if rid == "STATIN-PROHIBITED":
        return [(cause, f"statin tier {b['T']} while statins are prohibited")
                for cause in (statin_cause or ["M4-UNATTRIBUTED-PROHIBITION"])]
    if rid == "ST-BP-TRANSITION":
        s, t = b["S"], b["T"]
        src = rem if (b.get("K") == 1 and rem is not None) else s
        if is_offgraph(s) or is_offgraph(t):
            return [("ST-BP-STATE-SPACE", f"BP {s}->{t}: no stepped-care edge for a non-canonical regimen")]
        if _classes(src) - _classes(t):
            return [("R-CLASS-PERSIST", f"BP {src}->{t} drops {sorted(_classes(src) - _classes(t))}")]
        if src == "0":
            return [("R-STAGE1-ENTRY", f"BP 0->{t}: no direct entry to a double-dose or triple state")]
        return [("ST-BP-ADJACENCY", f"BP {src}->{t} is not a stepped-care edge (one step per stage)")]
    if rid in ("R-VEL-SBP", "R-VEL-DBP"):
        return [(rid, f"|{b['V'] / 1000:.3f} - {b['U'] / 1000:.3f}| mmHg exceeds the per-stage cap")]
    if rid in ("R-BP-FLOOR-S", "R-BP-FLOOR-D", "R-BMI-FLOOR"):
        return [(rid, f"value {b['V'] / 1000:.3f} below the floor")]
    if rid == "R-M3-BASELINE-REMEDIATION":
        return [(rid, f"stage-1 regimen {b['T']} is not a stepped-care successor of the remediated regimen {b['R']}")]
    if rid in ("R-ESCAL-STAGE2", "R-ESCAL-COMBO"):
        return [(rid, f"stage-1 regimen {b.get('S', '0')} does not meet the escalation requirement")]
    if rid == "R-LIFE-PERSIST":
        return [(rid, f"lifestyle component {b['M']} adopted at k{b['K'] - 1} is abandoned at k{b['K']}")]
    if rid == "R-STAT-MONO":
        return [(rid, f"statin tier {b['T0']} -> {b['T']}: de-escalation not permitted")]
    if rid == "C-DUAL-RAS":
        return [(rid, f"regimen {b['S']} combines an ACE inhibitor and an ARB")]
    if c.kind == MISSING:
        return [(rid, f"unresolved or missing input {b.get('V', '')}".strip())]
    detail = ", ".join(f"{k}={v}" for k, v in b.items() if k != "P")
    return [(rid, detail)]


# --------------------------------------------------------------------------- conflict diagnosis
def diagnose_conflict(profile: PatientProfile, baseline: Baseline, traj: Trajectory,
                      cfg: VerifierConfig = VerifierConfig(), targets: Optional[set[str]] = None) -> ConflictDiagnosis:
    """Scan every structural BP plan (canonical graph from the baseline, or from each week-0 remediation target)
    with the trajectory's own lipid / glycemic / lifestyle parts, using the verifier's own evaluation."""
    if targets is None:
        targets = _evaluate(profile, baseline, traj, cfg).targets
    starts = sorted(targets) if targets else [None]
    plans = []
    for r in starts:
        s0 = r if r is not None else profile.baseline_bp_state
        for b1 in BP_ADJACENCY[s0]:
            for b2 in BP_ADJACENCY[b1]:
                for b3 in BP_ADJACENCY[b2]:
                    plans.append((r, b1, b2, b3))
    n_clean, a_set, b_set, req_named, bound_named = 0, [], [], set(), set()
    for p in plans:
        ev = _evaluate(profile, baseline, replace(traj, bp_path=p[1:], remediation=p[0], claimed_predictions=None), cfg)
        rules = {v.rule_id for v in ev.violations}
        if not rules and not ev.missing:
            n_clean += 1
        elif rules and rules <= BOUND_RULES:
            a_set.append(p)
            bound_named |= rules
        elif rules and rules <= REQUIREMENT_RULES:
            b_set.append(p)
            req_named |= rules
    conflict = n_clean == 0 and bool(a_set) and bool(b_set)
    return ConflictDiagnosis(conflict, tuple(sorted(req_named)), tuple(sorted(bound_named)), len(plans),
                             tuple(a_set), tuple(b_set), n_clean)


# --------------------------------------------------------------------------- public API
def verify(profile: PatientProfile, baseline: Baseline, traj: Trajectory,
           config: VerifierConfig = VerifierConfig()) -> VerificationReport:
    ev = _evaluate(profile, baseline, traj, config)
    missing = list(ev.missing) + [f"{v.rule_id}:{v.detail}" for v in ev.violations if v.kind == MISSING]
    rules = {v.rule_id for v in ev.violations}
    conflict = None
    if missing:
        status = INSUFFICIENT_INFORMATION
    elif not ev.violations:
        status = VERIFIED
    elif rules <= (REQUIREMENT_RULES | BOUND_RULES) and config.diagnose_conflicts:
        conflict = diagnose_conflict(profile, baseline, traj, config, ev.targets)
        status = MODEL_SPECIFICATION_CONFLICT if conflict.conflict else VERIFICATION_FAILED
    else:
        status = VERIFICATION_FAILED
    return _report(status, profile, traj, ev, missing, conflict, config)


def _pick(atoms: set[str], name: str) -> tuple[str, ...]:
    return tuple(sorted(a for a in atoms if a.startswith(name + "(")))


def _atoms_at(atoms: set[str], name: str, k: int) -> tuple[str, ...]:
    return tuple(sorted(a for a in atoms if a.startswith(f"{name}(") and f",{k}," in a))


def _report(status, profile, traj, ev: _Eval, missing, conflict, cfg) -> VerificationReport:
    b0, t0 = profile.baseline_bp_state, profile.baseline_statin_tier
    g0 = "met" if profile.on_metformin is True or profile.branches.get("metformin_status") == "on" else "none"
    l0 = tuple(sorted(profile.baseline_lifestyle))
    vio = tuple(ev.violations)
    by_stage = lambda st: tuple(sorted({f"{v.rule_id}: {v.detail}" for v in vio if v.stage == st and not v.transition}))
    by_trans = lambda a, b: tuple(sorted({f"{v.rule_id}: {v.detail}" for v in vio if v.transition == (a, b)}))
    stages, transitions = [], []
    if not traj.malformed() and not ev.missing:
        stages.append(StageCheck("k0", 0, b0, t0, g0, l0, None, None, None, None,
                                 "FAIL" if by_stage("k0") else "PASS", by_stage("k0"),
                                 _atoms_at(ev.atoms, "review", 0), _atoms_at(ev.atoms, "assumption", 0), (), ()))
        prev = ("k0", b0, t0, g0, l0)
        if traj.remediation is not None:
            rs = ev.remed_sim
            stages.append(StageCheck("k0r", 0, traj.remediation, t0, g0, l0, rs.sbp if rs else None,
                                     rs.dbp if rs else None, None, None, "FAIL" if by_stage("k0r") else "PASS",
                                     by_stage("k0r"), (), (), tuple(sorted(rs.params)) if rs else (),
                                     tuple(sorted(rs.flags)) if rs else ()))
            tv = by_trans("k0", "k0r")
            transitions.append(TransitionCheck("k0", "k0r", (b0, traj.remediation, _bp_action_type(b0, traj.remediation)),
                                               None, None, None, "FAIL" if tv else "PASS", tv))
            prev = ("k0r", traj.remediation, t0, g0, l0)
        for k in (1, 2, 3):
            s = ev.sims[k - 1] if ev.sims else None
            st = f"k{k}"
            bp, tier, g, life = traj.bp_path[k - 1], traj.statin_path[k - 1], traj.glycemic_path[k - 1], \
                tuple(sorted(traj.lifestyle_path[k - 1]))
            sv = by_stage(st)
            stages.append(StageCheck(st, STAGE_WEEKS[k], bp, tier, g, life, s.sbp if s else None, s.dbp if s else None,
                                     s.tc if s else None, s.hdl if s else None, "FAIL" if sv else "PASS", sv,
                                     _atoms_at(ev.atoms, "review", k), _atoms_at(ev.atoms, "assumption", k),
                                     tuple(sorted(s.params)) if s else (), tuple(sorted(s.flags)) if s else ()))
            tv = by_trans(prev[0], st)
            if prev[0] == "k0r":                  # value / lifestyle / statin transitions are measured from k0
                tv = tuple(sorted(set(tv) | set(by_trans("k0", st))))
            statin_act = "maintain" if tier == prev[2] else ("initiate" if prev[2] == 0 else "stop" if tier == 0 else
                                                             "escalate" if tier > prev[2] else "step_down")
            transitions.append(TransitionCheck(
                prev[0], st, (prev[1], bp, _bp_action_type(prev[1], bp)), (prev[2], tier, statin_act),
                (prev[3], g, "maintain" if g == prev[3] else "change"), (prev[4], life), "FAIL" if tv else "PASS", tv))
            prev = (st, bp, tier, g, life)

    reg = _registry()
    review = _pick(ev.atoms, "review")
    cited = {v.rule_id for v in vio} | {a.split('"')[1] for a in review if '"' in a}
    prov = tuple((rid, reg[rid].source_ids, reg[rid].verification_status, reg[rid].decision_id)
                 for rid in sorted(cited) if rid in reg)
    params = sorted({p for s in (ev.sims or []) for p in s.params} | (set(ev.remed_sim.params) if ev.remed_sim else set()))
    flags = sorted({f for s in (ev.sims or []) for f in s.flags} | (set(ev.remed_sim.flags) if ev.remed_sim else set()))
    assumptions = list(_pick(ev.atoms, "assumption")) + [f"M2:{f}" for f in flags] + list(VERIFIER_ASSUMPTIONS)
    if cfg.remediate_baseline and traj.remediation is not None:
        assumptions.append("MODE:R-M3-BASELINE-REMEDIATION (model assumption)")
    if cfg.glyc_extended:
        assumptions.append("MODE:R-M3-GLYC-EXTENDED (model assumption)")
    assumptions += [f"M1-RULE-MODEL-ASSUMPTION:{rid}" for rid, _, _, _ in prov if reg[rid].is_model_assumption]

    expl = [f"{status} ({traj.producer} trajectory): BP {('[' + traj.remediation + ' at week 0] ') if traj.remediation else ''}"
            f"{' -> '.join(traj.bp_path)}, statin {traj.statin_path}, glycemic {traj.glycemic_path}."]
    if status == INSUFFICIENT_INFORMATION:
        expl.append("Missing or unresolved inputs: " + ", ".join(missing))
    for v in vio:
        if v.kind != MISSING:
            expl.append(f"[{v.where()}] {v.rule_id}: {v.detail} ({v.constraint})")
    if status == MODEL_SPECIFICATION_CONFLICT:
        expl.append(CONFLICT_NOTE)
        expl.append(f"Conflicting rule groups: requirement {list(conflict.requirement_rules)} vs model-assumption "
                    f"bounds {list(conflict.bound_rules)} over {conflict.n_bp_plans} BP plans.")
    elif conflict is not None:
        expl.append("Requirement/bound violations only, but the plan scan found no joint elimination: "
                    "reported as a verification failure of this trajectory.")
    expl += ev.notes
    if status == VERIFIED:
        expl.append("All M1 rules, M3 extensions and verifier obligations hold at every stage and transition; "
                    "M2 predictions recomputed and consistent.")
    return VerificationReport(
        status=status, stages=tuple(stages), transitions=tuple(transitions), violations=vio,
        violated_rules=tuple(sorted({v.rule_id for v in vio})), rule_provenance=prov, m2_parameters=tuple(params),
        unresolved_assumptions=tuple(dict.fromkeys(assumptions)), review_flags=review,
        warnings=_pick(ev.atoms, "warning"), assumed_branches=_pick(ev.atoms, "assumed"),
        missing=tuple(missing), explanation=tuple(expl), conflict=conflict, producer=traj.producer)


__all__ = ["verify", "diagnose_conflict", "VerifierConfig", "REQUIREMENT_RULES", "BOUND_RULES"]
