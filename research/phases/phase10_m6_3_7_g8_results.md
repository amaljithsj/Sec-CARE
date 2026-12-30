# M6.3-7 (G8) — main full-cohort evaluation: results and analysis

**Status:** COMPLETE. Executed 2026-12-30 under explicit project-lead approval of the G8 configuration and command.
**Scope:** the analyses permitted by the frozen M6.1 protocol rev 3.1 (md5 `e076fcc2610b29ae528f30a68e5c31a9`,
re-verified unchanged after the run). No comparator, no target-140 sensitivity, no substitute confirmatory test.

> **Research software. NOT for clinical use.** Every quantity below is a property of the *model and its rule layer*
> evaluated on real NHANES inputs. Nothing here is clinical validation, and nothing here is evidence of causal
> clinical effectiveness or of benefit for any individual.

---

## 1. Execution record

| Item | Value |
|---|---|
| Command | `python -m sec_care.eval.run --config …/main/main_config.json --patients …/main/main_input.json --out …/main/run` |
| Start → finish | 2026-12-30 08:56:53 → 20:15:14 IST (03:26:53 → 14:45:13 UTC) |
| Wall time | 40,699.588 s = **11 h 18 m 20 s** |
| Exit code | **0** |
| Platform | Windows-11-10.0.26300-SP0, Python 3.13.2, clingo 5.8.3 |
| Config sha256 | `8d0713fbad1978bf0aea1cf7ebc561438e8de5e17b311a0408dd041bce0d0835` |
| Input sha256 | `8de96793682c58bbf81cedf3794a5ab7f545194f3b81d495954466fba2032f8d` (15,560 records) |
| `input_kind` | `real_raw_records` |
| `pending_decisions` | `[]` |
| `n_evaluation_errors` | **0** |

Configuration: `mode=main`, `target_sbp=130`, `methods=["B0"]`, `scenario_budget=256`, `run_m5=true`,
`m5_c_values=[1.0, 2.0]`, `lipid_mode=maintain`, `remediate_baseline=true`, `glyc_extended=false`.

**Integrity re-verified after the run:** all seven `outputs_sha256` entries recompute identically; the frozen plan's
md5 is unchanged; `git -C CARE-LG status --porcelain` returns 0 entries.

**Deviation DL-05 (metadata only).** The executed `manifest.json` carries `milestone: "M6.3-2"` and the M6.3-1
synthetic-conformance disclaimer, because the main branch inherited the raw-mode defaults. Scientific content is
unaffected — `input_kind`, all hashes, counts and `pending_decisions` are correct — and `input_kind:
real_raw_records` positively contradicts the stale "synthetic" wording. Per the standing instruction not to alter
historical execution evidence, the artefact is preserved unchanged and corrected here; `run.py` now labels a main
run `M6.3-7` with a main-run disclaimer, pinned by
`test_main_mode_manifest_is_labelled_m6_3_7_not_synthetic`.

---

## 2. Cohort flow (recomputed from source inside the run)

| Step | n |
|---|---|
| Source records | 15,560 |
| Not examined | 1,260 |
| Age out of range | 8,927 |
| Not BP-relevant | 1,649 |
| BP relevance undetermined | 266 |
| BP relevance undetermined — indication (DL-01a) | 141 |
| No valid BP | 209 |
| Missing total cholesterol | 203 |
| **N_elig** | **2,905** |
| — EVALUABLE | 1,570 |
| — NON_REPRESENTABLE | 1,276 |
| — INSUFFICIENT_INFORMATION | 59 |

This reproduces the pre-registered readiness figures exactly (N_elig 2,905; EVALUABLE 1,570), confirming that the
run recomputed the cohort from source rather than inheriting it.

**Scenario enumeration.** 35,106 admissible scenarios over 1,570 patients: min 6, median 24, mean 22.4, max 216.
Distribution — 6:19, 12:632, 18:2, 24:760, 36:3, 48:141, 72:1, 96:1, 108:2, 144:1, 216:8.
**`budget_exceeded` = 0 patients** and **`SCENARIO_EVALUATION_INCOMPLETE` = 0**: the approved 256-scenario budget
was never reached, so every evaluable patient was evaluated exhaustively and no result is summarised from a partial
scenario set.

