"""M6.3-2: raw-record input mapping (synthetic records only; software conformance, not clinical validation)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from sec_care.eval import cohort as C
from sec_care.eval import mapping as M
from sec_care.eval.config import EvalConfig, canonical_json
from sec_care.eval.run import build_inputs
from sec_care.knowledge.guidelines import UNKNOWN

FIX = Path(__file__).parent / "fixtures"


def drug(name, *ings):
    return {"RXDDRUG": name, "ingredients": [{"name": n, "category": c} for n, c in ings]}


def raw(rid="syn-t", age=55, sex=1, sbp=(150, 148, 152), dbp=(92, 90, 94), meds=None, use=None, tc=210, hdl=50,
        k22=1, k25=2, diq=2, preg=None, stat=2, scr=0.9, k=4.3, alt=22, a1c=5.4, bpq=None):
    use = use if use is not None else (1 if meds else 2)
    demo = {"RIDSTATR": stat, "RIDAGEYR": age, "RIAGENDR": sex}
    if preg is not None:
        demo["RIDEXPRG"] = preg
    bpxo = {f"BPXOSY{i}": v for i, v in enumerate(sbp, 1) if v is not None}
    bpxo.update({f"BPXODI{i}": v for i, v in enumerate(dbp, 1) if v is not None})
    comps = {"DEMO": demo, "BPXO": bpxo, "TCHOL": {} if tc is None else {"LBXTC": tc},
             "HDL": {} if hdl is None else {"LBDHDD": hdl}, "GHB": {} if a1c is None else {"LBXGH": a1c},
             "BIOPRO": {k_: v for k_, v in (("LBXSCR", scr), ("LBXSKSI", k), ("LBXSATSI", alt)) if v is not None},
             "DIQ": {} if diq is None else {"DIQ010": diq},
             "KIQ_U": {k_: v for k_, v in (("KIQ022", k22), ("KIQ025", k25)) if v is not None},
             "BPQ": {} if bpq is None else {"BPQ050A": bpq},
             "RXQ_RX": {} if use == "missing" else {"RXDUSE": use, "drugs": meds or []}}
    return {"record_id": rid, "synthetic": True, "components": comps}


def run(**kw):
    return C.process(raw(**kw), 130.0)


def value(p, name):
    return next(i.value for i in p.record.inputs if i.name == name)


def prov(p, name):
    return next(i for i in p.record.inputs if i.name == name)


ACEI, ARB, CCB, THZ = ("lisinopril", "ACE_INHIBITOR"), ("losartan", "ARB"), ("amlodipine", "CCB"), \
    ("hydrochlorothiazide", "THIAZIDE")
ARNI = drug("sacubitril; valsartan", ("sacubitril", "OTHER_ANTIHYPERTENSIVE"), ("valsartan", "ARB"))


# ------------------------------------------------------------------ 3.1 fibrates (fenofibric acid: approved NR)
@pytest.mark.parametrize("agent,expected", [("gemfibrozil", "gemfibrozil"), ("fenofibrate", "fenofibrate")])
def test_named_fibrates_map_to_m1_values(agent, expected):
    p = run(meds=[drug(agent, (agent, "FIBRATE"))])
    assert p.record.mapping_status == "EVALUABLE" and p.profile["fibrate"] == expected


def test_fenofibric_acid_is_non_representable_never_fenofibrate_or_unknown():
    p = run(meds=[drug("fenofibric acid", ("fenofibric acid", "FIBRATE"))])
    assert p.record.mapping_status == "NON_REPRESENTABLE" and p.record.reasons == (M.NR_FIBRATE_AGENT,)
    assert p.profile is None                      # no profile: neither "fenofibrate" nor UNKNOWN is produced


def test_unrecognised_and_multiple_fibrates():
    assert run(meds=[drug("x", ("bezafibrate", "FIBRATE"))]).record.reasons == (M.NR_FIBRATE_UNRECOGNISED,)
    p = run(meds=[drug("a", ("gemfibrozil", "FIBRATE")), drug("b", ("fenofibrate", "FIBRATE"))])
    assert p.record.reasons == (M.NR_MULTIPLE_FIBRATES,)


def test_no_fibrate_with_known_medication_response_is_none_not_false():
    assert run().profile["fibrate"] == "none"


# ------------------------------------------------------------------ 3.2 ARNI (approved NR; never ARB)
@pytest.mark.parametrize("extra", [[], [drug("amlodipine", CCB)], [drug("hctz", THZ)]])
def test_arni_is_non_representable_alone_or_combined(extra):
    p = run(meds=[ARNI, *extra])
    assert p.record.mapping_status == "NON_REPRESENTABLE" and M.NR_ARNI in p.record.reasons and p.profile is None


def test_arni_never_maps_to_arb_even_if_its_valsartan_is_categorised_arb():
    m = M.parse_medications(raw(meds=[ARNI]))
    assert m.bp_letters == [] and M.NR_ARNI in m.nr and m.any_bp_lowering


def test_valsartan_alone_maps_to_arb_control():
    p = run(meds=[drug("valsartan", ("valsartan", "ARB"))])
    assert p.profile["baseline_bp_state"] == "B"


# ------------------------------------------------------------------ 3.3 glycemic baseline (approved NR)
def test_metformin_only_is_represented():
    p = run(diq=1, meds=[drug("metformin", ("metformin", "BIGUANIDE"))])
    assert p.record.mapping_status == "EVALUABLE" and p.profile["on_metformin"] is True


@pytest.mark.parametrize("cat", sorted(M.ANTIDIABETIC_OTHER))
def test_unsupported_glycemic_agents_are_non_representable(cat):
    p = run(diq=1, meds=[drug("x", ("agent", cat))])
    assert p.record.reasons == (M.NR_GLYCEMIC,) and p.profile is None


def test_metformin_combination_with_unsupported_agent_is_non_representable():
    p = run(diq=1, meds=[drug("metformin; sitagliptin", ("metformin", "BIGUANIDE"), ("sitagliptin", "DPP4_INHIBITOR"))])
    assert p.record.reasons == (M.NR_GLYCEMIC,)


def test_metformin_not_inferred_from_diabetes():
    p = run(diq=1, a1c=8.0)
    assert p.profile["on_metformin"] is False and p.profile["diabetes_dx"] is True


# ------------------------------------------------------------------ 3.4 diabetes (borderline approved UNKNOWN)
@pytest.mark.parametrize("diq,expected,label", [(1, True, ()), (2, False, ()), (3, UNKNOWN, (M.L_BORDERLINE,)),
                                                (7, UNKNOWN, ()), (9, UNKNOWN, ()), (None, UNKNOWN, ())])
def test_diq010_mapping(diq, expected, label):
    p = run(diq=diq)
    assert p.profile["diabetes_dx"] is expected and prov(p, "diabetes_dx").labels == label


def _readiness(p):
    prof, _ = build_inputs({"pid": p.record.record_id, "profile": p.profile, "baseline": p.baseline}, EvalConfig())
    return prof.readiness()


def test_borderline_is_resolved_by_m1_not_by_the_mapper():
    assert "branch:diabetic" not in _readiness(run(diq=3, a1c=7.0)).missing          # M1: HbA1c >= 6.5
    assert "branch:diabetic" in _readiness(run(diq=3, a1c=5.5)).missing              # HbA1c does not show absence
    p = run(diq=2, a1c=7.0)                                                          # passed unchanged
    assert p.profile["diabetes_dx"] is False and p.profile["hba1c"] == 7.0


# ------------------------------------------------------------------ BP regimen (D-M6-08)
@pytest.mark.parametrize("meds,state", [
    ([], "0"), ([drug("l", ACEI)], "A"), ([drug("v", ARB)], "B"), ([drug("a", CCB)], "C"), ([drug("h", THZ)], "D"),
    ([drug("l", ACEI), drug("a", CCB)], "AC"), ([drug("l;h", ACEI, THZ)], "AD"), ([drug("v", ARB), drug("a", CCB)], "BC"),
    ([drug("v", ARB), drug("c", ("chlorthalidone", "THIAZIDE"))], "BD"), ([drug("a", CCB), drug("h", THZ)], "CD"),
    ([drug("l", ACEI), drug("a", CCB), drug("h", THZ)], "ACD"), ([drug("v;a;h", ARB, CCB, THZ)], "BCD")])
def test_canonical_bp_states(meds, state):
    p = run(meds=meds)
    assert p.profile["baseline_bp_state"] == state
    assert (M.L_STANDARD_DOSE in prov(p, "baseline_bp_state").labels) == (state != "0")


@pytest.mark.parametrize("meds,reason", [
    ([drug("l", ACEI), drug("v", ARB)], M.NR_BP_COMBINATION),
    ([drug("l", ACEI), drug("e", ("enalapril", "ACE_INHIBITOR"))], M.NR_DUPLICATE_CLASS),
    ([drug("d", ("diltiazem", "CCB"))], M.NR_CCB_NON_DHP),
    ([drug("x", ("newdipine", "CCB"))], M.NR_CCB_UNRECOGNISED),
    ([drug("i", ("indapamide", "THIAZIDE"))], M.NR_THIAZIDE_AGENT),
    ([drug("m", ("metoprolol", "BETA_BLOCKER"))], "BP_AGENT_OUTSIDE_ACTION_SPACE:BETA_BLOCKER"),
    ([drug("f", ("furosemide", "LOOP_DIURETIC"))], "BP_AGENT_OUTSIDE_ACTION_SPACE:LOOP_DIURETIC"),
    ([drug("u", ("unspecified", "ANTIHYPERTENSIVE_UNSPECIFIED"))], M.NR_BP_UNSPECIFIED)])
def test_non_representable_bp_regimens(meds, reason):
    p = run(meds=meds)
    assert p.record.mapping_status == "NON_REPRESENTABLE" and reason in p.record.reasons


def test_statin_tier_assumption_and_unspecified_statin():
    p = run(meds=[drug("atorvastatin", ("atorvastatin", "STATIN"))])
    assert p.profile["baseline_statin_tier"] == 1 and M.L_STATIN_TIER1 in prov(p, "baseline_statin_tier").labels
    assert M.L_OBSERVED_DOSE_UNKNOWN in p.record.labels and M.L_STATIN_UNSPECIFIED not in p.record.labels
    q = run(meds=[drug("hmg-coa reductase inhibitors - unspecified", ("unspecified", "STATIN_UNSPECIFIED"))])
    assert q.record.mapping_status == "EVALUABLE" and q.profile["baseline_statin_tier"] == 1   # D-M6.3-14
    assert {M.L_STATIN_TIER1, M.L_STATIN_UNSPECIFIED} <= set(prov(q, "baseline_statin_tier").labels)
    assert q.record.pending == ()


@pytest.mark.parametrize("meds,status,reason", [
    ([drug("ezetimibe", ("ezetimibe", "LIPID_OTHER"))], "NON_REPRESENTABLE", M.NR_LIPID_OTHER),
    ([drug("ezetimibe; simvastatin", ("ezetimibe", "LIPID_OTHER"), ("simvastatin", "STATIN"))], "NON_REPRESENTABLE",
     M.NR_LIPID_OTHER),
    ([drug("antihyperlipidemic agents - unspecified", ("unspecified", "LIPID_UNSPECIFIED"))],
     "INSUFFICIENT_INFORMATION", M.INS_LIPID_UNSPECIFIED),
    ([drug("antidiabetic agents - unspecified", ("unspecified", "ANTIDIABETIC_UNSPECIFIED"))],
     "INSUFFICIENT_INFORMATION", M.INS_ANTIDIABETIC_UNSPECIFIED),
    ([drug("thiazide - unspecified", ("unspecified", "THIAZIDE"))], "NON_REPRESENTABLE", M.NR_THIAZIDE_UNSPECIFIED),
    ([drug("metolazone", ("metolazone", "THIAZIDE"))], "NON_REPRESENTABLE", M.NR_THIAZIDE_AGENT)])
def test_lipid_unspecified_and_thiazide_rules(meds, status, reason):
    p = run(meds=meds)
    assert p.record.mapping_status == status and p.record.reasons == (reason,) and p.profile is None


@pytest.mark.parametrize("use,meds,expected", [
    (2, None, M.INS_BP_SOURCES_DISCORDANT),
    (1, [drug("sertraline", ("sertraline", "OTHER"))], M.INS_BP_SOURCES_DISCORDANT)])
def test_bpq_now_taking_without_listed_bp_drug_is_discordant(use, meds, expected):
    p = run(use=use, meds=meds, bpq=1)
    assert p.record.mapping_status == "INSUFFICIENT_INFORMATION" and p.record.reasons == (expected,)


def test_bpq_consistent_with_listed_drug_or_not_taking_is_evaluable():
    assert run(bpq=1, meds=[drug("l", ACEI)]).profile["baseline_bp_state"] == "A"
    assert run(bpq=2).record.mapping_status == "EVALUABLE"


# ------------------------------------------------------------------ medication response / missing data
@pytest.mark.parametrize("use", [7, 9, "missing"])
def test_unknown_medication_use_is_insufficient_not_absence(use):
    p = run(use=use)
    assert p.record.mapping_status == "INSUFFICIENT_INFORMATION" and p.record.reasons == (M.INS_MEDICATION_UNKNOWN,)
    assert p.profile is None


def test_unidentified_drug_is_insufficient_and_known_nr_takes_precedence():
    assert run(meds=[drug("?", ("?", "UNIDENTIFIED"))]).record.reasons == (M.INS_UNIDENTIFIED,)
    p = run(meds=[drug("?", ("?", "UNIDENTIFIED")), drug("m", ("metoprolol", "BETA_BLOCKER"))])
    assert p.record.mapping_status == "NON_REPRESENTABLE"


def test_other_drugs_are_recorded_but_unused():
    p = run(meds=[drug("sertraline", ("sertraline", "OTHER"))])
    assert p.record.mapping_status == "EVALUABLE" and p.profile["baseline_bp_state"] == "0"
    assert p.record.medications[0]["roles"] == ["OTHER"]


@pytest.mark.parametrize("sex,age,preg,expected,cat", [
    (1, 42, None, False, "NOT_APPLICABLE"), (2, 42, 1, True, "KNOWN_VALUE"), (2, 42, 2, False, "KNOWN_ABSENCE"),
    (2, 42, 3, UNKNOWN, "UNKNOWN"), (2, 42, None, UNKNOWN, "UNKNOWN"), (2, 50, 2, UNKNOWN, "UNKNOWN"),
    (2, 65, None, UNKNOWN, "UNKNOWN")])
def test_pregnancy_table(sex, age, preg, expected, cat):
    p = run(sex=sex, age=age, preg=preg)
    assert p.profile["pregnant"] is expected and prov(p, "pregnant").category == cat
    if sex == 1:
        assert M.L_NA in prov(p, "pregnant").labels


@pytest.mark.parametrize("k22,k25,expected", [(1, 2, False), (1, 1, UNKNOWN), (1, 9, UNKNOWN), (2, None, UNKNOWN),
                                              (9, None, UNKNOWN), (None, None, UNKNOWN)])
def test_dialysis_assumption_free(k22, k25, expected):
    assert run(k22=k22, k25=k25).profile["dialysis"] is expected


def test_no_source_inputs_are_unknown_never_false():
    p = run()
    for name in ("alt_uln", "acute_hepatic_failure", "aki_flag", "risk10_percent", "asthma",
                 "compelling_cardiac_indication"):
        assert p.profile[name] is UNKNOWN
    assert run(k=None, alt=None, scr=None, a1c=None).profile["potassium"] is UNKNOWN


# ------------------------------------------------------------------ eGFR (CKD-EPI 2021)
def test_egfr_equation_at_the_knot_and_sex_factor():
    assert math.isclose(M.egfr_ckd_epi_2021(0.9, 50, False), 142 * 0.9938 ** 50)
    assert math.isclose(M.egfr_ckd_epi_2021(0.7, 50, True), 142 * 0.9938 ** 50 * 1.012)
    assert math.isclose(M.egfr_ckd_epi_2021(1.8, 60, False), 142 * 2 ** -1.200 * 0.9938 ** 60)
    assert math.isclose(M.egfr_ckd_epi_2021(0.35, 60, True), 142 * 0.5 ** -0.241 * 0.9938 ** 60 * 1.012)


def test_egfr_mapping_rounded_labelled_or_unknown():
    p = run(scr=1.13, age=61)
    e = p.profile["egfr"]
    assert e == round(M.egfr_ckd_epi_2021(1.13, 61, False), 3) and M.L_EGFR in prov(p, "egfr").labels
    assert M.L_EGFR == "EGFR_CKD_EPI_2021_IDMS_TRACEABLE"                 # D-M6.3-12 resolved
    assert run(scr=None).profile["egfr"] is UNKNOWN


# ------------------------------------------------------------------ input contract
@pytest.mark.parametrize("kw", [dict(diq=4), dict(k22=3), dict(k=12.0), dict(use=3),
                                dict(meds=[drug("x", ("x", "NOT_A_CATEGORY"))])])
def test_contract_violations_raise(kw):
    with pytest.raises(M.MappingInputError):
        run(**kw)


def test_drug_rows_with_no_prescription_use_raise():
    r = raw()
    r["components"]["RXQ_RX"]["drugs"] = [drug("l", ACEI)]
    with pytest.raises(M.MappingInputError):
        C.process(r, 130.0)


def test_bp_means_over_available_readings():
    p = run(sbp=(150, 152, 160), dbp=(None, 90, 92))                  # SBP without DBP allowed (NCHS edit)
    assert p.profile["sbp0"] == 154.0 and p.profile["dbp0"] == 91.0 and p.baseline["sbp0"] == 154.0
    assert run(sbp=(150, 151, 151)).profile["sbp0"] == 150.667
    assert run(sbp=(150, None, 160), dbp=(90, None, 92)).profile["sbp0"] == 155.0


@pytest.mark.parametrize("sbp,dbp", [((150, 148, 152), (0, 90, 94)),          # outside plausibility range
                                     ((150, None, 152), (90, 88, 94)),         # DBP without SBP
                                     ((150, 90, 152), (92, 90, 94)),           # SBP <= DBP
                                     ((310, 148, 152), (92, 90, 94))])         # SBP > 300
def test_readings_violating_nchs_edits_are_contract_errors(sbp, dbp):
    with pytest.raises(M.MappingInputError):
        run(sbp=sbp, dbp=dbp)


# ------------------------------------------------------------------ provenance and contract with M1
def _fixture():
    return json.loads((FIX / "eval_synthetic_raw_records.json").read_text(encoding="utf-8"))["records"]


def test_every_evaluable_fixture_profile_is_valid_m1_input_with_full_provenance():
    for r in _fixture():
        p = C.process(r, 130.0)
        if p.profile is None:
            continue
        prof, _ = build_inputs({"pid": r["record_id"], "profile": p.profile, "baseline": p.baseline}, EvalConfig())
        prof.validate()
        assert prof.pid == "p"                                           # L-M6.3-01
        named = {i.name for i in p.record.inputs}
        assert set(p.profile) - {"baseline_lifestyle"} <= named
        for f in ("diabetes_dx", "pregnant", "dialysis", "aki_flag", "acute_hepatic_failure", "on_metformin",
                  "fibrate", "potassium", "egfr", "alt", "alt_uln"):
            assert getattr(prof, f) is not None                          # never "not provided"
        for i in p.record.inputs:
            assert (i.value == "UNKNOWN") == (i.category == "UNKNOWN")   # UNKNOWN never written as False


def test_mapping_record_is_deterministic_and_carries_no_timing():
    a = [canonical_json(C.process(r, 130.0).record.to_dict()) for r in _fixture()]
    b = [canonical_json(C.process(r, 130.0).record.to_dict()) for r in _fixture()]
    assert a == b
    assert not any(k in "".join(a) for k in ('"timestamp"', '"runtime_s"', '"wall_seconds"'))


def test_mapper_never_calls_m3_m4_m5(monkeypatch):
    from sec_care.eval.methods import b0

    def boom(*a, **k):
        raise AssertionError("mapping must not plan / verify / analyse")
    for name in ("plan", "verify", "analyse"):
        monkeypatch.setattr(b0, name, boom)
    for r in _fixture():
        C.process(r, 130.0)
