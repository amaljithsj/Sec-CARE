# Phase 10 — M6.2 Pre-Download Feasibility Report
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Status:** **Feasibility assessment only. For independent review.**
- **No raw NHANES data downloaded.** Only official HTML documentation and codebook pages were retrieved.
- No benchmark code, no `sec_care/eval/`, no experiment or patient-level simulation.
- Protocol: `phase10_m6_plan.md` rev 3.1 (ACCEPTED and FROZEN).
- Machine-readable mapping: `phase10_m6_2_nhanes_to_seccare_map.csv` (30 rows).

> Research software, not for clinical use. Counts quoted from codebooks are whole-sample frequencies across all ages and are **not** cohort counts.

## 1. Sources consulted (official NHANES/NCHS documentation; retrieved 2026-12-06)
**Codebooks** (`https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/<FILE>.htm`):

| Codebook | First published |
|---|---|
| P_DEMO | May 2021 |
| P_BPXO | May 2021 |
| P_TCHOL | Aug 2021 |
| P_HDL | Aug 2021 |
| P_GHB | May 2021 |
| P_BIOPRO | Aug 2021 |
| P_RXQ_RX | Sep 2021 |
| P_KIQ_U | Aug 2021 |
| P_BPQ | May 2021 |
| P_DIQ | May 2021 |
| P_SMQ | Aug 2021 |
| P_MCQ | Aug 2021 |
| P_BMX | May 2021 |
| P_ALB_CR | Aug 2021 |

**Other pages:**
- Drug information file `RXQ_DRUG` (1988–2020; first published Aug 2007, last revised Sep 2021): `https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/1988/DataFiles/RXQ_DRUG.htm`.
- Data listing pages (sizes): `https://wwwn.cdc.gov/nchs/nhanes/search/datapage.aspx?Component=<Demographics|Examination|Laboratory|Questionnaire>&Cycle=2017-2020`.
- Cycle page: `https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?Cycle=2017-2020`, which links the NCHS Data User Agreement at `https://www.cdc.gov/nchs/policy/data-user-agreement.html`. That page returned **HTTP 403** to automated retrieval.
- eGFR equation citation: Inker LA et al. *NEJM* 2021, doi:10.1056/NEJMoa2102953, verified via Crossref with the citation-verification script. Coefficients **not yet** checked.

Local copies of these pages are in the session scratchpad (`nhanes_docs/`) for traceability. They are not committed to the project.

## 2. F1–F8 results
| Check | Result | Evidence |
|---|---|---|
| **F1 Cycle** | **Verified.** NHANES 2017–March 2020 pre-pandemic: "data collected from 2019 to March 2020 were combined with data from the NHANES 2017-2018 cycle to form a nationally representative sample". Files use the `P_` prefix | P_DEMO component description; cycle page |
| **F2 Variables** | **Verified** for all core variables (table in §3) with exact names, labels, targets and value codes. Absent sources confirmed: ALT upper limit of normal, acute hepatic failure, AKI, medication dose | codebooks in §1 |
| **F3 Input mapping** | **Done** (§3; CSV). 21 inputs supplied or derivable, 6 not suppliable, 3 not needed for planning | mapping CSV |
| **F4 Medication / dose** | **Classes supported** via the RXQ_DRUG Multum therapeutic categories. **No dose or strength variable exists** in P_RXQ_RX (its variables: SEQN, RXDUSE, RXDDRUG, RXDDRGID, RXQSEEN, RXDDAYS, RXDRSC1–3, RXDRSD1–3, RXDCOUNT) or in RXQ_DRUG | P_RXQ_RX, RXQ_DRUG (§4) |
| **F5 Missingness** | Whole-sample codebook counts only (§3). Eligible-subgroup missingness **cannot** be determined without the data | codebooks |
| **F6 Survey design** | **Verified:** WTMECPRP (full-sample MEC weight), SDMVPSU (1–3), SDMVSTRA (149–172); "Twenty-four masked variance strata and 49 masked primary sampling units" | P_DEMO |
| **F7 Access / terms** | **Partially verified.** Public-use files are listed openly with direct XPT links. The NCHS Data User Agreement page could **not** be retrieved automatically (403), so it must be read and accepted manually by the user. RXQ_DRUG embeds the **Multum Lexicon End-User License** (Appendix 1): derivative works must carry notices stating they are derived from the Multum Lexicon and changed, with dates. This applies to our medication mapping table | RXQ_DRUG Appendix 1; cycle page |
| **F8 Size** | **Verified** (official listing). Required: P_DEMO 3.4 MB, P_BPXO 1015.5 KB, P_TCHOL 287.1 KB, P_HDL 287.1 KB, P_GHB 163.7 KB, P_BIOPRO 3.3 MB, P_RXQ_RX 15.4 MB, P_KIQ_U 1.1 MB, P_BPQ 878.4 KB, P_DIQ 3.2 MB, P_SMQ 1.4 MB, P_MCQ 7.2 MB, plus RXQ_DRUG 3.2 MB. **Total ≈ 40.8 MB** (≈ 43.2 MB with the optional P_BMX 2.4 MB) | data listing pages |

