"""Minimal Clingo bridge used by the M3 planner to ENFORCE the M1 rules (Phase 10, Milestone 3).

Scope: admissible-set queries, deterministic consequences (derived facts) and per-trajectory verification.
It does not produce UNSAT certificates and does not evaluate PCE risk (Milestone 4).
Research software - NOT for clinical use.
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import clingo

from sec_care.knowledge.guidelines import PatientProfile, rules_program, to_scaled

EXT_PATH = Path(__file__).resolve().parents[1] / "rules" / "rules_m3_extensions.lp"


@lru_cache(maxsize=1)
def program() -> str:
    return rules_program() + "\n" + EXT_PATH.read_text(encoding="utf-8")


def mode_facts(remediate_baseline: bool, glyc_extended: bool) -> str:
    return ("planner_mode(remediate_baseline).\n" if remediate_baseline else "") + \
           ("planner_mode(glyc_extended).\n" if glyc_extended else "")


# Escalation-REQUIREMENT constraints of M1 (exact statements in rules_temporal.lp). Used ONLY by the diagnostic
# ablation probe that classifies a model-specification conflict; never used to produce a plan.
REQUIREMENT_RULES: dict[str, tuple[str, ...]] = {
    "R-ESCAL-STAGE2": (':- bp_action(P,1,"0"), stage2_trigger(P).',),
    "R-ESCAL-COMBO": (':- combo_indicated(P), baseline_bp_state(P,"0"), dual_available(P),\n'
                      '   bp_action(P,1,S), not dual_state(S).',
                      ':- combo_indicated(P), baseline_bp_state(P,"0"), not dual_available(P),\n'
                      '   bp_action(P,1,S), not std_mono(S).'),
}


@lru_cache(maxsize=8)
def ablated_program(rule_ids: tuple[str, ...]) -> str:
    """M1 + extensions with the named requirement constraints removed (diagnosis only). Fails loudly if a
    statement is not found exactly once, so a change to M1 cannot silently disable the diagnosis."""
    text = program()
    for rid in rule_ids:
        for stmt in REQUIREMENT_RULES[rid]:
            if text.count(stmt) != 1:
                raise RuntimeError(f"ablation: statement of {rid} not found exactly once in the M1 program")
            text = text.replace(stmt, f"% [ablated for diagnosis: {rid}]")
    return text


def _control(text: str, args: list[str]) -> clingo.Control:
    ctl = clingo.Control(args, logger=lambda c, m: None)
    ctl.add("base", [], text)
    ctl.ground([("base", [])])
    return ctl


def models(facts: str, extra: str = "", project: str | None = None, limit: int = 0,
           ablate: tuple[str, ...] = ()) -> list[list[clingo.Symbol]]:
    args = [str(limit)] + (["--project"] if project else [])
    proj = "".join(f"#project {p.strip()}." for p in project.split(";")) if project else ""
    prog = ablated_program(tuple(ablate)) if ablate else program()
    ctl = _control(prog + "\n" + facts + "\n" + extra + "\n" + proj, args)
    out: list[list[clingo.Symbol]] = []
    ctl.solve(on_model=lambda m: out.append(list(m.symbols(shown=True))))
    return out


def derived_facts(facts: str) -> set[str]:
    """Deterministic consequences of the patient facts (grounding-time facts), e.g. forbidden_class/2."""
    ctl = _control(program() + "\n" + facts, ["0"])
    return {str(a.symbol) for a in ctl.symbolic_atoms if a.is_fact}


def admissible_bp_paths(facts: str) -> set[tuple[str, str, str]]:
    res = set()
    for m in models(facts, project="bp_action/3"):
        d = {a.arguments[1].number: a.arguments[2].string for a in m if a.name == "bp_action"}
        res.add((d[1], d[2], d[3]))
    return res


def admissible_bp_plans(facts: str) -> set[tuple]:
    """Admissible (remediation, b1, b2, b3); remediation is None unless the baseline is remediated at week 0."""
    res = set()
    for m in models(facts, project="bp_action/3; bp_remediation/2"):
        d = {a.arguments[1].number: a.arguments[2].string for a in m if a.name == "bp_action"}
        r = next((a.arguments[1].string for a in m if a.name == "bp_remediation"), None)
        res.add((r, d[1], d[2], d[3]))
    return res


def admissible_statin_paths(facts: str) -> set[tuple[int, int, int]]:
    res = set()
    for m in models(facts, project="statin_at/3"):
        d = {a.arguments[1].number: a.arguments[2].number for a in m if a.name == "statin_at"}
        res.add((d[1], d[2], d[3]))
    return res


def admissible_glyc_paths(facts: str) -> set[tuple[str, str, str]]:
    res = set()
    for m in models(facts, project="glyc_at/3"):
        d = {a.arguments[1].number: a.arguments[2].name for a in m if a.name == "glyc_at"}
        res.add((d[1], d[2], d[3]))
    return res


def force(bp=None, statin=None, glyc=None, life=None, remediation=None) -> str:
    out = []
    if remediation is not None:
        out.append(f':- not bp_remediation(p,"{remediation}").')
    if bp:
        out += [f':- not bp_action(p,{k},"{s}").' for k, s in enumerate(bp, 1)]
    if statin:
        out += [f":- not statin_at(p,{k},{t})." for k, t in enumerate(statin, 1)]
    if glyc:
        out += [f":- not glyc_at(p,{k},{g})." for k, g in enumerate(glyc, 1)]
    if life is not None:
        for k, comps in enumerate(life, 1):
            for m in ("diet", "exercise", "sodium_smoking"):
                out.append(f":- {'not ' if m in comps else ''}life_on(p,{k},{m}).")
    return "\n".join(out)


def with_stage_values(profile: PatientProfile, sbp: dict[int, float], dbp: dict[int, float]) -> PatientProfile:
    return replace(profile, sbp_stages=dict(sbp), dbp_stages=dict(dbp))


def bound_violations(base_facts: str, bp_path, sbp: dict[int, float], dbp: dict[int, float],
                     remediation=None, ablate: tuple[str, ...] = ()) -> list[str]:
    """Localise which M1 model-assumption bound rejects a predicted trajectory, by probing the M1 rules with
    single-stage (floor-only) and adjacent-pair (velocity) value facts. Thresholds stay in M1.
    ``ablate`` is passed through only by the model-specification-conflict diagnosis."""
    reasons = []
    pin = force(bp=bp_path, remediation=remediation)
    for name, vals, floor_id, vel_id in (("sbp", sbp, "R-BP-FLOOR-S", "R-VEL-SBP"),
                                         ("dbp", dbp, "R-BP-FLOOR-D", "R-VEL-DBP")):
        fact = {k: f"{name}(p,{k},{to_scaled(vals[k])})." for k in (0, 1, 2, 3)}
        floor_ok = {0: True}                     # baseline (k=0) is not floor-constrained in M1
        for k in (1, 2, 3):
            floor_ok[k] = bool(models(base_facts, "\n".join((pin, fact[k])), limit=1, ablate=ablate))
            if not floor_ok[k]:
                reasons.append(f"{floor_id}@k{k}")
        for k in (1, 2, 3):                      # velocity only where both single values pass their floors
            if floor_ok[k] and floor_ok[k - 1]:
                pair = "\n".join((pin, fact[k], fact[k - 1]))
                if not models(base_facts, pair, limit=1, ablate=ablate):
                    reasons.append(f"{vel_id}@k{k}")
    return reasons


__all__ = ["program", "mode_facts", "models", "derived_facts", "admissible_bp_paths", "admissible_bp_plans",
           "admissible_statin_paths", "REQUIREMENT_RULES", "ablated_program",
           "admissible_glyc_paths", "force", "with_stage_values", "bound_violations"]
