"""Clinical knowledge registry and patient-fact encoding (Phase 10, Milestone 1).

* Loads and validates ``guidelines_validated.csv``, ``ddi_matrix.csv`` and ``references.csv``.
* Converts a patient profile into ASP facts using exact x1000 scaled-integer semantics
  (no silent rounding: values with more than 3 decimal places are rejected).
* Implements the tri-state missing-data contract (decision D-M1-MISSING-TRISTATE):
  every safety-relevant variable is a known value, a known absence (``False``), or ``UNKNOWN``.
  ``None`` means "not provided" and is a contract violation wherever the variable is relevant.
  An outcome-relevant ``UNKNOWN`` must be resolved by an explicit sensitivity branch,
  otherwise the profile is ``INSUFFICIENT_INFORMATION`` and no ASP facts are produced.

No treatment simulation, planning or solving lives here (Milestones 2-4).
Research software - NOT for clinical use.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable, Optional

from .ontology import BETA_BLOCKERS, BBSelectivity, BP_STATES, GLYC_TIERS, LIFESTYLE_COMPONENTS, STATIN_TIERS

KNOWLEDGE_DIR = Path(__file__).resolve().parent
RULES_PATH = KNOWLEDGE_DIR.parent / "rules" / "rules_temporal.lp"
SCALE = 1000

CATEGORIES = frozenset({
    "clinical_contraindication",
    "conditional_restriction",
    "conditional_restriction+model_assumption",
    "model_assumption",
    "structural",
    "review_flag",
    "superseded",
})
VERIFICATION_STATUSES = frozenset({
    "verified_primary_text",
    "partially_verified",
    "source_exists_claim_unverified",
    "model_assumption",
})
# A rule may only be called a clinical contraindication if its claim was (at least partly) verified.
CONTRAINDICATION_ALLOWED_STATUS = frozenset({"verified_primary_text", "partially_verified"})


# --------------------------------------------------------------------------- scaled integers
def to_scaled(value: float | int | str | Decimal, *, name: str = "value") -> int:
    """Exact x1000 conversion. Raises ValueError rather than rounding.

    ``Decimal(str(x))`` is used so that e.g. 5.001 -> 5001 exactly (no binary-float drift).
    """
    if isinstance(value, bool):
        raise ValueError(f"{name}: boolean is not a number")
    try:
        d = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{name}: not a number: {value!r}") from exc
    if not d.is_finite():
        raise ValueError(f"{name}: non-finite value {value!r}")
    scaled = d * SCALE
    if scaled != scaled.to_integral_value():
        raise ValueError(f"{name}={value!r} has more than 3 decimal places; refusing to round")
    return int(scaled)


# --------------------------------------------------------------------------- registry
@dataclass(frozen=True)
class Rule:
    rule_id: str
    category: str
    domain: str
    enforcement: str
    logic: str
    condition_scaled_x1000: str
    source_ids: tuple[str, ...]
    evidence_basis: str
    applicability: str
    verification_status: str
    verification_note: str
    decision_id: str

    @property
    def is_model_assumption(self) -> bool:
        return "model_assumption" in self.category or self.verification_status == "model_assumption"

    @property
    def is_superseded(self) -> bool:
        return self.category == "superseded"


def _read_csv(name: str) -> list[dict[str, str]]:
    with open(KNOWLEDGE_DIR / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_references() -> dict[str, dict[str, str]]:
    rows = _read_csv("references.csv")
    refs = {r["source_id"]: r for r in rows}
    if len(refs) != len(rows):
        raise ValueError("duplicate source_id in references.csv")
    return refs


def load_rules() -> dict[str, Rule]:
    refs = load_references()
    rules: dict[str, Rule] = {}
    for row in _read_csv("guidelines_validated.csv"):
        srcs = tuple(s for s in row["source_ids"].split(";") if s)
        rule = Rule(**{**row, "source_ids": srcs})
        if rule.rule_id in rules:
            raise ValueError(f"duplicate rule_id {rule.rule_id}")
        if rule.category not in CATEGORIES:
            raise ValueError(f"{rule.rule_id}: unknown category {rule.category!r}")
        if rule.verification_status not in VERIFICATION_STATUSES:
            raise ValueError(f"{rule.rule_id}: unknown verification_status {rule.verification_status!r}")
        missing = [s for s in srcs if s not in refs]
        if missing:
            raise ValueError(f"{rule.rule_id}: unknown source ids {missing}")
        if rule.category == "clinical_contraindication":
            if not srcs:
                raise ValueError(f"{rule.rule_id}: clinical contraindication without a source")
            if rule.verification_status not in CONTRAINDICATION_ALLOWED_STATUS:
                raise ValueError(f"{rule.rule_id}: clinical contraindication with unverified claim "
                                 f"({rule.verification_status}); reclassify as model assumption")
        if not rule.verification_note.strip():
            raise ValueError(f"{rule.rule_id}: empty verification note")
        if not rule.decision_id.strip():
            raise ValueError(f"{rule.rule_id}: missing decision_id (use 'spec' or a D-* id)")
        rules[rule.rule_id] = rule
    return rules


def load_ddi() -> list[dict[str, str]]:
    return _read_csv("ddi_matrix.csv")


# --------------------------------------------------------------------------- tri-state contract
class _Unknown:
    _inst = None

    def __new__(cls):
        if cls._inst is None:
            cls._inst = super().__new__(cls)
        return cls._inst

    def __repr__(self) -> str:
        return "UNKNOWN"


UNKNOWN: Any = _Unknown()

# Branch keys and allowed values (strings; emitted as ASP strings).
BRANCH_VALUES: dict[str, tuple[str, ...]] = {
    "k_band": ("lt3_5", "from3_5to5_0", "gt5_0"),
    "egfr_band": ("gt45", "from30to45", "from15to30", "lt15"),
    "click_loop": ("eligible", "excluded"),
    "aki": ("yes", "no"),
    "dialysis": ("yes", "no"),
    "fibrate": ("gemfibrozil", "fenofibrate"),
    "alt3x": ("yes", "no"),
    "hepatic_failure": ("yes", "no"),
    "pregnant": ("yes", "no"),
    "stage2": ("yes", "no"),
    "combo": ("yes", "no"),
    "diabetic": ("yes", "no"),
    "metformin_status": ("on", "naive"),
    "asthma": ("yes", "no"),
    "asthma_control": ("controlled", "uncontrolled"),
    "compelling_indication": ("yes", "no"),
}
SCENARIO_VALUES: dict[str, tuple[str, ...]] = {
    "alt": ("hard", "warn"),           # D-M1-ALT-SENS
    "statfib": ("maintain", "stepdown"),  # D-M1-STATFIB-L3
}
FIBRATE_VALUES = ("none", "gemfibrozil", "fenofibrate")

# Engineering plausibility bounds for VALIDATED values (CR-7). Not clinical thresholds.
# Raw source codes (e.g. NHANES DBP 0 = inaudible) must be mapped to UNKNOWN at ingestion.
RANGES: dict[str, tuple[float, float]] = {
    "egfr": (0, 200), "potassium": (1.5, 9.0), "sbp": (50, 300), "dbp": (20, 200),
    "target_sbp": (50, 300), "bmi": (10, 100), "hba1c": (3, 20), "alt": (0, 10000),
    "alt_uln": (0.001, 500), "loop_dose_feq_mg": (0, 2000), "risk10_percent": (0, 100),
}


class InsufficientInformation(Exception):
    """Raised by ``to_facts`` when an outcome-relevant unknown has no branch (or a scenario is missing)."""

    def __init__(self, missing: list[str]):
        super().__init__("INSUFFICIENT_INFORMATION: " + ", ".join(missing))
        self.missing = missing


@dataclass(frozen=True)
class Readiness:
    status: str                       # "READY" | "INSUFFICIENT_INFORMATION"
    missing: tuple[str, ...] = ()     # "branch:<key>" or "scenario:<name>"
    warnings: tuple[str, ...] = ()
    statuses: tuple[tuple[str, str], ...] = ()   # (variable, known|unknown|not_needed)

    @property
    def ready(self) -> bool:
        return self.status == "READY"


def _is_unknown(v: Any) -> bool:
    return v is UNKNOWN


def _tri_ok(v: Any) -> bool:
    return v is True or v is False or _is_unknown(v)


@dataclass
class PatientProfile:
    """Baseline patient facts for the M1 rules (clinical units, unscaled).

    Tri-state fields: value / ``False`` (known absence) / ``UNKNOWN``. ``None`` = not provided.
    ``branches`` resolve outcome-relevant unknowns; ``scenarios`` select labelled analysis scenarios.
    """

    pid: str = "p"
    baseline_bp_state: Optional[str] = None
    baseline_statin_tier: Optional[int] = None
    baseline_lifestyle: tuple[str, ...] = ()
    # numeric (value | UNKNOWN | None)
    egfr: Any = None
    potassium: Any = None
    sbp0: Any = None
    dbp0: Any = None
    risk10_percent: Any = None
    risk10_unit: Optional[str] = None       # must be "percent" whenever a risk value is given (CR-6)
    target_sbp: Any = None
    hba1c: Any = None                       # optional supporting value for diabetes status
    alt: Any = None                         # U/L
    alt_uln: Any = None                     # U/L, patient-/lab-specific ULN (D-M1-D3; no default)
    loop_dose_feq_mg: Any = None            # 0 = known: no loop diuretic
    # tri-state booleans (True | False | UNKNOWN | None)
    diabetes_dx: Any = None
    pregnant: Any = None
    dialysis: Any = None
    aki_flag: Any = None
    acute_hepatic_failure: Any = None
    on_metformin: Any = None
    asthma: Any = None
    asthma_uncontrolled: Any = None
    compelling_cardiac_indication: Any = None
    fibrate: Any = None                     # "none" | "gemfibrozil" | "fenofibrate" | UNKNOWN (type unknown)
    branches: dict[str, str] = field(default_factory=dict)
    scenarios: dict[str, str] = field(default_factory=dict)
    # Optional externally supplied stage values (k -> value), used only by model-assumption bounds.
    sbp_stages: dict[int, float] = field(default_factory=dict)
    dbp_stages: dict[int, float] = field(default_factory=dict)
    bmi_stages: dict[int, float] = field(default_factory=dict)
    bb_use: tuple[tuple[int, str], ...] = ()  # (stage, agent)

    # ------------------------------------------------------------------ validation (contract violations)
    def _check_num(self, name: str, v: Any, rng: str | None = None) -> None:
        if v is None or _is_unknown(v):
            return
        if isinstance(v, bool):
            raise ValueError(f"{name}: boolean given for a numeric variable")
        to_scaled(v, name=name)
        lo, hi = RANGES[rng or name]
        if not (lo <= float(v) <= hi):
            raise ValueError(f"{name}={v!r} outside plausibility bounds [{lo}, {hi}]")

    def validate(self) -> None:
        if not isinstance(self.pid, str) or not self.pid.isidentifier() or not self.pid[0].islower():
            raise ValueError("pid must be a lowercase ASP constant")
        if self.baseline_bp_state is None or self.baseline_bp_state not in BP_STATES:
            raise ValueError(f"baseline_bp_state must be a known BP state, got {self.baseline_bp_state!r}")
        if self.baseline_statin_tier is None or self.baseline_statin_tier not in STATIN_TIERS:
            raise ValueError(f"baseline_statin_tier must be a known tier, got {self.baseline_statin_tier!r}")
        for m in self.baseline_lifestyle:
            if m not in LIFESTYLE_COMPONENTS:
                raise ValueError(f"unknown lifestyle component {m!r}")
        for name in ("egfr", "potassium", "target_sbp", "hba1c", "alt", "alt_uln", "loop_dose_feq_mg",
                     "risk10_percent"):
            self._check_num(name, getattr(self, name))
        self._check_num("sbp0", self.sbp0, "sbp")
        self._check_num("dbp0", self.dbp0, "dbp")
        if self.risk10_percent is not None and not _is_unknown(self.risk10_percent) and self.risk10_unit != "percent":
            raise ValueError("risk10_unit='percent' is required when a risk value is given (CR-6)")
        for name in ("diabetes_dx", "pregnant", "dialysis", "aki_flag", "acute_hepatic_failure", "on_metformin",
                     "asthma", "asthma_uncontrolled", "compelling_cardiac_indication"):
            v = getattr(self, name)
            if v is not None and not _tri_ok(v):
                raise ValueError(f"{name} must be True, False or UNKNOWN, got {v!r}")
        if self.fibrate is not None and not _is_unknown(self.fibrate) and self.fibrate not in FIBRATE_VALUES:
            raise ValueError(f"fibrate must be one of {FIBRATE_VALUES} or UNKNOWN")
        for k, v in self.branches.items():
            if k not in BRANCH_VALUES:
                raise ValueError(f"unknown branch key {k!r}")
            if v not in BRANCH_VALUES[k]:
                raise ValueError(f"invalid value {v!r} for branch {k!r}; allowed {BRANCH_VALUES[k]}")
        for k, v in self.scenarios.items():
            if k not in SCENARIO_VALUES or v not in SCENARIO_VALUES[k]:
                raise ValueError(f"invalid scenario {k}={v!r}")
        for _, agent in self.bb_use:
            if agent not in BETA_BLOCKERS:
                raise ValueError(f"unknown beta-blocker {agent!r}")
        for name, d, rng in (("sbp", self.sbp_stages, "sbp"), ("dbp", self.dbp_stages, "dbp"),
                             ("bmi", self.bmi_stages, "bmi")):
            if any(k not in (0, 1, 2, 3) for k in d):
                raise ValueError(f"{name}_stages keys must be in 0..3")
            if d and sorted(d) != list(range(min(d), max(d) + 1)):
                raise ValueError(f"{name}_stages must be contiguous (audit m4)")
            for k, v in d.items():
                self._check_num(f"{name}_stages[{k}]", v, rng)
        # relevance-dependent requirements and branch legality are checked in _analyse()
        self._analyse()

    # ------------------------------------------------------------------ relevance analysis
    def _analyse(self) -> tuple[list[str], list[str], dict[str, str]]:
        """Return (missing, warnings, statuses). Raises ValueError on contract violations."""
        need: dict[str, str] = {}          # branch key -> reason
        statuses: dict[str, str] = {}
        missing: list[str] = []
        warnings: list[str] = []
        br = self.branches

        def require(name: str, v: Any) -> None:
            if v is None:
                raise ValueError(f"{name} not provided: must be a value, False (known absence) or UNKNOWN")

        def status(var: str, v: Any, key: Optional[str], relevant: bool = True) -> None:
            if _is_unknown(v):
                if relevant:
                    statuses[var] = "unknown"
                    if key:
                        need[key] = var
                else:
                    statuses[var] = "not_needed"
            elif v is not None:
                statuses[var] = "known"

        # --- always-required variables
        for name in ("potassium", "pregnant", "diabetes_dx", "fibrate", "alt", "acute_hepatic_failure", "dialysis"):
            require(name, getattr(self, name))
        status("potassium", self.potassium, "k_band")
        status("pregnancy", self.pregnant, "pregnant")
        status("fibrate", self.fibrate, "fibrate")
        status("hepatic_failure", self.acute_hepatic_failure, "hepatic_failure")
        status("dialysis", self.dialysis, "dialysis")

        dial_possible = self.dialysis is True or (_is_unknown(self.dialysis) and br.get("dialysis") != "no")
        dial_certain = self.dialysis is True or br.get("dialysis") == "yes"
        if not dial_certain:
            require("egfr", self.egfr)
        if self.egfr is not None:
            status("egfr", self.egfr, "egfr_band", relevant=not dial_certain)
        if self.dialysis is True and self.egfr is not None and not _is_unknown(self.egfr) and float(self.egfr) >= 30:
            warnings.append("DIALYSIS-EGFR-NOT-USED: known dialysis with eGFR >= 30; eGFR value ignored")

        # possible eGFR bands (when not on dialysis)
        if dial_certain:
            bands: set[str] = set()
        elif _is_unknown(self.egfr):
            bands = {br["egfr_band"]} if "egfr_band" in br else set(BRANCH_VALUES["egfr_band"])
        else:
            e = float(self.egfr)
            bands = {"lt15" if e < 15 else "from15to30" if e < 30 else "from30to45" if e <= 45 else "gt45"}

        # --- CLICK inputs (only in the CLICK eGFR band)
        if "from15to30" in bands:
            require("loop_dose_feq_mg", self.loop_dose_feq_mg)
            require("aki_flag", self.aki_flag)
            status("loop_dose", self.loop_dose_feq_mg, "click_loop")
            status("aki", self.aki_flag, "aki")
        else:
            for var, v in (("loop_dose", self.loop_dose_feq_mg), ("aki", self.aki_flag)):
                if v is not None:
                    status(var, v, None, relevant=False)

        # --- diabetes / metformin
        hb_diab = self.hba1c is not None and not _is_unknown(self.hba1c) and float(self.hba1c) >= 6.5
        status("diabetes", self.diabetes_dx, "diabetic", relevant=not hb_diab)
        diab_possible = self.diabetes_dx is True or hb_diab or (_is_unknown(self.diabetes_dx) and br.get("diabetic") != "no")
        if diab_possible and "from30to45" in bands:
            require("on_metformin", self.on_metformin)
            status("metformin", self.on_metformin, "metformin_status")
        elif self.on_metformin is not None:
            status("metformin", self.on_metformin, None, relevant=False)

        # --- statins: ALT / ULN, fibrate scenario
        if _is_unknown(self.alt):
            alt3x_possible = br.get("alt3x") != "no"
        else:
            require("alt_uln", self.alt_uln)
            statuses["alt"] = "known"
            status("alt_uln", self.alt_uln, "alt3x")
            if _is_unknown(self.alt_uln):
                alt3x_possible = br.get("alt3x") != "no"
            else:
                alt3x_possible = to_scaled(self.alt) > 3 * to_scaled(self.alt_uln)
        if _is_unknown(self.alt):
            statuses["alt"] = "unknown"
            need["alt3x"] = "alt"
        if alt3x_possible and "alt" not in self.scenarios:
            missing.append("scenario:alt")
        feno_possible = self.fibrate == "fenofibrate" or (_is_unknown(self.fibrate) and br.get("fibrate") != "gemfibrozil")
        prohibited_certain = (self.fibrate == "gemfibrozil" or br.get("fibrate") == "gemfibrozil"
                              or self.acute_hepatic_failure is True or br.get("hepatic_failure") == "yes")
        if self.baseline_statin_tier == 2 and feno_possible and not prohibited_certain and "statfib" not in self.scenarios:
            missing.append("scenario:statfib")

        # --- escalation inputs (treatment-naive baseline only)
        if self.baseline_bp_state == "0":
            for name in ("sbp0", "dbp0", "risk10_percent"):
                require(name, getattr(self, name))
            vals = {"sbp0": (self.sbp0, 140), "dbp0": (self.dbp0, 90), "risk10": (self.risk10_percent, 10)}
            known_true = any(not _is_unknown(v) and float(v) >= t for v, t in vals.values())
            any_unknown = any(_is_unknown(v) for v, _ in vals.values())
            for var, (v, _) in vals.items():
                if not _is_unknown(v):
                    statuses[var] = "known"
            if any_unknown and not known_true:
                need["stage2"] = "stage2"
                for var, (v, _) in vals.items():
                    if _is_unknown(v) and var != "sbp0":
                        statuses[var] = "unknown"
            elif any_unknown:
                for var, (v, _) in vals.items():
                    if _is_unknown(v) and var != "sbp0":
                        statuses[var] = "not_needed"
            # combo
            if _is_unknown(self.sbp0):
                statuses["sbp0"] = "unknown"
                need["combo"] = "sbp0"
                if self.target_sbp is not None:
                    status("target_sbp", self.target_sbp, None, relevant=False)
            elif float(self.sbp0) < 160:
                require("target_sbp", self.target_sbp)
                status("target_sbp", self.target_sbp, "combo")
            elif self.target_sbp is not None:
                status("target_sbp", self.target_sbp, None, relevant=False)
        else:
            for var, v in (("sbp0", self.sbp0), ("dbp0", self.dbp0), ("risk10", self.risk10_percent),
                           ("target_sbp", self.target_sbp)):
                if v is not None:
                    statuses[var] = "known" if not _is_unknown(v) else "not_needed"

        # --- beta-blocker inputs (only when a beta-blocker is proposed)
        if self.bb_use:
            require("compelling_cardiac_indication", self.compelling_cardiac_indication)
            require("asthma", self.asthma)
            status("compelling_indication", self.compelling_cardiac_indication, "compelling_indication")
            status("asthma", self.asthma, "asthma")
            asthma_possible = self.asthma is True or (_is_unknown(self.asthma) and br.get("asthma") != "no")
            cardiosel = any(BETA_BLOCKERS[a] is BBSelectivity.CARDIOSELECTIVE for _, a in self.bb_use)
            if asthma_possible and cardiosel:
                require("asthma_uncontrolled", self.asthma_uncontrolled)
                status("asthma_control", self.asthma_uncontrolled, "asthma_control")

        # --- branch legality: every branch must resolve an outcome-relevant unknown
        for k in br:
            if k not in need:
                raise ValueError(f"branch {k!r} given without a corresponding outcome-relevant UNKNOWN")
        for k, var in need.items():
            if k not in br:
                missing.append(f"branch:{k}")
        return missing, warnings, statuses

    def readiness(self) -> Readiness:
        self.validate()
        missing, warnings, statuses = self._analyse()
        return Readiness("READY" if not missing else "INSUFFICIENT_INFORMATION",
                         tuple(sorted(set(missing))), tuple(warnings), tuple(sorted(statuses.items())))

    # ------------------------------------------------------------------ ASP facts
    def to_facts(self) -> str:
        """Render the profile as ASP facts (scaled x1000). Raises InsufficientInformation if not READY."""
        r = self.readiness()
        if not r.ready:
            raise InsufficientInformation(list(r.missing))
        p = self.pid
        out: list[str] = [f"patient({p}).", f'baseline_bp_state({p},"{self.baseline_bp_state}").',
                          f"baseline_statin_tier({p},{self.baseline_statin_tier})."]
        out += [f"status({p},{var},{st})." for var, st in r.statuses]
        dial_certain = self.dialysis is True or self.branches.get("dialysis") == "yes"
        numeric = {
            "potassium": self.potassium, "sbp0": self.sbp0, "dbp0": self.dbp0, "target_sbp": self.target_sbp,
            "risk10": self.risk10_percent, "hba1c": self.hba1c, "alt": self.alt, "alt_uln": self.alt_uln,
            "loop_dose_feq": self.loop_dose_feq_mg,
        }
        if not dial_certain:
            numeric["egfr"] = self.egfr
        elif self.dialysis is True and self.egfr is not None and not _is_unknown(self.egfr):
            numeric["egfr"] = self.egfr   # emitted only for the warning; egfr_eval/1 blocks its use
        for pred, val in numeric.items():
            if val is not None and not _is_unknown(val):
                out.append(f"{pred}({p},{to_scaled(val, name=pred)}).")
        flags = {
            "diabetes_dx": self.diabetes_dx, "pregnant": self.pregnant, "dialysis": self.dialysis,
            "aki_flag": self.aki_flag, "acute_hepatic_failure": self.acute_hepatic_failure,
            "on_metformin": self.on_metformin, "asthma": self.asthma,
            "asthma_uncontrolled": self.asthma_uncontrolled,
            "compelling_cardiac_indication": self.compelling_cardiac_indication,
        }
        out += [f"{pred}({p})." for pred, v in flags.items() if v is True]
        if self.fibrate in ("gemfibrozil", "fenofibrate"):
            out.append(f"fibrate({p},{self.fibrate}).")
        out += [f'assume({p},{k},"{v}").' for k, v in sorted(self.branches.items())]
        out += [f"scenario({p},{k},{v})." for k, v in sorted(self.scenarios.items())]
        out += [f"baseline_life_on({p},{m})." for m in self.baseline_lifestyle]
        for pred, d in (("sbp", self.sbp_stages), ("dbp", self.dbp_stages), ("bmi", self.bmi_stages)):
            out += [f"{pred}({p},{k},{to_scaled(v, name=pred)})." for k, v in sorted(d.items())]
        out += [f"bb_use({p},{k},{a})." for k, a in self.bb_use]
        return "\n".join(out) + "\n"


def rules_program() -> str:
    return RULES_PATH.read_text(encoding="utf-8")


def rule_ids_in_program(program: Optional[str] = None) -> set[str]:
    """Rule IDs mentioned in rules_temporal.lp comments/strings (for registry<->program coverage)."""
    text = program if program is not None else rules_program()
    return set(re.findall(r"\b((?:C|R|DDI|FLAG)-[A-Z0-9]+(?:-[A-Z0-9]+)*)\b", text))


__all__: Iterable[str] = (
    "Rule", "PatientProfile", "Readiness", "InsufficientInformation", "UNKNOWN", "BRANCH_VALUES",
    "SCENARIO_VALUES", "RANGES", "load_rules", "load_ddi", "load_references", "to_scaled",
    "rules_program", "rule_ids_in_program", "RULES_PATH", "SCALE", "GLYC_TIERS",
)
