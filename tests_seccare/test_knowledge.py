"""Milestone 1 - knowledge base, ontology, registry and scaled-integer encoding tests."""
from __future__ import annotations

import itertools
import re
from pathlib import Path

import pytest

from conftest import make

from sec_care.knowledge import ontology as O
from sec_care.knowledge.guidelines import (PatientProfile, load_ddi, load_references, load_rules,
                                           rule_ids_in_program, to_scaled, KNOWLEDGE_DIR)

# --------------------------------------------------------------------------- ontology / graph

def test_sixteen_states_partition():
    tiers = [s.tier for s in O.BP_STATES.values()]
    assert len(O.BP_STATES) == 16
    assert (tiers.count("untreated"), tiers.count("mono"), tiers.count("mono_double"),
            tiers.count("dual"), tiers.count("triple")) == (1, 4, 4, 5, 2)


def test_adjacency_out_degrees_match_spec_table():
    expected = {"0": 10, "A": 4, "B": 4, "C": 5, "D": 5, "A2": 3, "B2": 3, "C2": 4, "D2": 4,
                "AC": 2, "AD": 2, "BC": 2, "BD": 2, "CD": 3, "ACD": 1, "BCD": 1}
    assert {s: len(t) for s, t in O.BP_ADJACENCY.items()} == expected
    assert sum(expected.values()) == 55
    assert all(t in O.BP_STATES for ts in O.BP_ADJACENCY.values() for t in ts)


def test_stage1_reachability_is_ten_states():
    reach = set(O.BP_ADJACENCY["0"])
    assert len(reach) == 10
    assert not reach & {"A2", "B2", "C2", "D2", "ACD", "BCD"}


def test_no_state_contains_ace_and_arb():
    for s in O.BP_STATES.values():
        assert not {O.DrugClass.ACE_INHIBITOR, O.DrugClass.ARB} <= s.classes, s.label


def test_class_persistence_on_every_edge():
    for src, dsts in O.BP_ADJACENCY.items():
        for dst in dsts:
            assert O.classes_of(src) <= O.classes_of(dst), (src, dst)


def _paths(admissible: set[str], root: str = "0", stage1: set[str] | None = None) -> int:
    n = 0
    for b1 in O.BP_ADJACENCY[root]:
        if b1 not in admissible or (stage1 is not None and b1 not in stage1):
            continue
        for b2 in O.BP_ADJACENCY[b1]:
            if b2 not in admissible:
                continue
            n += sum(1 for b3 in O.BP_ADJACENCY[b2] if b3 in admissible)
    return n


ALL = set(O.BP_STATES)


@pytest.mark.parametrize("admissible,stage1,expected", [
    (ALL, None, 110),
    ({"0", "C", "D", "C2", "D2", "CD"}, None, 24),
    ({"0", "C", "C2"}, None, 7),
    ({"0", "A", "B", "C", "A2", "B2", "C2", "AC", "BC"}, None, 41),
    (ALL, ALL - {"0"}, 71),
    ({"0", "C", "D", "C2", "D2", "CD"}, {"C", "D", "CD"}, 13),
    (ALL, set(O.DUAL_STATES), 17),
])
def test_graph_reproduces_reconciled_bounds(admissible, stage1, expected):
    """Pure-graph check of RECONCILIATION_REPORT Sec. 2.2 using the spec's admissible-state lists."""
    assert _paths(admissible, stage1=stage1) == expected


def test_lipid_and_lifestyle_and_glycemic_domain_sizes():
    lipid = [s for s in itertools.product(O.STATIN_TIERS, repeat=3) if s[0] <= s[1] <= s[2]]
    assert len(lipid) == 10
    life_one = [s for s in itertools.product((0, 1), repeat=3) if s[0] <= s[1] <= s[2]]
    assert len(life_one) ** len(O.LIFESTYLE_COMPONENTS) == 64
    assert len(O.GLYC_SEQUENCES) == 6
    assert sum(1 for s in O.GLYC_SEQUENCES.values() if set(s) & O.METFORMIN_TIERS) == 5


def test_beta_blocker_lists_match_reconciliation_report():
    nons = {k for k, v in O.BETA_BLOCKERS.items() if v is O.BBSelectivity.NONSELECTIVE}
    card = {k for k, v in O.BETA_BLOCKERS.items() if v is O.BBSelectivity.CARDIOSELECTIVE}
    assert nons == {"propranolol", "nadolol", "timolol", "sotalol", "labetalol", "carvedilol"}
    assert card == {"bisoprolol", "metoprolol_succinate", "nebivolol"}


