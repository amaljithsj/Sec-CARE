"""M6.3-4: NHANES 2017-March 2020 pre-pandemic XPT ingestion -> participant-level raw records for the existing
cohort rules and mapper (`cohort.py`, `mapping.py`). Ingestion and ingestion validation only: no evaluation,
no outcome, no pilot (gates G6-G8 not crossed).

    python -m sec_care.eval.ingest --raw data/raw/nhanes_2017_2020 --out data/processed/nhanes_2017_2020

- Raw files are verified against `manifest.json` (SHA-256) and never modified.
- SEQN is the participant id (record_id ``seqn-<SEQN>``); every P_DEMO participant yields exactly one record.
- Missing values stay missing (never imputed). SAS transport encodes 0 as ~5.4e-79; such values are normalised to 0.
- Medication classes come from the RXQ_DRUG Multum categories. RXQ_DRUG "does not distinguish the therapeutic
  category of each ingredient", so each ingredient of a multi-ingredient product is classified by its NAME, via
  the categories of the single-ingredient product with the same name. Unresolvable ingredients of products with a
  Sec-CARE-relevant category become UNIDENTIFIED (-> INSUFFICIENT_INFORMATION), never guessed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from . import cohort as C
from .config import canonical_json
from .mapping import MappingInputError

INGEST_VERSION = "m6.3-4/2026-12-29"

# Variables needed by cohort.py / mapping.py, per file (frozen §4.3, §4.4; specification §4).
COMPONENTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "DEMO": ("P_DEMO.xpt", ("RIDSTATR", "RIDAGEYR", "RIAGENDR", "RIDEXPRG")),
    "BPXO": ("P_BPXO.xpt", ("BPXOSY1", "BPXODI1", "BPXOSY2", "BPXODI2", "BPXOSY3", "BPXODI3")),
    "TCHOL": ("P_TCHOL.xpt", ("LBXTC",)),
    "HDL": ("P_HDL.xpt", ("LBDHDD",)),
    "GHB": ("P_GHB.xpt", ("LBXGH",)),
    "BIOPRO": ("P_BIOPRO.xpt", ("LBXSCR", "LBXSKSI", "LBXSATSI")),
    "DIQ": ("P_DIQ.xpt", ("DIQ010",)),
    "KIQ_U": ("P_KIQ_U.xpt", ("KIQ022", "KIQ025")),
    "BPQ": ("P_BPQ.xpt", ("BPQ050A",)),
}
CODED = {"RIDSTATR", "RIAGENDR", "RIDEXPRG", "RIDAGEYR", "DIQ010", "KIQ022", "KIQ025", "BPQ050A", "RXDUSE"}
RX_FILE, DRUG_FILE = "P_RXQ_RX.xpt", "RXQ_DRUG.xpt"
REQUIRED_FILES = tuple(f for f, _ in COMPONENTS.values()) + (RX_FILE, DRUG_FILE)
SAS_ZERO = 1e-70                          # |x| below this is the SAS transport representation of 0
UNKNOWN_DRUG_CODES = {"55555", "77777", "99999"}   # P_RXQ_RX: unknown / refused / don't know

# Multum category code -> synthetic mapping vocabulary (codes verified on RXQ_DRUG documentation, Appendix 3,
# and in the RXQ_DRUG file itself; register §R). Checked in this priority order over all of a drug's categories.
# D-M6.3-18: only categories 42 / 56 / 48 / 156 ARE the antihypertensive drug class, so category membership alone
# establishes a BP-lowering drug (eligibility, DL-01). The remaining cardiovascular categories are MECHANISM
# classes under parent 40 whose members may have other primary indications (43 contains tamsulosin, alfuzosin and
# silodosin; 157 under 49 contains acetazolamide; 45 contains nitroglycerin; 303 contains riociguat), so they map
# to BP_EFFECT_NOT_ESTABLISHED: representability is still blocked, eligibility is never conferred.
BP_CODES = [(42, "ACE_INHIBITOR"), (56, "ARB"), (48, "CCB"), (156, "THIAZIDE"), (154, "LOOP_DIURETIC"),
            (155, "POTASSIUM_SPARING_DIURETIC"), (274, "BETA_BLOCKER"), (275, "BETA_BLOCKER"), (47, "BETA_BLOCKER"),
            (482, "OTHER_ANTIHYPERTENSIVE"), (483, "OTHER_ANTIHYPERTENSIVE"),          # ARNI (contains an ARB)
            (340, "BP_EFFECT_NOT_ESTABLISHED"), (43, "BP_EFFECT_NOT_ESTABLISHED"),
            (44, "BP_EFFECT_NOT_ESTABLISHED"), (53, "BP_EFFECT_NOT_ESTABLISHED"),
            (45, "BP_EFFECT_NOT_ESTABLISHED"), (303, "BP_EFFECT_NOT_ESTABLISHED"),
            (157, "BP_EFFECT_NOT_ESTABLISHED"), (49, "BP_EFFECT_NOT_ESTABLISHED")]     # 49 DIURETICS (parent)
LIPID_CODES = [(173, "STATIN"), (241, "FIBRATE"), (316, "LIPID_OTHER"), (252, "LIPID_OTHER"), (484, "LIPID_OTHER"),
               (19, "LIPID_OTHER")]              # 19 ANTIHYPERLIPIDEMIC AGENTS (parent): any other agent
GLYC_CODES = [(214, "BIGUANIDE"), (213, "SULFONYLUREA"), (215, "INSULIN"), (371, "DPP4_INHIBITOR"),
              (458, "SGLT2_INHIBITOR"), (373, "GLP1_RECEPTOR_AGONIST"), (271, "THIAZOLIDINEDIONE"),
              (282, "MEGLITINIDE"), (216, "ALPHA_GLUCOSIDASE_INHIBITOR"), (372, "AMYLIN_ANALOG"),
              (99, "ANTIDIABETIC_OTHER")]       # 99 ANTIDIABETIC AGENTS (parent)
COMBINATION_CODES = {55, 314, 317}           # combination categories: classes come from the ingredients
# Class-only ("unspecified") products: category known, agent unknown.
UNSPECIFIED = {"c00173": "STATIN_UNSPECIFIED", "c00019": "LIPID_UNSPECIFIED", "c00099": "ANTIDIABETIC_UNSPECIFIED",
               "c00055": "ANTIHYPERTENSIVE_UNSPECIFIED",     # c00055 ANTIHYPERTENSIVE COMBINATIONS - UNSPECIFIED
               "h00024": "ANTIHYPERTENSIVE_UNSPECIFIED",     # h00024 ANTIHYPERTENSIVE AGENTS - UNSPECIFIED
               "c00049": "BP_EFFECT_NOT_ESTABLISHED",        # c00049 DIURETICS - UNSPECIFIED (D-M6.3-18)
               "c00040": "UNIDENTIFIED"}
RELEVANT_PARENTS = {40, 19, 99}              # cardiovascular, antihyperlipidemic, antidiabetic


class IngestionError(ValueError):
    """Raw files missing, altered, unreadable, or violating a data contract."""


# ----------------------------------------------------------------------------- files
def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_raw(raw: Path) -> dict:
    """Check every required XPT against manifest.json (presence, size, SHA-256, HTTP 200, transport header)."""
    man = json.loads((raw / "manifest.json").read_text(encoding="utf-8"))
    by = {Path(f["file"]).name: f for f in man["files"]}
    for name in REQUIRED_FILES:
        p = raw / "xpt" / name
        f = by.get(name)
        if f is None or not p.exists():
            raise IngestionError(f"required file {name} missing from manifest or disk")
        if f["http_status"] != 200 or p.stat().st_size != f["bytes"] or p.stat().st_size == 0:
            raise IngestionError(f"{name}: HTTP status / size mismatch")
        if sha256(p) != f["sha256"]:
            raise IngestionError(f"{name}: SHA-256 differs from manifest (file altered or re-downloaded)")
        if not p.read_bytes()[:48].startswith(b"HEADER RECORD*******LIBRARY HEADER RECORD!!!!!!!"):
            raise IngestionError(f"{name}: not a SAS transport (XPT) file")
    return man


def read_xpt(p: Path) -> pd.DataFrame:
    return pd.read_sas(p, format="xport", encoding="latin-1")


def clean(v: Any, coded: bool) -> Any:
    """NaN -> None; SAS-transport zero -> 0; coded variables -> int (refuse non-integral codes)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, float):
        if abs(v) < SAS_ZERO:
            v = 0.0
        if coded:
            if v != int(v):
                raise IngestionError(f"non-integral code {v}")
            return int(v)
        return round(v, 10)                   # remove binary noise from IBM->IEEE conversion; no real rounding
    return v


