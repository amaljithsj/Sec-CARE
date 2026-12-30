# Phase 10 — M6.3-2 Implementation Report: synthetic raw-record mapping and cohort rules
**Project:** Sec-CARE · **Date:** 2026-12-29 · **Status:** **Implemented and verified on synthetic records.**

> **Validation scope:** synthetic software-conformance testing only. Not clinical validation; no evaluation results. Fixture statuses describe invented records.

**Boundaries respected:**
- no NHANES download or external data;
- no ingestion, pandas or network access;
- no B5, pilot or main run;
- no change to M1–M5, the frozen M6.1 plan or CARE-LG.

**Authority:**
- the specification `phase10_m6_3_2_specification.md`;
- the approved decisions D-M6.3-05…08 (2026-12-29), recorded in `phase10_m6_3_decision_register.md`.

## 1. Files
| File | Change |
|---|---|
| `sec_care/eval/mapping.py` | **new**: medication parsing (closed synthetic category vocabulary), per-input mapping with provenance, CKD-EPI 2021 eGFR, `MappingRecord` |
| `sec_care/eval/cohort.py` | **new**: frozen §4.3 flow, `process()` (eligibility, then mapping), `flow_table()` |
| `sec_care/eval/run.py` | **modified**: raw-record mode (`"records"` input key). Adds `load_raw_records`, `evaluate_raw`, `not_evaluated_result`; writes `mapping_records.jsonl` and `tables/cohort_flow.csv`; manifest gains milestone M6.3-2, mapping-table version, record count and pending decisions. Profile mode (M6.3-1) is unchanged |
| `tests_seccare/fixtures/eval_synthetic_raw_records.json` | **new**: 18 invented raw records covering every flow step and decision |
| `tests_seccare/test_eval_mapping.py` | **new**: 79 tests |
| `tests_seccare/test_eval_cohort.py` | **new**: 13 tests |

No M1–M5 file changed.

## 2. Functionality
**Cohort:**
- flow order: examined → age 40–79 → BP relevance → core exclusions (no valid SBP/DBP; TC; HDL) → N_elig;
- undetermined BP relevance gets `ELIGIBILITY_UNDETERMINED` and is counted;
- the flow table must reconcile, or the run fails.

**Mapping decisions applied:**

| Item | Rule |
|---|---|
| Fenofibric acid | NON_REPRESENTABLE |
| ARNI | NON_REPRESENTABLE at product level, so its valsartan ingredient never becomes ARB `B` |
| Glycemic agents other than metformin (incl. metformin combinations) | NON_REPRESENTABLE |
| DIQ010 = 3 (borderline) | UNKNOWN, label `DIQ010_BORDERLINE`. HbA1c is passed unchanged; M1 combines the two |

**Other inputs (spec §4):**
- **Pregnancy:** the §4.4 table.
- **Dialysis:** D-M6-19 assumption-free mapping; only KIQ022 = 1 with KIQ025 = 2 counts as absence.
- **BP regimen and statins:** D-M6-08 standard-dose and tier-1 labels, plus `OBSERVED_DOSE_UNKNOWN`.
- **Not representable:** ACEi + ARB, duplicate class, beta-blocker, loop, potassium-sparing, other, unspecified product, non-DHP CCB.
- **Always UNKNOWN (no source):** ALT ULN, hepatic failure, AKI, risk10, asthma, compelling indication.
- **eGFR:** CKD-EPI 2021 (coefficients verified in M6.2), label `EGFR_CKD_EPI_2021_IDMS_UNVERIFIED`.
- **Medication response:**
  - RXDUSE 7/9/missing → INSUFFICIENT_INFORMATION;
  - an unidentified drug → INSUFFICIENT_INFORMATION;
  - a known non-representable reason takes precedence.

**Fail closed:**
- An "unspecified statin" gives `PENDING_D-M6.3-14`. The patient is NON_REPRESENTABLE, and any non-synthetic run with a pending decision is refused.
- Invalid codes, out-of-range values and unknown categories make the input invalid (exit 1), never coerced.

**Identity and provenance:**
- `record_id` must be unique and synthetic-labelled, and it is preserved in every output. M1 always receives pid `p` (L-M6.3-01).
- Each input records its category, source variables, raw values, mapped value and labels.

**Pipeline:**
- EVALUABLE records → the existing M6.3-1 enumeration → B0;
- eligible NON_REPRESENTABLE / INSUFFICIENT records → that status, zero evaluations, never a success, kept in N_elig.

