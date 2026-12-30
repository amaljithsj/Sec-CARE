# Phase 10 — M6.3-5: G6 100-patient feasibility pilot — execution report
**Project:** Sec-CARE · **Date:** 2026-12-29 · **Status: EXECUTED. Feasibility evidence only. Stopped for G7.**

> Frozen M6.1 §4.5: "A data and software feasibility exercise only: mapping defects, applicability counts,
> runtime, the scenario-budget estimate, harness tests… **not representative** (patients may be chosen to cover
> edge cases), **not** a clinical benchmark, **not** a statistical validation… no hypothesis test and no effect
> estimate… pilot results are not used as evidence."
>
> **No E1, E1-any, status proportion, confidence interval, comparative treatment effect or main-evaluation
> statistic was computed.** No B5 / comparator was run (G2 closed). No scenario budget was set (G7). No main
> evaluation was run (G8). Research software, NOT for clinical use.

## 1. Pre-execution verification (all passed)
| Check | Result |
|---|---|
| Frozen M6.1 plan | md5 `e076fcc2610b29ae528f30a68e5c31a9` — unchanged |
| CARE-LG | `git status --porcelain` → 0 entries |
| `mapping_records.jsonl` | `0645cdd4ff5821726714e3e4e4dee063c2e5ed0c184f6c342463939f7d5da32f`, equal to the hash recorded in the frozen selection |
| `raw_records.jsonl` | `ad4acc96f95cea1138dfd5bdcc2d3d4ff319a363a8c2f723fc8dc9c30f5cf432` |
| Selection rule / count | `PILOT-SEL-1`; 100 ids, 100 unique |
| `selection_sha256` recomputed from the id list | **matches** `ac1945a405c7cdbc8c631811d6245737ecf3886c8f2b189ea30ece191d36888d` |
| All 100 selected records ELIGIBLE + EVALUABLE | yes |
| Input ids ≡ selection ids; n = 100; input hash bound to the selection | yes |
| Pending mapping decisions among the selected records | **none** |
| M1 profiles rebuilt from raw | 100 / 100 |
| Pilot mode cannot emit outcome tables | `write_tables` raises in pilot mode; 34 focused tests passed |

**Defect found and fixed by this verification (before execution).** `pilot_input.json` carried a
`selection_sha256` computed over the ids in SEQN order while `pilot_selection.json` computed it in selection
order, so the input file was not actually bound to the frozen selection. Fixed in `sec_care/eval/pilot.py`; a new
test (`test_input_hash_binds_to_the_frozen_selection_not_the_file_order`) asserts the two hashes are equal; the
selection was regenerated. **The 100 ids and `ac1945a4…` are unchanged**; only `pilot_input.json`'s own hash
changed, to `20d11ba8bae98c557c37c68724011ac3483b7b190b6146aba23369e54009848b`.

## 2. DL-01a and the fail-closed gate — corrected finding
Earlier notes stated that DL-01a blocked the pilot. **That was wrong**, and the correction is recorded here rather
than silently dropped. `run.evaluate_raw` scans the records of the run's own input file; the pilot input holds only
the 100 selected records, **none of which carries a pending decision**, so the gate does not fire. The earlier
statement assumed the pilot would process all 15,560 records.

Verified empirically, so the pilot does not depend on how DL-01a is resolved:
- all **141** DL-01a-affected records carry an unestablished BP agent, which forces NON_REPRESENTABLE — so if
  eligibility were widened they would enter N_elig as NON_REPRESENTABLE and **could never become EVALUABLE**;
- the EVALUABLE pool is therefore invariant to the decision, and the **overlap with the 100 selected patients is 0**;
- frozen §4.5 and the deviation-log rule bind before any *outcome* is computed; the pilot computes none.

**DL-01a remains PROPOSED and is still required before the main run (G8)**, where N_elig itself is reported.