# --------------------------------------------------------------------------- registry
SPEC_RULE_IDS = {
    # spec Sec. 5 + RECONCILIATION_REPORT Sec. 2.4
    "C-RAS-HYPERK", "C-ACE-PREG", "C-BB-NONSEL-ASTHMA", "C-MET-CKD-CONTRA", "C-STAT-LIVER",
    "DDI-STAT-GEM", "C-HCTZ-CKD", "R-CHLOR-CLICK", "C-MET-CKD-NOINIT", "R-MET-CKD-CONT",
    "R-BB-CARDIOSEL-ASTHMA", "R-STAT-FENO", "R-ESCAL-STAGE2", "R-ESCAL-COMBO",
    "R-BP-FLOOR-S", "R-BP-FLOOR-D", "R-VEL-SBP", "R-VEL-DBP", "R-BMI-FLOOR",
}


def test_registry_loads_and_covers_all_spec_rules():
    rules = load_rules()
    assert SPEC_RULE_IDS <= set(rules)


def test_every_contraindication_has_resolvable_sources():
    rules, refs = load_rules(), load_references()
    for r in rules.values():
        if r.category == "clinical_contraindication":
            assert r.source_ids, r.rule_id
        assert all(s in refs for s in r.source_ids)


def test_model_assumptions_are_labelled_as_such():
    rules = load_rules()
    for rid in ("R-BP-FLOOR-S", "R-BP-FLOOR-D", "R-VEL-SBP", "R-VEL-DBP", "R-BMI-FLOOR", "SBP-WARN-100"):
        assert rules[rid].is_model_assumption, rid
    # clinical recommendations must not be silently labelled verified when the text was not read
    assert rules["R-ESCAL-STAGE2"].verification_status == "source_exists_claim_unverified"
    assert rules["R-ESCAL-COMBO"].verification_status == "source_exists_claim_unverified"


def test_registry_and_program_reference_the_same_rule_ids():
    rules = load_rules()
    in_program = rule_ids_in_program()
    graph_only = {"R-STAGE1-ENTRY", "R-CLASS-PERSIST"}  # encoded by the adjacency facts
    active = {r for r, rule in rules.items() if not rule.is_superseded}
    superseded = {r for r, rule in rules.items() if rule.is_superseded}
    flag_ids = {r for r in active if r.startswith(("C-", "R-", "DDI-", "FLAG-"))}
    assert flag_ids - graph_only <= in_program
    assert in_program <= active, in_program - active
    assert not (superseded & in_program), superseded & in_program   # retired rules must not be encoded


def test_ddi_matrix_rules_exist():
    rules = load_rules()
    rows = load_ddi()
    assert {r["rule_id"] for r in rows} <= set(rules)
    pairs = {(r["agent_or_class_a"], r["agent_or_class_b"]) for r in rows}
    assert ("ace_inhibitor", "arb") in pairs and ("statin", "gemfibrozil") in pairs


def test_bib_keys_are_registered_references():
    bib = (KNOWLEDGE_DIR / "references.bib").read_text(encoding="utf-8")
    keys = set(re.findall(r"@\w+\{([^,]+),", bib))
    refs = load_references()
    assert keys <= set(refs)
    for k in keys:
        assert refs[k]["existence_check"].startswith("verified"), k


# --------------------------------------------------------------------------- scaled integers
@pytest.mark.parametrize("value,expected", [
    (5.0, 5000), (5.001, 5001), ("90", 90000), (29.999, 29999), (0, 0), (18.5, 18500), (-25.001, -25001),
])
def test_to_scaled_exact(value, expected):
    assert to_scaled(value) == expected


@pytest.mark.parametrize("value", [89.9996, 0.1 + 0.2, "abc", float("nan"), float("inf")])
def test_to_scaled_refuses_to_round(value):
    with pytest.raises(ValueError):
        to_scaled(value)


def test_profile_facts_rendering():
    f = make(egfr=29.999, potassium=5.001, pregnant=True, sbp_stages={1: 120}).to_facts()
    assert "egfr(p,29999)." in f and "potassium(p,5001)." in f
    assert "pregnant(p)." in f and "sbp(p,1,120000)." in f
    assert 'baseline_bp_state(p,"0").' in f
    assert "status(p,potassium,known)." in f and "status(p,loop_dose,known)." in f
    assert "alt(p,20000)." in f and "alt_uln(p,40000)." in f


@pytest.mark.parametrize("kwargs", [
    {"baseline_bp_state": "AB"}, {"baseline_statin_tier": 3}, {"branches": {"click_loop": "maybe"}},
    {"bb_use": ((1, "atenolol"),)}, {"sbp_stages": {4: 120}}, {"pid": "P1"},
])
def test_profile_validation_rejects_bad_input(kwargs):
    make().validate()                       # the reference profile itself is valid ...
    with pytest.raises(ValueError):         # ... so the failure is caused by the bad field alone
        make(**kwargs).to_facts()
