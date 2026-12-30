"""M6.3-2: synthetic raw NHANES-shaped record -> Sec-CARE profile inputs + provenance (specification
`research/phases/phase10_m6_3_2_specification.md`). Synthetic records only; no ingestion, no data.

Rules:
- never guess: a value is KNOWN only when a source variable states it; otherwise UNKNOWN or the patient is
  NON_REPRESENTABLE / INSUFFICIENT_INFORMATION with a reason code;
- M1 decides relevance (readiness gating); this module never combines inputs clinically (e.g. it does not derive
  diabetes from HbA1c: M1 does that);
- the M1 pid is always "p" (L-M6.3-01); the record id is kept only in the records;
- open decisions fail closed: NON_REPRESENTABLE with reason ``PENDING_<decision>``.

Medication rows carry ingredient categories from a closed synthetic vocabulary (``CATEGORIES``). Translating real
Multum category codes into this vocabulary belongs to ingestion (M6.3-4) and must be verified there.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Optional

from ..knowledge.guidelines import RANGES, UNKNOWN
from ..knowledge.ontology import BP_STATES
from .records import _Rec

MAPPING_TABLE_VERSION = "m6.3-2/2026-12-29"

# ----------------------------------------------------------------------------- reason codes and labels
NR_ARNI = "BP_AGENT_OUTSIDE_ACTION_SPACE:ARNI"                 # D-M6.3-06 (approved)
NR_BP_OTHER = "BP_AGENT_OUTSIDE_ACTION_SPACE:{}"               # beta-blocker, loop, K-sparing, other (D-M6-08)
NR_BP_INDICATION_NOT_ESTABLISHED = "BP_AGENT_INDICATION_NOT_ESTABLISHED"   # D-M6.3-18: mechanism category only
NR_BP_UNSPECIFIED = "BP_PRODUCT_UNSPECIFIED"                   # class-only combination product (D-M6-08)
NR_CCB_NON_DHP = "BP_AGENT_OUTSIDE_ACTION_SPACE:NON_DHP_CCB"   # M1 class C = dihydropyridine
NR_CCB_UNRECOGNISED = "CCB_AGENT_UNRECOGNISED"
NR_THIAZIDE_AGENT = "THIAZIDE_AGENT_NOT_IN_M1"                 # M1 class D agents: HCTZ, chlorthalidone
NR_DUPLICATE_CLASS = "BP_DUPLICATE_CLASS"
NR_BP_COMBINATION = "BP_COMBINATION_NOT_CANONICAL"             # e.g. ACEi + ARB
NR_FIBRATE_AGENT = "FIBRATE_AGENT_NOT_IN_M1"                   # fenofibric acid (D-M6.3-05, approved)
NR_FIBRATE_UNRECOGNISED = "FIBRATE_AGENT_UNRECOGNISED"
NR_MULTIPLE_FIBRATES = "MULTIPLE_FIBRATES"
NR_GLYCEMIC = "GLYCEMIC_REGIMEN_OUTSIDE_MODEL"                 # D-M6.3-07 (approved)
NR_LIPID_OTHER = "LIPID_AGENT_OUTSIDE_MODEL"                    # D-M6.3-16: ezetimibe, PCSK9i, niacin, ...
NR_THIAZIDE_UNSPECIFIED = "THIAZIDE_AGENT_UNSPECIFIED"          # D-M6.3-17: agent-specific M1 class-D rules
INS_MEDICATION_UNKNOWN = "MEDICATION_USE_UNKNOWN"              # RXDUSE 7/9/missing: baseline states unknown
INS_UNIDENTIFIED = "UNIDENTIFIED_MEDICATION"                   # a drug of unknown identity could be BP/statin
INS_EMPTY_LIST = "MEDICATION_LIST_EMPTY"                       # RXDUSE = 1 but no drug rows
INS_LIPID_UNSPECIFIED = "UNSPECIFIED_ANTIHYPERLIPIDEMIC"       # c00019: could be a statin, fibrate or other
INS_ANTIDIABETIC_UNSPECIFIED = "UNSPECIFIED_ANTIDIABETIC"      # c00099: could be metformin or another agent
INS_BP_SOURCES_DISCORDANT = "BP_MEDICATION_SOURCES_DISCORDANT"  # BPQ050A = 1 but no BP-lowering drug listed

L_STANDARD_DOSE = "STANDARD_DOSE_ASSUMED"                      # D-M6-08
L_STATIN_TIER1 = "STATIN_TIER1_ASSUMED"                        # D-M6-08
L_STATIN_UNSPECIFIED = "STATIN_AGENT_UNSPECIFIED"              # D-M6.3-14: c00173, class known, agent unknown
L_OBSERVED_DOSE_UNKNOWN = "OBSERVED_DOSE_UNKNOWN"              # D-M6-08: kept in the mapping record
L_PAST_30_DAYS = "MEDS_PAST_30_DAYS"                           # D-M6.3-15: labelled assumption (evidence gap)
L_NA = "NA_BY_DEFINITION"
L_DIALYSIS_AT_INTERVIEW = "DIALYSIS_STATUS_AT_INTERVIEW"       # D-M6-19
L_BORDERLINE = "DIQ010_BORDERLINE"                             # D-M6.3-08 (approved: UNKNOWN)
L_EGFR = "EGFR_CKD_EPI_2021_IDMS_TRACEABLE"                    # D-M6.3-12 resolved: method standardized vs ID/MS
L_NO_SOURCE = "NO_SOURCE"
L_NOT_MAPPED = "NOT_MAPPED_FOR_PLANNING"
L_PROTOCOL = "PROTOCOL_SETTING"
L_BP_EFFECT_UNESTABLISHED = "BP_EFFECT_NOT_ESTABLISHED_BY_CATEGORY"   # D-M6.3-18

# ----------------------------------------------------------------------------- synthetic medication vocabulary
BP_CLASS_OF = {"ACE_INHIBITOR": "A", "ARB": "B", "CCB": "C", "THIAZIDE": "D"}
BP_OTHER = {"BETA_BLOCKER", "LOOP_DIURETIC", "POTASSIUM_SPARING_DIURETIC", "OTHER_ANTIHYPERTENSIVE"}
# D-M6.3-18. Only these four categories ARE the antihypertensive drug class, so category membership alone
# establishes a BP-lowering drug for eligibility (frozen §4.3, DL-01). Every other cardiovascular category in
# RXQ_DRUG is a MECHANISM class under parent 40 CARDIOVASCULAR AGENTS whose members may have other primary
# indications (e.g. 43 antiadrenergic peripherally acting contains tamsulosin; 49/157 carbonic anhydrase
# inhibitors contain acetazolamide), so it does not establish the indication. Such agents still block
# representability (their BP effect is not modelled) but never confer eligibility by themselves.
BP_ELIGIBILITY_CLASSES = frozenset(BP_CLASS_OF)
BP_NOT_ESTABLISHED = "BP_EFFECT_NOT_ESTABLISHED"
BP_UNSPECIFIED = "ANTIHYPERTENSIVE_UNSPECIFIED"
ANTIDIABETIC_OTHER = {"SGLT2_INHIBITOR", "GLP1_RECEPTOR_AGONIST", "INSULIN", "SULFONYLUREA", "DPP4_INHIBITOR",
                      "THIAZOLIDINEDIONE", "MEGLITINIDE", "ALPHA_GLUCOSIDASE_INHIBITOR", "AMYLIN_ANALOG",
                      "ANTIDIABETIC_OTHER"}
# Translation from RXQ_DRUG Multum categories (verified 2026-12-29 on the RXQ_DRUG documentation, Appendix 3) is an
# ingestion task (M6.3-4). RXQ_DRUG "does not distinguish the therapeutic category of each ingredient", so per-
# ingredient categories must be assigned by ingredient name. Key codes: 42 ACEi; 56 angiotensin II inhibitors;
# 48 CCB; 156 thiazide; 55 antihypertensive combinations; 482 ARB + neprilysin inhibitor (ARNI, d08369
# SACUBITRIL; VALSARTAN); 173 statins (c00173 unspecified); 241 fibric acid derivatives; 316 cholesterol
# absorption inhibitors; 252 bile acid sequestrants; 484 PCSK9 inhibitors; 317 antihyperlipidemic combinations;
# c00019 antihyperlipidemic unspecified; 99 antidiabetic agents (c00099 unspecified): 214 biguanides,
# 213 sulfonylureas, 215 insulin, 371 DPP-4, 458 SGLT-2, 373 GLP-1, 271 TZD, 282 meglitinides,
# 216 alpha-glucosidase, 372 amylin analogs, 314 combinations. RXDDRUG 55555 / 77777 / 99999 -> UNIDENTIFIED.
CATEGORIES = frozenset({*BP_CLASS_OF, *BP_OTHER, BP_UNSPECIFIED, BP_NOT_ESTABLISHED, "STATIN",
                        "STATIN_UNSPECIFIED", "FIBRATE", "LIPID_OTHER", "LIPID_UNSPECIFIED", "BIGUANIDE",
                        *ANTIDIABETIC_OTHER, "ANTIDIABETIC_UNSPECIFIED", "OTHER", "UNIDENTIFIED"})
DHP_CCB = frozenset({"amlodipine", "felodipine", "isradipine", "nicardipine", "nifedipine", "nisoldipine"})
NON_DHP_CCB = frozenset({"diltiazem", "verapamil"})
D_AGENTS = frozenset({"hydrochlorothiazide", "chlorthalidone"})
FIBRATE_OF = {"gemfibrozil": "gemfibrozil", "fenofibrate": "fenofibrate"}
FIBRATE_NOT_IN_M1 = frozenset({"fenofibric acid"})
ARNI_MARKER = "sacubitril"
BP_LOWERING = frozenset({*BP_CLASS_OF, *BP_OTHER, BP_UNSPECIFIED})

# Allowed codes per categorical source variable (codebook value sets; M6.2 mapping CSV). Anything else is an
# input-contract violation (never silently coerced).
CODES = {"RIDSTATR": {1, 2}, "RIAGENDR": {1, 2}, "RIDEXPRG": {1, 2, 3}, "DIQ010": {1, 2, 3, 7, 9},
         "KIQ022": {1, 2, 7, 9}, "KIQ025": {1, 2, 7, 9}, "RXDUSE": {1, 2, 7, 9}, "BPQ050A": {1, 2, 7, 9}}


class MappingInputError(ValueError):
    """Raw record violates the input contract (unknown code, out-of-range value, malformed drug row)."""


@dataclass(frozen=True)
class InputProvenance(_Rec):
    name: str
    category: str                       # KNOWN_VALUE | KNOWN_ABSENCE | NOT_APPLICABLE | UNKNOWN | DERIVED | FIXED
    source_vars: tuple[str, ...]
    raw: tuple[Any, ...]
    value: Any                          # JSON form; the M1 UNKNOWN token is written "UNKNOWN"
    labels: tuple[str, ...] = ()


@dataclass(frozen=True)
class MappingRecord(_Rec):
    record_id: str
    synthetic: bool
    mapping_table_version: str
    cohort_status: str                  # ELIGIBLE | EXCLUDED | ELIGIBILITY_UNDETERMINED
    cohort_reason: Optional[str]
    mapping_status: Optional[str]       # EVALUABLE | NON_REPRESENTABLE | INSUFFICIENT_INFORMATION | None (not eligible)
    reasons: tuple[str, ...] = ()
    labels: tuple[str, ...] = ()
    pending: tuple[str, ...] = ()       # open decisions hit (fail closed)
    medications: tuple[dict, ...] = ()  # per drug row: name, ingredients, role
    inputs: tuple[InputProvenance, ...] = ()


# ----------------------------------------------------------------------------- raw value helpers
def component(raw: dict, name: str) -> dict:
    comp = raw.get("components", {}).get(name)
    return comp if isinstance(comp, dict) else {}


def code(raw: dict, comp: str, var: str) -> Optional[int]:
    v = component(raw, comp).get(var)
    if v is None:
        return None
    if not isinstance(v, int) or isinstance(v, bool) or v not in CODES[var]:
        raise MappingInputError(f"{raw.get('record_id')}: {var}={v!r} not in codebook value set {sorted(CODES[var])}")
    return v


def number(raw: dict, comp: str, var: str, rng: Optional[str]) -> Optional[float]:
    v = component(raw, comp).get(var)
    if v is None:
        return None
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
        raise MappingInputError(f"{raw.get('record_id')}: {var}={v!r} is not a number")
    if rng is not None:
        lo, hi = RANGES[rng]
        if not lo <= v <= hi:
            raise MappingInputError(f"{raw.get('record_id')}: {var}={v} outside plausibility range {RANGES[rng]}")
    return float(v)


def bp_readings(raw: dict) -> tuple[list[float], list[float]]:
    """Examination readings (D-M6.3-11 resolved). P_BPXO: three oscillometric readings; NCHS edits ("Systolic BP
    cannot be greater than 300 mmHg"; "Systolic blood pressure must be greater than diastolic BP"; "If there is no
    systolic BP, there can be no diastolic BP. However, there can be a systolic measurement without a diastolic
    measurement."); no zero or special codes. A released (present) reading is therefore valid; SBP and DBP are
    averaged separately over the available readings (frozen §4.3). A reading that violates the NCHS edits or the
    M1 plausibility range is an input-contract violation, never silently dropped."""
    comp = component(raw, "BPXO")
    rid = raw.get("record_id")
    sbp, dbp = [], []
    for i in (1, 2, 3):
        s, d = comp.get(f"BPXOSY{i}"), comp.get(f"BPXODI{i}")
        for name, v, rng in ((f"BPXOSY{i}", s, "sbp"), (f"BPXODI{i}", d, "dbp")):
            if v is None:
                continue
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                raise MappingInputError(f"{rid}: {name}={v!r} is not a number")
            lo, hi = RANGES[rng]
            if not lo <= v <= hi:
                raise MappingInputError(f"{rid}: {name}={v} outside plausibility range {RANGES[rng]}")
        if d is not None and s is None:
            raise MappingInputError(f"{rid}: BPXODI{i} present without BPXOSY{i} (violates NCHS edit)")
        if s is not None and d is not None and not s > d:
            raise MappingInputError(f"{rid}: reading {i} SBP {s} <= DBP {d} (violates NCHS edit)")
        if s is not None:
            sbp.append(float(s))
        if d is not None:
            dbp.append(float(d))
    return sbp, dbp


DERIVED_DECIMALS = 3     # M1 accepts at most 3 decimals and refuses to round (to_scaled); derived values are
                         # rounded here, deliberately, and the raw inputs are kept in the provenance record


def mean(vals: list[float]) -> Optional[float]:
    return round(sum(vals) / len(vals), DERIVED_DECIMALS) if vals else None


def egfr_ckd_epi_2021(scr_mg_dl: float, age: float, female: bool) -> float:
    """CKD-EPI 2021 creatinine equation without race (Inker LA et al., N Engl J Med 2021;385:1737-1749,
    doi:10.1056/NEJMoa2102953; coefficients verified from the primary text, PMC8822996, M6.2 audit):
    142 x min(Scr/k,1)^a x max(Scr/k,1)^-1.200 x 0.9938^age x 1.012[female]; k 0.7 F / 0.9 M; a -0.241 F / -0.302 M.
    """
    k, a = (0.7, -0.241) if female else (0.9, -0.302)
    r = scr_mg_dl / k
    return 142.0 * min(r, 1.0) ** a * max(r, 1.0) ** -1.200 * 0.9938 ** age * (1.012 if female else 1.0)


# ----------------------------------------------------------------------------- medications
@dataclass
class Medications:
    known: bool                                   # RXDUSE answered (1 with rows, or 2)
    bp_letters: list[str] = field(default_factory=list)
    any_bp_lowering: bool = False                 # established antihypertensive class -> confers BP relevance
    bp_effect_unestablished: bool = False         # D-M6.3-18: blocks representability, never confers relevance
    statin: bool = False
    statin_unspecified: bool = False
    fibrates: set = field(default_factory=set)
    metformin: bool = False
    nr: set = field(default_factory=set)
    insufficient: set = field(default_factory=set)
    pending: set = field(default_factory=set)
    rows: list = field(default_factory=list)


def bpq_now_taking(raw: dict) -> bool:
    """P_BPQ BPQ050A = 1 ("now taking prescribed medicine", asked after BPQ040A = 1 "told to take prescribed
    medicine" because of high blood pressure). Only code 1 is informative: 2 does not exclude BP-lowering drugs
    taken for another indication (frozen §4.3: "of any class")."""
    return code(raw, "BPQ", "BPQ050A") == 1


def parse_medications(raw: dict) -> Medications:
    rid = raw.get("record_id")
    use = code(raw, "RXQ_RX", "RXDUSE")
    rows = component(raw, "RXQ_RX").get("drugs", [])
    if not isinstance(rows, list):
        raise MappingInputError(f"{rid}: RXQ_RX.drugs must be a list")
    if use in (None, 7, 9):
        if rows:
            raise MappingInputError(f"{rid}: drug rows present but RXDUSE={use}")
        return Medications(False, insufficient={INS_MEDICATION_UNKNOWN})
    if use == 2:
        if rows:
            raise MappingInputError(f"{rid}: drug rows present but RXDUSE=2 (no prescription use)")
        return Medications(True, insufficient={INS_BP_SOURCES_DISCORDANT} if bpq_now_taking(raw) else set())
    m = Medications(True)
    if not rows:
        m.insufficient.add(INS_EMPTY_LIST)
    for row in rows:
        name = str(row.get("RXDDRUG", "")).strip().lower()
        ings = row.get("ingredients")
        if not isinstance(ings, list) or not ings:
            raise MappingInputError(f"{rid}: drug row {name!r} needs a non-empty ingredient list")
        names = [str(i.get("name", "")).strip().lower() for i in ings]
        cats = [i.get("category") for i in ings]
        bad = [c for c in cats if c not in CATEGORIES]
        if bad:
            raise MappingInputError(f"{rid}: unknown ingredient category {bad} (vocabulary: mapping.CATEGORIES)")
        roles = []
        if ARNI_MARKER in names:                   # product-level rule: never via its valsartan ingredient
            m.nr.add(NR_ARNI)
            m.any_bp_lowering = True                # contains an ARB ingredient (category 482), so established
            m.rows.append({"name": name, "ingredients": names, "roles": ["ARNI"]})
            continue
        for n, c in zip(names, cats):
            role = c
            if c in BP_CLASS_OF:
                m.any_bp_lowering = True
                if c == "CCB" and n not in DHP_CCB:
                    m.nr.add(NR_CCB_NON_DHP if n in NON_DHP_CCB else NR_CCB_UNRECOGNISED)
                elif c == "THIAZIDE" and n not in D_AGENTS:
                    m.nr.add(NR_THIAZIDE_UNSPECIFIED if "unspecified" in n else NR_THIAZIDE_AGENT)
                else:
                    m.bp_letters.append(BP_CLASS_OF[c])
            elif c in BP_OTHER:
                m.bp_effect_unestablished = True      # D-M6.3-18: mechanism class, indication not established
                m.nr.add(NR_BP_OTHER.format(c))
            elif c == BP_NOT_ESTABLISHED:
                m.bp_effect_unestablished = True
                m.nr.add(NR_BP_INDICATION_NOT_ESTABLISHED)
            elif c == BP_UNSPECIFIED:
                m.any_bp_lowering = True
                m.nr.add(NR_BP_UNSPECIFIED)
            elif c == "STATIN":
                m.statin = True
            elif c == "STATIN_UNSPECIFIED":          # D-M6.3-14: class known; intensity assumed as for any statin
                m.statin = True
                m.statin_unspecified = True
            elif c == "LIPID_OTHER":
                m.nr.add(NR_LIPID_OTHER)
            elif c == "LIPID_UNSPECIFIED":
                m.insufficient.add(INS_LIPID_UNSPECIFIED)
            elif c == "ANTIDIABETIC_UNSPECIFIED":
                m.insufficient.add(INS_ANTIDIABETIC_UNSPECIFIED)
            elif c == "FIBRATE":
                if n in FIBRATE_OF:
                    m.fibrates.add(FIBRATE_OF[n])
                else:
                    m.fibrates.add(n)
                    m.nr.add(NR_FIBRATE_AGENT if n in FIBRATE_NOT_IN_M1 else NR_FIBRATE_UNRECOGNISED)
            elif c == "BIGUANIDE":
                if n == "metformin":
                    m.metformin = True
                else:
                    m.nr.add(NR_GLYCEMIC)
            elif c in ANTIDIABETIC_OTHER:
                m.nr.add(NR_GLYCEMIC)
            elif c == "UNIDENTIFIED":
                m.insufficient.add(INS_UNIDENTIFIED)
            roles.append(role)                      # "OTHER": not used by Sec-CARE; recorded only
        m.rows.append({"name": name, "ingredients": names, "roles": roles})
    if len(m.fibrates) > 1:
        m.nr.add(NR_MULTIPLE_FIBRATES)
    if bpq_now_taking(raw) and not (m.any_bp_lowering or m.bp_effect_unestablished):
        m.insufficient.add(INS_BP_SOURCES_DISCORDANT)       # D-M6.3-10: regimen cannot be determined
    letters = m.bp_letters
    if len(set(letters)) != len(letters):
        m.nr.add(NR_DUPLICATE_CLASS)
    elif letters and "".join(sorted(letters)) not in BP_STATES:
        m.nr.add(NR_BP_COMBINATION)
    return m


# ----------------------------------------------------------------------------- profile mapping
def _json(v: Any) -> Any:
    return "UNKNOWN" if v is UNKNOWN else v


def map_profile(raw: dict, meds: Medications, sbp: list[float], dbp: list[float], target_sbp: float):
    """Eligible record -> (mapping_status, reasons, labels, profile kwargs | None, baseline | None, provenance)."""
    prov: list[InputProvenance] = []

    def put(name, cat, srcs, rawv, value, *labels):
        prov.append(InputProvenance(name, cat, tuple(srcs), tuple(rawv), _json(value), tuple(labels)))
        return value

    def lab(name, comp, var, rng):
        v = number(raw, comp, var, rng)
        return put(name, "UNKNOWN" if v is None else "KNOWN_VALUE", [f"{comp}.{var}"], [v],
                   UNKNOWN if v is None else v)

    sex = code(raw, "DEMO", "RIAGENDR")
    age = number(raw, "DEMO", "RIDAGEYR", None)
    p: dict[str, Any] = {}
    sbp0, dbp0 = mean(sbp), mean(dbp)
    p["sbp0"] = put("sbp0", "KNOWN_VALUE", ["BPXO.BPXOSY1-3"], sbp, sbp0)
    p["dbp0"] = put("dbp0", "KNOWN_VALUE", ["BPXO.BPXODI1-3"], dbp, dbp0)
    tc0 = put("tc0", "KNOWN_VALUE", ["TCHOL.LBXTC"], [component(raw, "TCHOL").get("LBXTC")],
              number(raw, "TCHOL", "LBXTC", None))
    hdl0 = put("hdl0", "KNOWN_VALUE", ["HDL.LBDHDD"], [component(raw, "HDL").get("LBDHDD")],
               number(raw, "HDL", "LBDHDD", None))
    p["potassium"] = lab("potassium", "BIOPRO", "LBXSKSI", "potassium")
    p["alt"] = lab("alt", "BIOPRO", "LBXSATSI", "alt")
    p["hba1c"] = lab("hba1c", "GHB", "LBXGH", "hba1c")
    scr = number(raw, "BIOPRO", "LBXSCR", None)
    if scr is None or sex is None or age is None or scr <= 0:
        p["egfr"] = put("egfr", "UNKNOWN", ["BIOPRO.LBXSCR", "DEMO.RIDAGEYR", "DEMO.RIAGENDR"], [scr, age, sex],
                        UNKNOWN)
    else:
        e = round(egfr_ckd_epi_2021(scr, age, sex == 2), DERIVED_DECIMALS)
        lo, hi = RANGES["egfr"]
        if not lo <= e <= hi:
            raise MappingInputError(f"{raw.get('record_id')}: derived eGFR {e:.1f} outside {RANGES['egfr']}")
        p["egfr"] = put("egfr", "DERIVED", ["BIOPRO.LBXSCR", "DEMO.RIDAGEYR", "DEMO.RIAGENDR"], [scr, age, sex],
                        e, L_EGFR)
    # pregnancy (frozen §4.4 table)
    preg = code(raw, "DEMO", "RIDEXPRG")
    if sex == 1:
        p["pregnant"] = put("pregnant", "NOT_APPLICABLE", ["DEMO.RIAGENDR"], [sex], False, L_NA)
    elif sex == 2 and age is not None and age <= 44 and preg in (1, 2):
        p["pregnant"] = put("pregnant", "KNOWN_VALUE" if preg == 1 else "KNOWN_ABSENCE",
                            ["DEMO.RIDEXPRG"], [preg], preg == 1)
    else:
        p["pregnant"] = put("pregnant", "UNKNOWN", ["DEMO.RIAGENDR", "DEMO.RIDAGEYR", "DEMO.RIDEXPRG"],
                            [sex, age, preg], UNKNOWN)
    # dialysis (D-M6-19: only KIQ022 = 1 and KIQ025 = 2 is a known absence; everything else UNKNOWN)
    k22, k25 = code(raw, "KIQ_U", "KIQ022"), code(raw, "KIQ_U", "KIQ025")
    if k22 == 1 and k25 == 2:
        p["dialysis"] = put("dialysis", "KNOWN_ABSENCE", ["KIQ_U.KIQ022", "KIQ_U.KIQ025"], [k22, k25], False,
                            L_DIALYSIS_AT_INTERVIEW)
    else:
        p["dialysis"] = put("dialysis", "UNKNOWN", ["KIQ_U.KIQ022", "KIQ_U.KIQ025"], [k22, k25], UNKNOWN)
    # diabetes (D-M6.3-08 approved: borderline -> UNKNOWN; HbA1c is passed separately, M1 combines)
    d = code(raw, "DIQ", "DIQ010")
    dx = {1: True, 2: False}.get(d, UNKNOWN)
    p["diabetes_dx"] = put("diabetes_dx", {1: "KNOWN_VALUE", 2: "KNOWN_ABSENCE"}.get(d, "UNKNOWN"),
                           ["DIQ.DIQ010"], [d], dx, *((L_BORDERLINE,) if d == 3 else ()))
    # no-source and not-mapped inputs
    for name, label in (("alt_uln", L_NO_SOURCE), ("acute_hepatic_failure", L_NO_SOURCE), ("aki_flag", L_NO_SOURCE),
                        ("risk10_percent", L_NO_SOURCE), ("asthma", L_NOT_MAPPED),
                        ("asthma_uncontrolled", L_NOT_MAPPED), ("compelling_cardiac_indication", L_NOT_MAPPED)):
        p[name] = put(name, "UNKNOWN", [], [], UNKNOWN, label)
    p["target_sbp"] = put("target_sbp", "FIXED", [], [], target_sbp, L_PROTOCOL)
    p["baseline_lifestyle"] = ()
    # medication-derived inputs
    med_src = ["RXQ_RX.RXDUSE", "RXQ_RX.drugs"]
    reasons = sorted(meds.nr) if meds.nr else sorted(meds.insufficient)
    status = ("NON_REPRESENTABLE" if meds.nr else "INSUFFICIENT_INFORMATION" if meds.insufficient
              else "EVALUABLE")
    labels = [L_OBSERVED_DOSE_UNKNOWN]
    if meds.known:
        labels.append(L_PAST_30_DAYS)
        if meds.bp_effect_unestablished:
            labels.append(L_BP_EFFECT_UNESTABLISHED)
        state = "".join(sorted(meds.bp_letters)) or "0"
        if status == "EVALUABLE":
            p["baseline_bp_state"] = put("baseline_bp_state", "KNOWN_VALUE" if state != "0" else "KNOWN_ABSENCE",
                                         med_src, [state], state,
                                         *((L_STANDARD_DOSE, L_OBSERVED_DOSE_UNKNOWN) if state != "0" else ()))
            p["baseline_statin_tier"] = put("baseline_statin_tier",
                                            "KNOWN_VALUE" if meds.statin else "KNOWN_ABSENCE", med_src,
                                            [meds.statin], 1 if meds.statin else 0,
                                            *((L_STATIN_TIER1, L_OBSERVED_DOSE_UNKNOWN) if meds.statin else ()),
                                            *((L_STATIN_UNSPECIFIED,) if meds.statin_unspecified else ()))
            fib = next(iter(meds.fibrates)) if meds.fibrates else "none"
            p["fibrate"] = put("fibrate", "KNOWN_VALUE" if meds.fibrates else "KNOWN_ABSENCE", med_src,
                               sorted(meds.fibrates), fib)
            p["on_metformin"] = put("on_metformin", "KNOWN_VALUE" if meds.metformin else "KNOWN_ABSENCE",
                                    med_src, [meds.metformin], meds.metformin)
            p["loop_dose_feq_mg"] = put("loop_dose_feq_mg", "KNOWN_ABSENCE", med_src, [], 0)
            if state != "0":
                labels.append(L_STANDARD_DOSE)
            if meds.statin:
                labels.append(L_STATIN_TIER1)
            if meds.statin_unspecified:
                labels.append(L_STATIN_UNSPECIFIED)
    if status != "EVALUABLE":
        return status, tuple(reasons), tuple(sorted(set(labels))), None, None, tuple(prov)
    baseline = {"sbp0": sbp0, "dbp0": dbp0, "tc0": tc0, "hdl0": hdl0}
    return status, (), tuple(sorted(set(labels))), p, baseline, tuple(prov)