## 3. Execution
| Item | Value |
|---|---|
| Command | `python -m sec_care.eval.run --config pilot_config.json --patients pilot_input.json --out run` |
| Mode / methods | `pilot` / `("B0",)` only |
| Configuration | target SBP 130.0, `scenario_budget: null`, `lipid_mode: maintain`, `remediate_baseline: true`, `run_m5: true`, `m5_c_values: [1.0, 2.0]`, stop rule 1800 s per patient / 28800 s total |
| Start → end | 2026-12-29 21:16:23 → 21:58:53 IST |
| **Wall time** | **42 m 30 s** (process CPU 99 %) |
| **Exit code** | **0** |
| Patients completed | **100 / 100** |
| Stop rule fired | **no** (`"stopped": null`) |
| Versions | Python 3.13.2, clingo 5.8.3; lockfile `036700b9374f4f9e…`; 45 source files hashed |

## 4. Applicability counts
| Analysis set | n |
|---|---|
| S0 (no outcome-relevant UNKNOWN) | **0** |
| S1 (≥ 1 branch, evaluated exhaustively) | **100** |
| Not evaluated | 0 |

**Every selected patient is S1; S0 is empty.** This confirms frozen §4.4's recorded feasibility risk ("S0 may
therefore be small") as an observed fact for this cohort, driven by inputs that are UNKNOWN for every participant
(`alt_uln`, `acute_hepatic_failure`, `aki_flag`, `risk10_percent`, `asthma`, `asthma_uncontrolled`,
`compelling_cardiac_indication`) plus `dialysis` (D-M6-19, unresolved) and `pregnant`.

## 5. Scenario counts per patient
2,226 admissible scenarios over 100 patients; every scenario enumerated and evaluated, none truncated.

| Scenarios | Patients | Cumulative |
|---|---|---|
| 6 | 1 | 1 % |
| 12 | 41 | 42 % |
| 24 | 52 | 94 % |
| 48 | 4 | 98 % |
| 72 | 1 | 99 % |
| 216 | 1 | 100 % |

Min 6, median 24, max 216, total 2,226 (mean 22.3). Full per-patient table: `tables/scenario_counts.csv`.
Enumeration alone (M1 readiness, no planning) took **0.7 s for all 100 patients**, so the scenario count is cheap
to compute in advance for the whole cohort.

## 6. Runtime
| Statistic | Value |
|---|---|
| Total evaluation time | 2,548.6 s (sum of per-patient times) |
| Per patient | min 3.1 s · **median 17.1 s** · mean 25.5 s · **max 545.3 s** |
| Per scenario | mean **1.14 s** · slowest single scenario 17.2 s |

Slowest five patients (seconds, scenarios): 545.3 / 48 · 99.9 / 12 · 89.9 / 216 · 53.3 / 48 · 53.1 / 48.

**Key finding for G7: the scenario count is a poor proxy for runtime.** The slowest patient (545.3 s) has 48
scenarios, while the 216-scenario patient finished in 89.9 s — a 6× difference in the opposite direction. Cost is
dominated by per-scenario planning hardness (clingo search plus M5 on every verified plan), not by the number of
scenarios.

## 7. Mapping and execution defects
| Check | Result |
|---|---|
| Harness evaluation errors (`EVALUATION_ERROR`) | **0** |
| Statuses outside the frozen §6 vocabulary | **0** |
| Mapping contract errors | 0 (all 100 re-processed cleanly) |
| Patients with zero scenarios | 0 |
| Pending mapping decisions | none |
| Mapping statuses of the input | 100 EVALUABLE, 0 NON_REPRESENTABLE, 0 INSUFFICIENT_INFORMATION (by construction of the pool) |
| Independent M4 re-check of selected trajectories | **2,166 VERIFIED**; 60 with no plan to re-check (48 `NO_ADMISSIBLE_TRAJECTORY`, 12 `MODEL_SPECIFICATION_CONFLICT`) — no scenario was marked planned-and-verified without an M4 re-check |
| `VERIFICATION_FAILED` | **0** |

