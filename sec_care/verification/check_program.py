"""Check-mode compilation of the M1 rules and M3 extensions for trajectory verification (Phase 10, Milestone 4).

The planner SEARCHES with the M1 rules (choice rules + integrity constraints). The verifier instead EVALUATES one
fixed trajectory supplied as facts. To identify *which* rule fails, at *which* stage or transition, every integrity
constraint ``:- body.`` of rules_temporal.lp and rules_m3_extensions.lp is rewritten mechanically (clingo AST) into

    m4_v(CID, (V1, ..., Vn)) :- body.

where CID indexes the constraint and V1..Vn are the variables of its positive body literals (their bindings give
the stage K, states S/T, values ...). The choice rules are removed (their obligations are restored in
rules_m4_verifier.lp). No rule body is changed, so a trajectory has no m4_v atom iff it satisfies every M1/M3
constraint (tested against the M1 solver). Every constraint must be mapped to a rule identifier in CONSTRAINT_MAP;
an unmapped constraint fails loudly. Research software - NOT for clinical use.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from clingo import Number, ast

from sec_care.knowledge.guidelines import RULES_PATH, rules_program

EXT_PATH = RULES_PATH.parent / "rules_m3_extensions.lp"
VERIFIER_LP = Path(__file__).resolve().parent / "rules_m4_verifier.lp"

# kinds
MISSING, STRUCTURAL, CONTRA, CONDITIONAL, MODEL, REQUIREMENT, BOUND, REMEDIATION, SCENARIO = (
    "missing_information", "structural", "clinical_contraindication", "conditional_restriction",
    "model_assumption", "escalation_requirement", "model_assumption_bound", "baseline_remediation",
    "scenario_definition")
# scopes: "stage" (binding K = stage), "transition" (K-1 -> K), "patient" (no stage), "remediation" (k0r -> k1)

# Printed (clingo-normalised) constraint text -> (rule id, kind, scope). Rule ids are the M1 registry ids
# (guidelines_validated.csv) where one exists; generic constraints are refined in verifier.py.
CONSTRAINT_MAP: dict[str, tuple[str, str, str]] = {
    "#false :- patient(P); always_required(V); not declared(P,V).": ("M1-INPUT-REQUIRED", MISSING, "patient"),
    "#false :- egfr_needed(P); not declared(P,egfr).": ("M1-INPUT-REQUIRED", MISSING, "patient"),
    "#false :- unknown(P,V); not resolved(P,V).": ("M1-UNKNOWN-UNRESOLVED", MISSING, "patient"),
    "#false :- patient(P); not has_baseline_bp(P).": ("M1-BASELINE-REQUIRED", MISSING, "patient"),
    "#false :- patient(P); not has_baseline_statin(P).": ("M1-BASELINE-REQUIRED", MISSING, "patient"),
    "#false :- bp_action(P,K,T); bp_action(P,(K-1),S); stage(K); not valid_bp_transition(S,T).":
        ("ST-BP-TRANSITION", STRUCTURAL, "transition"),
    "#false :- ckd_15to30(P); not declared(P,loop_dose).": ("R-CHLOR-CLICK", MISSING, "patient"),
    "#false :- ckd_15to30(P); not declared(P,aki).": ("R-CHLOR-CLICK", MISSING, "patient"),
    "#false :- bp_action(P,K,S); contains_class(S,ace_inhibitor); contains_class(S,arb).":
        ("C-DUAL-RAS", CONTRA, "stage"),
    "#false :- bb_use(P,K,X); not listed_bb(X).": ("ST-BB-UNLISTED-AGENT", STRUCTURAL, "stage"),
    "#false :- bb_use(P,K,X); bb_agent(X,nonselective); asthma(P).": ("C-BB-NONSEL-ASTHMA", CONTRA, "stage"),
    "#false :- metformin_at(P,K); stage(K); ckd_lt30(P).": ("C-MET-CKD-CONTRA", CONTRA, "stage"),
    "#false :- statin_at(P,K,T); stage(K); T > 0; statin_prohibited(P).": ("STATIN-PROHIBITED", CONTRA, "stage"),
    "#false :- bp_action(P,K,S); stage(K); state_forbidden(P,S).": ("CLASS-FORBIDDEN", CONTRA, "stage"),
    "#false :- bb_use(P,K,X); not compelling_cardiac_indication(P).": ("R-BB-FIRSTLINE", STRUCTURAL, "stage"),
    "#false :- bb_use(P,K,X); bb_agent(X,cardioselective); asthma(P); asthma_uncontrolled(P).":
        ("R-BB-CARDIOSEL-ASTHMA", CONDITIONAL, "stage"),
    "#false :- metformin_at(P,K); stage(K); dialysis(P).": ("R-MET-DIALYSIS", CONDITIONAL, "stage"),
    "#false :- metformin_at(P,K); stage(K); met_noinit_band(P); not on_metformin(P).":
        ("C-MET-CKD-NOINIT", CONDITIONAL, "stage"),
    "#false :- metformin_at(P,K); stage(K); not diabetic(P).": ("R-GLYC-NONDIAB", STRUCTURAL, "stage"),
    "#false :- alt3x(P); not scenario(P,alt,hard); not scenario(P,alt,warn).": ("R-STAT-ALT3X", MISSING, "patient"),
    "#false :- statin_at(P,K,2); stage(K); fibrate(P,fenofibrate); baseline_statin_tier(P,T0); T0 < 2.":
        ("R-STAT-FENO", CONDITIONAL, "stage"),
    "#false :- statfib_case(P); not scenario(P,statfib,maintain); not scenario(P,statfib,stepdown).":
        ("R-STAT-FENO", MISSING, "patient"),
    "#false :- statfib_case(P); scenario(P,statfib,maintain); statin_at(P,K,T); stage(K); T != 2.":
        ("R-STAT-FENO", SCENARIO, "stage"),
    "#false :- statfib_case(P); scenario(P,statfib,stepdown); statin_at(P,K,T); stage(K); T != 1.":
        ("R-STAT-FENO", SCENARIO, "stage"),
    '#false :- bp_action(P,1,"0"); stage2_trigger(P).': ("R-ESCAL-STAGE2", REQUIREMENT, "stage1"),
    '#false :- combo_indicated(P); baseline_bp_state(P,"0"); dual_available(P); bp_action(P,1,S); not dual_state(S).':
        ("R-ESCAL-COMBO", REQUIREMENT, "stage1"),
    '#false :- combo_indicated(P); baseline_bp_state(P,"0"); not dual_available(P); bp_action(P,1,S); not std_mono(S).':
        ("R-ESCAL-COMBO", REQUIREMENT, "stage1"),
    "#false :- life_on(P,(K-1),M); stage(K); not life_on(P,K,M).": ("R-LIFE-PERSIST", CONDITIONAL, "transition"),
    "#false :- statin_at(P,K,T); statin_at(P,(K-1),T0); stage(K); T < T0; not statin_prohibited(P); "
    "not statfib_stepdown(P).": ("R-STAT-MONO", CONDITIONAL, "transition"),
    "#false :- sbp(P,K,V); stage(K); V < 90000.": ("R-BP-FLOOR-S", BOUND, "stage"),
    "#false :- dbp(P,K,V); stage(K); V < 60000.": ("R-BP-FLOOR-D", BOUND, "stage"),
    "#false :- sbp(P,K,V); sbp(P,(K-1),U); stage(K); |(V-U)| > 25000.": ("R-VEL-SBP", BOUND, "transition"),
    "#false :- dbp(P,K,V); dbp(P,(K-1),U); stage(K); |(V-U)| > 15000.": ("R-VEL-DBP", BOUND, "transition"),
    "#false :- bmi(P,K,V); stage(K); V < 18500.": ("R-BMI-FLOOR", BOUND, "stage"),
    "#false :- bp_remediation(P,R); bp_action(P,1,T); not valid_bp_transition(R,T).":
        ("R-M3-BASELINE-REMEDIATION", REMEDIATION, "remediation"),
}


@dataclass(frozen=True)
class Constraint:
    cid: int
    text: str
    file: str
    line: int
    variables: tuple[str, ...]
    rule_id: str
    kind: str
    scope: str

    @property
    def location(self) -> str:
        return f"{self.file}:{self.line}"


class _Vars(ast.Transformer):
    def __init__(self) -> None:
        self.names: list[str] = []

    def visit_Variable(self, node):
        if node.name != "_" and node.name not in self.names:
            self.names.append(node.name)
        return node


def _is_constraint(st) -> bool:
    return (st.ast_type == ast.ASTType.Rule and st.head.ast_type == ast.ASTType.Literal
            and st.head.atom.ast_type == ast.ASTType.BooleanConstant and not st.head.atom.value)


def _compile(text: str, file: str, start_cid: int, constraints: list[Constraint], dropped: list[str]) -> list[str]:
    out: list[str] = []

    def cb(st):
        if st.ast_type == ast.ASTType.Program:
            return
        if st.ast_type == ast.ASTType.Rule and st.head.ast_type == ast.ASTType.Aggregate:
            dropped.append(f"{file}:{st.location.begin.line}: {st}")     # choice rule: trajectory given as facts
            return
        if _is_constraint(st):
            printed = str(st)
            if printed not in CONSTRAINT_MAP:
                raise RuntimeError(f"verifier: unmapped integrity constraint at {file}:{st.location.begin.line}: "
                                   f"{printed}")
            v = _Vars()
            for lit in st.body:
                if (lit.ast_type == ast.ASTType.Literal and lit.sign == ast.Sign.NoSign
                        and lit.atom.ast_type == ast.ASTType.SymbolicAtom):
                    v(lit)
            cid = start_cid + len(constraints)
            rid, kind, scope = CONSTRAINT_MAP[printed]
            constraints.append(Constraint(cid, printed, file, st.location.begin.line, tuple(v.names), rid, kind,
                                          scope))
            loc = st.location
            head_tuple = ast.Function(loc, "", [ast.Variable(loc, n) for n in v.names], False)
            head = ast.Literal(loc, ast.Sign.NoSign, ast.SymbolicAtom(
                ast.Function(loc, "m4_v", [ast.SymbolicTerm(loc, Number(cid)), head_tuple], False)))
            out.append(str(st.update(head=head)))
            return
        out.append(str(st))

    ast.parse_string(text, cb)
    return out


@dataclass(frozen=True)
class CheckProgram:
    text: str
    constraints: tuple[Constraint, ...]
    dropped_choice_rules: tuple[str, ...]

    def constraint(self, cid: int) -> Constraint:
        return self.constraints[cid]


@lru_cache(maxsize=1)
def check_program() -> CheckProgram:
    constraints: list[Constraint] = []
    dropped: list[str] = []
    parts = _compile(rules_program(), "rules_temporal.lp", 0, constraints, dropped)
    parts += _compile(EXT_PATH.read_text(encoding="utf-8"), "rules_m3_extensions.lp", 0, constraints, dropped)
    unused = set(CONSTRAINT_MAP) - {c.text for c in constraints}
    if unused:
        raise RuntimeError(f"verifier: CONSTRAINT_MAP entries not present in the rules: {sorted(unused)}")
    text = "\n".join(parts) + "\n" + VERIFIER_LP.read_text(encoding="utf-8")
    return CheckProgram(text, tuple(constraints), tuple(dropped))


__all__ = ["check_program", "CheckProgram", "Constraint", "CONSTRAINT_MAP", "MISSING", "STRUCTURAL", "CONTRA",
           "CONDITIONAL", "MODEL", "REQUIREMENT", "BOUND", "REMEDIATION", "SCENARIO"]
