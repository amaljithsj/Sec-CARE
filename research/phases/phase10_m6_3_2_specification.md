# Phase 10 — M6.3-2 Implementation Specification: synthetic raw-record mapping and cohort rules
**Project:** Sec-CARE · **Date:** 2026-12-29 · **Status:** **Approved 2026-12-29; implemented on synthetic records (`phase10_m6_3_2_implementation_report.md`).** *(Previous value: "Specification for review. Implementation NOT started and NOT authorized.")*

**Scope of M6.3-2 (architecture §10):**
- `sec_care/eval/mapping.py`: a raw record dict → `PatientProfile` + `Baseline` + `MappingRecord`;
- `sec_care/eval/cohort.py`: the frozen §4.3 eligibility rules + the cohort-flow table;
- tests on **synthetic raw records** built from documented codebook value sets.

**Out of scope:**
- XPT reading, pandas, downloads (M6.3-4; G3–G5);
- B5 (G2), the pilot (G6), the main run (G8);
- any change to M1–M5, the frozen M6.1 plan or CARE-LG.

**Evidence tags:**

| Tag | Meaning |
|---|---|
| [P] | frozen M6.1 plan |
| [M] | M6.2 mapping CSV / resolution reports |
| [C] | code, verified by reading it or by running M1 `readiness()` on 2026-12-29 |
| [D] | NHANES documentation already cited in M6.2 |
| [U] | unverified, so it must be checked before use |
| [G] | decision for the project lead |

> No clinical mapping, threshold or equivalence is introduced here. Where the source does not determine a value, the spec lists options and a **fail-closed** interim rule. It never picks a clinical answer.

---

## 1. Design principles
1. **Never guess.** A value is KNOWN only when a source variable states it. Otherwise it is UNKNOWN, or the patient is NON_REPRESENTABLE with a reason code. A missing safety input is never set to normal or absent [P §4.4].
2. **Fail closed on open decisions.** Until a decision below is made, a record that needs it maps to a labelled interim outcome: status NON_REPRESENTABLE, reason `PENDING_<decision-id>`.
   - Such a patient stays in denominators and is never a success.
   - `run.py` refuses (exit 1) any non-synthetic run in which a `PENDING_*` reason occurs, so no real result can depend on an undecided mapping.
3. **Pure and deterministic.** The same raw record and mapping-table version give a byte-identical profile and `MappingRecord`.
4. **Full provenance** per input (§6).
5. **M1 is the authority on relevance.** Mapping sets values / `False` / `UNKNOWN`. Whether an UNKNOWN matters is decided by M1 `readiness()` (relevance gating), never by the mapper.
6. **M1 pid is always `"p"`** (L-M6.3-01). The record id lives only in the harness records.

## 2. Raw-record input contract (synthetic)
- **Container:** `{"synthetic_dataset": true, "mapping_table_version": "<id>", "records": [...]}`.
- **Each record:** `{"record_id", "synthetic": true, "components": {"DEMO": {...}, "BPXO": {...}, "TCHOL": {...}, "HDL": {...}, "GHB": {...}, "BIOPRO": {...}, "DIQ": {...}, "KIQ_U": {...}, "BPQ": {...}, "MCQ": {...}, "RXQ_RX": [ {drug row}, ... ]}}`.
  - Variable names and codes follow the M6.2 mapping CSV [M].
  - A missing component means every variable in it is missing.
  - `RXQ_RX` is a list of drug rows (one-to-many), each with `RXDUSE`, `RXDDRUG`, `RXDDRGID` and the RXQ_DRUG category / ingredient fields used by the mapping table.
- **Synthetic guard:** records, values and drug rows are invented. Ids use the reserved prefix `syn-`, so they cannot look like real SEQNs. Non-synthetic input is refused, as in M6.3-1.

