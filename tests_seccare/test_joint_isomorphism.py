"""Correction pass: joint search-space enumeration (RT-JOINT, `slow`) and Python-vs-Clingo BP path-SET
equality (RT-ISO). Python path sets are derived independently: adjacency from ontology.BP_ADJACENCY and
admissible states from the class-level restriction definitions, not from the ASP program."""
from __future__ import annotations

import pytest

from sec_care.knowledge import ontology as O
from sec_care.knowledge.ontology import DrugClass as DC

from conftest import bp_paths, count, make

ALL = set(O.BP_STATES)
NO_AB = {s for s in ALL if not O.classes_of(s) & {DC.ACE_INHIBITOR, DC.ARB}}
NO_D = {s for s in ALL if DC.THIAZIDE not in O.classes_of(s)}


def py_paths(admissible, root="0", stage1=None):
    out = set()
    for b1 in O.BP_ADJACENCY[root]:
        if b1 not in admissible or (stage1 is not None and b1 not in stage1):
            continue
        for b2 in O.BP_ADJACENCY[b1]:
            if b2 not in admissible:
                continue
            for b3 in O.BP_ADJACENCY[b2]:
                if b3 in admissible:
                    out.add((b1, b2, b3))
    return out


ISO_CASES = {
    "untreated": (dict(), ALL, "0", None, 110),
    "baseline_A": (dict(baseline_bp_state="A"), ALL, "A", None, 24),
    "hyperK": (dict(potassium=5.5, egfr=60), NO_AB, "0", None, 24),
    "ckd_hyperK_thz_excl": (dict(egfr=20, potassium=5.5, loop_dose_feq_mg=250), NO_AB & NO_D, "0", None, 7),
    "ckd_normalK_thz_excl": (dict(egfr=20, potassium=4.5, loop_dose_feq_mg=250), NO_D, "0", None, 41),
    "stage2": (dict(sbp0=145), ALL, "0", ALL - {"0"}, 71),
    "stage2_hyperK": (dict(sbp0=145, potassium=5.5, egfr=60), NO_AB, "0", NO_AB - {"0"}, 13),
    "combo": (dict(sbp0=160), ALL, "0", set(O.DUAL_STATES), 17),
    "dialysis": (dict(dialysis=True), ALL, "0", None, 110),                       # recalculated 2026-12-05
    "dialysis_hyperK": (dict(dialysis=True, potassium=5.5), NO_AB, "0", None, 24),
}


@pytest.mark.parametrize("name", list(ISO_CASES))
def test_python_clingo_path_set_equality(name):
    kw, adm, root, s1, n = ISO_CASES[name]
    expected = py_paths(adm, root=root, stage1=s1)
    assert len(expected) == n
    assert bp_paths(make(**kw)) == expected


JOINT = "bp_action/3; statin_at/3; life_on/3; glyc_at/3"
JOINT_CASES = [
    ("non_diabetic", dict(), 70_400),
    ("diabetic", dict(diabetes_dx=True, egfr=60), 422_400),
    ("hyperK", dict(potassium=5.5, egfr=60), 15_360),
    ("hyperK_gemfibrozil", dict(potassium=5.5, egfr=60, fibrate="gemfibrozil"), 1_536),
    ("fenofibrate", dict(fibrate="fenofibrate"), 28_160),
    ("baseline_A_statin1", dict(baseline_bp_state="A", baseline_statin_tier=1), 6_144),
    ("ckd_hyperK_thz_excl_gem", dict(egfr=20, potassium=5.5, loop_dose_feq_mg=250, fibrate="gemfibrozil"), 448),
    # dialysis (recalculated 2026-12-05; derived 64 x 10 x N_BP x N_glyc)
    ("dialysis_non_diabetic", dict(dialysis=True), 70_400),                       # 64 x 10 x 110 x 1
    ("dialysis_diabetic", dict(dialysis=True, diabetes_dx=True), 70_400),          # metformin blocked -> N_glyc = 1
    ("dialysis_hyperK", dict(dialysis=True, potassium=5.5), 15_360),               # 64 x 10 x 24 x 1
]


@pytest.mark.slow
@pytest.mark.parametrize("name,kw,expected", JOINT_CASES, ids=[c[0] for c in JOINT_CASES])
def test_joint_search_space(name, kw, expected):
    assert count(make(**kw), project=JOINT) == expected
