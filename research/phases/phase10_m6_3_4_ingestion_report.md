# Phase 10 — M6.3-4 Implementation Report: NHANES ingestion (validation only)
**Project:** Sec-CARE · **Date:** 2026-12-29 · **Status:** **Ingestion implemented and validated. No evaluation performed.**

> **Scope:** data loading, merging, medication classification and mapping only. **No outcome was computed:** no E1 / E1-any, no RQ2 / RQ3 / RQ4, no status-success statistics, no pilot (G6), no scenario budget (G7), no main run (G8), no B5 (G2). The counts below describe **data availability and model applicability**, not performance.

**Authorizations used:** G3 (pandas, pinned), G4 (NCHS public-use data terms, reviewed and accepted by the project lead), G5 (download). Approved deviations DL-01, DL-02, DL-03 are implemented unchanged.

## 1. Datasets downloaded
Source page: `https://wwwn.cdc.gov/nchs/nhanes/search/datapage.aspx?Cycle=2017-2020` — combined **2017–March 2020 pre-pandemic** public-use release (`P_` files), not independently merged cycles. `RXQ_DRUG` is the cumulative 1988–2020 drug-information file, as the protocol's mapping requires.

Each file was fetched from `https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/<year>/DataFiles/<name>.<ext>`, with the XPT data file and its HTML codebook (22 files in total; 11 XPT ≈ 33.8 MB).

| File | Rows | Columns | SHA-256 (first 16) |
|---|---|---|---|
| P_DEMO.xpt | 15,560 | 29 | `2e46c6c26bf77cd8` |
| P_BPXO.xpt | 11,656 | 12 | `5edbcb81e99fe8da` |
| P_TCHOL.xpt | 12,198 | 3 | `759cd9c408b5d1b9` |
| P_HDL.xpt | 12,198 | 3 | `04a344f00fe34b3d` |
| P_GHB.xpt | 10,409 | 2 | `dac9e423f56041c2` |
| P_BIOPRO.xpt | 10,409 | 41 | `f242cb9f9da5787f` |
| P_RXQ_RX.xpt | 32,962 | 13 | `0ee30345ccfee5ce` |
| RXQ_DRUG.xpt | 1,551 | 63 | `a872fb3c7ce58997` |
| P_KIQ_U.xpt | 9,232 | 16 | `e1f6cc9b6b06c826` |
| P_BPQ.xpt | 10,195 | 11 | `88af3557dd185cee` |
| P_DIQ.xpt | 14,986 | 28 | `79153f799fc21717` |

Full URLs, byte sizes, HTTP status, download timestamps and complete hashes: `phase10_m6_3_4_raw_manifest.json` (a copy of `data/raw/nhanes_2017_2020/manifest.json`).

**Storage:** raw files in `data/raw/nhanes_2017_2020/` (never modified), processed outputs in `data/processed/nhanes_2017_2020/`. `data/` is excluded from Git.

## 2. Integrity and validation
- All 22 downloads returned **HTTP 200**; sizes match the published listing; no file is empty or truncated.
- Every XPT begins with the SAS transport header; all are readable by pandas.
- Every required variable is present in every component.
- SEQN is integral, non-missing and unique in all participant-level files; `P_RXQ_RX` is one-to-many (32,962 rows, 15,560 persons).
- **No unmatched SEQN** in any file; **no person is missing** from the prescription file.
- Re-verification compares each file against the manifest SHA-256 before loading; an altered file aborts ingestion (tested).

## 3. Pinned dependency
`pandas==2.3.3` in `requirements-seccare.txt`, with the full resolved set (including `numpy==2.6.0`) in `requirements-seccare.lock.txt`. pandas is imported only in `ingest.py` and its tests, so M1–M5 stay dependency-free.