## 3. The four unresolved mappings
### 3.1 Fenofibric acid — **D-M6.3-05 [G]**
| Aspect | Specification |
|---|---|
| Source | RXQ_DRUG category 241 FIBRIC ACID DERIVATIVES; drug names gemfibrozil / fenofibrate / fenofibric acid [M row 20] |
| M1 representation | `fibrate ∈ {"none","gemfibrozil","fenofibrate"}` or `UNKNOWN`; `False` is invalid (raises) [C]. `UNKNOWN` means **"on a fibrate of unknown type"**: M1 branches over `{gemfibrozil, fenofibrate}` only [C: `BRANCH_VALUES["fibrate"]`] |
| Reliable? | **Agent identity: yes** (named). **Mapping to an M1 value: no.** M1 has no fenofibric-acid value, and treating it as fenofibrate is a clinical equivalence claim that no cited source in this project supports [U] |
| Options | **A.** Map to `"fenofibrate"` as a labelled assumption `FENOFIBRIC_ACID_AS_FENOFIBRATE`. This needs a citation-verified source (e.g. the product label) supporting equivalence **for the statin–fibrate rules M1 encodes**. **B.** Patient NON_REPRESENTABLE, reason `FIBRATE_AGENT_NOT_IN_M1`. **C.** `UNKNOWN`: **not recommended**. The branch would include gemfibrozil, which is known to be false for this patient, so the scenario set would misstate the record |
| Interim (fail closed) | NON_REPRESENTABLE, reason `PENDING_D-M6.3-05` |
| Must not | infer the agent from the category alone; collapse fenofibric acid into "none"; use `UNKNOWN` to stand for a known agent |
| Tests | each named agent → its value; fenofibric acid → the interim reason (and, once decided, the chosen rule); category-241 product with an unrecognised name → NON_REPRESENTABLE `FIBRATE_AGENT_UNRECOGNISED`; two different fibrates in one record → NON_REPRESENTABLE `MULTIPLE_FIBRATES`; mapper output accepted by `PatientProfile.validate()` |

### 3.2 Sacubitril/valsartan (ARNI) — **D-M6.3-06 [G: confirm]**
| Aspect | Specification |
|---|---|
| Source | RXQ drug name and ingredient categories. Valsartan is an angiotensin II inhibitor (category 56 [M: D-M6-08 resolution]). How the **combination product** is categorised in RXQ_DRUG is **[U]**: it must be checked in the documentation already cited before coding the rule |
| M1 representation | `baseline_bp_state` must be one of the 16 canonical states [C: `BP_STATES`]. No state contains a neprilysin inhibitor |
| Reliable? | **No.** Mapping it to state `B` (ARB) would drop the neprilysin-inhibitor component, an invented equivalence |
| Protocol position | Frozen §4.3: "regimens outside the 16 canonical states (status NON_REPRESENTABLE, kept in overall denominators)" [P]. NON_REPRESENTABLE is therefore **already determined by the protocol**; only confirmation is needed |
| Rule | any regimen containing sacubitril → NON_REPRESENTABLE, reason `BP_AGENT_OUTSIDE_ACTION_SPACE:ARNI` |
| Must not | map to `B`; classify the product by its valsartan ingredient alone |
| Tests | ARNI alone; ARNI + CCB; ARNI + thiazide → all NON_REPRESENTABLE with that reason. **Regression guard:** ingredient-level class mapping must not turn ARNI into `B`. Valsartan alone → `B` (control) |

### 3.3 Glycemic baseline — **D-M6.3-07 [G]**
| Aspect | Specification |
|---|---|
| Source | RXQ categories 214 biguanides, 458 SGLT-2 inhibitors, 373 GLP-1 receptor agonists; other antidiabetic categories (insulin, sulfonylureas, DPP-4 inhibitors, thiazolidinediones, …; codes [U]) [M row 23]. DIQ050 / DIQ070 self-report [U: not in the mapping CSV] |
| M1/M3 representation | `on_metformin` tri-state, with branch `metformin_status ∈ {on, naive}` [C]. The planner derives the baseline glycemic tier **only** from metformin: `g0 = "met"` if on metformin, else `"none"` (`planner.py` lines 395–396) [C]. `GLYC_TIERS` includes `met_sglt2i` / `met_glp1ra` as **actions**, not as baselines [C] |
| Reliable? | **Metformin presence: yes**, including combination products, via ingredient categories. **Whole baseline: no** for patients on SGLT2i, GLP-1RA, insulin, sulfonylurea, DPP-4i or TZD. The planner could propose adding an agent the patient already takes, and other agents have no representation |
| Options | **A.** Patient NON_REPRESENTABLE if any non-metformin antidiabetic is present (reason `GLYCEMIC_BASELINE_OUTSIDE_MODEL`). **B.** Evaluate, with `on_metformin` from the metformin ingredient only, the label `GLYCEMIC_BASELINE_INCOMPLETE`, and glycemic outputs marked not interpretable. Admissible only if **BP outcomes are shown to be invariant to the glycemic baseline**. The code comment says the domains are "independent of the BP choice" (`planner.py` line 316) [C], but the whole-program infeasibility fallback (lines 403–408) couples them, so invariance must be tested, not assumed. Either option is a **deviation-log entry** before outcomes (D-M6.3-13) |
| Interim (fail closed) | non-metformin antidiabetic present → NON_REPRESENTABLE `PENDING_D-M6.3-07`. Metformin only, or no antidiabetic (with medication response known) → mapped |
| UNKNOWN | RXDUSE 7/9 → `on_metformin = UNKNOWN`. M1 gates its relevance; the baseline BP/statin state is then also unknown, so the patient is not evaluable anyway (§5.3) |
| Must not | infer metformin from a diabetes diagnosis or HbA1c; infer "no antidiabetic" from diabetes = no; set g0 to `met_sglt2i` / `met_glp1ra` (not a planner input) |
| Tests | metformin single and combination product (e.g. a metformin + DPP-4i product) → `on_metformin = True`, plus the interim reason for the second ingredient; no drugs with RXDUSE = 2 → `False`; RXDUSE 7/9 → `UNKNOWN`; SGLT2i / GLP-1RA / insulin alone → interim reason; mapper never calls the planner. For option B: a synthetic BP-invariance test (B0 status and BP path identical for g0 = none vs met on matched profiles) |

