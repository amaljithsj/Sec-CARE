# Phase 10 — M6.3-6: G7 scenario-budget recommendation (D-M6-16)
**Project:** Sec-CARE · **Date:** 2026-12-29 · **Status: RECOMMENDATION ONLY. No budget is set. Awaiting G7.**

Evidence: the executed G6 pilot (`phase10_m6_3_5_pilot_report.md`) plus a cohort-wide scenario enumeration run for
this analysis. Enumeration calls **M1 `readiness()` only** — no planner, no verifier, no M5, no status, no outcome.
**No E1, E1-any, confidence interval, comparative effect or main-evaluation statistic was computed, and the main
evaluation was not run.** The frozen M6.1 protocol and the estimands are unchanged.

## 1. What the protocol fixes, and what G7 decides
Frozen §4.4: S1 patients are evaluated **"exhaustively over all admissible combinations of their required branch
values (`BRANCH_VALUES`). No arbitrary cap."** The budget is a *resource guard*, not an analytic device:

> "A per-patient evaluation budget (number of scenario evaluations or wall time) is fixed **before** the main run,
> from the pilot timing (D-M6-16). A patient whose exhaustive evaluation would exceed the budget is classified
> **SCENARIO_EVALUATION_INCOMPLETE**: counted in N_elig and as non-success for **both** E1 and E1-any, and as its
> own category in RQ1; excluded from S1 invariance summaries; **never** summarized from a partial set of scenarios."

D-M6.3-03 already adopted the budget **type** (a deterministic scenario count, not wall time, so that §9.5
byte-identical reproducibility holds on any machine). **G7 sets only the value.**

## 2. Scenario-count distribution — measured on all 1,570 EVALUABLE records
Enumerated in **12.5 s** for the whole cohort (readiness only). **All 1,570 are S1; S0 = 0.**

| Scenarios | Records | Cumulative |
|---|---|---|
| 6 | 19 | 1.2 % |
| 12 | 632 | 41.5 % |
| 18 | 2 | 41.7 % |
| 24 | 760 | 90.1 % |
| 36 | 3 | 90.3 % |
| 48 | 141 | 99.3 % |
| 72 | 1 | 99.4 % |
| 96 | 1 | 99.5 % |
| 108 | 2 | 99.6 % |
| 144 | 1 | 99.7 % |
| **216** | **8** | **100 %** |

Min 6 · median 24 · mean 22.4 · **max 216** · **total 35,106 scenarios**.

The pilot's 100 purposive patients gave min 6 / median 24 / max 216 — the **same** range and median as the full
cohort, so PILOT-SEL-1's coverage design worked: the pilot already contained the worst case.

**Branch keys required** (patients needing each): `alt3x` 1,570 · `hepatic_failure` 1,570 · `dialysis` 1,530 ·
`pregnant` 721 · `stage2` 299 · `diabetic` 55 · `aki` 21 · `egfr_band` 11 · `k_band` 11. The universal `alt3x` and
`hepatic_failure` branches come from the ALT upper-limit-of-normal gap recorded in frozen §4.4; `dialysis` comes
from the unresolved **D-M6-19**.

## 3. Computational cost — measured
| Quantity | Pilot measurement | Cohort implication |
|---|---|---|
| Mean seconds per scenario | **1.14 s** | 35,106 × 1.14 ≈ **40,000 s ≈ 11.1 h** single-threaded |
| Mean seconds per patient | 25.5 s | 1,570 × 25.5 ≈ **40,035 s ≈ 11.1 h** |
| Median seconds per patient | 17.1 s | — |
| Worst patient observed | **545.3 s** (48 scenarios) | worst case is not the largest scenario count |
| Slowest single scenario | 17.2 s | 216 × 17.2 ≈ 62 min worst-case patient |

The two independent scalings (per scenario, per patient) agree at **≈ 11 hours**, which is the central cost
estimate. It is **indicative**: PILOT-SEL-1 is purposive and over-represents rare cells by design.

**Runtime is not proportional to the scenario count.** The 545 s patient has 48 scenarios while the 216-scenario
patient took 89.9 s — a 6× inversion. Per-scenario planning hardness, not scenario volume, drives cost. **A
scenario-count budget therefore bounds work per patient but does not bound wall time**, and must not be sold as a
runtime guarantee.

## 4. Is exhaustive enumeration feasible? **Yes.**
35,106 scenarios at ≈ 11 h single-threaded, on hardware already in use, with no patient exceeding 216 scenarios.
Architecture §11's per-patient parallelism (with deterministic output ordering) reduces this further if wanted.
**There is no computational need to exclude any patient**, so the frozen "no arbitrary cap" intent can be honoured
in full.

## 5. Recommendation
> **Recommended budget: 256 scenarios per patient.**

| Property | Value |
|---|---|
| Records exceeding it today | **0 of 1,570** |
| Scenarios evaluated | **35,106 — the complete exhaustive set** |
| `SCENARIO_EVALUATION_INCOMPLETE` patients | **0** |
| Worst-case per-patient work it permits | 256 × 1.14 s ≈ 4.9 min (≈ 73 min at the slowest observed per-scenario time) |
| Headroom above the observed maximum | 1.19× (256 / 216) |

**Why 256 rather than the observed maximum of 216.** At 216 the budget sits exactly on the data, so any legitimate
change in the input set — a DL-01a rejection widening eligibility, a resolution of D-M6-19 removing the `dialysis`
branch, a re-ingestion, or the pooled-cycle secondary cohort D2 — could push a patient over it and silently convert
a scientific result into an `INCOMPLETE`. 256 keeps a genuine ceiling against pathological blow-up while leaving a
margin that the current data does not consume.