## 3. Sec-CARE input mapping (summary; full detail in the CSV)
**Missing-data categories** (frozen §4.4): KNOWN_VALUE, KNOWN_ABSENCE, NOT_APPLICABLE, UNKNOWN. No unknown safety input is imputed.

| Sec-CARE input | NHANES source (verified name) | Whole-sample missing / total (codebook; all ages) | Category rules / decision |
|---|---|---|---|
| eligibility: examined, age | RIDSTATR (2 = examined: 14,300 of 15,560); RIDAGEYR (top-coded at 80; 682 coded 80) | 0 / 15,560 | frozen eligibility |
| pregnant | RIDEXPRG (released only for women 20–44: 1 = 87; 2 = 1,604; 3 = 183) | 13,686 / 15,560 by design | males: NOT_APPLICABLE. Women 40–44: 1 → KNOWN_VALUE, 2 → KNOWN_ABSENCE, 3/missing → UNKNOWN. Women ≥ 45: UNKNOWN |
| SBP0 / DBP0 | BPXOSY1–3 / BPXODI1–3 (oscillometric) | 1,304 / 11,656 (reading 1) | mean of available readings; none → core exclusion; transfer label (protocol differs from Keenan's mercury mean of 2) |
| TC0, HDL0 | LBXTC; LBDHDD | 1,370 / 12,198 each | core exclusion if missing |
| HbA1c | LBXGH | 672 / 10,409 | UNKNOWN if missing (relevance-gated) |
| eGFR | derived from LBXSCR (enzymatic method) | 934 / 10,409 | CKD-EPI 2021 (citation verified; coefficients and IDMS traceability **unresolved**); missing → UNKNOWN (branch `egfr_band`) |
| potassium | LBXSKSI | 943 / 10,409 | missing → UNKNOWN (branch `k_band`) |
| ALT | LBXSATSI | 936 / 10,409 | KNOWN_VALUE |
| **ALT upper limit of normal** | **none** | — | UNKNOWN for all → branch `alt3x` (+ scenario `alt` when alt3x = yes). **No ULN value may be invented** |
| **acute hepatic failure** | **none.** MCQ160l / MCQ170l / MCQ500 ask about *any* (chronic) liver condition, which is not equivalent | — | UNKNOWN for all → branch `hepatic_failure` |
| dialysis | KIQ025, asked only if KIQ022 = 1 ("weak/failing kidneys": Yes 383; No 8,834; DK 15) | KIQ025 8,849 / 9,232 (skip) | KIQ025 1/2 → known. **KIQ022 = 2 (skipped): derived absence vs UNKNOWN undecided (D-M6-19)** |
| diabetes | DIQ010 (Yes 1,445; No 13,249; Borderline 284; DK 8) | 0 / 14,986 | **borderline mapping undecided**; M1 also uses HbA1c ≥ 6.5 |
| metformin, fibrate, BP classes, statins, SGLT2i / GLP-1RA | RXDUSE / RXDDRUG / RXDDRGID + RXQ_DRUG Multum categories | RXDDRUG blank 8,716 / 32,962 rows (person-drug file) | §4 |
| loop-diuretic dose, AKI | none (loop presence via category 154; no dose) | — | UNKNOWN; relevant only at eGFR 15–<30 (branches `click_loop`, `aki`) |
| risk10 (PCE) | none (PCE not implemented) | — | UNKNOWN unless D-M6-01 adopts PCE. Treatment-naive patients with SBP < 140 and DBP < 90 need branch `stage2` (D-M6-20) |
| target SBP; baseline lifestyle | protocol | — | 130 / 140; empty lifestyle (labelled) |
| asthma, compelling indication | MCQ010 / MCQ035 / MCQ160 items | — | not needed (beta-blockers are outside Sec-CARE's action space) |
| survey design | WTMECPRP, SDMVPSU, SDMVSTRA | 0 / 15,560 | weighted secondary analyses |

**Inputs NHANES cannot supply:**
- ALT upper limit of normal;
- acute hepatic failure;
- AKI;
- loop-diuretic dose;
- medication dose / strength (BP agents and statins);
- 10-year risk (requires PCE).

Dialysis is only partially suppliable (skip pattern).

## 4. Medication and dose mapping
- **Classes are supported.** RXQ_DRUG assigns Multum therapeutic categories per drug and per ingredient (RXDDCI1A–RXDDCI4C, RXDDCN1A–RXDDCN4C; December 2019 Multum classification):

  | Category | ID |
  |---|---|
  | ACE inhibitors | 42 |
  | angiotensin II inhibitors (ARBs) | not captured; to confirm |
  | calcium channel blocking agents | 48 |
  | thiazide and thiazide-like diuretics | 156 |
  | antihypertensive combinations | 55 (e.g. 467 ACEi + thiazide, 473 ARB + thiazide, 476 ACEi + CCB, 479 ARB + CCB; ingredients classified individually) |
  | statins | 173 |
  | fibric acid derivatives | 241 |
  | biguanides | 214 |
  | SGLT-2 inhibitors | 458 |
  | GLP-1 receptor agonists | 373 |
  | beta-blockers | 47 / 274 / 275 |
  | loop diuretics | 154 |
  | potassium-sparing diuretics | 155 |

- **No dose or strength information.** Consequences:
  - BP baseline states can only be single-class / combination labels. Double-dose states (A2, B2, C2, D2) are **not derivable**.
  - Statin intensity (tier 1 vs 2) is **not derivable**.
  - The frozen protocol (§4.3) prespecifies standard dose and moderate intensity as **labelled assumptions** (never treated as known values). The feasibility finding confirms that this assumption would apply to **every** treated participant (D-M6-08 confirmation needed). No dose equivalence is defined here.
- **Unsupported or non-representable:**
  - beta-blockers, loop diuretics, potassium-sparing diuretics and other antihypertensive classes;
  - concurrent ACEi + ARB;
  - baseline SGLT2i / GLP-1RA without metformin, insulin and sulfonylureas: the planner derives the glycemic baseline from `on_metformin` only (representation decision needed);
  - non-dihydropyridine CCBs fall under Sec-CARE class C by class-effect assumption (M2-EG-2);
  - fenofibric acid: mapping to `fenofibrate` undecided.
- **Missing medication response:** RXDUSE = 7/9 (refused / don't know) → medication-derived inputs UNKNOWN. M1 requires known baseline BP and statin states, so these patients are not evaluable (status reported).
- **Licence:** any mapping table derived from Multum categories must carry the Multum notices (RXQ_DRUG Appendix 1).

## 5. Feasibility of the frozen analysis sets: blocking finding
- **Every** participant has UNKNOWN acute hepatic failure, and every participant with ALT has UNKNOWN ALT upper limit of normal.
- Both are always required by M1 (`always_required(hepatic_failure)`; `alt_uln` required whenever ALT is known; `guidelines.py` readiness logic, read-only).
- So **S0 (no branch needed) is expected to be empty or near-empty**, and every patient falls into S1.
- **Consequence:** the frozen primary common analysis set C (defined on S0, plan §9.2) would be **empty**, and the primary confirmatory comparison could not be run as specified.
- This requires a **logged protocol amendment before any outcome is computed** (D-M6-18). Options to review:
  - **(a)** define C on scenario-invariant S1 patients under all-scenario semantics. The frozen plan already contains this as a sensitivity set;
  - **(b)** S2 declared assumptions (e.g. hepatic failure absent in MEC-examined participants). The frozen plan allows S2 only as secondary;
  - **(c)** keep the plan and report that the primary comparison is infeasible.
- No ALT ULN value may be invented under any option.

**Minimum scenario multiplicity per patient** (from M1 branch definitions):
- hepatic failure {yes, no} × alt3x {no, yes × alt scenario {hard, warn}} = **6**;
- × 2 for women ≥ 45 (pregnancy);
- × 3 if potassium is missing;
- × 4 if creatinine is missing;
- × 2 if dialysis is UNKNOWN;
- × 2 for treatment-naive patients with SBP < 140 and DBP < 90 (stage2).

Typical patients: 6–24 scenarios; worst case in the hundreds. These counts are derived from the rule structure, not from data.

## 6. Cohort-flow estimate (documentation and local metadata only)
- **Documentation:** P_DEMO lists 15,560 participants, of whom 14,300 were interviewed and MEC-examined; 682 are aged ≥ 80 (top-coded). The codebooks do **not** give counts for ages 40–79 or for the BP-relevance criterion.
- **Indicative local metadata (not a cohort count):**
  - CARE-LG's existing derived file `data/nhanes_real_full.csv` (same cycle; ages 40–79 with complete PCE inputs, per CARE-LG's cohort-flow table) has 4,539 rows.
  - Read-only counting of its derived columns: 2,746 rows have `systolic_bp` ≥ 130 or `treated_bp` = True (SBP ≥ 130: 1,877; treated: 1,810).
  - This uses CARE-LG's own derivations (BP averaging, treatment definition and PCE-input completeness are unverified), so it is **only an order-of-magnitude indication** (low thousands).
- **Actual eligible counts require processing the raw files** (after authorization).

**Likely exclusions or non-evaluable categories:**
- missing BP readings (whole-sample reading-1 missingness 1,304 / 11,656);
- missing TC / HDL;
- NON_REPRESENTABLE regimens (beta-blocker, loop and other classes; ACEi + ARB);
- medication response refused / don't know;
- SCENARIO_EVALUATION_INCOMPLETE beyond the scenario budget.

## 7. Resource estimate
- **Download:** ≈ 41–43 MB (13 files).
- **Storage:** derived tables are small (tens of MB).
- **Compute** (rough, single-threaded; to be measured in the pilot):
  - Indicative ≈ 2,700 patients × ~12 scenarios × ~1–2 s (M3 + M4 + M5 per evaluation) ≈ 9–18 h for B0.
  - Baseline arms add M4 / M5 time; multi-core local parallelism is possible; no paid resources.
- **Software:** an XPT reader as a new pinned dependency (D-M6-10).
- **Human review:** drug-class mapping, Multum licence notices, the NCHS agreement.

## 8. Remaining blockers before any download
| ID | Blocker | Needed |
|---|---|---|
| X1 | Frozen primary set C empty (§5) | protocol amendment decision **D-M6-18**. **Status 2026-12-08: PROPOSED, pending review** (`phase10_m6_2_d_m6_18_resolution.md`): retain Option A. The confirmatory comparison is not executable under the frozen protocol (C ⊆ S0 = ∅); no amendment; no substitute confirmatory analysis; E1 and the prespecified descriptive estimands retained. Alternatives B / B-struct / C / S2-primary are not demonstrated feasible and change the estimand (S2-primary contradicts D-M6-07). An amendment remains permitted by the §4.3 freezing rule if decided before outcomes **ACCEPTED (user, 2026-12-08): Option A; no replacement confirmatory test.** |
| X2 | NCHS Data User Agreement not retrieved (403) | user reads and accepts manually |
| X3 | Dialysis skip pattern | decision **D-M6-19** (derived absence vs UNKNOWN). **Status 2026-12-06: investigated, UNRESOLVED** (`phase10_m6_2_d_m6_19_resolution.md`): KIQ022 = 2 and KIQ025 = 1 lack documentary support; currently UNKNOWN. **2026-12-08 consolidated review:** no new evidence; remains UNRESOLVED; not blocking for descriptive evaluation (frozen §4.4 UNKNOWN → branch) |
| X4 | Dose absent for all treated participants | confirm the frozen labelled-assumption rule (D-M6-08); double-dose baselines not representable. **Status 2026-12-08: PROPOSED (evidence-supported), pending review** (`phase10_m6_2_d_m6_08_resolution.md`): confirm the frozen §4.3 rule with provenance safeguards (observed dose = UNKNOWN kept separately; assumed inputs labelled; agent-equivalence label for statins); no dose-level effect claims. Open: effect of the dose assumption on treated-patient endpoints; restricted-use dose data; statin agent equivalence. **Clarified 2026-12-08 (§10 of that report):** no dose embedded in RXDDRUG / RXDDRGID (one code per generic name), so no partial recovery; the §4.3 'no dose data' branch applies as prespecified; observed UNKNOWN vs assumed label kept in the per-patient mapping record (as for `NA_BY_DEFINITION`), with no M1–M5 or protocol change; treated / untreated breakdown permitted as descriptive exploratory reporting (§9.4), logged in the deviation log, with no amendment. Status: PROPOSED (clarified), pending review. **Wording corrected 2026-12-08 (§10.5):** BP-untreated patients need no assumed antihypertensive dose, but the tier-1 statin assumption may still affect their cholesterol outputs; the baseline statin tier does not affect the primary BP endpoint. Deviation-log entry drafted as a pre-outcome documentation requirement. **D-M6-08 remains PROPOSED, pending independent review** **ACCEPTED (user, 2026-12-08)**, with assumptions, limitations and evidence gaps preserved. |
| X5 | risk10 requires PCE | decision **D-M6-20** (branch `stage2` vs PCE under D-M6-01). **Status 2026-12-08: SUPPORTED for the native primary evaluation, with clarifications** (`phase10_m6_2_d_m6_20_resolution.md`): PCE not required; risk10 input = explicit UNKNOWN for all (readiness `not_needed` for treated baselines); branch `stage2` for treatment-naive SBP 130–139 and DBP < 90; PCE only for optional O / labelled S2. D-M1-ESCAL-PROVISIONAL (risk threshold; PCE vs PREVENT) remains unresolved. `stage2` patients are outside B-struct (feasibility limitation). **2026-12-08 consolidated review:** secondary summaries (ACC, AMA) indicate the 2025 AHA/ACC guideline uses PREVENT 10-year total-CVD risk ≥ 7.5 % rather than PCE ≥ 10 %. This does not alter D-M6-20 (risk10 stays UNKNOWN; the branch absorbs the gate); D-M1-ESCAL-PROVISIONAL remains unresolved. *Corrected 2026-12-08:* the branch replaces only the **risk disjunct** of R-ESCAL-STAGE2. Its 140/90 BP disjuncts and R-ESCAL-COMBO (SBP ≥ 160 or > target + 20) do enter the evaluation. Neither is equivalent to the guideline's stage-2 two-agent recommendation (consolidated review §2.2) |
| X6 | eGFR: CKD-EPI 2021 coefficients and creatinine IDMS traceability unverified | verification from the primary source / laboratory methods documentation |
| X7 | ARB Multum category ID not captured *(2026-12-08: verified as 56, ANGIOTENSIN II INHIBITORS, in RXQ_DRUG)*; fenofibric acid mapping; diabetes "borderline"; glycemic baseline representation | small mapping decisions with documentation |
| X8 | Multum licence notices for derived mapping tables | include notices |
| X9 | XPT reader dependency | approve D-M6-10 |

**Not blocking the download, but blocking patient-level CARE-LG use:** D-M6-12 and D-M6-14 (unchanged; not resolved here).

## 9. Carried evidence gaps and limitations
- M5 ER-1…ER-7.
- M5 limitations: ROBUSTNESS_NOT_ESTABLISHED; interval-bound extension deferred; transfer labels.
- PROGRESS age overlap does not establish transferability.
- M1 EG-01…EG-16; M2-EG-1…9.
- PCE coefficients unverified.
- The oscillometric BP protocol differs from M5's measurement-error source (transfer).

**Not done:** no raw data download, no cohort processing, no benchmark code, no `sec_care/eval/`, no experiments, no M6.3 work.

## 9. Consolidated status (2026-12-08)
See `phase10_m6_2_consolidated_feasibility_review.md`.
- D-M6-08 PROPOSED (clarified).
- D-M6-18 PROPOSED (Option A).
- D-M6-19 UNRESOLVED (not blocking for descriptive evaluation).
- D-M6-20 SUPPORTED with clarifications.
- D-M1-ESCAL-PROVISIONAL UNRESOLVED. *Corrected 2026-12-08:* M1's escalation rules are not equivalent to the 2025 AHA/ACC guideline: stage-1 initiation qualifiers (CVD, stroke, diabetes, CKD, PREVENT ≥ 7.5 %) are not encoded, and stage-2 two-agent initiation differs from M1's combination trigger. See consolidated review §2.2.
- Recommended: close M6.2 as complete with documented unresolved dependencies. No amendment is needed for the descriptive programme under Option A; deviation-log entries are required before outcomes.

## 10. M6.2 closure (2026-12-08, user)
| Decision | Final status |
|---|---|
| **M6.2** | **documentation-complete and closed** |
| D-M6-08 dose / intensity | **ACCEPTED**: frozen §4.3 no-dose branch (standard dose / statin tier 1 as labelled assumptions); observed dose UNKNOWN in the mapping record; treated / untreated breakdown descriptive under §9.4; limitations and gaps preserved |
| D-M6-18 confirmatory set | **ACCEPTED**: Option A. Confirmatory comparison infeasible (C ⊆ S0 = ∅); no replacement confirmatory test |
| D-M6-19 dialysis skip | **UNRESOLVED**: dialysis absence is never inferred from skipped NHANES responses |
| D-M1-ESCAL-PROVISIONAL | **UNRESOLVED**: M1 unchanged; no guideline-concordance claim |
| D-M6-20 risk input | **SUPPORTED with clarifications** (unchanged) |

- **Methodological direction:** descriptive evaluation under Option A, as prespecified. Deviation-log entries are required before any outcome is computed (consolidated review §8).
- **M6.3:** not started; not authorized.
- **Outstanding prerequisites:**
  - evaluation harness (`sec_care/eval/`);
  - input mapping;
  - comparators, including B5;
  - NCHS data-use acceptance;
  - download authorization;
  - pilot scenario-budget determination (D-M6-16).