## 4. Implementation
| File | Change |
|---|---|
| `sec_care/eval/ingest.py` | **new**: manifest verification, XPT loading, SEQN merge, NHANES code handling, Multum medication classification, participant-record construction, ingestion report. CLI `python -m sec_care.eval.ingest` |
| `sec_care/eval/mapping.py` | two-tier BP classification (D-M6.3-18, §6); no other rule changed |
| `sec_care/eval/cohort.py` | eligibility uses established antihypertensive classes or BPQ050A = 1; new flow step `BP_RELEVANCE_UNDETERMINED_INDICATION` |
| `tests_seccare/test_eval_ingest.py` | **new**: 70 tests |
| `requirements-seccare{,.lock}.txt` | pandas pinned |

`cohort.py` and `mapping.py` are **reused unchanged in substance**: ingestion produces the same raw-record shape the synthetic fixtures use, so one code path serves both.

**Handling rules:**
- Missing stays missing; nothing is imputed. The SAS-transport representation of 0 (≈ 5.4e-79) is normalised to 0.
- UNKNOWN / KNOWN_ABSENCE / NOT_APPLICABLE distinctions come from the existing mapper (pregnancy table, dialysis rule, DIQ010 borderline).
- `RXDDRUG` 55555 / 77777 / 99999 → `UNIDENTIFIED` → INSUFFICIENT_INFORMATION; never treated as absence.
- Non-integral codes, unknown codes, out-of-range values and readings violating the NCHS BPXO edits abort rather than being coerced.
- **Ingredient classification:** RXQ_DRUG "does not distinguish the therapeutic category of each ingredient", so each ingredient of a multi-ingredient product is classified **by name**, using the categories of the single-ingredient product with the same name. An unresolvable ingredient of a Sec-CARE-relevant product becomes `UNIDENTIFIED` (→ INSUFFICIENT_INFORMATION), never guessed.

## 5. Participant merge and cohort flow
*(Data-availability counts. Not outcomes.)*

| Step | n |
|---|---|
| Source (P_DEMO participants) | 15,560 |
| Not MEC-examined | 1,260 |
| Age outside 40–79 (80 top-coded) | 8,927 |
| Age missing | 0 |
| Not BP-relevant | 1,649 |
| BP relevance undetermined (medication use unknown) | 266 |
| BP relevance undetermined (indication not established, D-M6.3-18) | 141 |
| No valid BP reading | 209 |
| TC missing | 203 |
| HDL missing | 0 |
| **N_elig** | **2,905** |

Counts reconcile exactly: excluded + undetermined + N_elig = 15,560. The reconciliation is asserted in code and tested.

**Mapping status within N_elig** (every eligible participant keeps a status; none is dropped):

| Status | n |
|---|---|
| EVALUABLE | 1,570 |
| NON_REPRESENTABLE | 1,276 |
| INSUFFICIENT_INFORMATION | 59 |

**Reason codes** (a record may carry several):

| Reason | n |
|---|---|
| BP_AGENT_OUTSIDE_ACTION_SPACE:BETA_BLOCKER | 716 |
| GLYCEMIC_REGIMEN_OUTSIDE_MODEL | 512 |
| BP_AGENT_INDICATION_NOT_ESTABLISHED | 337 |
| BP_AGENT_OUTSIDE_ACTION_SPACE:LOOP_DIURETIC | 176 |
| BP_AGENT_OUTSIDE_ACTION_SPACE:POTASSIUM_SPARING_DIURETIC | 85 |
| LIPID_AGENT_OUTSIDE_MODEL | 66 |
| BP_AGENT_OUTSIDE_ACTION_SPACE:NON_DHP_CCB | 64 |
| UNIDENTIFIED_MEDICATION | 39 |
| BP_MEDICATION_SOURCES_DISCORDANT | 37 |
| BP_DUPLICATE_CLASS | 15 |
| BP_AGENT_OUTSIDE_ACTION_SPACE:ARNI | 5 |
| BP_COMBINATION_NOT_CANONICAL | 4 |
| FIBRATE_AGENT_NOT_IN_M1 | 4 |
| BP_PRODUCT_UNSPECIFIED | 4 |
| MEDICATION_USE_UNKNOWN | 4 |
| THIAZIDE_AGENT_NOT_IN_M1 | 3 |
| CCB_AGENT_UNRECOGNISED | 1 |