def one_row_per_seqn(df: pd.DataFrame, name: str) -> pd.DataFrame:
    if df["SEQN"].isna().any():
        raise IngestionError(f"{name}: missing SEQN")
    if df["SEQN"].duplicated().any():
        raise IngestionError(f"{name}: duplicate SEQN ({int(df['SEQN'].duplicated().sum())})")
    return df.set_index(df["SEQN"].astype("int64"))


# ----------------------------------------------------------------------------- medication classification
def _codes(row: pd.Series) -> set[int]:
    out = set()
    for k, v in row.items():
        if str(k).startswith("RXDDCI"):
            c = clean(v, coded=False)
            if c not in (None, 0):
                out.add(int(c))
    return out


def classify_codes(codes: set[int]) -> str:
    for table in (BP_CODES, LIPID_CODES, GLYC_CODES):
        for code, cat in table:
            if code in codes:
                return cat
    return "OTHER"


def build_classifier(drug: pd.DataFrame) -> tuple[dict[str, dict], dict[str, str]]:
    """(products by RXDDRGID, single-ingredient name -> category)."""
    products, single = {}, {}
    for _, r in drug.iterrows():
        gid, name = str(r["RXDDRGID"]).strip(), str(r["RXDDRUG"]).strip().lower()
        codes = _codes(r)
        products[gid] = {"name": name, "codes": codes, "ingredients": [s.strip() for s in name.split(";")]}
        if len(products[gid]["ingredients"]) == 1 and gid not in UNSPECIFIED and not gid.startswith(("c", "h")):
            cat = classify_codes(codes)
            if single.get(name, cat) != cat:
                raise IngestionError(f"ingredient {name!r} has conflicting single-product categories")
            single[name] = cat
    return products, single