### 3.4 Diabetes "borderline" (DIQ010 = 3) — **D-M6.3-08 [G]**
| Aspect | Specification |
|---|---|
| Source | DIQ010: 1 Yes; 2 No; 3 Borderline; 7/9 → UNKNOWN [M row 18]. HbA1c LBXGH [M row 11] |
| M1 representation | `diabetes_dx` tri-state, with branch `diabetic`. M1 also treats HbA1c ≥ 6.5 as diabetic (guidelines.py line 380) [C]. Probed 2026-12-29 [C]: `diabetes_dx = UNKNOWN` + HbA1c 7.0 → READY (resolved by HbA1c); `UNKNOWN` + HbA1c 5.5 → needs branch `diabetic` (HbA1c < 6.5 does **not** establish absence); `False` + HbA1c 7.0 → READY, no warning |
| Reliable? | **No.** "Borderline" is neither a diagnosis nor a documented absence |
| Options | **A (least assumption).** `UNKNOWN`, label `DIQ010_BORDERLINE`; M1 resolves it via HbA1c or branches. **B.** `False` (KNOWN_ABSENCE): an inference that a borderline self-report means "not diabetic"; a labelled assumption, S2-type only. **C.** `True`: no source supports it |
| Interim | option A **is** assumption-free and safe. It is still listed for decision because it enlarges S1 |
| Must not | combine DIQ010 with HbA1c inside the mapper (M1 does that); "correct" a DIQ010 = 2 when HbA1c ≥ 6.5 (pass both values; record the label `DX_HBA1C_DISCORDANT`) |
| Tests | 1 → True; 2 → False; 3 → UNKNOWN + label; 7/9/missing → UNKNOWN; 3 with HbA1c 7.0 → READY via M1; 3 with HbA1c 5.5 → branch `diabetic`; 2 with HbA1c 7.0 → values passed unchanged + discordance label |