---

## 3. Primary estimand E1 and the E1-any sensitivity variant

E1 = the proportion of **N_elig** whose patient-level status is `PLANNED_VERIFIED_TARGET_MET`, which requires the
target to be met under **every** admissible scenario. Intervals are Wilson 95 % score intervals for a binomial
proportion.

| Estimand | k | n | Estimate | 95 % CI |
|---|---|---|---|---|
| **E1 (protocol primary, denominator N_elig)** | 1,050 | 2,905 | **0.3614** | 0.3442 – 0.3791 |
| **E1-any (sensitivity: ≥ 1 scenario)** | 1,187 | 2,905 | **0.4086** | 0.3909 – 0.4266 |
| E1, evaluable-only denominator (descriptive) | 1,050 | 1,570 | 0.6688 | 0.6451 – 0.6916 |
| E1-any, evaluable-only denominator (descriptive) | 1,187 | 1,570 | 0.7561 | 0.7342 – 0.7767 |

The primary denominator deliberately counts every eligible participant, including the 1,276 NON_REPRESENTABLE and
59 INSUFFICIENT_INFORMATION, as a non-success. E1 is therefore a **joint measure of model coverage and planning
success**, not a success rate among patients the model can represent; the evaluable-only rows are reported only to
separate those two components and are descriptive.

**E1-any − E1 = 137 patients**, exactly the `SCENARIO_DEPENDENT` patients that have at least one target-met
scenario (139 total, of which 2 mix NOT_MET with MODEL_SPECIFICATION_CONFLICT and so contribute to neither). The gap
is the entire price of requiring success under all admissible completions of the missing data.

### Exploratory stratification (DL-03)

| Stratum | n | E1 | 95 % CI | E1-any | 95 % CI |
|---|---|---|---|---|---|
| BP_TREATED | 811 | 0.5882 | 0.5540 – 0.6215 | 0.6720 | 0.6390 – 0.7034 |
| BP_UNTREATED | 759 | 0.7549 | 0.7231 – 0.7842 | 0.8458 | 0.8184 – 0.8698 |
| NOT_MAPPED | 1,335 | 0.0000 | 0.0000 – 0.0029 | 0.0000 | 0.0000 – 0.0029 |

Denominators here are evaluable patients within each stratum. The treated/untreated difference is **descriptive and
exploratory**: the strata differ systematically in baseline BP, comorbidity and number of agents already in use, the
comparison was not pre-specified as confirmatory, and no adjustment or multiplicity control was applied. It must not
be read as an effect of treatment status.

---

## 4. E2 — not computed, and why

The frozen protocol (§3, §9.2) defines E2 as **paired differences between B0 and B5 on the common analysis set C**.
Two independent conditions fail:

1. **No comparator exists.** `AUTHORIZED_METHODS = ("B0",)`; B5 is explicitly prohibited by standing instruction.
   The configuration gate refuses `methods=["B5"]` and refuses `main` without a declared budget.
2. **C is empty.** C is defined inside analysis set S0, and this run measured **S0 = 0** for all 1,570 evaluable
   records (every one is S1). A paired comparison over an empty set has no estimate, not a null estimate.

This is the already-accepted outcome of **D-M6-18 (Option A, 2026-12-08)**: the pre-specified confirmatory
comparison is not executable and **no replacement confirmatory test is defined**. Accordingly, **this study reports
no confirmatory inferential result**. Every quantity in this document is descriptive. No substitute comparator,
historical control or external benchmark has been introduced, and none may be.

**S2 is likewise unavailable:** it requires an assumption declared under D-M6-07/D-M6-15 (none approved), and
`scenarios.analysis_set` implements S0/S1 only.

---

## 5. Status distribution (patient level, n = 2,905)