Every EVALUABLE record was additionally checked against M1's own `validate()`: **0 invalid profiles, 0 contract errors.** No planning, verification or robustness analysis was run.

## 6. D-M6.3-18 — Multum category membership does not establish an antihypertensive indication
**Defect found during validation** (raised by the project lead): the first classification treated membership of broad cardiovascular categories as evidence of a BP-lowering drug, so **tamsulosin** (category 43) and **acetazolamide** (157, under 49) were counted as antihypertensives.

**Evidence** (downloaded `RXQ_DRUG.htm`, Appendix 3 hierarchy; `RXQ_DRUG.xpt` ingredient lists):
- The hierarchy is parent **40 CARDIOVASCULAR AGENTS** over *mechanism* classes: 42 ACE inhibitors, 43 "ANTIADRENERGIC AGENTS, PERIPHERALLY ACTING", 44 "ANTIADRENERGIC AGENTS, CENTRALLY ACTING", 45 "ANTIANGINAL AGENTS", 47 beta-blockers, 48 CCB, 49 DIURETICS (154 loop, 155 potassium-sparing, 156 thiazide, **157 carbonic anhydrase inhibitors**), 51 "MISCELLANEOUS CARDIOVASCULAR AGENTS", 53 "VASODILATORS", 303 "AGENTS FOR PULMONARY HYPERTENSION", 340 aldosterone receptor antagonists.
- **No category is defined by a hypertension indication.** Multum names indication-specific categories separately (41 "AGENTS FOR HYPERTENSIVE EMERGENCIES", 55 "ANTIHYPERTENSIVE COMBINATIONS"), which confirms the others are mechanism classes.
- Ingredients actually present in the eligible population confirm mixed indications: category 43 contains **tamsulosin (230 uses), alfuzosin (11), silodosin (4)** alongside doxazosin, terazosin and prazosin; 157 contains **acetazolamide**; 45 contains **nitroglycerin** and isosorbide; 303 contains riociguat, sildenafil, tadalafil, ambrisentan, macitentan.
- No authoritative statement establishing an antihypertensive indication for these agents was found in the downloaded NHANES documentation. **None was assumed, and no pharmacological equivalence was invented.**

**Resolution implemented (conservative, two-tier):**
1. **Eligibility (DL-01).** Category membership establishes "currently taking a BP-lowering drug" **only** for the four categories that *are* the antihypertensive drug class and are encoded in M1: 42 ACE inhibitors, 56 angiotensin II inhibitors, 48 CCB, 156 thiazide / thiazide-like (`mapping.BP_ELIGIBILITY_CLASSES`). The questionnaire route (BPQ050A = 1) is unchanged and remains the authoritative indication source.
2. **Representability.** Every other BP-affecting cardiovascular agent still blocks evaluation: NON_REPRESENTABLE with its reason code, or the new `BP_AGENT_INDICATION_NOT_ESTABLISHED`. A patient on such a drug therefore **never** enters the evaluation with an unmodelled baseline.
3. **Neither included nor excluded.** A participant whose BP relevance would depend *solely* on such an agent (mean SBP < 130, BPQ050A ≠ 1) is reported as `BP_RELEVANCE_UNDETERMINED_INDICATION` — the already-approved DL-01 "undetermined" state — and sits outside N_elig. **141 participants.**
4. These records carry **`PENDING_D-M6.3-18`**, so any non-synthetic evaluation run is refused until the project lead decides (fail closed; tested).

**Effect:** N_elig 3,012 → 2,905; EVALUABLE 1,578 → 1,570. Tamsulosin, alfuzosin, silodosin and acetazolamide no longer confer eligibility.