**One model-specification finding (not a harness defect).** Patient `seqn-109712` returns
`MODEL_SPECIFICATION_CONFLICT` from the planner in **all 12** of its scenarios, so the status is
scenario-invariant. Its mapped baseline is SBP 199 / DBP 120 mmHg, treatment-naive (`baseline_bp_state = "0"`),
target 130, eGFR 107, no contraindicating labs, no medications. `MODEL_SPECIFICATION_CONFLICT` is a legitimate
frozen §6 status and is reported, not suppressed; the plausible mechanism is the interaction of `R-ESCAL-COMBO`
(dual therapy required at k1 when SBP ≥ 160 or > target + 20) with the stepped-care and monotonicity constraints
at an extreme baseline. **Diagnosing it is not a pilot task** and it touches M1 rules, which are frozen; it is
recorded here as an input to G7/G8 scoping. No count in this report depends on it.

**Labelling defect in this run's manifest (no effect on results).** The manifest records
`input_kind: "synthetic_raw_records"` although the inputs are real NHANES records (hash-verified above); the field
was hard-coded for M6.3-2. Fixed in `run.py` after the run (`real_raw_records` for pilot and main modes). The
executed manifest still shows the stale label.

## 8. Scenario-budget feasibility evidence for G7 (the value is NOT set here)
D-M6.3-03 adopted the budget *type* as a deterministic scenario count; D-M6-16 sets its *value* at G7.

- **Observed scenario counts:** a count budget of **24 would leave 94 %** of these patients fully evaluated, **48
  → 98 %**, **72 → 99 %**, **216 → 100 %**. A patient over the budget is `SCENARIO_EVALUATION_INCOMPLETE`, counted
  in N_elig and never a success, and is never summarized from a partial set (frozen §4.4).
- **Runtime does not track the count** (§6), so a scenario-count budget bounds the work per patient but **not** the
  wall time; the 545 s patient would pass any count budget ≥ 48.
- **Determinism argument for keeping a count budget:** a wall-clock budget is machine-dependent and would break
  the §9.5 byte-identical requirement. The pilot supports keeping the count type and handling runtime separately.
- **Indicative projection to the 1,570 EVALUABLE records**, scaling the pilot's means: ≈ 35,000 scenarios and
  ≈ 11 h single-threaded. **Treat as indicative only** — PILOT-SEL-1 is purposive and over-represents rare cells
  by design, so this is not an unbiased estimate. Per-patient parallelism with deterministic output ordering
  (architecture §11) is the stated mitigation.

## 9. Failure and incomplete-execution reasons
None. Exit code 0; the stop rule did not fire; 100/100 patients completed; no patient was
`SCENARIO_EVALUATION_INCOMPLETE` (no budget was in force); no partial scenario set was summarized; no evaluation
error occurred.

## 10. Outputs and provenance
`data/processed/nhanes_2017_2020/pilot/run/` (outside Git; hashes recorded here):

| File | SHA-256 |
|---|---|
| `pilot_patients.jsonl` | `38e4bbc1fe1a2c39e68b54d6e6585cba155e6a342e3a0dbe14c397f45712cd51` |
| `mapping_records.jsonl` | `34f66de3bee5d71cbf3afc6672e288522335636b69c12eae586c4f771c45d111` |
| `tables/scenario_counts.csv` | `397dd6f35564a7bec9bdd7d2f54bdf8e80a54ac967eee23ac03d846d4c9ea9e4` |
| `tables/timings.csv` | `06d6b7d30cb59839583402e58746ce4d7bc0cb8d8e6d70f7180533f8eaee6be9` |
| `tables/applicability_counts.csv` | `509a9e4ecc07009d874162192092e51dfa4dc18c292a741ac266439217107483` |
| `tables/cohort_flow.csv` | `b8c674964a4abfc8b484836857984b5df10d732f0bed0ea032c0a4275298bd7e` |
| input `pilot_input.json` | `20d11ba8bae98c557c37c68724011ac3483b7b190b6146aba23369e54009848b` |

