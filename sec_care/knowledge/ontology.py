"""Intervention and drug ontologies for Sec-CARE (Phase 10, Milestone 1).

Single Python source of the action-space *definitions* (not of planning). Every structure here
mirrors research/clinical/clinical_guidelines_and_rules.md and
research/mathematics/action_space_combinatorics.md; the ASP program
sec_care/rules/rules_temporal.lp carries the same facts and tests_seccare/test_rules.py checks
that the two are identical (Clingo-Python isomorphism requirement, combinatorics spec Sec. 5).

Research software - NOT for clinical use.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping


# --------------------------------------------------------------------------- drug classes
class DrugClass(str, Enum):
    """First-line antihypertensive classes (2025 AHA/ACC, spec Sec. 2.1)."""

    ACE_INHIBITOR = "ace_inhibitor"  # A
    ARB = "arb"                      # B
    CCB = "ccb"                      # C (dihydropyridine)
    THIAZIDE = "thiazide"            # D (thiazide / thiazide-like)


CLASS_LETTER: Mapping[str, DrugClass] = MappingProxyType({
    "A": DrugClass.ACE_INHIBITOR,
    "B": DrugClass.ARB,
    "C": DrugClass.CCB,
    "D": DrugClass.THIAZIDE,
})

# Example agents per class exactly as listed in the spec (Sec. 2.1). Doses are descriptive only.
EXAMPLE_AGENTS: Mapping[DrugClass, tuple[str, ...]] = MappingProxyType({
    DrugClass.ACE_INHIBITOR: ("lisinopril 10-20 mg", "enalapril 10-20 mg"),
    DrugClass.ARB: ("losartan 50-100 mg", "valsartan 80-160 mg"),
    DrugClass.CCB: ("amlodipine 5-10 mg",),
    DrugClass.THIAZIDE: ("chlorthalidone 12.5-25 mg", "hydrochlorothiazide 25 mg"),
})

# Class-D agents distinguished at eGFR < 30 (C-HCTZ-CKD vs R-CHLOR-CLICK).
D_AGENTS: tuple[str, ...] = ("hctz", "chlorthalidone")


# --------------------------------------------------------------------------- BP state graph
@dataclass(frozen=True)
class BPState:
    label: str
    classes: frozenset[DrugClass]
    dose: str  # "none" | "standard" | "double"
    tier: str  # "untreated" | "mono" | "mono_double" | "dual" | "triple"


def _state(label: str, dose: str, tier: str) -> BPState:
    letters = label.rstrip("2") if label != "0" else ""
    return BPState(label, frozenset(CLASS_LETTER[c] for c in letters), dose, tier)


BP_STATES: Mapping[str, BPState] = MappingProxyType({s.label: s for s in (
    _state("0", "none", "untreated"),
    *(_state(x, "standard", "mono") for x in ("A", "B", "C", "D")),
    *(_state(x, "double", "mono_double") for x in ("A2", "B2", "C2", "D2")),
    *(_state(x, "standard", "dual") for x in ("AC", "AD", "BC", "BD", "CD")),
    *(_state(x, "standard", "triple") for x in ("ACD", "BCD")),
)})

STD_MONO: frozenset[str] = frozenset({"A", "B", "C", "D"})
DUAL_STATES: frozenset[str] = frozenset({"AC", "AD", "BC", "BD", "CD"})

# Stepped-care adjacency, spec Sec. 2.3 (verbatim).
BP_ADJACENCY: Mapping[str, tuple[str, ...]] = MappingProxyType({
    "0": ("0", "A", "B", "C", "D", "AC", "AD", "BC", "BD", "CD"),
    "A": ("A", "A2", "AC", "AD"),
    "B": ("B", "B2", "BC", "BD"),
    "C": ("C", "C2", "AC", "BC", "CD"),
    "D": ("D", "D2", "AD", "BD", "CD"),
    "A2": ("A2", "AC", "AD"),
    "B2": ("B2", "BC", "BD"),
    "C2": ("C2", "AC", "BC", "CD"),
    "D2": ("D2", "AD", "BD", "CD"),
    "AC": ("AC", "ACD"),
    "AD": ("AD", "ACD"),
    "BC": ("BC", "BCD"),
    "BD": ("BD", "BCD"),
    "CD": ("CD", "ACD", "BCD"),
    "ACD": ("ACD",),
    "BCD": ("BCD",),
})


# --------------------------------------------------------------------------- beta-blockers
class BBSelectivity(str, Enum):
    NONSELECTIVE = "nonselective"
    CARDIOSELECTIVE = "cardioselective"


# Lists exactly as in RECONCILIATION_REPORT.md Sec. 2.4 (C-BB-NONSEL-ASTHMA / R-BB-CARDIOSEL-ASTHMA).
# Beta-blockers are NOT part of the 16-state primary-hypertension action space.
BETA_BLOCKERS: Mapping[str, BBSelectivity] = MappingProxyType({
    "propranolol": BBSelectivity.NONSELECTIVE,
    "nadolol": BBSelectivity.NONSELECTIVE,
    "timolol": BBSelectivity.NONSELECTIVE,
    "sotalol": BBSelectivity.NONSELECTIVE,
    "labetalol": BBSelectivity.NONSELECTIVE,
    "carvedilol": BBSelectivity.NONSELECTIVE,  # spec: "mixed carvedilol"
    "bisoprolol": BBSelectivity.CARDIOSELECTIVE,
    "metoprolol_succinate": BBSelectivity.CARDIOSELECTIVE,
    "nebivolol": BBSelectivity.CARDIOSELECTIVE,
})


# --------------------------------------------------------------------------- lipid domain
STATIN_TIERS: Mapping[int, str] = MappingProxyType({
    0: "none",
    1: "moderate intensity (atorvastatin 10-20 mg or rosuvastatin 10 mg)",
    2: "high intensity (atorvastatin 40-80 mg or rosuvastatin 20-40 mg)",
})


# --------------------------------------------------------------------------- lifestyle domain
LIFESTYLE_COMPONENTS: tuple[str, ...] = ("diet", "exercise", "sodium_smoking")
LIFESTYLE_DESCRIPTIONS: Mapping[str, str] = MappingProxyType({
    "diet": "Dietary pattern optimisation (DASH / Mediterranean)",
    "exercise": "Aerobic physical exercise >= 150 min/week",
    "sodium_smoking": "Sodium restriction / smoking cessation",
})


# --------------------------------------------------------------------------- glycemic domain
GLYC_TIERS: tuple[str, ...] = ("none", "met", "met_sglt2i", "met_glp1ra")
METFORMIN_TIERS: frozenset[str] = frozenset({"met", "met_sglt2i", "met_glp1ra"})

# The 6 canonical diabetic sequences (combinatorics spec Sec. 3.2), keyed by the ids used in ASP.
GLYC_SEQUENCES: Mapping[int, tuple[str, str, str]] = MappingProxyType({
    1: ("none", "none", "none"),
    2: ("none", "none", "met"),
    3: ("none", "met", "met"),
    4: ("none", "met", "met_sglt2i"),
    5: ("none", "met", "met_glp1ra"),
    6: ("met", "met", "met"),
})


# --------------------------------------------------------------------------- horizon
STAGES: tuple[int, ...] = (1, 2, 3)
STAGE_WEEKS: Mapping[int, int] = MappingProxyType({0: 0, 1: 12, 2: 24, 3: 52})


def classes_of(label: str) -> frozenset[DrugClass]:
    """Drug classes contained in a BP state label."""
    return BP_STATES[label].classes