def product_ingredients(gid: str, name: str, products: dict, single: dict, stats: Counter) -> list[dict]:
    """Ingredient list in the mapping vocabulary for one reported product."""
    if name in UNKNOWN_DRUG_CODES or not gid:
        stats["drug_unidentified_code"] += 1
        return [{"name": name or "blank", "category": "UNIDENTIFIED"}]
    if gid in UNSPECIFIED:
        stats["drug_unspecified_class"] += 1
        return [{"name": "unspecified", "category": UNSPECIFIED[gid]}]
    p = products.get(gid)
    if p is None:
        stats["drug_id_not_in_rxq_drug"] += 1
        return [{"name": name, "category": "UNIDENTIFIED"}]
    if gid.startswith(("c", "h")):            # other class-only products
        relevant = bool(p["codes"] & (RELEVANT_PARENTS | {c for t in (BP_CODES, LIPID_CODES, GLYC_CODES)
                                                          for c, _ in t}))
        stats["drug_unspecified_class"] += 1
        return [{"name": "unspecified", "category": "UNIDENTIFIED" if relevant else "OTHER"}]
    ings = p["ingredients"]
    if len(ings) == 1:
        stats["drug_single_ingredient"] += 1
        return [{"name": ings[0], "category": classify_codes(p["codes"])}]
    stats["drug_multi_ingredient"] += 1
    relevant_product = bool(p["codes"] & (RELEVANT_PARENTS | COMBINATION_CODES |
                                          {c for t in (BP_CODES, LIPID_CODES, GLYC_CODES) for c, _ in t}))
    out = []
    for n in ings:
        if n == "sacubitril":                  # d08369 SACUBITRIL; VALSARTAN (category 482): mapping's ARNI rule
            out.append({"name": n, "category": "OTHER_ANTIHYPERTENSIVE"})
        elif n in single:
            out.append({"name": n, "category": single[n]})
        else:
            stats["ingredient_unresolved"] += 1
            out.append({"name": n, "category": "UNIDENTIFIED" if relevant_product else "OTHER"})
    return out