| Status | count | proportion |
|---|---|---|
| NON_REPRESENTABLE | 1,276 | 0.4392 |
| PLANNED_VERIFIED_TARGET_MET | 1,050 | 0.3614 |
| PLANNED_VERIFIED_TARGET_NOT_MET | 329 | 0.1133 |
| SCENARIO_DEPENDENT | 139 | 0.0478 |
| INSUFFICIENT_INFORMATION | 59 | 0.0203 |
| NO_ADMISSIBLE_TRAJECTORY | 43 | 0.0148 |
| MODEL_SPECIFICATION_CONFLICT | 9 | 0.0031 |
| VERIFICATION_FAILED | 0 | 0.0000 |
| EVALUATION_ERROR | 0 | 0.0000 |
| SCENARIO_EVALUATION_INCOMPLETE | 0 | 0.0000 |

### Scenario level (n = 35,106)

| Status | count | share |
|---|---|---|
| PLANNED_VERIFIED_TARGET_MET | 25,386 | 0.7231 |
| PLANNED_VERIFIED_TARGET_NOT_MET | 8,652 | 0.2465 |
| NO_ADMISSIBLE_TRAJECTORY | 876 | 0.0250 |
| MODEL_SPECIFICATION_CONFLICT | 192 | 0.0055 |

**Independent verification: 34,038 of 34,038 scenarios that produced a plan were re-checked `VERIFIED`, and
`VERIFICATION_FAILED` is 0 at both levels.** The remaining 1,068 scenarios (876 + 192) produced no plan to re-check.
Across 35,106 scenario evaluations there were **zero** evaluation errors and zero statuses outside frozen §6.

A target-met plan ends at median SBP 126.5 mmHg (range 91.3 – 130.0); the upper bound is exactly the 130 mmHg
target, as the planner's goal predicate requires.

---

## 6. Failure analysis

### 6.1 `NO_ADMISSIBLE_TRAJECTORY` — 876 scenarios, 44 patients: an exact, explainable boundary

Baseline DBP partitions this status **perfectly**:

| Baseline DBP | n (evaluable) | Statuses |
|---|---|---|
| **< 60 mmHg** | 44 | 43 NO_ADMISSIBLE_TRAJECTORY, 1 SCENARIO_DEPENDENT |
| ≥ 60 mmHg | 1,526 | 1,050 MET, 329 NOT_MET, 138 SCENARIO_DEPENDENT, 9 CONFLICT |

Every patient with baseline DBP < 60 is affected and no patient with DBP ≥ 60 is; the agreement is 44/44 with no
exceptions in either direction. The mechanism is explicit in the rule layer: `rules_temporal.lp:344` imposes
**R-BP-FLOOR-D**, `:- dbp(P,K,V), stage(K), V < 60000`, i.e. DBP ≥ 60 mmHg at *every* stage including k = 1. These
participants are **already below the floor at baseline** (max observed 59.67, mean 55.4 mmHg), so the bound is
unsatisfiable regardless of which action is chosen — including no action.

This is a genuine scope boundary, not a solver failure. The affected participants have wide pulse pressure
(mean SBP 122.2 with mean DBP 55.4), the pattern of isolated systolic hypertension in older adults, where lowering
SBP toward 130 is exactly the situation in which diastolic safety limits bind. The honest reading is that
**Sec-CARE declines to plan for this phenotype rather than returning a plan its own safety bound rejects.**

### 6.2 `MODEL_SPECIFICATION_CONFLICT` — 192 scenarios, 11 patients

Reported when the planner finds that M1's escalation **requirements** alone admit candidate plans and the
model-assumption **bounds** alone admit candidate plans, but no plan satisfies both
(`planner.classify_infeasibility`). All 11 are treatment-naive (`baseline_bp_state = "0"`); the 9 whose every
scenario conflicts have mean SBP 189.8 / DBP 101.3 mmHg, and **all 9 fall inside the 25 treatment-naive
participants with SBP ≥ 180** (the other 16 of those 25 are `PLANNED_VERIFIED_TARGET_NOT_MET`). The two remaining
patients are scenario-dependent with baseline DBP 60.3 and 61.3 mmHg — barely above the floor.

