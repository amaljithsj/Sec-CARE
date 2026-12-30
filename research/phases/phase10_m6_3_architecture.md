# Phase 10 — M6.3 Evaluation Architecture and Preflight
**Project:** Sec-CARE · **Date:** 2026-12-08 · **Status:** **Architecture refined and verified (2026-12-08) per reviewer decisions 1–4 (§0). M6.3-1 IMPLEMENTED (2026-12-08; §14, `phase10_m6_3_1_implementation_report.md`); later steps not started.**
- No code, no data download, no data-use acceptance, no simulation.
- No change to M1–M5, CARE-LG or the frozen M6.1 plan.
- The design has **not** been validated experimentally.

**Basis:**
- frozen M6.1 rev 3.1 (`phase10_m6_plan.md`);
- M6.2 closure (`phase10_m6_2_consolidated_feasibility_review.md`): Option A, descriptive programme, D-M6-08 accepted;
- the code inspected in this pass. Every reused name below exists in the repository.

**Tags:** [C] existing code · [P] frozen protocol · [N] new component (proposed) · [G] needs an authorization or decision before implementation.

## 0. Reviewer decisions (2026-12-08) and verification results
| # | Decision | Verified implementation consequence |
|---|---|---|
| 1 | B0 uses the planner's **native** target-met semantics; no substitution | Native semantics are unambiguous [C]: `planner._bp_key` sets `met_p = sbp3.point <= target` (line 216); the plan status is `"PLANNED" if best_c.goal_met_point else "PLANNED_GOAL_NOT_MET"` (line 383), where `best_c` is the first **verified** candidate in objective order; M3 report objective 1 "SBP₃ point ≤ target"; test `test_plan_meets_target_with_minimal_burden` (`test_planner.py` lines 133–137) asserts PLANNED with `stages[2].sbp.point <= 130`. B0 maps `Plan.status` directly and never recomputes attainment. No mismatch found |
| 2 | **B5 not authorized** | B5 stays design-only. Its four open choices (§5) are documented without defaults |
| 3 | Deterministic **scenario-count** budget; value from the pilot | §6. No value is set |
| 4 | No duplicated clinical policy; small tested adapter; no M1–M5 change | `eval/policy_adapter.py` wraps the existing planner policy function (§4) and is pinned by tests. Used by B5 only when B5 is authorized |

**Architecture checks (this pass):**
1. **Referenced functions:** all names in §4 were checked against source (file and line). Planner, verifier and robustness behaviour is covered by the existing tests (`test_planner.py`, `test_verifier.py`, `test_uncertainty.py`, `test_missing_data.py`). ✔
2. **Conditional enumeration vs an independent brute force:** a throwaway preflight script (scratchpad, not project code; synthetic profiles; it calls only the pure `readiness()`) compared the §6 algorithm with a brute force over a statically chosen candidate-key set, on 10 small state spaces. All 10 match ✔:

   | Case | Leaves (DFS = brute) | Raw DFS leaves | Brute-force product |
   |---|---|---|---|
   | all known (S0) | 1 | 1 | 9 |
   | hepatic + ALT ULN unknown | 6 | 6 | 81 |
   | dialysis × eGFR unknown | 5 | 5 | 1,215 |
   | dialysis unknown, eGFR 20 (CLICK band) | 5 | **8** | 243 |
   | hepatic × statfib (tier 2 + fenofibrate) | 9 | 9 | 81 |
   | stage2 (naive SBP 135 / DBP 85, risk UNKNOWN) | 2 | 2 | 27 |
   | pregnancy + potassium unknown | 6 | 6 | 108 |
   | fibrate type unknown + hepatic | 5 | 5 | 81 |
   | diabetes + metformin unknown | 2 | 2 | 81 |
   | NHANES-like (hepatic, ALT ULN, dialysis, pregnancy, stage2) | 48 | 48 | 19,683 |