## 4. Other mappings needed by M6.3-2 (decided or protocol-fixed)
| Input | Rule | Basis |
|---|---|---|
| `pid` | `"p"` always; `record_id` kept separately | L-M6.3-01 |
| `sbp0` / `dbp0` | mean of valid examination readings BPXOSY1–3 / BPXODI1–3 ("one occasion"); the validity definition is D-M6.3-11 | [P §4.3] |
| `tc0`, `hdl0`, `potassium`, `alt`, `hba1c` | direct; missing → UNKNOWN (TC/HDL missing → core exclusion) | [M] |
| `egfr` | CKD-EPI 2021 from creatinine, age, sex (Inker 2021 *NEJM*, already cited in the mapping CSV); implementation tested against published worked examples (citation-verified) | [M]; IDMS question D-M6.3-12 |
| `alt_uln` | always UNKNOWN (no source) → branch `alt3x` | [M] |
| `acute_hepatic_failure` | always UNKNOWN (no equivalent source) → every patient in S1; S0 = ∅ | [M], D-M6-18 |
| `aki_flag` | UNKNOWN | [M] |
| `risk10_percent` | UNKNOWN | D-M6-20 |
| `pregnant` | §4.4 table: males → `False` + `NA_BY_DEFINITION`; women 40–44 by RIDEXPRG (1 True, 2 False, 3/missing UNKNOWN); women 45–79 → UNKNOWN | [P §4.4] |
| `dialysis` | KIQ022 = 1 and KIQ025 = 2 → `False` + `DIALYSIS_STATUS_AT_INTERVIEW`; KIQ022 = 2, KIQ025 = 1, and 7/9 → **UNKNOWN** (the assumption-free mapping while D-M6-19 is unresolved) | D-M6-19 |
| `baseline_bp_state` | ingredient classes A/B/C/D → canonical state at standard dose, label `STANDARD_DOSE_ASSUMED`; ACEi + ARB, beta-blocker, loop, potassium-sparing, other classes, ARNI, "unspecified" combination products → NON_REPRESENTABLE with a reason; observed dose UNKNOWN kept in the record | D-M6-08 |
| `baseline_statin_tier` | any statin → tier 1, label `STATIN_TIER1_ASSUMED`; none (response known) → 0; "unspecified statin" product → D-M6.3-14 | D-M6-08 |
| `loop_dose_feq_mg` | on a loop diuretic → patient NON_REPRESENTABLE (outside action space); no loop and response known → 0; RXDUSE 7/9 → UNKNOWN | [M] |
| `asthma`, `asthma_uncontrolled`, `compelling_cardiac_indication` | UNKNOWN (not mapped for planning). M1 gates them; probed 2026-12-29: READY with UNKNOWN [C] | [M] |
| `baseline_lifestyle`, `target_sbp` | frozen: `()`; `cfg.target_sbp` | [P] |

**Medication timing:** RXQ records use in the **past 30 days**, which is treated as current use. This is a labelled assumption, `MEDS_PAST_30_DAYS` (D-M6.3-15).

## 5. Cohort rules (`cohort.py`, frozen §4.3)
### 5.1 Ordered flow
Each step is recorded with counts, and the counts reconcile exactly:

| Step | Rule | Undeterminable case |
|---|---|---|
| 1 | Source: participants in the input | — |
| 2 | MEC-examined: RIDSTATR = 2 | missing → not eligible (examination data absent) |
| 3 | Age 40–79: RIDAGEYR in [40, 79]; 80 = top-coded → excluded | missing → not eligible (reason recorded) |
| 4 | BP relevance: mean examination SBP ≥ 130 **or** currently taking a BP-lowering drug of any class | **D-M6.3-10:** which sources define "taking" (RXQ categories, BPQ050A, or both), and what happens when SBP < 130 and medication use is unknown. Interim: `ELIGIBILITY_UNDETERMINED`, counted and reported; never silently included or excluded |
| 5 | Core-input exclusions (the only ones): no valid SBP/DBP reading; TC missing; HDL missing | — |
| = | **N_elig** | — |

### 5.2 After N_elig
Every eligible patient gets exactly one of:
- **evaluable** (a profile produced);
- **NON_REPRESENTABLE** (reason code);
- **INSUFFICIENT_INFORMATION** (mapping-level reason, e.g. RXDUSE 7/9: M1 needs a concrete baseline BP/statin state).

All stay in N_elig. **There are no other exclusions** [P §4.3].

### 5.3 Must not
- exclude for missing safety inputs;
- exclude non-representable regimens;
- tune any criterion on observed results;
- change any rule except through the §4.3 logged-amendment rule.

## 6. Record identity, missing-data states and provenance
**Identity:**
- `record_id` is a string, unique per input file (duplicate → refusal, exit 1).
- Component rows are joined on `record_id`. A duplicate id within any one-row component → refusal. There is no silent de-duplication.
- Drug rows are many-to-one.
- `record_id` appears in `PatientResult.pid` and every table. It never reaches M1, where pid is `"p"`.

**Input categories** (per input, recorded):

| Category | Representation |
|---|---|
| KNOWN_VALUE | value |
| KNOWN_ABSENCE | `False` (`"none"` / `0` where the M1 type requires) |
| NOT_APPLICABLE | `False` + label `NA_BY_DEFINITION` |
| UNKNOWN | `UNKNOWN` |

