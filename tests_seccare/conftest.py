"""Test-only Clingo harness for Milestone 1 rule tests (not the Milestone 4 verifier)."""
from __future__ import annotations

import sys
from pathlib import Path

import clingo
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sec_care.knowledge.guidelines import UNKNOWN, PatientProfile, rules_program  # noqa: E402,F401

PROGRAM = rules_program()

# Explicit, complete "reference" profile: every safety-relevant variable is a stated known value or
# known absence. Tests override fields; nothing is left to a silent default (D-M1-MISSING-TRISTATE).
REFERENCE = dict(
    baseline_bp_state="0", baseline_statin_tier=0,
    egfr=90, potassium=4.5, pregnant=False, dialysis=False, diabetes_dx=False, on_metformin=False,
    fibrate="none", alt=20, alt_uln=40, acute_hepatic_failure=False,
    sbp0=120, dbp0=75, risk10_percent=5, risk10_unit="percent", target_sbp=130,
    loop_dose_feq_mg=0, aki_flag=False, asthma=False, asthma_uncontrolled=False,
    compelling_cardiac_indication=False,
)


def make(**overrides) -> PatientProfile:
    d = dict(REFERENCE)
    d.update(overrides)
    return PatientProfile(**d)


def facts_of(profile_or_facts) -> str:
    if isinstance(profile_or_facts, PatientProfile):
        return profile_or_facts.to_facts()
    return profile_or_facts


def solve(profile=None, extra: str = "", *, project: str | None = None, limit: int = 0):
    """Return all (projected) stable models' shown atoms. `profile` may be a PatientProfile or raw facts."""
    args = [str(limit)]
    proj = ""
    if project:
        args.append("--project")
        proj = "".join(f"#project {p.strip()}." for p in project.split(";"))
    ctl = clingo.Control(args, logger=lambda code, msg: None)
    facts = facts_of(profile if profile is not None else make())
    ctl.add("base", [], PROGRAM + "\n" + facts + "\n" + extra + "\n" + proj)
    ctl.ground([("base", [])])
    models = []
    ctl.solve(on_model=lambda m: models.append(list(m.symbols(shown=True))))
    return models


def count(profile=None, extra: str = "", project: str = "bp_action/3") -> int:
    return len(solve(profile, extra, project=project))


def satisfiable(profile=None, extra: str = "") -> bool:
    return len(solve(profile, extra, limit=1)) > 0


def bp_breakdown(profile=None, extra: str = "") -> dict[str, int]:
    """BP path counts grouped by the Stage-1 state."""
    from sec_care.knowledge.ontology import BP_STATES
    out = {}
    for s in BP_STATES:
        n = count(profile, extra + f'\n:- not bp_action(p,1,"{s}").')
        if n:
            out[s] = n
    return out


def bp_paths(profile=None, extra: str = "") -> set[tuple[str, str, str]]:
    paths = set()
    for m in solve(profile, extra, project="bp_action/3"):
        d = {a.arguments[1].number: a.arguments[2].string for a in m if a.name == "bp_action"}
        paths.add((d[1], d[2], d[3]))
    return paths


def lipid_paths(profile=None, extra: str = "") -> set[tuple[int, int, int]]:
    out = set()
    for m in solve(profile, extra, project="statin_at/3"):
        d = {a.arguments[1].number: a.arguments[2].number for a in m if a.name == "statin_at"}
        out.add((d[1], d[2], d[3]))
    return out


def atoms(models, name: str) -> set:
    return {str(a) for m in models for a in m if a.name == name}