3. **No omission or double counting:** set equality with the brute force shows nothing is omitted. The CLICK-band case (8 raw → 5 unique) shows that de-duplication is **required** and sufficient against double counting. Separately, a **scenario-key finding**: superfluous `scenarios` are **not** legality-checked by M1 (`validate()` lines 300–302 check only key and value), unlike branches (lines 460–462). The enumeration therefore assigns a scenario only when `readiness()` lists it, and the reference test requires scenario minimality. ✔
4. **INCOMPLETE cannot succeed:** the aggregation rule (§7) returns non-success for E1 and E1-any whenever the budget is exceeded, and when no leaf was evaluated; checked in the preflight script. ✔
5. **B0 passes through the independent M4 verifier** [C]: `plan()` submits every ranked candidate to `verify()` (`planner.py` line 342) and returns PLANNED / PLANNED_GOAL_NOT_MET only for a VERIFIED candidate. The B0 adapter additionally re-runs `verify(profile, baseline, trajectory_from_plan(plan))` and requires status VERIFIED before assigning a PLANNED_VERIFIED_* status. A disagreement is a harness error, never a success. ✔
6. **M5 classifications preserved:** recorded verbatim from `RobustnessReport` (§7); never recomputed or merged. ✔
7. **Synthetic testing ≠ clinical validation:** see §9 (validation scope). ✔

The preflight script is evidence for this design review only. It is not part of the repository; M6.3-1 re-implements the check as a project test.

---

## 1. Architecture overview
A new package `sec_care/eval/` [N; P: "a separate `sec_care/eval/` package (later)", §9.5].
- It **calls** M1–M5 through their existing public functions, and never edits them.
- It has five layers:

```
raw NHANES XPT ──► ingest ──► cohort ──► mapping ──► scenarios ──► methods (B0, B5, …) ──► status ──► estimands ──► reports
   (gated)        SHA-256    §4.3 flow   §4.4 + D-M6-08/19/20   readiness()   plan()/verify()/analyse()   §6   E1/E1-any §9   CSV/MD + manifest
```

- **Synthetic-first:** every layer after `ingest` takes plain Python records. The whole pipeline can therefore be built and tested on synthetic patients before any data is downloaded or `pandas` is approved (D-M6-10).

## 2. End-to-end execution flow
1. **ingest** [N][G: D-M6-10, NCHS terms, download]:
   - read the 13 required XPT files (feasibility report §1; download not yet authorized);
   - record a SHA-256 per raw file;
   - merge on `SEQN`;
   - emit one dict per participant (raw values; NHANES special codes kept as-is).
2. **cohort** [N]: apply §4.3 eligibility (RIDSTATR = 2; age 40–79; SBP ≥ 130 or BP-lowering drug; valid SBP / DBP; TC and HDL present), producing the cohort-flow table (counts per step).
3. **mapping** [N]: raw dict → `MappedPatient(profile: PatientProfile, baseline: Baseline, record: MappingRecord)`, or a terminal status `NON_REPRESENTABLE` / `INSUFFICIENT_INFORMATION`.
   - The **MappingRecord** stores, per input, the §4.4 category (KNOWN_VALUE / KNOWN_ABSENCE / NOT_APPLICABLE / UNKNOWN), the source variable(s) and any label (`NA_BY_DEFINITION`, `ASSUMED_STANDARD_DOSE`, `ASSUMED_STATIN_TIER_1`, `DIALYSIS_STATUS_AT_INTERVIEW`).
4. **scenarios** [N]: enumerate all admissible branch / scenario assignments for the patient (§6), classify S0 / S1, and apply the budget rule (INCOMPLETE).
5. **methods** [N]: for each method and each scenario, produce a `ScenarioResult` using M1–M5 (§5).
6. **status** [N]: map each scenario result to an M6.1 §6 status, then aggregate per patient (invariant / SCENARIO_DEPENDENT / SCENARIO_EVALUATION_INCOMPLETE).
7. **estimands** [N]: E1, E1-any and the status distribution over N_elig (Wilson 95 % CI); descriptive paired differences once comparators exist (§9.3).
8. **reports** [N]: patient JSONL, aggregate CSV / Markdown tables, run manifest.