**Checked for the same problem elsewhere:**
- **Lipid (19) and antidiabetic (99) parents:** used only as a fallback to NON_REPRESENTABLE / INSUFFICIENT_INFORMATION, never to claim a modelled therapy, so the defect cannot occur. The already-approved DL-02 covers them.
- **Beta-blockers (47 / 274 / 275), loop (154), potassium-sparing (155), aldosterone antagonists (340), ARNI (482 / 483):** all non-representable in every case, so only the eligibility tier was affected; they are now in the unestablished tier. **ARNI keeps conferring eligibility**, because the product contains an ARB ingredient (category 482 is "angiotensin receptor blockers and neprilysin inhibitors") — an established class, not an inference.
- **Class-only products:** `h00024` is named "ANTIHYPERTENSIVE AGENTS - UNSPECIFIED", so it establishes the indication by name; `c00049` "DIURETICS - UNSPECIFIED" does not and moved to the unestablished tier.
- **Non-dihydropyridine CCBs** (diltiazem, verapamil) remain non-representable, as M1 class C is dihydropyridine.

**Needs project-lead approval:** this narrows the operationalisation in **DL-01** ("a drug in a BP-lowering category"). Proposed amendment **DL-01a** is in `phase10_m6_deviation_log.md`, **PROPOSED**. DL-01's two positive criteria and all other approved wording are unchanged; the affected participants are routed to DL-01's existing undetermined state rather than being silently included or excluded.

## 7. Medication classification coverage
| Item | n |
|---|---|
| Product rows classified (single-ingredient) | 22,207 |
| Product rows classified (multi-ingredient, per ingredient by name) | 1,772 |
| Class-only ("unspecified") products | 45 |
| Unknown / refused / don't-know drug codes (55555 / 77777 / 99999) | 222 |
| Ingredients not resolvable by name | 640 |

- **Unresolved ingredients** are dominated by insulin products whose components are not single-ingredient entries (for example "insulin isophane", "insulin lispro protamine", "insulin aspart protamine") and by `lixisenatide`. Each is a diabetes agent whose regimen is non-representable anyway, so the conservative `UNIDENTIFIED`/`ANTIDIABETIC_OTHER` outcome does not change any record's disposition.
- **RXDDRGID coverage:** 775 of the 1,551 catalogue entries occur in this cycle; one reported `RXDDRGID` has no catalogue row and is classified `UNIDENTIFIED`.
- `RXDUSE` per person: 1 → 6,844; 2 → 8,701; 7 → 7; 9 → 8.

## 8. Tests
- **Focused:** `test_eval_ingest.py` (70) + `test_eval_mapping.py` (95) + `test_eval_cohort.py` (15) = **180 passed**.
- Ingestion tests that need the raw files skip automatically when `data/` is absent, so the suite stays runnable without the data.
- One test asserts the ingestion report contains **no** outcome statistics.
- Full regression: see §10.

## 9. Blockers and unresolved decisions
| Item | Status |
|---|---|
| **D-M6.3-18** (this report, §6) | **Open. Needs project-lead approval of DL-01a.** 141 participants are held outside N_elig and flagged pending; any non-synthetic evaluation run is refused until it is resolved |
| D-M6.3-15 | Evidence gap; labelled assumption `MEDS_PAST_30_DAYS` (covered by DL-01) |
| D-M6-19 | Unresolved; dialysis skip → UNKNOWN (assumption-free) |
| D-M1-ESCAL-PROVISIONAL | Unresolved; no guideline-concordance claim |
| L-M6.3-01 | M3 requires the ASP patient constant `p`; handled in the harness |
| G2, G6, G7, G8 | Not authorized: B5, pilot, scenario budget, main run |

**Known data-source caveat:** `P_BIOPRO.htm` names two analysing laboratories without reconciling them; the creatinine method files name ARDL. Recorded, not resolved.

## 10. Full regression
`pytest -q -p no:cacheprovider` (one run, 2026-12-29): **`1600 passed in 339.48s`, exit code 0.**
1,600 = 1,530 (M1-M5 and earlier M6.3) + 70 (`test_eval_ingest.py`). No failures, so no fixes were needed.

## 11. Confirmation
No pilot, no B5 or comparative evaluation, and no main evaluation was run. No E1, E1-any, RQ2, RQ3 or RQ4 quantity was computed, and no outcome table was produced. The only pipeline executed beyond mapping is M1's input `validate()`, a data contract check that performs no planning.
