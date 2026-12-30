"""M6.3-4: NHANES ingestion pipeline and its data contracts.

Pure-logic tests always run. Tests marked `nhanes` need the downloaded raw files (gates G3-G5) and are skipped
when `data/raw/nhanes_2017_2020` is absent. No evaluation, outcome or pilot is computed here.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")

from sec_care.eval import cohort as C                                    # noqa: E402
from sec_care.eval import ingest as I                                    # noqa: E402
from sec_care.eval import mapping as M                                   # noqa: E402

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "data" / "raw" / "nhanes_2017_2020"
needs_raw = pytest.mark.skipif(not (RAW / "manifest.json").exists(), reason="NHANES raw files not downloaded")


# ------------------------------------------------------------------ value cleaning and contracts
@pytest.mark.parametrize("v,coded,expected", [
    (float("nan"), False, None), (None, True, None), (5.397605346934028e-79, True, 0), (0.0, True, 0),
    (2.0, True, 2), (130.5, False, 130.5), (-1e-80, False, 0.0)])
def test_clean_values(v, coded, expected):
    assert I.clean(v, coded) == expected


def test_clean_refuses_non_integral_code():
    with pytest.raises(I.IngestionError):
        I.clean(2.5, coded=True)


def test_one_row_per_seqn_rejects_duplicates_and_missing():
    ok = pd.DataFrame({"SEQN": [1.0, 2.0], "X": [1.0, 2.0]})
    assert list(I.one_row_per_seqn(ok, "t").index) == [1, 2]
    for bad in (pd.DataFrame({"SEQN": [1.0, 1.0]}), pd.DataFrame({"SEQN": [1.0, float("nan")]})):
        with pytest.raises(I.IngestionError):
            I.one_row_per_seqn(bad, "t")


# ------------------------------------------------------------------ Multum category classification (D-M6.3-18)
@pytest.mark.parametrize("codes,expected", [
    ({40, 42}, "ACE_INHIBITOR"), ({40, 56}, "ARB"), ({40, 48}, "CCB"), ({40, 49, 156}, "THIAZIDE"),
    ({40, 49, 154}, "LOOP_DIURETIC"), ({40, 49, 155}, "POTASSIUM_SPARING_DIURETIC"),
    ({40, 47, 274}, "BETA_BLOCKER"), ({40, 482}, "OTHER_ANTIHYPERTENSIVE"),
    ({40, 43}, "BP_EFFECT_NOT_ESTABLISHED"),          # tamsulosin, alfuzosin, silodosin, doxazosin, ...
    ({40, 44}, "BP_EFFECT_NOT_ESTABLISHED"),          # clonidine, guanfacine, methyldopa
    ({40, 45}, "BP_EFFECT_NOT_ESTABLISHED"),          # nitroglycerin, isosorbide
    ({40, 49, 157}, "BP_EFFECT_NOT_ESTABLISHED"),     # acetazolamide
    ({40, 53}, "BP_EFFECT_NOT_ESTABLISHED"), ({40, 303}, "BP_EFFECT_NOT_ESTABLISHED"),
    ({40, 340}, "BP_EFFECT_NOT_ESTABLISHED"),
    ({358, 19, 173}, "STATIN"), ({358, 19, 241}, "FIBRATE"), ({358, 19, 316}, "LIPID_OTHER"),
    ({358, 19, 252}, "LIPID_OTHER"), ({358, 19, 484}, "LIPID_OTHER"), ({358, 19}, "LIPID_OTHER"),
    ({358, 99, 214}, "BIGUANIDE"), ({358, 99, 458}, "SGLT2_INHIBITOR"), ({358, 99, 373}, "GLP1_RECEPTOR_AGONIST"),
    ({358, 99, 215}, "INSULIN"), ({358, 99, 213}, "SULFONYLUREA"), ({358, 99, 371}, "DPP4_INHIBITOR"),
    ({358, 99, 271}, "THIAZOLIDINEDIONE"), ({358, 99, 282}, "MEGLITINIDE"),
    ({358, 99, 216}, "ALPHA_GLUCOSIDASE_INHIBITOR"), ({358, 99, 372}, "AMYLIN_ANALOG"),
    ({358, 99}, "ANTIDIABETIC_OTHER"), ({58, 1}, "OTHER"), (set(), "OTHER")])
def test_classify_codes(codes, expected):
    assert I.classify_codes(codes) == expected


def test_every_mapped_category_is_in_the_mapping_vocabulary():
    cats = {c for table in (I.BP_CODES, I.LIPID_CODES, I.GLYC_CODES) for _, c in table}
    assert cats | set(I.UNSPECIFIED.values()) | {"OTHER"} <= M.CATEGORIES


def test_broad_mechanism_categories_never_claim_an_antihypertensive_indication():
    """D-M6.3-18: only 42 / 56 / 48 / 156 may map to a class that confers BP relevance."""
    confer = M.BP_ELIGIBILITY_CLASSES
    for code, cat in I.BP_CODES:
        if cat in confer:
            assert code in (42, 56, 48, 156), f"category {code} must not confer BP relevance"


def test_unspecified_products_keep_class_but_not_agent():
    assert I.UNSPECIFIED["c00173"] == "STATIN_UNSPECIFIED"          # class known -> tier 1 (D-M6.3-14)
    assert I.UNSPECIFIED["c00019"] == "LIPID_UNSPECIFIED"           # could be a statin -> INSUFFICIENT
    assert I.UNSPECIFIED["c00099"] == "ANTIDIABETIC_UNSPECIFIED"
    assert I.UNSPECIFIED["h00024"] == "ANTIHYPERTENSIVE_UNSPECIFIED"   # named "antihypertensive agents"
    assert I.UNSPECIFIED["c00049"] == "BP_EFFECT_NOT_ESTABLISHED"      # "diuretics - unspecified"


# ------------------------------------------------------------------ ingredient resolution
def _classifier():
    products = {
        "d00253": {"name": "hydrochlorothiazide", "codes": {40, 49, 156}, "ingredients": ["hydrochlorothiazide"]},
        "d00012": {"name": "lisinopril", "codes": {40, 42}, "ingredients": ["lisinopril"]},
        "d00321": {"name": "tamsulosin", "codes": {40, 43}, "ingredients": ["tamsulosin"]},
        "d03826": {"name": "hydrochlorothiazide; lisinopril", "codes": {40, 55, 467},
                   "ingredients": ["hydrochlorothiazide", "lisinopril"]},
        "d08369": {"name": "sacubitril; valsartan", "codes": {40, 482}, "ingredients": ["sacubitril", "valsartan"]},
        "d09999": {"name": "aaa; bbb", "codes": {40, 55}, "ingredients": ["aaa", "bbb"]},
        "d08888": {"name": "ccc; ddd", "codes": {58}, "ingredients": ["ccc", "ddd"]},
    }
    single = {"hydrochlorothiazide": "THIAZIDE", "lisinopril": "ACE_INHIBITOR",
              "tamsulosin": "BP_EFFECT_NOT_ESTABLISHED"}
    return products, single


@pytest.mark.parametrize("gid,name,expected", [
    ("d00253", "hydrochlorothiazide", [("hydrochlorothiazide", "THIAZIDE")]),
    ("d00321", "tamsulosin", [("tamsulosin", "BP_EFFECT_NOT_ESTABLISHED")]),
    ("d03826", "hydrochlorothiazide; lisinopril",
     [("hydrochlorothiazide", "THIAZIDE"), ("lisinopril", "ACE_INHIBITOR")]),
    ("d08369", "sacubitril; valsartan", [("sacubitril", "OTHER_ANTIHYPERTENSIVE"), ("valsartan", "UNIDENTIFIED")]),
    ("", "99999", [("99999", "UNIDENTIFIED")]),
    ("d00001", "not in rxq_drug", [("not in rxq_drug", "UNIDENTIFIED")]),
    ("c00173", "hmg-coa reductase inhibitors - unspecified", [("unspecified", "STATIN_UNSPECIFIED")]),
])
def test_product_ingredients(gid, name, expected):
    from collections import Counter
    products, single = _classifier()
    got = I.product_ingredients(gid, name, products, single, Counter())
    assert [(g["name"], g["category"]) for g in got] == expected


def test_unresolved_ingredient_of_a_relevant_product_is_unidentified_not_guessed():
    from collections import Counter
    products, single = _classifier()
    stats = Counter()
    rel = I.product_ingredients("d09999", "aaa; bbb", products, single, stats)
    assert [g["category"] for g in rel] == ["UNIDENTIFIED", "UNIDENTIFIED"]      # BP combination product
    irrel = I.product_ingredients("d08888", "ccc; ddd", products, single, stats)
    assert [g["category"] for g in irrel] == ["OTHER", "OTHER"]                  # not a Sec-CARE-relevant product
    assert stats["ingredient_unresolved"] == 4


# ------------------------------------------------------------------ raw-file verification
@needs_raw
def test_manifest_matches_every_required_raw_file():
    man = I.verify_raw(RAW)
    by = {Path(f["file"]).name: f for f in man["files"]}
    for name in I.REQUIRED_FILES:
        assert by[name]["http_status"] == 200 and by[name]["bytes"] > 0
        assert len(by[name]["sha256"]) == 64


@needs_raw
def test_altered_raw_file_is_refused(tmp_path):
    man = json.loads((RAW / "manifest.json").read_text(encoding="utf-8"))
    (tmp_path / "xpt").mkdir()
    for name in I.REQUIRED_FILES:
        (tmp_path / "xpt" / name).write_bytes((RAW / "xpt" / name).read_bytes())
    (tmp_path / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    I.verify_raw(tmp_path)                                   # unaltered copy passes
    p = tmp_path / "xpt" / "P_GHB.xpt"
    p.write_bytes(p.read_bytes() + b"x")
    with pytest.raises(I.IngestionError):
        I.verify_raw(tmp_path)


@needs_raw
def test_required_variables_present_in_every_component():
    for comp, (fname, cols) in I.COMPONENTS.items():
        df = I.read_xpt(RAW / "xpt" / fname)
        assert "SEQN" in df.columns
        assert set(cols) <= set(df.columns), f"{fname} missing {set(cols) - set(df.columns)}"


# ------------------------------------------------------------------ ingested outputs (no evaluation)
@pytest.fixture(scope="module")
def report():
    path = REPO / "data" / "processed" / "nhanes_2017_2020" / "ingestion_report.json"
    if not path.exists():
        pytest.skip("ingestion has not been run")
    return json.loads(path.read_text(encoding="utf-8"))


def test_no_participant_is_lost(report):
    flow = report["cohort_flow"]
    assert report["n_records"] == report["n_demo"] == int(flow["source"])
    assert report["n_mapped"] + report["n_contract_errors"] == report["n_records"]
    assert sum(int(flow[s]) for s in C.FLOW_STEPS) + int(flow["N_elig"]) == int(flow["source"])


def test_merges_are_clean(report):
    assert report["rx"]["persons_without_rx_rows"] == 0
    for comp, info in report["components"].items():
        assert info["unmatched_seqn"] == 0, comp


def test_no_contract_errors_or_invalid_profiles(report):
    assert report["n_contract_errors"] == 0 and report["n_invalid_m1_profiles"] == 0


def test_eligible_records_partition_by_mapping_status(report):
    flow, st = report["cohort_flow"], report["mapping_status"]
    assert sum(st.values()) == int(flow["N_elig"])
    assert set(st) <= {"EVALUABLE", "NON_REPRESENTABLE", "INSUFFICIENT_INFORMATION"}


def test_no_decision_is_pending_after_dl_01a_approval(report):
    """DL-01a APPROVED by the project lead 2026-12-29, resolving D-M6.3-18, so nothing is held fail-closed.

    (Previously `test_open_decision_is_still_flagged`, which required `pending_decisions == ["D-M6.3-18"]` while
    the decision was open. The fail-closed gate itself is still tested in test_eval_cohort.py with an injected
    decision.) The 141 affected participants are still reported outside N_elig as
    BP_RELEVANCE_UNDETERMINED_INDICATION — the approval cleared the hold, not the classification."""
    assert report["pending_decisions"] == []
    assert int(report["cohort_flow"]["BP_RELEVANCE_UNDETERMINED_INDICATION"]) == 141
    assert int(report["cohort_flow"]["N_elig"]) == 2905


def test_report_carries_no_outcome_statistics(report):
    text = json.dumps(report)
    for forbidden in ("e1", "E1", "wilson", "target_met", "PLANNED"):
        assert forbidden not in text