- **Special codes:** refused / don't-know codes (7, 9, and their multi-digit forms per codebook), codebook "missing", DBP 0, and any value outside `RANGES` → UNKNOWN with a raw-code label. A value outside `RANGES` that is not a documented code → **MAPPING_ERROR** (`EVALUATION_ERROR`-like; run exit 2), never clipped.
- **Patient statuses from mapping:** evaluable / NON_REPRESENTABLE (reason) / INSUFFICIENT_INFORMATION (reason) / `ELIGIBILITY_UNDETERMINED` (cohort level).

**`MappingRecord`** (JSON, deterministic):
- `record_id`; cohort-step outcomes;
- per input: category, source variables, raw values, mapping-rule id, labels;
- NON_REPRESENTABLE / INSUFFICIENT reason codes;
- D-M6-08 assumption labels and the observed-dose `UNKNOWN`;
- the list of `PENDING_*` decisions hit.

**Manifest additions:**
- mapping-table version and SHA-256;
- SHA-256 of `mapping.py` / `cohort.py` (already covered by the code-hash list);
- raw-input SHA-256;
- the decision ids in force and their status.

## 7. Tests required
- **`test_eval_mapping.py`:** all tests in §3.1–3.4; every row of §4 (incl. pregnancy table, dialysis table, D-M6-08 regimen table with NON_REPRESENTABLE reasons, special codes → UNKNOWN, out-of-range → MAPPING_ERROR); output always passes `PatientProfile.validate()`; no safety input is ever `None`; never `False` for an unknown; round-trip and determinism of `MappingRecord`; **no mapper path calls M3, M4 or M5**.
- **`test_eval_cohort.py`:** each flow step on boundary values (age 39/40/79/80; SBP 129.x/130; RIDSTATR 1/2; TC/HDL missing); counts reconcile; `ELIGIBILITY_UNDETERMINED` counted; nothing excluded for missing safety inputs; NON_REPRESENTABLE kept in N_elig.
- **Integration:** synthetic raw records → mapper → existing M6.3-1 pipeline (B0). Status per record as expected; `PENDING_*` in a non-synthetic run → exit 1; record ids preserved.
- **Guards:** all existing 1,420 tests still pass; no M1–M5 file changes (Git diff empty outside `sec_care/eval/`, `tests_seccare/`, docs).

## 8. Decisions and blockers
*Status as of specification (historical). Current status: decision register §R (2026-12-29).*

| ID | Decision | Blocks M6.3-2 coding? | Blocks pilot (G6)? |
|---|---|---|---|
| D-M6.3-05 | fenofibric acid | no (fail closed) | yes |
| D-M6.3-06 | ARNI → NON_REPRESENTABLE (protocol-determined; confirm) | no | confirmation needed |
| D-M6.3-07 | glycemic baseline representation (A or B) | no (fail closed) | yes |
| D-M6.3-08 | DIQ010 = 3 (A recommended as least assumption) | no | yes |
| D-M6.3-09 | **new finding:** M1 `fibrate = UNKNOWN` means "type unknown", **not** "use unknown". Fibrate **use** unknown (RXDUSE 7/9) has no M1 representation. Such patients are INSUFFICIENT_INFORMATION in any case (baseline BP/statin unknown), so the issue is contained, but it must be recorded | no | record only |
| D-M6.3-10 | BP-relevance operationalisation (RXQ / BPQ050A; undetermined case) | no (interim status) | yes (deviation log before outcomes) |
| D-M6.3-11 | valid BP reading definition (e.g. DBP 0; minimum readings; SBP mean when a DBP is invalid) | no (parameterised) | yes |
| D-M6.3-12 | creatinine IDMS traceability for eGFR | no | yes |
| D-M6.3-13 | deviation-log wording for NON_REPRESENTABLE reasons outside the BP regimen (fibrate, glycemic) | no | yes |
| D-M6.3-14 | "unspecified statin" products (tier assumption or NON_REPRESENTABLE) | no (fail closed) | yes |
| D-M6.3-15 | `MEDS_PAST_30_DAYS` as current use (labelled assumption) | no | yes |
| D-M6-19 | dialysis skip pattern: UNKNOWN used meanwhile | no | no (UNKNOWN is assumption-free) |
| [U] items | RXQ_DRUG category codes for ARNI and for non-metformin antidiabetics; special-code values per variable | must be verified from the already-cited documentation **before** the corresponding rules are coded | — |

**Blocker for starting implementation:** only your approval of this specification, including the fail-closed `PENDING_*` design. No data, B5 or pilot is involved.