## 3. Proposed module / file structure [N]
```
sec_care/eval/
  __init__.py
  config.py        # EvalConfig (frozen dataclass) + snapshot/hash
  records.py       # MappingRecord, ScenarioResult, PatientResult (+ JSON (de)serialisation)
  ingest.py        # XPT loading, SEQN merge, raw SHA-256        [G: D-M6-10 pandas, terms, download]
  cohort.py        # §4.3 eligibility + cohort-flow table
  mapping.py       # raw dict -> PatientProfile/Baseline/MappingRecord (§4.4, D-M6-08/19/20)
  scenarios.py     # admissible-assignment enumeration, S0/S1, budget rule
  status.py        # §6 status mapping + patient-level aggregation
  methods/
    __init__.py    # Method protocol: evaluate(profile, baseline, cfg) -> ScenarioResult
    b0.py          # Sec-CARE: plan() (+ analyse() for verified plans)
    b5.py          # guideline-protocol heuristic                 [G: NOT AUTHORIZED; spec open]
  policy_adapter.py # thin tested wrapper of planner._domain_policies (Decision 4)
  estimands.py     # E1, E1-any, status proportions, Wilson; paired descriptive (Tango) later
  report.py        # tables, cohort flow, manifest
  run.py           # CLI orchestration (python -m sec_care.eval.run --config …)
tests_seccare/
  test_eval_scenarios.py, test_eval_status.py, test_eval_b0.py, test_eval_estimands.py,
  test_eval_records.py, test_eval_mapping.py, test_eval_b5.py, test_eval_determinism.py
  fixtures/eval_synthetic_patients.json
```
B2 / B3 / B6 (and B4 = B0 without M5) follow the same `Method` protocol later. They are not part of the first milestones.

## 4. Existing APIs to reuse [C]
| Need | Existing API (file) | Notes |
|---|---|---|
| Patient input | `PatientProfile` dataclass; `UNKNOWN`; `BRANCH_VALUES`; `SCENARIO_VALUES` (`sec_care/knowledge/guidelines.py`) | tri-state; `branches` / `scenarios` dicts; `validate()` requires a concrete `baseline_bp_state` / `baseline_statin_tier` (lines 274–277) |
| Readiness / branch needs | `PatientProfile.readiness() -> Readiness(status, missing, warnings, statuses)` (lines 468–472) | pure; `missing` items are `branch:<key>` / `scenario:<name>`; raises `ValueError` for a branch given without a need (lines 460–462) |
| Baseline biomarkers | `Baseline(sbp0, dbp0, tc0, hdl0)` (`sec_care/scm/model.py` line 38) | `validate()` raises `InsufficientInformation` if any value is missing |
| Planning (B0) | `plan(profile, baseline, PlannerConfig) -> Plan` (`sec_care/planner/planner.py` line 245); `PlannerConfig(target_sbp, lipid_mode="maintain", …)` | statuses PLANNED / PLANNED_GOAL_NOT_MET / NO_ADMISSIBLE_TRAJECTORY / MODEL_SPECIFICATION_CONFLICT / VERIFICATION_FAILED / INSUFFICIENT_INFORMATION; `Plan.verified`, `Plan.verification`, `Plan.stages`, `Plan.alternatives` |
| Verification (any method) | `verify(profile, baseline, Trajectory, VerifierConfig) -> VerificationReport` (`sec_care/verification/verifier.py` line 329); `Trajectory(…, producer=…)` (`trajectory.py` line 29) | accepts external trajectories, so B5 is checked by the same M4 |
| Robustness (RQ4) | `analyse(profile, baseline, traj, UncertaintyConfig) -> RobustnessReport`; `trajectory_from_plan(plan)` (`sec_care/uncertainty/robustness.py` lines 190, 435) | run only for verified plans |
| Predictions (B5) | `simulate(baseline, bp_path, statin_path, …)` (`sec_care/scm/model.py` line 102) | stage values for B5's "until predicted target is met" |
| M1 admissibility (B5) | `m1_bridge.derived_facts`, `mode_facts`, `admissible_bp_plans`, `force`, `models` (`sec_care/planner/m1_bridge.py`) | contraindication facts (`forbidden_class`, `agent_blocked`) via `derived_facts` |
| BP state graph | `BP_STATES`, `BP_ADJACENCY`, `STATIN_TIERS` (`sec_care/knowledge/ontology.py`); `classes`, `bp_burden`, transition types (`sec_care/planner/action_space.py`) | B5 successor generation and cost metrics |
| Shared lipid / glycemic / lifestyle policy | `planner._domain_policies(profile, facts, config, notes)` (line 393; **private**), with `facts = profile.to_facts() + m1_bridge.mode_facts(…)` as built in `plan()` (lines 264–265) | **Decision 4:** wrapped by a small adapter `eval/policy_adapter.py` (no logic of its own). Tests pin that its output equals the statin / glycemic / lifestyle paths of `plan()` on fixtures, so any future change in the planner is detected. No re-implementation of the policy |

## 5. Comparator architecture
**Common contract** [N]: `Method.evaluate(profile_with_branches, baseline, eval_cfg) -> ScenarioResult`. Every method receives the **identical** scenario-specific `PatientProfile` (same branches and scenarios) and `Baseline` [P §5.2 "identical" inputs].

