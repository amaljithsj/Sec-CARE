# Phase 10 — M6.3-1 Implementation Report: synthetic-first evaluation foundation
**Project:** Sec-CARE · **Date:** 2026-12-08 · **Status:** **Implemented, verified and acceptance-reviewed on synthetic records (2026-12-08; §10). For acceptance.**

**Scope boundaries respected:**
- synthetic records only;
- no NHANES data, input mapping, ingestion, pandas or network access;
- no B5;
- no experiment or pilot;
- no change to M1–M5, the frozen M6.1 plan or CARE-LG.

> **Validation scope:** the tests below establish **software conformance to the frozen M6.1 protocol** on invented synthetic profiles. They are **not** clinical validation and are **not** evaluation results. The statuses in the smoke run describe made-up test patients only.

## 1. Files created and modified
**Created** (19 files; none existed before; the 19th, `test_eval_acceptance.py`, was added in the acceptance review, §10):

| File | Purpose |
|---|---|
| `sec_care/eval/__init__.py` | package (disclaimer, exports) |
| `sec_care/eval/config.py` | `EvalConfig`; validation (authorized methods = B0 only; `main` mode requires an explicit scenario budget); canonical JSON snapshot + SHA-256 |
| `sec_care/eval/records.py` | `ScenarioResult`, `MethodOutcome`, `PatientResult`, `M5Record`; JSON round-trip; no timing or path fields |
| `sec_care/eval/scenarios.py` | conditional DFS enumeration (scenario only when listed; drop-unneeded branches; de-duplication; per-leaf re-verification); raw vs unique counts; S0 / S1; scenario-count budget rule |
| `sec_care/eval/status.py` | M6.1 §6 status mapping (native planner semantics; M4 disagreement → `EVALUATION_ERROR`); patient aggregation (invariant / SCENARIO_DEPENDENT / INCOMPLETE) |
| `sec_care/eval/methods/__init__.py` | `Method` protocol; registry (B0 only; B5 refused) |
| `sec_care/eval/methods/b0.py` | B0: `plan()` → independent `verify()` re-check → `analyse()` if verified; verbatim `M5Record`; cost metrics pinned to the planner |
| `sec_care/eval/estimands.py` | E1, E1-any, status distribution, Wilson 95 % CI (Wilson 1927 *JASA* 22:209–212; Newcombe 1998 *Stat Med* 17:857–872; both Crossref-verified); exploratory stratum summary |
| `sec_care/eval/run.py` | CLI `python -m sec_care.eval.run --config … --patients … --out …`; `patients.jsonl`, `tables/*.csv`, `manifest.json` (deterministic); `run_info.json` (timestamps, timings, paths; excluded from determinism) |
| `tests_seccare/fixtures/eval_synthetic_patients.json` | 14 profiles (syn14 added in the acceptance review), each `synthetic: true`, dataset `synthetic_dataset: true` |
| `tests_seccare/fixtures/eval_synthetic_config.json` | synthetic test config (scenario_budget = 10, a **test value**, not the D-M6-16 budget) |
| `tests_seccare/test_eval_{config,records,scenarios,status,estimands,b0,determinism}.py` | the seven planned test modules |
| `tests_seccare/test_eval_acceptance.py` | acceptance review: end-to-end SCENARIO_DEPENDENT, four non-success status cases, record-id integrity (§10) |

**Modified:** none in code. Documentation: `phase10_m6_3_architecture.md` (implementation status, §14), `research/HANDOFF.md`, `research-state.md` (concise entries).

**Scope check:** there is no root Git repository (and none may be created), so `git diff` is not available. Instead:
- a file-modification scan of `sec_care/`, `tests_seccare/` and the requirement files since the architecture refinement lists exactly the 18 files above;
- CARE-LG `git status --porcelain` is empty.