# ----------------------------------------------------------------------------- participant records
def build_records(raw: Path, stats: Counter, report: dict) -> list[dict]:
    x = raw / "xpt"
    demo = one_row_per_seqn(read_xpt(x / "P_DEMO.xpt"), "P_DEMO")
    seqns = list(demo.index)
    report["n_demo"] = len(seqns)
    comps: dict[str, pd.DataFrame] = {}
    report["components"] = {}
    for comp, (fname, cols) in COMPONENTS.items():
        df = one_row_per_seqn(read_xpt(x / fname), fname) if comp != "DEMO" else demo
        missing_cols = [c for c in cols if c not in df.columns]
        if missing_cols:
            raise IngestionError(f"{fname}: expected variables missing {missing_cols}")
        unmatched = sorted(set(df.index) - set(seqns))
        comps[comp] = df[list(cols)]
        report["components"][comp] = {
            "file": fname, "rows": len(df), "matched_to_demo": len(df) - len(unmatched),
            "unmatched_seqn": len(unmatched),
            "missing_by_variable": {c: int(df[c].isna().sum()) for c in cols},
            "value_counts_coded": {c: {str(k): int(v) for k, v in df[c].map(lambda z: clean(z, True))
                                       .value_counts(dropna=False).sort_index().items()}
                                   for c in cols if c in CODED and c != "RIDAGEYR"}}
        if unmatched:
            raise IngestionError(f"{fname}: {len(unmatched)} SEQN not in P_DEMO")
    rx = read_xpt(x / RX_FILE)
    drug = read_xpt(x / DRUG_FILE)
    if drug["RXDDRGID"].duplicated().any():
        raise IngestionError("RXQ_DRUG: duplicate RXDDRGID")
    for c in ("SEQN", "RXDUSE", "RXDDRUG", "RXDDRGID"):
        if c not in rx.columns:
            raise IngestionError(f"P_RXQ_RX: expected variable {c} missing")
    products, single = build_classifier(drug)
    rx_unmatched = set(rx["SEQN"].astype("int64")) - set(seqns)
    if rx_unmatched:
        raise IngestionError(f"P_RXQ_RX: {len(rx_unmatched)} SEQN not in P_DEMO")
    report["rx"] = {"rows": len(rx), "persons": int(rx["SEQN"].nunique()),
                    "persons_without_rx_rows": len(set(seqns) - set(rx["SEQN"].astype("int64"))),
                    "RXDUSE_person_counts": {}, "RXDDRUG_special": {}}
    by_person: dict[int, list] = {}
    for r in rx.itertuples(index=False):
        by_person.setdefault(int(r.SEQN), []).append(r)
    use_counts: Counter = Counter()
    records = []
    for s in seqns:
        components: dict[str, dict] = {}
        for comp, df in comps.items():
            vals = {}
            if s in df.index:
                for c, v in df.loc[s].items():
                    cv = clean(v, c in CODED)
                    if cv is not None:
                        vals[c] = cv
            components[comp] = vals
        rows = by_person.get(s, [])
        uses = {clean(r.RXDUSE, True) for r in rows}
        if len(uses) > 1:
            raise IngestionError(f"SEQN {s}: inconsistent RXDUSE across rows {uses}")
        use = next(iter(uses)) if uses else None
        use_counts[str(use)] += 1
        drugs = []
        if use == 1:
            for r in rows:
                name = str(r.RXDDRUG or "").strip()
                gid = str(r.RXDDRGID or "").strip()
                if name in UNKNOWN_DRUG_CODES:
                    report["rx"]["RXDDRUG_special"][name] = report["rx"]["RXDDRUG_special"].get(name, 0) + 1
                if not name and not gid:
                    raise IngestionError(f"SEQN {s}: RXDUSE = 1 with a blank drug row")
                drugs.append({"RXDDRUG": name.lower(), "RXDDRGID": gid,
                              "ingredients": product_ingredients(gid, name.lower(), products, single, stats)})
        else:
            if any(str(r.RXDDRUG or "").strip() for r in rows):
                raise IngestionError(f"SEQN {s}: drug names present with RXDUSE = {use}")
        components["RXQ_RX"] = {} if use is None else {"RXDUSE": use, "drugs": drugs}
        records.append({"record_id": f"seqn-{s}", "synthetic": False, "components": components})
    report["rx"]["RXDUSE_person_counts"] = dict(sorted(use_counts.items()))
    return records