**B0: Sec-CARE** [C + N adapter]:
1. `plan(profile, baseline, PlannerConfig(target_sbp=cfg.target_sbp, lipid_mode="maintain"))`. The target is 130 primary and 140 sensitivity (D-M6-09) [P]. Target attainment is the planner's native status (Decision 1).
2. **Independent M4 check:** `verify(profile, baseline, trajectory_from_plan(plan), VerifierConfig(remediate_baseline=…, glyc_extended=…, lipid_source=…))` must return VERIFIED, and must agree with `plan.verified`.
3. If verified: `analyse(profile, baseline, trajectory_from_plan(plan), UncertaintyConfig(target_sbp=…))` for RQ4. The report is stored verbatim (§7).
4. Record the status, paths, stage predictions, cost metrics (burden, changes, double doses), M4 violations or review flags, M5 classes and runtime.

**B5: guideline-protocol heuristic** [N][G: **NOT AUTHORIZED** (Decision 2); design only]:
- **Frozen definition:** "stepped-care graph; M1 contraindications; protocol escalation; add one class per stage until the predicted target is met or no admissible successor; then maintain" [P §5.2].
- **Proposed realisation** (no M1–M5 change):
  - successors from `BP_ADJACENCY[current]` that add exactly one class at standard dose;
  - candidate states filtered by M1 contraindication facts from `derived_facts` (`state_forbidden` / `forbidden_class` / `agent_blocked`);
  - stage predictions from `simulate`;
  - stop when predicted SBP_k ≤ target, then maintain;
  - statin / glycemic / lifestyle from the shared B0 policy;
  - the full trajectory is passed to `verify()` (B5 is **not** generated under M1's escalation requirements, so M4 violations such as R-ESCAL-COMBO are expected and reported for RQ2b).
- **Open design choices; no defaults are set** (Decision 2). They must be prespecified and logged before outcomes:
  1. **class addition order** when several one-class additions are admissible (including the first class from "0");
  2. **week-zero replacement** of a contraindicated baseline regimen;
  3. **point vs conservative** predicted-target attainment;
  4. **dose escalation** (e.g. A → A2) excluded or allowed.
- A B5 that copies B0's objective for choice 1 would make the comparators non-distinct. These are protocol-specification decisions for the reviewer.

## 6. Scenario evaluation architecture [N]
- **Need discovery:** `readiness().missing` lists the branch / scenario keys needed *given the current assignment*. Needs are **conditional**:
  - `dialysis = yes` removes the need for `egfr_band` (`guidelines.py` lines 350–364);
  - the hepatic branch changes whether `scenario:statfib` is needed (lines 406–409);
  - `alt3x = yes` adds `scenario:alt` (lines 403–404).
  - `readiness()` raises `ValueError` if a supplied branch is no longer needed (lines 460–462).
- **Enumeration algorithm:**
  1. Depth-first search: at each node, call `readiness()`. If READY, the node is a leaf. Otherwise take the first missing key in sorted order and branch over its allowed values (`BRANCH_VALUES` / `SCENARIO_VALUES`). A scenario is assigned **only** when `readiness()` lists it, because M1 does not reject superfluous scenarios (§0 check 3).
  2. If a child raises the "given without a corresponding outcome-relevant UNKNOWN" error, drop the key(s) named in the error and re-check.
  3. Deduplicate leaves as frozensets of (key, value).
  4. Result: the set of **admissible complete assignments**, i.e. M6.1's "all admissible combinations of their required branch values" [P §4.4].
- **Verification of the enumeration** (test, §9): on synthetic profiles, compare the result with brute force over the Cartesian product of statically chosen candidate keys (including "absent"). An assignment is kept iff `readiness()` is READY without error **and** every scenario key in it is necessary (removing it breaks readiness). The two sets must be equal, and the raw-leaf / unique-leaf counts are reported. Preflight: 10 / 10 cases match (§0).
- **S0 / S1:** S0 iff the only leaf is the empty assignment. Under NHANES every patient is S1 (hepatic failure), so S0 is kept for synthetic tests and completeness.
- **Budget (D-M6-16):**
  - compute the leaf count before any evaluation (enumeration only calls `readiness()`);
  - if count > budget → SCENARIO_EVALUATION_INCOMPLETE, with no method run and no partial summary [P §4.4];
  - **Budget type decided** (Decision 3): deterministic **scenario count** (unique admissible leaves per patient, before any method runs). The numerical value comes from the pilot (D-M6-16); none is set now. Until fixed, the harness requires the budget as an explicit config value and refuses to run the main analysis without it.
- **Expected multiplicity** (for planning, from M1 branch definitions): ≥ 6 per patient (hepatic 2 × ALT 3), × 2 per pregnancy / dialysis / stage2 branch where needed, × 3 for `k_band`, × 4 for `egfr_band`, etc. Runtime per scenario is a pilot measurement [G].

## 7. Input / output contracts and result schema [N]
**Mapping output** (`mapping.py`):
- `PatientProfile` with every safety-relevant field set to a value / `False` / `UNKNOWN` (never `None` for always-required inputs);
- `risk10_percent = UNKNOWN` (D-M6-20);
- `target_sbp = cfg.target_sbp`;
- `sbp0` / `dbp0` equal to `Baseline` (the planner checks this for naive patients, `planner.py` lines 249–252);
- baseline BP state / statin tier as **labelled assumptions** (D-M6-08);
- dialysis per D-M6-19's assumption-free mapping (skips → UNKNOWN);
- pregnancy per the §4.4 table.

**Records** (`records.py`, JSON-serialisable dataclasses):
- `MappingRecord`: seqn; per input {category, source_vars, raw_values, label}; non-representability reason; D-M6-08 labels.
- `ScenarioResult`:
  - method; assignment (branches, scenarios); planner / verifier status; `m6_status`; verified;
  - bp_path, statin_path, glycemic_path, remediation;
  - SBP / DBP / TC / HDL per stage (point, low, high); attainment stage; burden_k3; cumulative burden; changes; double doses at k3;
  - violated rule IDs; review flags; assumed branches; M5 classes per c (B0 only); runtime_s.
- `PatientResult`: seqn; cohort flags; mapping record; S0 / S1; n_scenarios; budget status; per method {scenario results, patient_status, e1_success, e1_any_success}; treated / untreated stratum (D-M6-08 breakdown).

**Status mapping** (`status.py`) [P §6, C]:
- PLANNED + verified → PLANNED_VERIFIED_TARGET_MET;
- PLANNED_GOAL_NOT_MET + verified → PLANNED_VERIFIED_TARGET_NOT_MET;
- NO_ADMISSIBLE_TRAJECTORY, MODEL_SPECIFICATION_CONFLICT, VERIFICATION_FAILED, INSUFFICIENT_INFORMATION → same name;
- mapping-layer NON_REPRESENTABLE;
- B5: from `verify()` status plus target attainment.
- **Target met** = the planner's native status (Decision 1; verified §0): PLANNED ⇔ the selected verified plan's SBP₃ point prediction ≤ target. The harness does not recompute attainment.
- A PLANNED_VERIFIED_* status additionally requires the independent `verify()` re-check to be VERIFIED (§5).

**Patient-level aggregation:** identical status across leaves → that status; otherwise SCENARIO_DEPENDENT; budget exceeded → SCENARIO_EVALUATION_INCOMPLETE [P §4.4, §6].
- **E1 success requires:** not INCOMPLETE, ≥ 1 evaluated leaf, and every leaf PLANNED_VERIFIED_TARGET_MET.
- **E1-any success requires:** not INCOMPLETE and ≥ 1 leaf met.
- An INCOMPLETE patient has no evaluated leaves by construction (the budget check precedes evaluation).

**M5 record** (B0, verified plans only): stored verbatim from `RobustnessReport`:
- `m4_status`, `nominal_class`;
- per c: `PopulationResult.bp_class`, `bp_goal_class`, `violated`, `not_established`;
- `IndividualResult` tipping values and flags;
- `LipidResult.tc_goal_class` and evidence grades;
- `bp_class()` aggregate;
- evidence grades; assumptions; flags.
- No re-classification, merging or BP + lipid combination [C: no combined status exists in M5].

**Estimands** (`estimands.py`) [P §3, §9]:
- E1 = #{patients whose every leaf is PLANNED_VERIFIED_TARGET_MET} / N_elig;
- E1-any = #{≥ 1 leaf met} / N_elig;
- INCOMPLETE and every other status count as non-success;
- Wilson 95 % CI;
- status distribution partitions N_elig.
- Not computed: confirmatory B0-vs-B5 on C (Option A; C = ∅); weighted S0 estimates (S0 = ∅).

**Outputs:** `results/patients.jsonl`; `results/tables/*.csv` and `*.md` (cohort flow, status distribution, E1 / E1-any with CI, RQ7 subgroups, treated / untreated breakdown, scenario-count distribution); `manifest.json`; `run.log`.

## 8. Reproducibility strategy [P §9.5; N]
- **Determinism:** B0 and B5 are deterministic; no seed is needed. Seeds are fixed in config for any bootstrap (B = 2000) or optional Monte Carlo. A determinism check re-runs 100 patients and requires byte-identical JSONL, excluding timing fields [P].
- **Configuration snapshot:** `EvalConfig` serialised to JSON with its SHA-256. It covers target, budget, method list, planner / verifier / uncertainty configs, file list and seeds.
- **Code provenance:** no root Git exists (and none may be initialised), so the manifest records SHA-256 of every file in `sec_care/` (including `.lp` rules and parameter CSVs), the lockfile `requirements-seccare.lock.txt`, and the Python / clingo / pandas versions.
- **Data provenance:** SHA-256 per raw XPT, download URL and date, codebook versions. Raw files are kept outside the repository [P F7].
- **Output manifest:** SHA-256 per output file; cohort-flow table; deviation-log reference.
- **Deviation log** (new file `research/phases/phase10_m6_deviation_log.md`) [G]: the three entries required before any outcome is computed (consolidated review §8): confirmatory infeasibility, treated / untreated breakdown, escalation-rule limitation. Plus the budget value / type and the B5 specification.

## 9. Testing strategy (minimum per stage) [N]
| Stage | Minimum tests |
|---|---|
| Regression | existing suite (1,330 tests) passes unchanged; M1–M5 file hashes unchanged |
| records / config | round-trip JSON; config hash stability |
| scenarios | enumeration = brute force on ≥ 10 synthetic profiles covering conditional needs (dialysis × egfr_band; hepatic × statfib; alt3x → scenario:alt; stage2; pregnancy); leaves READY; no duplicates; budget → INCOMPLETE with no method calls |
| status | every planner / verifier status maps correctly; invariant / dependent / incomplete aggregation; INCOMPLETE ≠ success |
| B0 adapter | equals a direct `plan()` call on fixtures; M5 called only when verified; target and lipid mode passed through |
| estimands | Wilson CI against known values; E1 ≤ E1-any; statuses partition N_elig |
| mapping | each §4.4 category; pregnancy table; D-M6-08 labels (observed dose UNKNOWN kept); D-M6-19 (KIQ022 = 2 → UNKNOWN, never absence); D-M6-20 (risk10 = UNKNOWN token, not `None`); NHANES special codes → UNKNOWN; NON_REPRESENTABLE regimens; RXDDRUG strength-unit check |
| B5 | one class per stage; stops at target then maintains; respects contraindication facts; same statin / glycemic / lifestyle as B0 per scenario (pins the private-API use); every trajectory passes through `verify()` |
| determinism | repeat run byte-identical |
| data safety | tests use only synthetic fixtures; no network access |
| M4 pass-through | B0 adapter rejects (harness error) any plan whose `verify()` re-check is not VERIFIED; PLANNED_VERIFIED_* never assigned without it |
| M5 preservation | recorded M5 fields equal a direct `analyse()` call on fixtures |
| E1 safety | INCOMPLETE, zero-leaf and mixed-leaf patients are never E1 successes; E1 ≤ E1-any |

**Validation scope:** these tests establish **software conformance to the frozen protocol** on synthetic patients: correct enumeration, status mapping, aggregation, provenance and determinism. They are **not** clinical validation and do not establish the accuracy of any prediction, the validity of any rule, or any clinical benefit. Synthetic fixtures are labelled as such in file names and records (`synthetic: true`), and no synthetic result is reported as an evaluation outcome.

## 10. Implementation sequence and authorization gates
| Step | Content | Gate before starting |
|---|---|---|
| **M6.3-1** (first coding milestone) | `config.py`, `records.py`, `scenarios.py`, `status.py`, `methods/__init__.py`, `methods/b0.py`, `estimands.py`, minimal `run.py`; synthetic fixtures; tests listed in §13. **No** mapping, ingestion, B5 or real data | **G1: authorize M6.3-1** |
| M6.3-2 | `mapping.py` + `cohort.py` against synthetic raw dicts built from codebook value sets | G1 (same authorization) or separate |
| M6.3-3 | `methods/b5.py` + use of `policy_adapter.py` | **G2: B5 authorization + its four design choices (§5), logged** (B5 currently NOT authorized) |
| M6.3-4 | `ingest.py` | **G3: D-M6-10 (pandas, pinned)**; **G4: user accepts NCHS data-use terms**; **G5: download authorization** |
| M6.3-5 | 100-patient pilot (feasibility only, §4.5): runtime, mapping defects, empirical hepatic / ALT invariance check | **G6: pilot authorization** |
| M6.3-6 | fix the scenario-count budget value (D-M6-16) and record the deviation-log entries | **G7: budget value approved (type already decided: scenario count); deviation log recorded before outcomes** |
| M6.3-7 | main descriptive run + reports; later B2 / B3 / B6 / B4 if authorized | **G8: main-run authorization** |

## 11. Estimated complexity and technical risks
| Item | Complexity | Risk / mitigation |
|---|---|---|
| Scenario enumeration | medium | conditional needs and the legality error → canonical DFS + brute-force equivalence test |
| B0 adapter, status, estimands | low–medium | mostly composition of existing APIs |
| Mapping | medium–high | many inputs and special codes; mitigated by the mapping CSV and per-category tests; open mappings (fenofibric acid, ARNI, glycemic baseline, diabetes "borderline") must be decided [G] |
| B5 | medium | under-specified in M6.1 (§5) [G]; private `_domain_policies` coupling (test-pinned) |
| Runtime | unknown | per-scenario planning runs clingo several times, and M5 adds more. With ≥ 6 leaves per patient over a cohort of unknown size, cost is unknown until the pilot. Mitigation: count budget, M5 only for verified plans, per-patient parallelism (deterministic ordering of outputs) |
| Statistics | low | Wilson now; Tango / bootstrap only for descriptive paired differences once comparators exist; validate against published examples (citation-verified) |
| Provenance without Git | low | file-hash manifest |
| Interpretation | — | all outputs model-based; no confirmatory test (Option A); escalation-rule and dose-assumption limitations carried into every report |

## 12. Unresolved dependencies and blockers
- **Blocking implementation steps:** G2 (B5 authorization and its four design choices), G3 (D-M6-10), G4 (NCHS terms, user), G5 (download), G6–G8 (pilot, budget value, main run). Resolved in this pass: B0 target semantics (native), budget type (scenario count), shared-policy approach (adapter).
- **Mapping decisions:** fenofibric acid; ARNI (sacubitril; valsartan); glycemic baseline representation; diabetes "borderline"; creatinine IDMS traceability (eGFR).
- **Carried unresolved decisions** (not blocking descriptive evaluation): D-M6-19; D-M1-ESCAL-PROVISIONAL; D-M6-12 / D-M6-14 (CARE-LG patient-level use).
- **Confirmatory comparison:** not executable (D-M6-18, Option A); not implemented.

## 13. M6.3-1 implementation plan (exact scope; pending G1)
**Goal:** a tested, deterministic evaluation core on **synthetic** patients: enumeration, B0, status, E1. No real data and no clinical claims.

| # | File | Content | Tests (`tests_seccare/`) |
|---|---|---|---|
| 1 | `sec_care/eval/config.py` | frozen `EvalConfig` (target_sbp; `scenario_budget: Optional[int]`, required for a main run; method list = ("B0",); planner / verifier / uncertainty settings; seeds); `snapshot()` → canonical JSON + SHA-256 | `test_eval_config.py`: hash stability; refusal of a main-run mode without a budget |
| 2 | `sec_care/eval/records.py` | `MappingRecord` (minimal for now), `ScenarioResult`, `PatientResult`, `M5Record`; JSON round-trip; `synthetic` flag | `test_eval_records.py`: round-trip; required fields |
| 3 | `sec_care/eval/scenarios.py` | `enumerate_assignments(profile) -> tuple[Assignment, ...]` (§6 DFS, scenario-only-when-listed, drop-unneeded, dedupe, sorted output); `classify_set()` S0 / S1; `apply_budget(n, budget)` | `test_eval_scenarios.py`: brute-force equality on ≥ 10 synthetic profiles (the §0 cases plus k_band and egfr_band × CLICK); raw vs unique counts; every leaf READY; no duplicates; scenario minimality; budget → INCOMPLETE with zero method calls (spy) |
| 4 | `sec_care/eval/status.py` | planner / verifier → §6 status map; `aggregate_patient(scenario_results, incomplete)` | `test_eval_status.py`: every status maps; invariant / dependent / incomplete; E1 safety cases |
| 5 | `sec_care/eval/methods/__init__.py`, `methods/b0.py` | `Method` protocol; `B0.evaluate(profile, baseline, cfg)`: `plan()` → independent `verify()` re-check → `analyse()` if verified → `ScenarioResult` with verbatim `M5Record` | `test_eval_b0.py`: status equals direct `plan()`; harness error on verify disagreement; M5 fields equal direct `analyse()`; M5 skipped when not verified; target / lipid mode passed through |
| 6 | `sec_care/eval/estimands.py` | E1, E1-any, status distribution over N_elig; Wilson 95 % CI | `test_eval_estimands.py`: Wilson against reference values (citation-verified); partition of N_elig; E1 ≤ E1-any |
| 7 | `sec_care/eval/run.py` | `python -m sec_care.eval.run --config <json> --patients <synthetic json> --out <dir>`: patients.jsonl, status / E1 tables, manifest (config hash, `sec_care/` file hashes, lockfile hash, versions, output hashes) | `test_eval_determinism.py`: two runs byte-identical (timing excluded); manifest complete |
| 8 | `tests_seccare/fixtures/eval_synthetic_patients.json` | 10–20 synthetic profiles (labelled synthetic) covering S0, conditional branches, naive / treated, INCOMPLETE | — |

**Acceptance criteria for M6.3-1:**
- all new tests pass;
- the existing 1,330 tests pass unchanged;
- M1–M5, M6.1 and CARE-LG hashes unchanged;
- no network access and no data files;
- no B5 or mapping code;
- the report states that results are synthetic software tests, not clinical validation.

**Dependencies:** none beyond the current lockfile (clingo, pytest). Wilson needs only the standard library. No pandas.

## 14. Implementation status (2026-12-08)
- **M6.3-1 implemented** as specified in §13: `sec_care/eval/` (config, records, scenarios, status, methods/B0, estimands, run), 13 synthetic fixtures, 7 test modules.
- **Tests:** 76 new tests pass; full suite 1,406 passed (1,330 existing + 76). Two-run determinism is byte-identical. Enumeration equals brute force on 12 cases.
- **Acceptance review (2026-12-08):** +14 tests (end-to-end SCENARIO_DEPENDENT; INCOMPLETE / EVALUATION_ERROR / NO_ADMISSIBLE / ordinary failure; record-id integrity); full suite **1,420 passed**; 14-patient determinism byte-identical. The M3 limitation is recorded as L-M6.3-01 (`phase10_m6_3_decision_register.md`).
- **Integration finding:** the M3 planner / `m1_bridge` require the ASP patient constant `p` (hard-coded in derived-atom matching). The harness always passes `pid="p"` and keeps record ids separately; B0 refuses other pids. M1–M5 are unchanged.
- **Deviation from §13:** none in scope. `run.py` writes run-specific metadata to `run_info.json`, excluded from determinism (§8 requirement made explicit).
- **Not started:** M6.3-2 onward (mapping, B5, ingestion, pilot, main run); each awaits its gate (§10).
- **Closure verification (2026-12-29):** reports, register, tests (1,420 collected) and code agree; `phase10_m6_3_1_closure_report.md`. Formal closure awaits the project lead. Note: §7 lists `runtime_s` in `ScenarioResult`; the implementation keeps all timing in `run_info.json` instead (deterministic outputs carry none).
- **M6.3-2 specification (2026-12-29):** `phase10_m6_3_2_specification.md`; open decisions D-M6.3-05…15 in the M6.3 register. Implementation not started.
- **M6.3-1 CLOSED (2026-12-29, project lead). M6.3-2 implemented (2026-12-29):** `mapping.py`, `cohort.py`, raw mode in `run.py`; `phase10_m6_3_2_implementation_report.md`. `MappingRecord` lives in `mapping.py` (not `records.py`, as §3 proposed).
- **Decision resolution (2026-12-29):** D-M6.3-09…17 resolved or dispositioned (register §R). The deviation log `phase10_m6_deviation_log.md` was created (DL-01…03 PROPOSED). Ingestion constraint for M6.3-4: RXQ_DRUG does not give per-ingredient categories, so ingredient classes must be assigned by ingredient name.
- **M6.3-4 implemented (2026-12-29):** `ingest.py` (XPT -> participant records) feeding the existing `cohort.py` / `mapping.py`; report `phase10_m6_3_4_ingestion_report.md`. Ingestion and validation only; G6–G8 not crossed. New decision D-M6.3-18 (Multum category membership does not establish an antihypertensive indication); DL-01a proposed.