The contradiction is structural: for severe untreated hypertension, `R-ESCAL-STAGE2` / `R-ESCAL-COMBO`
(`rules_temporal.lp:310–316`) *require* initiation, and dual initiation where a dual state is available, while
`R-VEL-DBP` (`:- … |V-U| > 15000`, line 346) caps DBP movement at 15 mmHg per stage and R-BP-FLOOR-D caps the
destination. **The system reports the contradiction instead of silently preferring one rule over the other** — which
is the intended behaviour of a fail-closed design, and also an honest statement that the three-stage horizon with
these provisional bounds does not represent severe untreated hypertension.

*Caveat:* `violated_rules` is empty for every no-plan scenario, so the harness does not itself attribute the UNSAT
core. The mechanisms above are read from the rule text and the classifier's own definition, together with the
empirical partition; they are **not** extracted from the artefact. A per-scenario UNSAT-core export is recorded as
future work.

### 6.3 Non-representability — 1,276 patients (43.9 % of N_elig), the dominant limitation

| Reason | n |
|---|---|
| BP agent outside action space: **beta blocker** | 716 |
| Glycaemic regimen outside model | 512 |
| BP agent indication not established (DL-01a) | 337 |
| BP agent outside action space: loop diuretic | 176 |
| BP agent outside action space: potassium-sparing diuretic | 85 |
| Lipid agent outside model | 66 |
| BP agent outside action space: non-dihydropyridine CCB | 64 |
| BP duplicate class | 15 |
| BP agent outside action space: ARNI | 5 |
| Fibrate agent not in M1 / BP product unspecified / BP combination not canonical | 4 / 4 / 4 |
| Thiazide agent not in M1 | 3 |
| CCB agent unrecognised | 1 |

(Reasons are not mutually exclusive; a record may carry several.) The single largest cause is that the modelled
action space is A/B/C/D — ACE inhibitor, ARB, dihydropyridine CCB, thiazide — and **beta blockers are not in it**,
yet they are among the most frequently dispensed cardiovascular agents in the cohort. This is the clearest
quantitative statement of the system's current reach: it can plan for 1,570 of 2,905 eligible participants, and the
chief obstacle is action-space breadth, not reasoning capability.

`INSUFFICIENT_INFORMATION` (59) is driven by unidentified medication products (39) and discordant BP-medication
sources (37), with 4 records where medication use itself is unknown.

---

## 7. Robustness under uncertainty (M5) — RQ4

M5 was run at ellipsoidal uncertainty scalings **c = 1.0 and c = 2.0** over the 34,038 scenarios that produced a
plan. `bp_class_overall` is the conservative aggregate across both.

| Class | overall | c = 1.0 | c = 2.0 |
|---|---|---|---|
| ROBUSTLY_VERIFIED | 20,898 (61.4 %) | 27,978 (82.2 %) | 20,898 (61.4 %) |
| UNCERTAINTY_SENSITIVE | 11,520 (33.8 %) | 5,070 (14.9 %) | 11,520 (33.8 %) |
| ROBUSTNESS_NOT_ESTABLISHED | 1,620 (4.8 %) | 990 (2.9 %) | 1,620 (4.8 %) |

`nominal_class` is `NOMINALLY_VERIFIED` for all 34,038 — i.e. **every plan that the verifier accepts at nominal
parameter values**, and a third of them cease to be certifiable once a 2 σ uncertainty set is admitted. The overall
class equals the c = 2.0 column exactly, confirming that the aggregate takes the least favourable scaling.

**Goal robustness is markedly scarcer than safety robustness.** Of the 25,386 target-met scenarios, the goal
predicate itself is certified robust (`GOAL_ROBUST`) in only 3,300 (13.0 %) at c = 1 and 1,008 (4.0 %) at c = 2;
the remainder are `GOAL_NOMINAL_ONLY`. Attaining 130 mmHg is therefore, in this model, a **nominal** property far
more often than a robust one.

### Patient-level robustness of the 1,050 E1 successes