**The choice is low-risk and does not affect any result.** At **every** value ≥ 216 the evaluated scenario set is
identical (all 35,106) and no patient is incomplete, so 216, 256 and 864 would all produce the same evaluation
today. The decision is only about how much headroom to carry.

**Alternatives, for the record:**

| Option | Effect | Assessment |
|---|---|---|
| **216** (observed maximum) | 0 incomplete today; zero headroom | defensible, but fragile to any input change |
| **256** (recommended) | 0 incomplete; 1.19× headroom | balances the §4.4 "no arbitrary cap" intent with a real guard |
| **864** (4× the maximum) | 0 incomplete; covers a patient needing two further binary branches | safest; the guard becomes close to nominal (≈ 16 min/patient) |
| **24** (90th percentile) | **157 records (10.0 %) INCOMPLETE** | **not recommended** — discards 9,132 scenarios of real patients for no computational need |
| **48** | **13 records (0.83 %) INCOMPLETE** | not recommended for the same reason |

Rejecting 24 and 48 is not a preference: with exhaustive evaluation feasible, excluding patients would contradict
frozen §4.4 and would bias RQ1 toward the most data-complete patients.

## 6. Exactly which records would become INCOMPLETE if a budget bound
| Budget | Fully evaluated | INCOMPLETE | % | Scenarios evaluated |
|---|---|---|---|---|
| 6 | 19 | 1,551 | 98.79 % | 114 |
| 12 | 651 | 919 | 58.54 % | 7,698 |
| 24 | 1,413 | **157** | 10.00 % | 25,974 |
| 48 | 1,557 | **13** | 0.83 % | 32,850 |
| 72 | 1,558 | 12 | 0.76 % | 32,922 |
| 96 | 1,559 | 11 | 0.70 % | 33,018 |
| 144 | 1,562 | 8 | 0.51 % | 33,378 |
| **216 / 256 / 864** | **1,570** | **0** | **0 %** | **35,106** |

The 13 records above 48 scenarios, named so the effect of any lower budget is auditable:

| Record | Scenarios | Branch keys required |
|---|---|---|
| `seqn-110036`, `seqn-112244`, `seqn-113301`, `seqn-113907`, `seqn-116642`, `seqn-119455`, `seqn-119809` | 216 | aki, alt3x, dialysis, egfr_band, hepatic_failure, k_band, pregnant, scenario:alt |
| `seqn-114653` | 216 | aki, alt3x, dialysis, egfr_band, hepatic_failure, k_band, stage2, scenario:alt |
| `seqn-121157` | 144 | alt3x, dialysis, hepatic_failure, k_band, pregnant, stage2, scenario:alt |
| `seqn-113893`, `seqn-111920` | 108 | aki, alt3x, dialysis, egfr_band, hepatic_failure, k_band, scenario:alt |
| `seqn-112994` | 96 | alt3x, diabetic, dialysis, hepatic_failure, pregnant, stage2, scenario:alt |
| `seqn-111177` | 72 | aki, alt3x, dialysis, egfr_band, hepatic_failure, pregnant, scenario:alt |

Every one is heavy for the same reason: missing potassium or creatinine (`k_band` 3 values × `egfr_band` 4 values)
on top of the universal ALT and hepatic branches. These are the **least** data-complete patients, which is exactly
why excluding them would bias RQ1.

## 7. No scenario is silently discarded, and no partial set is ever a success
Verified in code and pinned by tests, not asserted:
- `scenarios.budget_exceeded(n_unique, budget)` compares the **de-duplicated** count before any method call;
- `run.evaluate_patient` guards the scenario loop with `if not over:`, so an over-budget patient has **zero**
  scenarios evaluated — there is no partial set in existence to summarize;
- `status.aggregate_patient` **raises** if an INCOMPLETE patient carries any evaluated scenario, and returns
  `(SCENARIO_EVALUATION_INCOMPLETE, e1=False, e1_any=False)`;
- INCOMPLETE is in `PATIENT_STATUSES` but **not** in `SCENARIO_STATUSES`, so it can never be a scenario outcome;
- tests: `test_eval_status.py:39-40`, `test_eval_scenarios.py:142`, `test_eval_acceptance.py:74,118-125`.

## 8. Project-lead approval required
1. **Set the D-M6-16 scenario-count budget value.** Recommended **256**; alternatives 216 or 864 (§5). Any value
   ≥ 216 leaves 0 records incomplete and evaluates all 35,106 scenarios; a value below 216 excludes the named
   records in §6 and needs an explicit justification in the deviation log.
2. **Record the chosen value in the deviation log before the main run** (frozen §4.3 freezing rule; the budget must
   be fixed *before* outcomes, and D-M6.3-03 requires the value to be logged).
3. **Acknowledge the runtime caveat** (§3): the count budget bounds per-patient work, not wall time; the main run
   is expected to take ≈ 11 h single-threaded and is not time-bounded by this decision.

**Still required before the main run, independent of G7:** DL-01a (D-M6.3-18) — the main run reports N_elig, which
that decision defines. Also open: D-M6.3-19 (latent), D-M6-19 (unresolved; it alone contributes the `dialysis`
branch to 1,530 of 1,570 records, so resolving it would roughly halve the scenario space).

**G8 is not requested and not authorized by this document.**
