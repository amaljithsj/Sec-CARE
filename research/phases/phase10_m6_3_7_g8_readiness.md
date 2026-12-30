# Phase 10 — M6.3-7: G8 main-evaluation readiness report
**Project:** Sec-CARE · **Date:** 2026-12-29 · **Status: READINESS ASSESSMENT. G8 NOT executed. Awaiting separate
explicit project-lead approval.**

No outcome statistic, table, E1, E1-any, confidence interval or comparative result was produced for this report.
No comparator was introduced. CARE-LG is unmodified. Nothing was committed or pushed.

## 1. Approved decisions now on record

| Decision | Status | Recorded |
|---|---|---|
| **DL-01a** (Multum categories that establish a BP-lowering drug; D-M6.3-18) | **APPROVED, project lead, 2026-12-29** | deviation log table + entry; register entry "D-M6.3-18 — RESOLVED" |
| **DL-04** (scenario-count budget value **256**; D-M6-16 / D-M6.3-03) | **APPROVED, project lead, 2026-12-29** | deviation log DL-04; register row D-M6.3-03 |
| DL-01 (BP relevance), DL-02 (non-BP NON_REPRESENTABLE reasons), DL-03 (treated/untreated breakdown) | APPROVED 2026-12-29 | deviation log |
| D-M6.3-05…08 (fenofibric acid, ARNI, glycemic baseline, borderline diabetes) | ACCEPTED 2026-12-29 | register |
| D-M6.3-09…17 | resolved / dispositioned 2026-12-29 | register §R |
| D-M6-18 | **ACCEPTED 2026-12-08: Option A** | `phase10_m6_2_d_m6_18_resolution.md` |

All deviation-log entries were approved **before any outcome was computed**, as the §4.3 freezing rule requires.

### 1.1 DL-01a implemented exactly as approved
Implemented without broadening or reinterpretation:
- **Eligibility tier** — `mapping.BP_ELIGIBILITY_CLASSES` = {ACE_INHIBITOR, ARB, CCB, THIAZIDE}, i.e. Multum 42,
  56, 48, 156 plus the corresponding ingredients of 55; or BPQ050A = 1. Unchanged from the approved text.
- **Representability tier** — every other BP-affecting agent still forces NON_REPRESENTABLE, with its class reason
  or `BP_AGENT_INDICATION_NOT_ESTABLISHED`.
- **Undetermined tier** — relevance resting solely on such an agent gives `BP_RELEVANCE_UNDETERMINED_INDICATION`,
  outside N_elig: **141 participants**, reported, neither included nor excluded.
- **Interim hold removed** — `cohort.process` no longer attaches `PENDING_D-M6.3-18`. The fail-closed mechanism
  itself is retained for any future open decision and is still tested (with an injected decision).
- **Consistency verified across cohort eligibility and medication mapping:** re-ingestion under the approved
  decision reproduced **identical counts** (N_elig 2,905; EVALUABLE 1,570; NON_REPRESENTABLE 1,276;
  INSUFFICIENT_INFORMATION 59; 0 contract errors; 0 invalid M1 profiles) with `pending_decisions: []`.
  `raw_records.jsonl` is byte-identical; `mapping_records.jsonl` differs only by the emptied `pending` field.
  The frozen PILOT-SEL-1 selection regenerated to the **same 100 ids and the same `selection_sha256`**.

### 1.2 Budget implemented as approved
- `sec_care/eval/scenarios.APPROVED_SCENARIO_BUDGET = 256`, documented with its basis.
- Enumeration remains **exhaustive**; the budget is a ceiling, never a sampling device.
- **Over-budget behaviour** (tests, §4): `budget_exceeded` compares the de-duplicated count **before** any method
  call; `run.evaluate_patient` guards the loop with `if not over:`, so an over-budget patient evaluates **zero**
  scenarios; `status.aggregate_patient` **raises** if such a patient carries any scenario and returns
  `(SCENARIO_EVALUATION_INCOMPLETE, e1=False, e1_any=False)`. No truncation, no sampling, no partial evaluation.