## 3. Tests
| Run | Result |
|---|---|
| Focused (`test_eval_mapping.py`, `test_eval_cohort.py`) | **92 passed** (20.1 s) |
| Full regression suite | **1,512 passed**, 0 failed, 0 skipped (354.8 s; exit code 0) = 1,420 existing + 92 new |

**Coverage:**
- every approved decision;
- BP-state table (12 canonical, 8 non-representable);
- pregnancy and dialysis tables;
- DIQ010 codes and M1 resolution of borderline diabetes;
- eGFR equation identities;
- contract violations;
- valid-reading means;
- M1 validity and full provenance for every evaluable fixture record;
- deterministic records;
- the mapper never calls M3/M4/M5;
- cohort boundaries (age 39/40/79/80; mean SBP 129.667 vs 130), the medication route, undetermined relevance, core-only exclusions and flow reconciliation;
- duplicate or unlabelled records refused; pending decisions refused in non-synthetic mode;
- end-to-end raw CLI (real B0) run twice, byte-identical.

## 4. Synthetic fixture run (CLI, budget 10; software check only)
- 18 records in total; 7 excluded or undetermined; N_elig = 11.
- Of the 11 eligible: 4 evaluable, 6 NON_REPRESENTABLE, 1 INSUFFICIENT_INFORMATION.
- Of the 4 evaluable: 1 target met, 1 target not met, 2 SCENARIO_EVALUATION_INCOMPLETE (12 and 24 scenarios exceed the test budget).
- Two runs were byte-identical. Exit code 0.

## 5. Remaining blockers and open decisions
*Superseded 2026-12-29 by §7 (decision resolution). Kept as the state at implementation.*

- **Open, interim behaviour in code:**
  - D-M6.3-10: BP relevance from the prescription list only;
  - D-M6.3-11: valid-reading rule;
  - D-M6.3-12: IDMS (label applied);
  - D-M6.3-13: deviation-log wording;
  - D-M6.3-14: unspecified statin (fail closed);
  - D-M6.3-15: past-30-days label;
  - **new** D-M6.3-16: ezetimibe and other lipid drugs recorded, not represented;
  - **new** D-M6.3-17: other thiazide-class agents NON_REPRESENTABLE.
- **Carried:** D-M6-19, D-M1-ESCAL-PROVISIONAL, L-M6.3-01.
- **Real data (M6.3-4):** a verified translation of Multum category codes into the synthetic vocabulary. The RXQ_DRUG codes for ARNI and for non-metformin antidiabetics are still unverified.
- **Gates G2–G8 unchanged:** B5, pandas, NCHS terms (yours), download, pilot, budget, main run.

## 6. Full regression suite
`pytest -q -p no:cacheprovider` (workspace venv, 2026-12-29): **`1512 passed in 354.76s (0:05:54)`, exit code 0.** 1,512 = 1,420 (M1–M5 and M6.3-1, unchanged) + 92 (M6.3-2). No failures, so no fixes were needed.

## 7. Decision resolution update (2026-12-29)
D-M6.3-09…17 were resolved against NHANES documentation (`phase10_m6_3_decision_register.md` §R).

**Code changes:**

| File | Change |
|---|---|
| `mapping.py` | readings must satisfy the NCHS BPXO edits (contract errors, no silent dropping); BPQ050A parsing and the discordance rule; unspecified statin → tier 1 with label (no pending decision); `LIPID_OTHER` → NON_REPRESENTABLE; `LIPID_UNSPECIFIED` / `ANTIDIABETIC_UNSPECIFIED` → INSUFFICIENT_INFORMATION; unspecified thiazide reason; extended antidiabetic vocabulary; eGFR label `EGFR_CKD_EPI_2021_IDMS_TRACEABLE`; verified Multum category codes recorded for ingestion |
| `cohort.py` | BP relevance = SBP ≥ 130, or a BP-lowering drug listed, or BPQ050A = 1 |
| Fixture | 21 records: r13 now has no DBP reading; r15 evaluable; r19 ezetimibe; r20 BPQ route; r21 discordant sources |
| Tests | updated and extended: mapping 79 → 95, cohort 13 → 15 |

**Fail-closed mechanism:** retained. No decision is currently pending; this is tested with an injected pending record.

**Tests:**
- focused: **110 passed**;
- full regression (one run): **1,530 passed, 0 failed, 0 skipped (342.9 s); exit code 0**.

**Needs the project lead's sign-off:** deviation-log entries DL-01, DL-02 and DL-03 (`phase10_m6_deviation_log.md`).