## 2. Implemented functionality
- **Enumeration:** exhaustive, never truncated. Raw and unique leaf counts are recorded. Every leaf is re-verified: READY, no unnecessary branch (M1 raises), no unnecessary scenario (explicit check, because M1 does not reject superfluous scenarios).
- **Budget:** deterministic scenario count, checked **before** any evaluation. Exceeding it gives SCENARIO_EVALUATION_INCOMPLETE with zero method calls, kept distinct from planning failures.
- **B0:**
  - native planner target semantics (PLANNED ⇔ the selected verified plan's SBP₃ point ≤ target);
  - an independent M4 `verify()` re-check of the selected trajectory;
  - planner / verifier disagreement, an unexpected exception, or zero evaluated scenarios → `EVALUATION_ERROR` (never a success; any occurrence makes the CLI exit with code 2);
  - M5 copied verbatim.
- **Estimands:** E1 (every scenario met), E1-any (≥ 1 met), status distribution partitioning N_elig, Wilson CIs, exploratory BP-treated / untreated breakdown. No confirmatory test (Option A).
- **Reproducibility:** canonical JSON; config SHA-256; SHA-256 of every `sec_care/` source / rule / parameter file; lockfile hash; Python and clingo versions; input and output hashes.

## 3. Integration finding: M3 requires the ASP patient constant `p`
- **Symptom (first smoke run):** 7 of 13 synthetic patients ended as `EVALUATION_ERROR` with planner-internal RuntimeErrors ("the verifier found verified BP plans the planner missed"; "M1 admitted a plan outside the structural action space"). Others reported NO_ADMISSIBLE_TRAJECTORY.
- **Cause [code]:** `sec_care/planner/planner.py` (lines 167–200) and `m1_bridge.force` (lines 115–125) string-match derived atoms with the hard-coded constant `p` (e.g. `forbidden_class(p,…)`, `stage2_trigger(p)`). The M4 verifier uses `profile.pid`. With any other pid, M3's derived-fact lookups miss.
- **Handling (no M1–M5 change):**
  - the harness always passes `pid="p"` to M1–M5 and keeps the record id only in `PatientResult.pid`;
  - B0 refuses any other pid explicitly (recorded as `EVALUATION_ERROR`);
  - pinned by `test_record_pid_is_separate_from_m3_constant` and `test_non_p_pid_is_refused_not_misplanned`.
- **Significance:** the safeguards worked. No affected scenario was counted as a success, and M3's own self-checks raised rather than returning wrong plans. The constraint is undocumented in M3 and should be recorded as an M3 limitation (not fixed: M3 is closed).

## 4. Test results (exact counts)
| Run | Result |
|---|---|
| New M6.3-1 tests (7 modules) | **76 passed**, 0 failed (28.6 s) |
| Complete suite (`pytest -p no:cacheprovider`) | **1,406 passed**, 0 failed, 0 skipped (288.8 s) = 1,330 existing + 76 new |

| Module | Tests |
|---|---|
| `test_eval_scenarios.py` | 12 brute-force equality cases (incl. dialysis × eGFR, CLICK band, k_band, statfib, stage2, pregnancy, NHANES-like = 48 scenarios); duplicate accounting; S0 / S1; pre-assigned-branch rejection; unnecessary-scenario detection; budget → INCOMPLETE with zero evaluations; within budget each unique scenario evaluated exactly once |
| `test_eval_status.py` | 11 mapping cases (incl. disagreement → error); E1 success; SCENARIO_DEPENDENT; invariant failure; INCOMPLETE never succeeds; zero scenarios never succeed; any error blocks success; unknown status rejected |
| `test_eval_b0.py` | status / path equal direct `plan()` (3 fixtures); native semantics consistent with SBP₃ point; pid handling; cost metrics pinned to planner candidates; disagreement → error (M5 not run); exception → error; no plan → no re-check, no M5; missing baseline → INSUFFICIENT_INFORMATION; M5 verbatim vs direct `analyse()`; config passed through |
| `test_eval_estimands.py` | Wilson vs independent quadratic derivation (7 cases); edges and symmetry; partition of N_elig; E1 ≤ E1-any; inconsistent records rejected |
| `test_eval_config.py`, `test_eval_records.py` | hash stability; main mode needs a budget; invalid configs; unknown keys; B5 refused; JSON round-trip; no timing or path keys |
| `test_eval_determinism.py` | two runs byte-identical; no paths or timestamps in deterministic outputs; manifest contents; unlabelled data refused; profile / config target mismatch refused |

**Negative tests (incomplete and zero-scenario):** `test_incomplete_never_succeeds`, `test_zero_scenarios_never_succeed`, `test_budget_exceeded_means_no_evaluation_and_no_success`, `test_any_evaluation_error_blocks_success`. All pass.

## 5. Determinism results
- **In-suite:** 3-patient subset (S0; S1 with 2 scenarios; budget-exceeded), two runs; all 6 deterministic files byte-identical.
- **Full fixture via CLI** (13 patients), two runs, both exit code 0. Identical SHA-256 prefixes:
  - `patients.jsonl` 63f1270e8b3456fb;
  - `manifest.json` 20d20dd5e4cd09aa;
  - `tables/e1.csv` 43e0055868376c3c;
  - `tables/status_distribution.csv` 6b073ce554b77bd6;
  - `tables/scenario_counts.csv` d1064675d7a70acd;
  - `tables/e1_by_bp_treatment_stratum_exploratory.csv` 6a9b763945452de4.
  - `run_info.json` differs, as designed (timestamps, timings).
- **Smoke-run runtime:** 27.2 s for 23 evaluated synthetic scenarios (about 1.2 s per scenario including M5). This is indicative only; it is not the pilot measurement.

## 6. Scenario enumeration verification
- 12 / 12 brute-force cases equal (set equality, so no omission or extra scenario; unique count = reference count, so no duplicates).
- Every leaf READY, and every scenario key necessary.
- The CLICK-band case shows raw 8 → unique 5, confirming de-duplication.
- The synthetic fixture syn10 enumerates 48 scenarios, which are recorded in full even though the budget is exceeded.

## 7. Protected-file verification
- M6.1 `phase10_m6_plan.md` md5 `e076fcc2…` (unchanged).
- M5 plan `c9b95d92…`; M1 decision register `40d9bd45…`.
- All 11 tracked M1–M5 code files: hash check 0 failures.
- CARE-LG: no changes.
- No data files; no `pandas` / network imports in `sec_care/eval` or the new tests.
- `sec_care/eval/methods/` contains only `__init__.py` and `b0.py` (no B5).

## 8. Remaining limitations
- Synthetic only. No input mapping or ingestion; NHANES-specific categories and labels (D-M6-08 / 19 / 20) are not yet implemented (M6.3-2).
- ~~The fixtures contain no SCENARIO_DEPENDENT patient.~~ Resolved in the acceptance review: syn14 exercises it end to end (§10).
- No comparator other than B0, so no paired differences and no RQ2b. B5 is not authorized.
- The scenario budget value is not set (D-M6-16, from the pilot). The fixture budget of 10 is a test value only.
- The M3 constant-`p` constraint is handled in the harness. It is now recorded as **L-M6.3-01** in `phase10_m6_3_decision_register.md`; a fix would require reopening M3.
- Runtime at cohort scale is unknown until the pilot.

## 9. Next milestone and authorization gates
- **M6.3-2:** input mapping and cohort rules on synthetic raw records built from codebook value sets (§4.4 categories; D-M6-08 labels; D-M6-19 assumption-free mapping; D-M6-20 risk10 = UNKNOWN; pregnancy table; NON_REPRESENTABLE). No data download. **Requires your authorization.** The open mapping decisions (fenofibric acid, ARNI, glycemic baseline, diabetes "borderline") must be decided or recorded as UNKNOWN / NON_REPRESENTABLE.
- **Later gates (unchanged):**
  - G2: B5 authorization and its four design choices;
  - G3: pandas (D-M6-10);
  - G4: NCHS data-use terms (yours);
  - G5: download;
  - G6: pilot;
  - G7: budget value and deviation-log entries before outcomes;
  - G8: main run.

## 10. Acceptance review (2026-12-08)
Focused review; no redesign. Synthetic software-conformance testing only, **not clinical validation**.

**Changes:**
- added fixture `syn14`: ACE inhibitor baseline at 140/85, pregnancy UNKNOWN;
- added test module `tests_seccare/test_eval_acceptance.py` (14 tests);
- created `phase10_m6_3_decision_register.md` (D-M6.3-01…04; **L-M6.3-01**).
- No implementation code changed.

**1. End-to-end SCENARIO_DEPENDENT** (real M1–M5 run through `evaluate_patient` and the CLI):
- syn14 gives 2 scenarios: pregnant = no → PLANNED_VERIFIED_TARGET_MET; pregnant = yes → PLANNED_VERIFIED_TARGET_NOT_MET.
- Both are M4-re-verified, with M5 present.
- Patient status SCENARIO_DEPENDENT; E1 = False, E1-any = True. It appears in the CLI status table.

**2–3. Status distinctions** (each tested through the pipeline):

| Status | Meaning | Scenarios evaluated | E1 / E1-any | Run exit | Test |
|---|---|---|---|---|---|
| SCENARIO_EVALUATION_INCOMPLETE | unique scenario count > budget; **no** method call | 0 | False / False, **even when every scenario would be met** (spy returns TARGET_MET; zero calls) | 0 | `test_incomplete_never_succeeds_even_if_every_scenario_would_be_met` |
| EVALUATION_ERROR | harness defect (planner / verifier disagreement, exception, zero scenarios) | ≥ 0 | False / False | **2**; `n_evaluation_errors` in manifest | `test_evaluation_error_is_distinct_and_fails_the_run` |
| NO_ADMISSIBLE_TRAJECTORY | evaluated planning outcome; no re-check, no error | 1 | False / False | 0 | `test_no_admissible_trajectory_is_an_evaluated_outcome_not_an_error` |
| Ordinary planning failure | planner completed: PLANNED_VERIFIED_TARGET_NOT_MET (real, syn13, verified), or VERIFICATION_FAILED / MODEL_SPECIFICATION_CONFLICT / INSUFFICIENT_INFORMATION (passed through) | 1 | False / False | 0 | `test_ordinary_planning_failure_real_target_not_met`, `test_other_planning_failures_pass_through` |

The four statuses are counted separately in the status distribution, with E1 = E1-any = 0 (`test_four_cases_are_counted_separately`).

**4. Record-id integrity** under the M3 constant-`p` workaround (L-M6.3-01):
- original ids are preserved in `patients.jsonl` and `scenario_counts.csv`;
- no output uses `p` as an id;
- scenario results carry no pid;
- results are identical regardless of batch order (no state shared between patients);
- M1 receives `p` while the record keeps its id;
- duplicate ids are rejected;
- no M1–M5 cache is keyed by patient (code inspection).

**5. Limitation recorded:** L-M6.3-01 in `phase10_m6_3_decision_register.md` (finding, code lines, effect, handling, evidence). M1–M5 unchanged.

**6. Test results (exact):**
- acceptance module: **14 passed**;
- full suite: **1,420 passed**, 0 failed, 0 skipped (360.1 s) = 1,330 existing + 90 M6.3-1 (76 + 14).

**Determinism (14-patient fixture, two CLI runs, both exit 0):** all six deterministic outputs byte-identical (SHA-256 prefixes below); `run_info.json` differs as designed.
- `patients.jsonl` fee84cbcaeef63db;
- `manifest.json` 07680d08bd98bbf7;
- `tables/e1.csv` d234ce7d89c64219;
- `tables/status_distribution.csv` 92932a028cf0c689;
- `tables/scenario_counts.csv` e2cba8d9238189ff;
- `tables/e1_by_bp_treatment_stratum_exploratory.csv` 752e18872e1f9ca1.

**Synthetic fixture summary** (software test only; invented profiles; not results):
- 14 patients: 4 TARGET_MET, 8 TARGET_NOT_MET, 1 SCENARIO_DEPENDENT, 1 INCOMPLETE;
- E1 = 4 / 14, E1-any = 5 / 14.
- These numbers describe the test fixture and carry no clinical or evaluative meaning.
- The §5 hashes refer to the earlier 13-patient fixture and are superseded by the hashes above.

**Protected files:**
- M6.1 md5 `e076fcc2…` unchanged;
- all 11 tracked M1–M5 code files: hash check 0 failures;
- CARE-LG: no changes;
- since the implementation report, only `eval_synthetic_patients.json` and `test_eval_acceptance.py` changed under `sec_care/` and `tests_seccare/`.

**Acceptance status:** M6.3-1 meets its acceptance criteria and is ready for your acceptance. M6.3-2 is not started.

## 11. Addendum (2026-12-29)
- Closure verification: `phase10_m6_3_1_closure_report.md`.
- §1's statement that no root Git repository exists is historical: the project lead created one on 2026-12-23 (`7188693`).
- No content above is changed.