- **At 256, no record is over budget**: the cohort-wide maximum is 216 over all 1,570 EVALUABLE records.
- M1–M5 behaviour and the M6.1 estimands are unchanged (no file outside `sec_care/eval/` was touched).

## 2. Authorised methods and comparisons
| Question | Answer |
|---|---|
| Methods authorised | **B0 only.** `config.AUTHORIZED_METHODS = ("B0",)`; a config naming B5 is refused: `methods ['B5'] not authorized`. |
| B5 / B2 / B3 / B4 / B6 | **Not authorised** (G2 closed; D-M6.3-02's four design choices remain open with no defaults). Not introduced. |
| CARE-LG (B1) patient-level comparison | **Withheld** — D-M6-12 and D-M6-14 unresolved. |
| B7 counterfactual methods | contextual only; out of scope. |

### 2.1 Does D-M6-18 prevent a confirmatory B0-vs-B5 analysis? **Yes.**
D-M6-18 is **ACCEPTED (2026-12-08): Option A** — the prespecified confirmatory comparison is **not executable**,
because its common set C is defined inside S0 and S0 is empty, and **no replacement confirmatory test** is adopted.

This is no longer a prediction. The G6 pilot and the cohort-wide enumeration **measured S0 = 0 for all 1,570
EVALUABLE records**, so **C = ∅** as observed fact: every patient needs at least one branch (`alt3x` and
`hepatic_failure` for all 1,570, `dialysis` for 1,530). Two independent reasons therefore block the confirmatory
analysis — the comparator is unauthorised **and** the common set is empty.

**Consequence for G8: the authorised output is descriptive only.** No hypothesis test, no confirmatory claim, no
B0-vs-B5 comparison, and no replacement analysis was invented.

## 3. Final cohort counts (frozen §4.3 definitions, approved decisions applied)
| Step | n |
|---|---|
| Source participants | 15,560 |
| Not MEC-examined | 1,260 |
| Age outside 40–79 | 8,927 |
| Not BP-relevant | 1,649 |
| Relevance undetermined — medication use unknown | 266 |
| Relevance undetermined — indication not established (DL-01a) | 141 |
| No valid BP reading | 209 |
| TC missing | 203 |
| HDL missing | 0 |
| **N_elig** | **2,905** |

Within N_elig: **EVALUABLE 1,570** · NON_REPRESENTABLE 1,276 · INSUFFICIENT_INFORMATION 59. Counts reconcile to
15,560; 0 contract errors; 0 invalid M1 profiles.

**Applicability:** S0 = 0, S1 = 1,570. **35,106** admissible scenarios in total (min 6, median 24, mean 22.4,
max 216); 0 patients over the approved 256 budget.

## 4. Outputs G8 would produce, and what it cannot
**Authorised and implemented:** cohort flow (`cohort_flow.csv`); per-patient applicability and scenario counts
(`scenario_counts.csv`); **E1 and E1-any for B0 with Wilson 95 % intervals** (`e1.csv`); status distribution over
the frozen §6 categories including `SCENARIO_EVALUATION_INCOMPLETE` (`status_distribution.csv`); the **approved
DL-03 exploratory treated/untreated subgroup breakdown** (`e1_by_bp_treatment_stratum_exploratory.csv`); per-patient
records with M5 robustness fields (`patients.jsonl`); provenance (`manifest.json` with config hash, input hashes,
SHA-256 of all 45 `sec_care/` files, lockfile and versions) and `run_info.json`.

**Not available, with reasons — no substitute invented:**

| Requested analysis | Availability |
|---|---|
| Confirmatory B0 vs B5 | **Blocked** — D-M6-18 Option A and C = ∅ (§2.1); B5 unauthorised |
| Any comparator contrast (RQ3) | **Not available** — no comparator is authorised |
| **S2 sensitivity set** | **Not available.** Scientifically it needs a declared, labelled assumption under D-M6-07 / D-M6-15 — none is approved; technically `scenarios.analysis_set` implements **S0/S1 only**, so S2 is not implemented |
| **Target SBP 140 sensitivity** (D-M6-09, prespecified) | **Supported by the harness but needs its own authorisation** — a second full run with `target_sbp: 140.0`, roughly doubling runtime |
| RQ2a/RQ2b violation profiles, cost/actionability | per-scenario fields are recorded in `patients.jsonl`; **no aggregate table is implemented** in the current harness |
| RQ4 (B4, no-uncertainty) | comparator unauthorised; M5 fields are recorded per scenario |

## 5. Interpretation limits that must accompany any G8 output
- Sec-CARE outcomes are **model-based predictions** under declared assumptions; **no result is evidence of clinical
  effectiveness or of a causal treatment benefit**, and none supports an individual treatment-benefit claim.
- `TRANSFER_PROGRESS_POPULATION` remains in force: PROGRESS-derived uncertainty estimates are not established as
  transferable to NHANES participants.
- Labelled assumptions applying to every evaluable patient: `MEDS_PAST_30_DAYS` (D-M6.3-15, evidence gap),
  `OBSERVED_DOSE_UNKNOWN`, plus `STANDARD_DOSE_ASSUMED` (811) and `STATIN_TIER1_ASSUMED` (366).
- **D-M1-ESCAL-PROVISIONAL:** R-ESCAL-STAGE2's risk threshold is unverified and whether the criterion is PCE- or
  PREVENT-based is unresolved; **no clinical-validity claim may be made for that rule**. It bears on the 299
  patients requiring the `stage2` branch.
- **D-M6-19:** the dialysis skip pattern is unresolved; `dialysis` is UNKNOWN for 1,530 of 1,570 and is branched,
  never assumed absent. It roughly doubles the scenario space.
- One pilot patient returned `MODEL_SPECIFICATION_CONFLICT` in all its scenarios (`seqn-109712`, SBP 199/120,
  treatment-naive); the status is legitimate under frozen §6 and must be reported, not suppressed.

## 6. G6 closure

### 6.1 The frozen §9.5 determinism check — **performed, 2026-12-29, PASSED**
It had **not** been performed at the time of the pilot report. It has now been run **once**, using the exact frozen
inputs: `pilot_input.json` (`20d11ba8bae98c557c37c68724011ac3483b7b190b6146aba23369e54009848b`, byte-identical to
the executed pilot's input) and the same `pilot_config.json`.

| Item | Value |
|---|---|
| Run | 2026-12-29 22:28:21 → 23:11:20 IST, **42 m 59 s**, **exit 0**, 100/100 patients, stop rule not fired |
| Output | `data/processed/nhanes_2017_2020/pilot/run_determinism/` (preserved alongside the original run) |

Byte comparison against the executed pilot:

| File | Result |
|---|---|
| `pilot_patients.jsonl` | **IDENTICAL** |
| `mapping_records.jsonl` | **IDENTICAL** |
| `tables/scenario_counts.csv` | **IDENTICAL** |
| `tables/applicability_counts.csv` | **IDENTICAL** |
| `tables/cohort_flow.csv` | **IDENTICAL** |
| `defects.json` | **IDENTICAL** |
| `tables/timings.csv` | differs — wall times, run-specific by design (see §6.3) |

This is stronger evidence than determinism alone: the two runs were made with **different code states** (the
second after the DL-01a hold removal, the budget constant and the `input_kind` fix), so the byte-identical results
also demonstrate that none of those changes altered any pilot result.

### 6.2 `input_kind` metadata corrected without touching the evidence
Addendum A of `phase10_m6_3_5_pilot_report.md` documents the correction; the executed manifest is unaltered and
still shows the stale `"synthetic_raw_records"`. The determinism run's manifest confirms the fix:
`input_kind: "real_raw_records"`, `milestone: "M6.3-5"`, `outcome_tables_written: false`, `pilot_stopped: null`,
`selection_sha256: ac1945a4…`.

### 6.3 Contract inconsistency found and fixed during this check
`run.py`'s docstring claimed that **all** `tables/*.csv` are byte-identical across runs, but `tables/timings.csv`
records wall times by design. The docstring now states the exemption explicitly (timings.csv and run_info.json are
excluded from determinism checks; manifest.json matches only across runs with identical code). **Documentation
only — no behaviour changed**, and the finding is recorded rather than quietly patched.

### 6.4 G6 closure criteria
| Criterion | Status |
|---|---|
| Pilot executed on the frozen 100-patient selection | ✅ exit 0, 100/100, no stop-rule abort |
| Selection deterministic and reproducible | ✅ regenerated byte-identically, twice, before and after DL-01a |
| §9.5 determinism (byte-identical re-run) | ✅ **passed** (§6.1) |
| Applicability, scenario counts, runtime, defects recorded | ✅ pilot report §4–§7 |
| Scenario-budget evidence delivered | ✅ recommendation accepted as DL-04 (256) |
| Record-id integrity; no ASP constant `p` leaked | ✅ verified |
| No outcome statistic produced | ✅ verified (0 matches for E1 fields; no outcome tables) |
| M1–M5, frozen plan, CARE-LG unchanged | ✅ verified |
| Metadata defects corrected and documented | ✅ Addendum A; §6.3 |

**Remaining G6 issue: one, non-blocking.** Patient `seqn-109712` returns `MODEL_SPECIFICATION_CONFLICT` in all 12
of its scenarios (SBP 199/120, treatment-naive). It is a legitimate frozen §6 status, is reported not suppressed,
and diagnosing it would require reopening frozen M1 rules. **G6 is otherwise complete and ready to be closed.**

## 7. Blocking decisions versus documented limitations

### 7.1 Decisions that genuinely block G8: **none remain**
Both former blockers are resolved: **DL-01a APPROVED** (D-M6.3-18 resolved; fail-closed gate cleared — the
cohort now reports `pending_decisions: []`) and **DL-04 APPROVED** (budget 256 set and implemented).

### 7.2 Unresolved items that do **not** block G8
| Item | Why it does not block | What it requires instead |
|---|---|---|
| **D-M6.3-19** — Multum 342 RENIN INHIBITORS unmapped | **0 participants** in this release use any aliskiren product (verified over all of P_RXQ_RX), so no count or result changes | stays OPEN and latent; must be fixed before the pooled-cycle cohort D2 (D-M6-03). Recommended fix already specified |
| **D-M6-19** — dialysis skip pattern UNRESOLVED | handled conservatively: `dialysis` is UNKNOWN for 1,530 of 1,570 and is **branched**, never assumed absent, so exhaustive evaluation covers both values | a declared limitation in every report; it roughly doubles the scenario space |
| **D-M1-ESCAL-PROVISIONAL** — R-ESCAL-STAGE2 threshold unverified | the rule is M1's and is applied unchanged; the harness adds nothing | **no clinical-validity claim for that rule**; relevant to the 299 patients needing `stage2`; must appear in the limitations of any output |
| **D-M6.3-15** — RXQ past-30-day use as current use | retained as the labelled assumption `MEDS_PAST_30_DAYS` under approved DL-01 | declared limitation |
| **L-M6.3-01** — M3 hard-codes the ASP constant `p` | harness workaround in place, test-pinned, and re-verified in the pilot | recorded limitation |
| **D-M6.3-02 / G2** — B5 design choices open | B5 is not run; no comparator is authorised | means G8 has **no comparator**, so RQ3 has no primary contrast |
| **D-M6-12 / D-M6-14** — CARE-LG | no CARE-LG analysis is produced | patient-level comparison stays withheld |
| **D-M6-07 / D-M6-15** — S2 declared assumptions | S2 is secondary and not produced | **S2 is unavailable** (§4): no approved assumption, and `analysis_set` implements S0/S1 only |
| **D-M6-18** — Option A | accepted; confirmatory analysis not executable, no replacement invented | G8 output is **descriptive only** |

### 7.3 Scope consequences the project lead should note before authorising G8
1. **Descriptive only.** No hypothesis test, no confirmatory claim, no comparator contrast.
2. **No S2 sensitivity set**, for the two independent reasons above.
3. **The target-140 sensitivity (D-M6-09) is prespecified but needs its own authorisation** — a second full run.
4. **No aggregate RQ2a/RQ2b or cost/actionability tables** are implemented; the per-scenario fields exist in
   `patients.jsonl`, but building those tables is additional, unauthorised work.

## 8. Tests and verification evidence
| Scope | Result |
|---|---|
| Focused: pilot + cohort + mapping | **162 passed** (after the DL-01a and budget changes) |
| New budget tests | approved value is 256; `budget_exceeded` strict-greater-than at 255/256/257 and at the 216 cohort maximum; an over-budget patient evaluates **zero** scenarios with **no method call** (asserted by counting `B0Method.evaluate`); `(INCOMPLETE, e1=False, e1_any=False)`; an INCOMPLETE patient carrying any scenario raises; and over all 1,570 EVALUABLE records the maximum is 216 ≤ 256, so none is INCOMPLETE |
| New DL-01a tests | nothing is pending after approval; `syn-r14` stays `BP_RELEVANCE_UNDETERMINED_INDICATION` outside N_elig with no refusal; the fail-closed gate still fires for an injected future decision |
| Ingestion reproducibility | re-ingested under the approved decision: identical counts, `pending_decisions: []` |
| Determinism | §6.1 — byte-identical |
| Full regression | §9 |

## 9. Exact command and configuration that would execute G8
**Not executed.** Configuration to be written to `data/processed/nhanes_2017_2020/main/main_config.json`:

```json
{
 "mode": "main",
 "target_sbp": 130.0,
 "methods": ["B0"],
 "scenario_budget": 256,
 "lipid_mode": "maintain",
 "lipid_source": "stellar",
 "remediate_baseline": true,
 "glyc_extended": false,
 "run_m5": true,
 "m5_c_values": [1.0, 2.0]
}
```

Input: the full ingested cohort as `{"records": [...]}`, built from
`data/processed/nhanes_2017_2020/raw_records.jsonl` (`ad4acc96f95cea1138dfd5bdcc2d3d4ff319a363a8c2f723fc8dc9c30f5cf432`)
— all 15,560 records, so that the cohort flow is recomputed from source inside the run rather than assumed.

```
python -m sec_care.eval.run \
  --config  data/processed/nhanes_2017_2020/main/main_config.json \
  --patients data/processed/nhanes_2017_2020/main/main_input.json \
  --out      data/processed/nhanes_2017_2020/main/run
```

Expected: ~1,570 evaluated patients (2,905 in N_elig), 35,106 scenarios, **≈ 11 hours single-threaded**, exit 0.
Exit 1 = invalid input or config; exit 2 = at least one `EVALUATION_ERROR` (harness defect, never hidden).
**One preparatory step is still needed**: `main_input.json` does not exist yet — the JSONL→`{"records": …}`
adapter currently lives in `pilot.py` and is scoped to a selection. Building the full-cohort input is a small,
unauthorised-as-yet addition (a `--all` path or an equivalent one-off builder) and is **not** part of this report.

## 10. Conclusion
**G8 is scientifically and technically ready, with no remaining blocking decision**, subject to the scope limits in
§7.3 and the preparatory input-builder step in §9. **G8 was not executed and awaits separate explicit project-lead
approval.** No outcome statistic was computed; no comparator was introduced; CARE-LG, M1–M5 and the frozen M6.1
plan are unchanged; nothing was committed or pushed.