Manifest: `milestone M6.3-5`, `outcome_tables_written: false`, `pilot_stopped: null`, `selection_rule PILOT-SEL-1`,
`selection_sha256 ac1945a4…`, plus SHA-256 of all 45 `sec_care/` source files and the lockfile.

## 11. Confirmation of what was NOT produced
No `e1.csv`, no `status_distribution.csv`, no stratum table — the output directory contains only
`scenario_counts.csv`, `timings.csv`, `applicability_counts.csv` and `cohort_flow.csv`. A text search of
`pilot_patients.jsonl` for `e1_success`, `e1_any_success`, `e1_lo` and `wilson` returns **0 matches**: the per-
patient E1 fields are removed by `pilot_patient_view`, and `write_tables` raises in pilot mode so the estimand
layer is never reached. No comparator, no hypothesis test, no effect estimate, no confidence interval.

## 12. Outstanding before G7 / G8
1. **Determinism check (frozen §9.5)** — "a determinism check re-runs 100 patients and requires byte-identical
   JSONL". **Not yet performed**; it needs a second 42-minute run and was not part of the approved execution step.
2. **DL-01a approval** — required before the main run (G8), not for this pilot (§2).
3. **D-M6.3-19** — open and latent (Multum category 342 renin inhibitors; 0 affected participants in this release).
4. **D-M6-19** — unresolved; it is the dominant driver of the scenario space (`dialysis` UNKNOWN for 1,530 of
   1,570 evaluable records), so resolving it would materially shrink the main run.
5. **G7 decision** — the scenario-budget value, with §8 as its evidence base.

---

## Addendum A — correction of the `input_kind` metadata (2026-12-29)
**The executed pilot record in §3–§10 is unaltered.** This addendum documents a metadata correction rather than
changing historical execution evidence.

| Item | Value |
|---|---|
| Field | `manifest.json` → `input_kind` |
| Value recorded by the executed run | `"synthetic_raw_records"` |
| Correct value | `"real_raw_records"` — the inputs were real NHANES records, hash-verified in §1 and §10 |
| Cause | the field was hard-coded for M6.3-2, where raw-record mode existed only for synthetic fixtures |
| Fix | `sec_care/eval/run.py` now emits `real_raw_records` whenever `cfg.mode` is `pilot` or `main`, and `synthetic_raw_records` otherwise |
| Applied | after the run, so the executed `manifest.json` still shows the stale label |
| Effect on results | **none** — the field is descriptive metadata; no count, timing, status or table depends on it |

Readers of the executed manifest should treat `input_kind: "synthetic_raw_records"` as erroneous and rely on the
input hash `20d11ba8bae98c557c37c68724011ac3483b7b190b6146aba23369e54009848b` together with §1, which establish
that the 100 inputs are the real NHANES records of the frozen PILOT-SEL-1 selection. The run was **not** repeated
to regenerate the label, because re-running would replace the historical execution evidence for a metadata string.

## Addendum B — effect of the DL-01a approval on the pilot (2026-12-29)
DL-01a was **approved** on 2026-12-29 and the interim fail-closed hold was removed from `cohort.process`. The
pilot's inputs and results are unaffected, verified rather than assumed:

- `raw_records.jsonl` after re-ingestion is **byte-identical** (`ad4acc96f95cea11…`), and `pilot_input.json` is
  **byte-identical** (`20d11ba8bae98c55…`);
- PILOT-SEL-1 regenerated to the **same 100 record ids** and the same `selection_sha256 ac1945a4…`;
- cohort counts are unchanged (N_elig 2,905; EVALUABLE 1,570), and `mapping_records.jsonl` differs only by the
  emptied `pending` field;
- the §12 note "DL-01a approval — required before the main run" is now **satisfied**.