| | k | share of successes | 95 % CI |
|---|---|---|---|
| All scenarios ROBUSTLY_VERIFIED | **658** | 0.6267 | 0.5970 – 0.6554 |
| At least one UNCERTAINTY_SENSITIVE | 352 | 0.3352 | 0.3073 – 0.3643 |
| At least one ROBUSTNESS_NOT_ESTABLISHED | 40 | 0.0381 | 0.0281 – 0.0515 |

Combining both filters: **658 / 2,905 = 0.2265 (95 % CI 0.2117 – 0.2421)** of eligible participants receive a plan
that is target-met under every admissible scenario *and* robustly verified under every uncertainty scaling. This is
the most conservative headline the data support, and it is roughly **one third lower than E1 itself** — the single
most important qualification in this report.

---

## 8. Computational cost — RQ5

| Measure | Value |
|---|---|
| Total wall time | 40,699.6 s (11 h 18 m) |
| Time inside patient evaluation | 40,691 s — **99.98 %** of wall time |
| Per patient | min 1.6 / p25 9.3 / median 16.5 / mean 25.9 / p90 52.2 / p99 216.3 / max 734.1 s |
| Per scenario (n = 35,106) | min 0.16 / median 0.81 / mean 1.16 / p99 9.21 / max 18.80 s |

The per-scenario mean of 1.16 s matches the pilot's 1.14 s almost exactly, so the pilot was a sound basis for the
budget decision. Cost is **not** proportional to scenario count: the slowest patient (734 s) is not the one with 216
scenarios, and the distribution is heavy-tailed (p99 is 13× the median), because difficulty is driven by the
hardness of individual ASP instances. Median 0.81 s per scenario means single-patient interactive use is
comfortably feasible; a full-cohort rerun is an overnight job on one core.

---

## 9. What this run does and does not establish

**Descriptive findings (supported).**
1. The pipeline executed the entire eligible cohort with **zero** evaluation errors, zero verification failures and
   zero incomplete evaluations, on real NHANES inputs, deterministically and exhaustively.
2. A target-met, independently re-verified plan exists for **36.1 % (95 % CI 34.4 – 37.9) of eligible
   participants** under all admissible completions of their missing data, and for 40.9 % under at least one.
3. Non-representability, not reasoning failure, is the binding constraint: 43.9 % of eligible participants fall
   outside the four-class action space or the glycaemic/lipid model.
4. Refusals are explainable and exactly localised: baseline DBP < 60 mmHg accounts for the no-admissible-trajectory
   group with 44/44 agreement, and severe treatment-naive hypertension for the specification conflicts.
5. Under a 2 σ uncertainty set, only 61.4 % of plans remain robustly verified and only 4.0 % of target attainments
   are goal-robust; 22.7 % of eligible participants obtain a plan that is both successful and robust throughout.

**Not established (and not claimed).**
- **No confirmatory inferential result.** The pre-specified B0-vs-B5 comparison is inexecutable (D-M6-18 Option A);
  no replacement test was invented. Every proportion here is descriptive, and the confidence intervals quantify
  sampling variability of a proportion only — they are not tests of a hypothesis.
- **No causal or clinical claim.** E1 measures whether the *model* reaches its own goal under its own rules. It
  says nothing about whether any participant's blood pressure would fall, or whether they would benefit.
- **No external validity.** NHANES survey weights were not applied; these are unweighted proportions over an
  analytic subset, not US-population estimates. The treated/untreated split is exploratory and unadjusted.
- **No dose or adherence realism.** `OBSERVED_DOSE_UNKNOWN` applies to all 1,570 evaluable patients and
  `STANDARD_DOSE_ASSUMED` to the 811 treated ones; outcomes are modelled, never observed.

---

## 10. Artefacts

`data/processed/nhanes_2017_2020/main/run/` — `manifest.json`, `run_info.json`, `patients.jsonl` (148 MB, one
record per eligible participant with every scenario, plan, verification and M5 result), `mapping_records.jsonl`,
and `tables/{cohort_flow,e1,status_distribution,e1_by_bp_treatment_stratum_exploratory,scenario_counts}.csv`.
All hashes recorded in `manifest.outputs_sha256` and re-verified after the run.