def ingest(raw: Path, out: Path, target_sbp: float = 130.0) -> dict:
    """Verify, load, merge, then apply the existing cohort rules and mapper. Writes processed outputs only."""
    from ..knowledge.guidelines import PatientProfile
    from .run import build_inputs
    from .config import EvalConfig

    man = verify_raw(raw)
    stats: Counter = Counter()
    report: dict = {"ingest_version": INGEST_VERSION, "pandas": pd.__version__,
                    "raw_manifest_sha256": sha256(raw / "manifest.json")}
    records = build_records(raw, stats, report)
    mapped, contract_errors, invalid_profiles = [], [], []
    for r in records:
        try:
            p = C.process(r, target_sbp)
        except MappingInputError as e:
            contract_errors.append({"record_id": r["record_id"], "error": str(e)})
            continue
        if p.profile is not None:              # data-contract check only: M1 validate(); no planning
            try:
                prof, _ = build_inputs({"pid": r["record_id"], "profile": p.profile, "baseline": p.baseline},
                                       EvalConfig(target_sbp=target_sbp))
                PatientProfile.validate(prof)
            except ValueError as e:
                invalid_profiles.append({"record_id": r["record_id"], "error": str(e)})
        mapped.append(p.record)
    recs = mapped
    elig = [m for m in recs if m.cohort_status == C.ELIGIBLE]
    report.update({
        "n_records": len(records), "n_mapped": len(recs), "n_contract_errors": len(contract_errors),
        "contract_errors": contract_errors[:50], "n_invalid_m1_profiles": len(invalid_profiles),
        "invalid_m1_profiles": invalid_profiles[:50],
        "cohort_flow": dict(row.split(",") for row in C.flow_table(recs)[1:]) if recs else {},
        "mapping_status": dict(Counter(m.mapping_status for m in elig)),
        "reason_codes": dict(sorted(Counter(x for m in elig for x in m.reasons).items())),
        "labels_eligible": dict(sorted(Counter(x for m in elig for x in m.labels).items())),
        "pending_decisions": sorted({d for m in recs for d in m.pending}),
        "medication_classification": dict(sorted(stats.items())),
    })
    if report["n_records"] != report["n_demo"] or len(recs) + len(contract_errors) != len(records):
        raise IngestionError("participant count does not reconcile")
    out.mkdir(parents=True, exist_ok=True)
    (out / "raw_records.jsonl").write_text("".join(canonical_json(r) + "\n" for r in records),
                                           encoding="utf-8", newline="\n")
    (out / "mapping_records.jsonl").write_text("".join(canonical_json(m.to_dict()) + "\n" for m in recs),
                                               encoding="utf-8", newline="\n")
    (out / "cohort_flow.csv").write_text("\n".join(C.flow_table(recs)) + "\n", encoding="utf-8", newline="\n")
    (out / "ingestion_report.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n",
                                               encoding="utf-8", newline="\n")
    return report


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Sec-CARE M6.3-4 NHANES ingestion (validation only; no evaluation)")
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    try:
        rep = ingest(a.raw, a.out)
    except (IngestionError, KeyError) as e:
        print(f"ingestion failed: {e}", file=sys.stderr)
        return 1
    return 1 if rep["n_contract_errors"] or rep["n_invalid_m1_profiles"] else 0


if __name__ == "__main__":
    sys.exit(main())
