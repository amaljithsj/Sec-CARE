# Phase 10 — Milestone 6.1 Plan: Experimental Protocol (canonical, revision 3.1)
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Status:** **M6.1 revision 3.1 ACCEPTED and FROZEN (user, 2026-12-06).** The cohort, endpoints, statistical plan and research decisions below are frozen; changes require a logged protocol amendment. M6.2 is limited to pre-download feasibility (see `phase10_m6_2_feasibility_report.md`).

**Limitations recorded at acceptance:**
1. **PROGRESS age overlap does not establish transferability.** The age overlap with PROGRESS (Keenan 2009: mean age 63, SD 9) is a rationale for the age range only. It does **not** establish that PROGRESS-derived uncertainty estimates (σ_w, τ²) transfer to NHANES participants (`TRANSFER_PROGRESS_POPULATION` remains in force; M5 ER-gaps unchanged).
2. **SCENARIO_EVALUATION_INCOMPLETE patients** count as non-success in primary E1 (and E1-any), but are **reported separately** from evaluated planning failures (NO_ADMISSIBLE_TRAJECTORY, MODEL_SPECIFICATION_CONFLICT, VERIFICATION_FAILED, PLANNED_VERIFIED_TARGET_NOT_MET).
3. **The patient-level CARE-LG comparison remains blocked** until D-M6-12 and D-M6-14 are resolved.
- No benchmark code, data download or experiment has been run.
- M1–M5 (accepted), the M5 plan and CARE-LG are unchanged.
- This is the single canonical version: revisions 1–2 are superseded and their substantive decisions are carried into this text (§13).

> Research software, not for clinical use.
> - Sec-CARE outcomes in M6 are **model-based predictions** (population-average, trial-anchored effects under declared assumptions).
> - No M6 result is evidence of clinical effectiveness or of a causal treatment benefit.
> - Synthetic results are not clinical validation.
> - Predictive, associational and causal evidence are kept apart (§2, §8).

---

## 1. Background, capability inventory and source-verified discrepancies

### 1.1 Inputs inspected (read-only)
- **Project documents:** `research/HANDOFF.md`, `research-state.md`, the M1–M5 reports, the M5 plan rev 3.1, the M5 acceptance review, `experiments/experimental_protocol.md`, `phases/phase8_feasibility_review.md`, `phases/phase9_1_blueprint_correction.md`, `phases/phase1_7_care_lg_audit_and_proposal.md`, `architecture/sec_care_architecture.md`.
- **Code:** the `sec_care/` packages.
- **CARE-LG:** `README.md`, `requirements.txt`, the adapter list, the PCE import in `experiment_final/adapters/nhanes_pooled.py`, the header and row count of `data/nhanes_real_full.csv`, and `experiment_final/results/tables/*.csv`.
- **NHANES 2017–March 2020 P_DEMO documentation page** (codebook; no data file downloaded).

### 1.2 Capability inventory (M1–M5)
- **Implemented:**
  - M1 rules: contraindications, 16-state stepped-care graph, statin tiers, glycemic menu, lifestyle persistence, tri-state missing data;
  - M2 SCM for SBP / DBP / TC / HDL (no HbA1c, BMI or lifestyle effects);
  - M3 planner: SBP-target objective; lipid maintain / TC-% target; week-0 remediation; MODEL_SPECIFICATION_CONFLICT;
  - M4 independent verifier (also for external trajectories);
  - M5 set-based robustness: certified corner search, ROBUSTNESS_NOT_ESTABLISHED, individual sensitivity layer, optional Monte Carlo.
- **Not implemented:** PCE risk, risk-threshold recourse, formal UNSAT certificates, a three-tier pipeline package, NHANES ingestion, LOF plausibility, survival analysis.

### 1.3 CARE-LG sex difference (verified against the source table)
**Source:** `CARE-LG/experiment_final/results/tables/fairness_tier_split.csv`.

| Row | Sex | n (as listed) | Tier 1 % | Tier 2 % | Tier 3 % |
|---|---|---|---|---|---|
| `nhanes_pooled` | Female | 5,415 | 89.51 | 10.49 | 0.00 |
| `nhanes_pooled` | Male | 9,587 | 48.23 | 46.07 | 5.70 |
| `nhanes` (2017–2020) | Female | 729 | 75.58 | 24.42 | 0.00 |
| `nhanes` (2017–2020) | Male | 1,422 | 21.52 | 54.15 | 24.33 |

- The pooled Tier-1 difference is **41.28 percentage points in favour of women**. The cause is not established.
- HANDOFF §2 item 3 was corrected on 2026-12-06, with the original wording retained.
- The misreading remains in `architecture/sec_care_architecture.md`, `experiments/experimental_protocol.md` (H1) and `phases/phase1_7_care_lg_audit_and_proposal.md`. Correction notices for them are decision D-M6-11.
- **The n values are not treated as patient counts** until verified from CARE-LG's code (D-M6-12, unresolved). The percentages above are reported as listed in the table, as contextual information only.

### 1.4 Other discrepancies with the earlier protocol (`experimental_protocol.md`)
| Item | Status in M6 |
|---|---|
| H1 (female-gap target) | **withdrawn** (§1.3) |
| H2 (LOF manifold plausibility) | not applicable as a hypothesis |
| H3 (UNSAT certificate) | not implemented |
| H4 (σ_ITR / ρ probability bound) | replaced by RQ4; parameters retired in M5 |
| Open pre-M6 items (§7: comparator set, follow-up duration, EXP-1…5) | addressed by §5 (comparators); follow-up is moot while mortality analyses are deferred (D-M6-04) |

**Local data:**
- CARE-LG's `data/nhanes_real_full.csv` (4,539 rows) lacks HDL, creatinine / eGFR, potassium, ALT, pregnancy, dialysis, medication classes and fibrate.
- No raw NHANES or mortality-linkage files exist locally.

## 2. Evidence families and claims policy
| Family | Content | Data | Permitted claims | Prohibited claims |
|---|---|---|---|---|
| **P: primary native** | RQ1, RQ3–RQ5, RQ7 and the descriptive part of RQ2 | NHANES covariate profiles (D1) | "under the Sec-CARE model and stated assumptions, the predicted …"; "the verifier finds …" | clinical effectiveness; observed outcomes; causal benefit |
| **S: synthetic and conformance mechanism tests** | RQ2a (conformance on real inputs), RQ8 (known-truth mechanism tests) | D1 inputs (conformance) / D4 generated | "the implementation satisfies property X" | anything about real-world performance or prevalence |
| **O: optional PCE** (D-M6-01) | PCE evaluated at model-predicted profiles | D1 | associational / prognostic statements | risk reduction caused by a plan |
| **E: external validation** (not in M6.2) | independent trial aggregates (D5); individual trial data (D6) | literature / restricted | only after verified evidence and approvals | any claim before that |

- Families are reported separately and never pooled into one headline figure.
- An automated phrase check enforces the prohibited claims in the M6 report.

## 3. Research questions and estimands
| ID | Question | Family | Estimand (unit: patient) | Inference |
|---|---|---|---|---|
| RQ1 | Applicability and outcome distribution of Sec-CARE on the eligible cohort | P | **overall-cohort** proportions of each status (§6), incl. NON_REPRESENTABLE and scenario categories | descriptive (95 % CI) |
| RQ2a | Conformance: Sec-CARE outputs satisfy every M1/M3 constraint under the independent verifier | S | count of violations in B0 outputs (expected 0 **by construction**, since planner and verifier share the M1/M3 constraints) | pass/fail; any violation is a defect |
| RQ2b | Violation profiles of baseline outputs relative to the **Sec-CARE-encoded** rule set | P (definitional) | per baseline, the proportion of patients with ≥ 1 violation, by rule category (a) label-sourced contraindications, (b) Sec-CARE structural / model-assumption rules | **descriptive only**: proportions and paired differences with CIs; **no hypothesis test**; not evidence of clinical superiority (§8) |
| RQ3-overall | Verified predicted-target success across the whole eligible cohort | P | **E1 (primary)** = (# patients with patient-level status PLANNED_VERIFIED_TARGET_MET, §6: in S0 under their single evaluation; in S1 under **all** admissible scenarios) / N_elig. **E1-any (sensitivity)** = the same, but S1 patients count if target met under **at least one** admissible scenario. Every other status, incl. SCENARIO_EVALUATION_INCOMPLETE, counts as non-success in both | descriptive (95 % CI), per method |
| RQ3-conditional | Treatment-performance comparison where methods are comparable | P | E2 = paired differences on the **common analysis set C** (§9.2): predicted attainment at k3, attainment stage, burden, changes | primary inferential comparison: B0 vs B5 attainment at k3 (§9) |
| RQ4 | Distribution and sensitivity of M5 robustness classes | P | class proportions among B0's verified plans (conditional; denominator stated), plus overall-cohort proportions | descriptive |
| RQ5 | Runtime | P | per-patient runtime distribution | descriptive |
| RQ6 | Predicted PCE (only if D-M6-01) | O | PCE at the model-predicted k3 profile | descriptive, associational |
| RQ7 | Subgroups (sex, age band, race/ethnicity, CKD, diabetes) | P | RQ1 / RQ3-overall / RQ4 proportions by subgroup | descriptive; Holm within RQ7 if tests are reported |
| RQ8 | Mechanism properties under known truth | S | e.g. remediation anchoring; certificate soundness vs dense sampling; robustness for draws inside Θ × B₀; detection of injected violations | pass/fail |

## 4. Data strategy

### 4.1 Datasets
| ID | Dataset | Can validate | Cannot validate | Use |
|---|---|---|---|---|
| D1 | **NHANES 2017–March 2020 pre-pandemic (P_ files)**, public use, not local | applicability; distributions of plan statuses, burden and robustness on real covariate profiles; runtime | treatment response; trajectories; outcomes (cross-sectional; confounding by indication) | primary (P, O, and conformance S) |
| D2 | Pooled NHANES 1999–2018 (or –2023) | as D1 with larger N | as D1; protocol changes across cycles | secondary, after the pilot (D-M6-03) |
| D3 | NHANES public-use Linked Mortality Files (1999–2016; N = 24,518 per prior documents, to re-verify) | baseline-profile associations with mortality | effects of plans | deferred (D-M6-04) |
| D4 | Synthetic cohorts generated from Sec-CARE's model | mechanism properties | anything clinical | RQ8 |
| D5 | Independent trial summaries (none named until verified) | aggregate plausibility of M2 predictions | individual response | family E (optional, D-M6-05) |
| D6 | Individual-level trial data (availability to be verified) | observed longitudinal treated BP | — | family E (out of scope unless authorized) |
| — | CARE-LG's Kaggle cardio / UCI heart | CARE-LG reproduction | Sec-CARE (inputs absent) | context only |

### 4.2 NHANES feasibility checks (before any bulk download; M6.2 step 1)
| Check | Content | Output |
|---|---|---|
| F1 Cycle | Confirm the 2017–March 2020 pre-pandemic file list. P_DEMO documentation confirms that 2019–March 2020 data were combined with 2017–2018 to form a nationally representative pre-pandemic sample | file list with URLs and documentation dates |
| F2 Variables | Confirm the component file, variable, units and coding for every required input | mapping table with a confirmed or "not available" status per row |
| F3 Input mapping | Map every `PatientProfile` field to a variable, a cited derivation (e.g. eGFR equation) or a missing-data category (§4.4) | versioned `nhanes_to_seccare_map.csv` |
| F4 Medication / dose | Drug names → Sec-CARE classes; non-representable agents; check whether dose or strength exists | versioned mapping + human review; dose rule as prespecified in §4.3 |
| F5 Missingness | Per-variable missingness in the eligible set; exclusion cascade per §4.3 | cohort-flow table; included vs excluded characteristics |
| F6 Survey design | **Confirmed in P_DEMO documentation:** WTMECPRP (full-sample MEC exam weight), SDMVPSU (masked pseudo-PSU), SDMVSTRA (masked pseudo-stratum); 24 strata and 49 PSUs. Analytic guidelines to be read before weighted analysis | design specification |
| F7 Access / terms | Record the NCHS public-use terms and citation requirements; raw files kept outside the repository | written record |
| F8 Size | File sizes before download | download only after approval |

### 4.3 Cohort definition (prespecified now; frozen before any data inspection beyond F1–F8 documentation checks)
**Target population:** NHANES 2017–March 2020 pre-pandemic **MEC-examined adults aged 40–79 years** who meet the BP-relevance criterion (mean examination SBP ≥ 130 mmHg, or currently taking a BP-lowering drug). The evaluation cohort is this population minus the core-input exclusions below. Eligibility is unchanged from revision 3.

| Element | Prespecified rule | Justification |
|---|---|---|
| Source | NHANES 2017–March 2020 pre-pandemic, MEC-examined participants | primary cycle (D-M6-03); BP and laboratory data require examination |
| Age | 40–79 years at examination | **Independent of the optional PCE analysis:** (i) the same age definition as the frozen comparator's NHANES cohorts (CARE-LG cohort-flow table: ages 40–79), so the populations of contextual CARE-LG results and Sec-CARE results are defined alike; (ii) the upper bound gives an exactly known age range. Per the P_DEMO codebook, RIDAGEYR is top-coded at 80 (all participants aged ≥ 80 coded "80"), so ages ≥ 80 are not individually known; (iii) M5's BP variability anchors come from PROGRESS (Keenan 2009, Table 1: mean age 63, SD 9), so restricting to middle-aged and older adults limits transfer distance (`TRANSFER_PROGRESS_POPULATION` still applies). No Sec-CARE rule uses age as an input; the restriction defines the population, it is not a model requirement. (If D-M6-01 adopts PCE, the same range happens to be PCE's stated input range, but that is not the reason for the restriction.) |
| BP relevance | mean examination SBP ≥ 130 mmHg **or** currently taking a BP-lowering drug of any class (RXQ_RX / BPQ) | the native objective is an SBP target of 130 mmHg (primary); patients below target and untreated have no planning problem |
| Core-input exclusions | no valid SBP / DBP examination readings; missing TC or HDL | without these the SCM baseline is undefined. These are the **only** exclusions |
| Not excluded | missing safety inputs (handled by §4.4); regimens outside the 16 canonical states (status NON_REPRESENTABLE, kept in overall denominators) | applicability is itself an outcome (RQ1) |
| Target SBP | 130 mmHg primary; 140 mmHg sensitivity (A10) | prespecified (D-M6-09) |
| Dose / intensity | if F4 finds no dose data: BP agents at standard dose, statins at moderate intensity (tier 1), labelled assumptions. If dose data exist: mapped by a prespecified table reviewed **before** outcomes are computed | prespecified (D-M6-08) |
| BP value | mean of available examination readings = one occasion (M5 σ_w transfer label) | M5 measurement model |
| Freezing rule | Criteria may change only if F1–F8 show a required variable does not exist. Any amendment is logged with its reason **before** any outcome is computed. Cohort definitions are never tuned on observed results | prevents outcome-driven selection |

### 4.4 Missing-data semantics and scenario evaluation
**Categories per input and patient:**

| Category | Meaning | Example (NHANES) | Representation in M1 |
|---|---|---|---|
| KNOWN_VALUE | measured or reported value | creatinine present | numeric value |
| KNOWN_ABSENCE | reported "no", or a lab-confirmed negative | RIDEXPRG = 2 (not pregnant at exam); dialysis question answered "no" | `False` |
| NOT_APPLICABLE | the input cannot apply by definition | pregnancy for males | `False`, with label `NA_BY_DEFINITION` (M1 has no separate NA state; the mapping is recorded per patient) |
| UNKNOWN | not measured, not released, not ascertained, "don't know", refused, or missing | RIDEXPRG = 3 or missing; ALT upper limit of normal (no source); AKI; loop dose | `UNKNOWN`; outcome-relevant only via M1 relevance gating |

M1's own `not_needed` status (relevance gating) is distinct from NOT_APPLICABLE. It means an UNKNOWN is irrelevant for this patient's outcome.

**Pregnancy (verified scope):**
- Per the P_DEMO codebook, RIDEXPRG is ascertained for females aged 8–59 but **released only for women aged 20–44** (codes: 1 pregnant; 2 not pregnant; 3 cannot be ascertained, including interviewed-but-not-examined). It is missing otherwise.
- Within the eligible ages 40–79:

| Group | Category |
|---|---|
| males | NOT_APPLICABLE |
| women 40–44 | 1 → KNOWN_VALUE (pregnant); 2 → KNOWN_ABSENCE; 3 or missing → UNKNOWN |
| women 45–59 | UNKNOWN (ascertained but suppressed) |
| women 60–79 | UNKNOWN (not ascertained) |

- The documentation's population statement (pregnancy < 1 % among ages 45–59) is **not** individual knowledge. Treating women ≥ 45 as KNOWN_ABSENCE would be a declared assumption, analysed only in S2 (D-M6-15).

**Analysis sets (unit = patient):**

| Set | Definition |
|---|---|
| S0 | patients with no outcome-relevant UNKNOWN (no branch needed) |
| S1 | patients needing ≥ 1 branch, evaluated **exhaustively** over all admissible combinations of their required branch values (`BRANCH_VALUES`). **No arbitrary cap** |
| S2 | S1 under declared, labelled single assignments (only if D-M6-07 / D-M6-15 approve them); secondary |

**Resource limits (prespecified classification rule):**
- A per-patient evaluation budget (number of scenario evaluations or wall time) is fixed **before** the main run, from the pilot timing (D-M6-16).
- A patient whose exhaustive evaluation would exceed the budget is classified **SCENARIO_EVALUATION_INCOMPLETE**:
  - counted in N_elig and as non-success for **both** E1 (all-scenario) and E1-any, and as its own category in RQ1;
  - excluded from S1 invariance summaries;
  - **never** summarized from a partial set of scenarios.
- The count and characteristics of such patients are reported.

**Patient-level summary over scenarios (S1, completed evaluations):**
- **Patient-level status** = the status common to all admissible scenarios if it is identical across them (scenario-invariant). Otherwise **SCENARIO_DEPENDENT**, with the per-scenario status distribution reported.
- **Primary success semantics:** an S1 patient is a success (PLANNED_VERIFIED_TARGET_MET) **only if** an M4-verified plan meets the predicted target under **all** its admissible scenarios. This is the conservative definition used for E1 and for set C.
- **Sensitivity semantics:** "target met under **at least one** admissible scenario", reported separately as E1-any. It is never used for primary results.
- Scenario rows are never counted as patients.

**Known feasibility risk:** the ALT upper limit of normal has no NHANES source, so every patient with ALT data needs an `alt3x` branch, and women ≥ 45 need a `pregnant` branch. S0 may therefore be small. F3/F5 quantify this before any download decision.

### 4.5 The 100-patient pilot (M6.2)
- **A data and software feasibility exercise only:** mapping defects, applicability counts, runtime, the scenario-budget estimate, harness tests.
- **Not representative** (patients may be chosen to cover edge cases), **not** a clinical benchmark, **not** a statistical validation.
- No hypothesis test and no effect estimate.
- Pilot results are not used as evidence, and pilot observations may not alter the frozen cohort rules except via the logged-amendment rule in §4.3.

## 5. Methods compared and fair-comparison requirements

### 5.1 Requirements
1. **Same patients and inputs** within any direct comparison.
2. **Explicit action space** per method.
3. **Stated constraints** (shared vs differing).
4. **Stated stopping conditions.**
5. **Same evaluator:** M2 predictions, M4 and M5.
6. **Methods that cannot produce sequential treatment plans** are either translated under a versioned, reviewed rule (ambiguity rate reported) or reported contextually only, and are never forced into a paired test.
7. **Direct quantitative and contextual comparisons are reported in separate tables.**

### 5.2 Matrix
| Method | Inputs | Action space | Constraints at generation | Stopping | Output | Comparison type |
|---|---|---|---|---|---|---|
| **B0: Sec-CARE** (M3 + M4 + M5) | Sec-CARE profile (§4.4) | 16 BP states (stepped-care graph), statin tiers 0–2, glycemic menu, lifestyle; week-0 remediation | all M1 rules + M3 extensions | 3 stages (12/24/52 wk); lexicographic objective | verified trajectory or status | reference |
| B2: static one-step | identical | any of the 16 states at k1 (no stepped edges), then maintained | contraindications, statin / glycemic rules; **no** adjacency / persistence | final regimen chosen by B0's objective at k1 | trajectory | direct (RQ2b descriptive; RQ3 secondary) |
| B3: unconstrained sequential | identical | complete transition graph | contraindications; **no** adjacency / persistence / escalation requirements | 3 stages; B0's objective | trajectory | direct (RQ2b descriptive; RQ3 secondary) |
| B4: no uncertainty | identical | as B0 | as B0 | as B0 | B0's plan without M5 | RQ4 only |
| B5: guideline-protocol heuristic | identical | stepped-care graph | M1 contraindications; protocol escalation | add one class per stage until the predicted target is met or no admissible successor; then maintain | trajectory | **direct, primary RQ3-conditional comparator** |
| B6: greedy maximal effect | identical | stepped-care graph | M1 admissibility per stage | largest predicted fall per stage; 3 stages | trajectory | direct (RQ3 secondary) |
| B1: CARE-LG (frozen; separate working copy) | CARE-LG feature set | latent-graph targets and intervention cards | CARE-LG rules | CARE-LG tiers; learned-oracle risk < 7.5 % | target profile + cards | **(a)** direct-limited, **withheld** until D-M6-12 (meaning of table n) and D-M6-14 (seed-aggregation rule) are resolved: RQ2b violation profile of the translated static-jump trajectory (descriptive) on patients in both cohorts with a successful translation. **No patient-level CARE-LG comparison is reported before then.** **(b)** contextual: native outcomes as published (may be reported now, labelled contextual) |
| B7: DiCE / FACE / Growing Spheres / C-CHVAE | inside CARE-LG | feature-space counterfactuals | none clinical | method-specific | feature vectors | contextual only (CARE-LG tables) |

B2, B3, B5 and B6 are implemented in the M6 harness by reusing M1 admissibility and M2 predictions, with no M1–M5 changes.

## 6. Outcome definitions and metrics
**Status categories per patient and method:**
- PLANNED_VERIFIED_TARGET_MET;
- PLANNED_VERIFIED_TARGET_NOT_MET;
- NO_ADMISSIBLE_TRAJECTORY;
- MODEL_SPECIFICATION_CONFLICT;
- VERIFICATION_FAILED;
- INSUFFICIENT_INFORMATION;
- NON_REPRESENTABLE;
- SCENARIO_DEPENDENT (S1 only: status differs across admissible scenarios; per-scenario distribution reported);
- SCENARIO_EVALUATION_INCOMPLETE (S1 only: prespecified budget exceeded);
- (B1 only) TRANSLATION_FAILED.

**Status definitions:**
- For S0 patients the status is that of their single evaluation.
- For S1 patients the status is the scenario-invariant status, or SCENARIO_DEPENDENT, or SCENARIO_EVALUATION_INCOMPLETE (§4.4).
- **INSUFFICIENT_INFORMATION** arises only where an outcome-relevant UNKNOWN has no defined branch or scenario values. Under exhaustive S1 evaluation, all M1 branches (`BRANCH_VALUES`) and scenario parameters (`SCENARIO_VALUES`) are enumerated, so it is expected to be rare; it is reported, not assumed absent.
- Each patient has exactly one status per method. Statuses partition N_elig.

| Metric family | Metrics |
|---|---|
| Success | E1 (overall, §3); E2 components (conditional, §9.2); predicted attainment at k1 / k2 / k3; TC-% attainment if configured |
| Planning failures and missing plans | each status category reported separately per method, with counts and proportions of the eligible cohort |
| Temporal consistency (RQ2b) | ≥ 1 transition violation; violations per transition (k0→k1, k1→k2, k2→k3, remediation) |
| Constraint violations (RQ2a/b) | per rule ID: (a) label-sourced contraindications; (b) Sec-CARE structural / model-assumption rules. B0 = conformance only |
| Cost / actionability | classes and double doses at k3; cumulative burden; number of changes; remediation frequency |
| Robustness (RQ4) | M5 classes per c; goal classes; certified-criterion share; tipping σ_u; TC goal class + evidence grade |
| Efficiency (RQ5) | wall time per component; solver calls; peak memory; hardware |
| Failure reasons | histogram of M1 rule IDs behind failures |

## 7. Ablations (harness-level; no M1–M5 change)
| Arm | Change | Isolates | Mechanism |
|---|---|---|---|
| A0 | full B0 | reference | — |
| A1 | adjacency removed (= B3) | temporal structure | harness |
| A2 | single stage (= B2) | sequencing | harness |
| A3 | `remediate_baseline=False` | remediation | config |
| A4 | M4 gate logged, not filtered | planner vs verifier agreement (expected 0 rejections; conformance) | logging |
| A5 | no M5 (= B4) | uncertainty layer | skip |
| A6 | c ∈ {1, 2}; declared c_u / c_D grid | robustness sensitivity | config |
| A7 | FDA-label vs STELLAR lipids | evidence source | config |
| A8 | extended glycemic menu | D1 mode | config |
| A9 | escalation-requirement ablation (diagnostic) | share of MODEL_SPECIFICATION_CONFLICT failures | existing diagnostic, never produces plans |
| A10 | target SBP 140 | objective sensitivity | config |

Ablation results are descriptive (overall and conditional estimands as in §9), with no additional confirmatory tests.

## 8. Threats to validity
| Threat | Handling |
|---|---|
| **Circularity (RQ2)** | Planner and verifier share the M1/M3 constraints. B0's zero violations is a **conformance check** (RQ2a, family S). Baseline violation rates (RQ2b) measure deviation from the **Sec-CARE-encoded** rule set: they are definitional and descriptive, and **not** evidence of clinical superiority or harm. Violations are split into label-sourced vs Sec-CARE-specific rules |
| Model-based outcomes | labelled model-predicted throughout |
| Unsupported causal claims | family O associational; NHANES confounded by indication; mortality deferred |
| Synthetic circularity | family S makes internal-validity claims only |
| Selection bias | overall denominators include every eligible patient; S0 / S1 / S2 / INCOMPLETE counts; included vs excluded characteristics |
| Conditional-set bias | E2 restricted to set C; exclusions per reason reported; E1 reported alongside |
| Measurement | single examination visit (M5: one occasion does not reveal usual BP); on-treatment reference BP; dose assumptions labelled |
| Translation validity (B1) | versioned rule; ambiguity and failure rates; limited to descriptive RQ2b |
| Data leakage / tuning | Sec-CARE is not trained on data; CARE-LG on its own seeded split; cohort, targets and configs frozen (§4.3) |
| Researcher degrees of freedom | protocol frozen; one primary comparison; amendments logged before outcomes |
| Cycle / population | single primary cycle; pooled secondary; US survey population |
| Carried evidence gaps | grades and flags on every result (§12) |

## 9. Statistical analysis plan

### 9.1 Unit and estimands
- **Unit:** the patient. Scenario outcomes are summarized per patient first (§4.4). CARE-LG seed outcomes must be aggregated per patient by a rule fixed **before** any patient-level CARE-LG analysis (D-M6-14, unresolved); until then no patient-level CARE-LG result is produced.
- **Overall-cohort estimands** (denominator: all eligible patients, N_elig; statuses partition N_elig, §6): E1 (all-scenario, primary), E1-any (sensitivity), the status distribution, and overall robustness proportions.
- **Conditional estimands** (denominator: a stated subset): E2 on set C; M5 classes among verified plans; burden among planned patients.
- **Every estimate states its denominator.**

### 9.2 Common analysis set C (RQ3-conditional)
- **Definition:** C = patients in S0 for whom **every** method in the comparison (primary: B0 and B5) returns an M4-evaluable trajectory.
- **Reporting:** N_elig; N excluded from C by reason (all S1 patients, by S1 status: SCENARIO_DEPENDENT / SCENARIO_EVALUATION_INCOMPLETE / scenario-invariant; INSUFFICIENT_INFORMATION; NON_REPRESENTABLE; per-method planning failure or missing plan); |C|. These counts sum to N_elig.
- **Sensitivity:** C extended with scenario-invariant S1 patients for whom every compared method returns an M4-evaluable trajectory under **all** admissible scenarios (all-scenario semantics). An at-least-one-scenario variant is reported descriptively only.

### 9.3 Tests and intervals by outcome
| Outcome | Comparison | Set | Method |
|---|---|---|---|
| E1 (all-scenario, primary) and E1-any (sensitivity); status proportions | per method, descriptive | all eligible (N_elig) | proportion with Wilson 95 % CI; between-method **paired** differences, descriptive only, with a paired-design CI (below) |
| **Primary:** predicted attainment at k3, B0 vs B5 | paired binary | C | **McNemar** (exact if discordant < 25); paired risk difference with a **paired-design interval** (Tango score interval; patient-level bootstrap with pairing preserved as a check). Unpaired (Wilson / Newcombe-independent) intervals are **not** used for paired data |
| Secondary attainment (B0 vs B6, B2, B3) | paired binary | C (per comparison, stated) | as primary; Holm across the secondary family |
| Burden, changes, attainment stage | paired count / ordinal | C | Wilcoxon signed-rank (Pratt zeros); Hodges–Lehmann estimate with CI; Holm within the secondary family |
| RQ2b violation proportions (baselines; B1 translated) | descriptive | all eligible; for B1 only after D-M6-12 and D-M6-14 are resolved (translation-success set) | proportions with Wilson CIs; paired differences vs B0 with Tango intervals, **reported without hypothesis tests** (definitional, §8) |
| RQ2a conformance, RQ8 mechanisms | pass/fail | — | exact counts; any failure is a defect |
| Incomparable outputs (CARE-LG native tiers vs Sec-CARE statuses; B7) | none | — | descriptive tables only; no test |
| Subgroups (RQ7) | unpaired | as per estimand | Wilson CIs; χ² / Fisher as descriptive tests, Holm within RQ7 |
| M5 classes, ablations, runtime | descriptive | stated | proportions / quantiles with CIs |
| Weighted population estimates (secondary) | descriptive | S0 with design | design-based estimation (WTMECPRP, SDMVSTRA, SDMVPSU; Taylor linearization) per NHANES analytic guidelines; no bootstrap on weighted data |

### 9.4 Multiplicity
- **Primary family:** one confirmatory test (B0 vs B5 attainment on C), α = 0.05; no adjustment needed.
- **Secondary family:** the prespecified secondary paired comparisons (§9.3), Holm-adjusted.
- **RQ7:** Holm within RQ7 when tests are shown.
- **Everything else is descriptive or exploratory** and labelled as such, with no confirmatory claims.

### 9.5 Precision, runs and reproducibility
- **Sample size:** no power calculation is claimed; N is fixed by data availability and the frozen cohort rules. Precision is reported: for a proportion near 0.5, the 95 % CI half-width is ≈ 1.96·√(0.25/n) (≈ 2.2 points at n = 2,000). Small subgroups are flagged.
- **Runs:** Sec-CARE is deterministic (one run plus a determinism check on 100 patients). CARE-LG runs over its seeds 0–4. Optional Monte Carlo uses fixed seeds. Bootstrap B = 2000 with a fixed seed and Monte Carlo error reported.
- **Reproducibility:** frozen protocol; a separate `sec_care/eval/` package (later); SHA-256 for raw files; cohort-flow table; pinned dependencies; one-command rebuild; deviation log.

## 10. Resource requirements
- **Compute:** local CPU, no paid infrastructure.
  - M3 0.2–1.5 s, verification ≈ 0.07 s per candidate, M5 0.1–0.5 s per analysis.
  - Exhaustive scenario evaluation multiplies the runtime per S1 patient by its number of branch combinations. The budget (D-M6-16) is set from the pilot.
- **Storage:** size measured in F8 before download.
- **Software:**
  - Sec-CARE venv;
  - an XPT reader as a new pinned dependency (D-M6-10);
  - CARE-LG in a separate venv and working copy.
- **Human review:** medication / dose mapping, the B1 translation rule, branch assumptions, the EuBIVAS re-read (ER-4).

## 11. M6 acceptance criteria (for the later implementation)
1. Protocol frozen (this document after review); cohort rules applied as written; amendments logged before outcomes.
2. F1–F8 completed before bulk download; SHA-256 checksums; cohort-flow table; versioned and reviewed mapping tables.
3. M1–M5 and CARE-LG unchanged (hash check); all 1330 existing tests pass; harness tests and targeted mutation checks.
4. Every estimand computed with its stated denominator and CI. RQ2a conformance = 0 violations (a defect otherwise). RQ2b descriptive. Primary and secondary tests per §9; incomparable outputs not tested.
5. Families P / S / O / E reported separately; claims policy enforced (phrase check).
6. One-command reproducibility; determinism check; CARE-LG seeds documented.
7. Negative and null results reported; the CARE-LG sex difference stated correctly (§1.3).
8. No bulk download or full run without authorization; HANDOFF, research-state and the M6 report updated.

## 12. Unresolved decisions and evidence gaps
| ID | Decision | Recommendation |
|---|---|---|
| D-M6-01 | PCE (family O) | native endpoints primary; PCE optional, associational, citation-verified coefficients |
| D-M6-02 | CARE-LG mode | separate working copy; translated violation profile (descriptive) + native outcomes (contextual) |
| D-M6-03 | Cohort cycle | 2017–March 2020 primary; pooled secondary after the pilot |
| D-M6-04 | Mortality analyses | defer |
| D-M6-05 | Family E evidence search | optional, citation-verified |
| D-M6-06 | LOF | not a hypothesis; optional descriptive |
| D-M6-07 | S2 declared branch assumptions | allow only as labelled secondary analyses |
| D-M6-08 | Dose / intensity rule | as prespecified in §4.3 |
| D-M6-09 | Target SBP | 130 primary; 140 sensitivity |
| D-M6-10 | XPT reader dependency | pandas, pinned separately |
| D-M6-11 | Correction notices in the architecture document, `experimental_protocol.md` and the phase 1.7 document | add notices (original text retained); needs authorization |
| D-M6-12 | Meaning of n in CARE-LG's fairness table (patients vs patient-rows across seeds) | **unresolved; blocking** for any patient-level CARE-LG use. Verify from CARE-LG code (read-only); until then n is not treated as patient counts |
| D-M6-13 | *(superseded)* scenario cap of 16 | **withdrawn**: exhaustive evaluation with the budget rule (§4.4) |
| D-M6-14 | CARE-LG per-patient seed aggregation | **unresolved; blocking** for any patient-level CARE-LG comparison. To be fixed before any such analysis (candidate options, not decided: majority of seeds; all seeds; per-seed reporting only) |
| D-M6-15 | Pregnancy for women ≥ 45 (UNKNOWN per codebook scope) | UNKNOWN in primary analyses (S1); a declared-absence assumption only in S2, labelled |
| D-M6-16 | Per-patient scenario-evaluation budget | value fixed from pilot timing before the main run; the classification rule is fixed now (§4.4) |
| D-M6-17 | BP-relevance eligibility (SBP ≥ 130 or treated) | as prespecified (§4.3); changes only via the logged-amendment rule |

**Evidence gaps carried forward (unchanged):**
- **M5 ER-1…ER-7:** Bell 2010 full text (heterogeneity sensitivity-only); measurement-error split; drift covariance; EuBIVAS re-read; class-specific σ_w; lipid drift / statin heterogeneity / lipid CIs; short-spacing independence.
- **M5 limitations:** ROBUSTNESS_NOT_ESTABLISHED frequent at low DBP with a thiazide at c = 2; interval-bound extension deferred; transfer labels (PROGRESS; healthy adults); no joint coverage claim for CI boxes; PCE guarantees deferred.
- **M1–M2:** EG-01…EG-16; M2-EG-1…9 (unverified STELLAR TC; ecological Law slopes; class-effect assumption).
- **Not yet verified:** PCE coefficients; NHANES variable names other than those confirmed in §4.2 (F6) and §4.4 (RIDEXPRG); NCHS terms; Kaggle / UCI licences; individual-trial-data availability.

## 13. Revision record
- **Rev 1:** initial plan.
- **Rev 2:** the 41.3-point correction; fair-comparison rules; F1–F8; S0 / S1 / S2; pilot scope; test table; endpoint families.
- **Rev 3 (this document; canonical):**
  - document consolidated (single numbering 1–13);
  - RQ2 split into a conformance check (RQ2a, family S) and a descriptive, definitional violation profile (RQ2b, no tests);
  - the B0-vs-B2 test removed as a primary inference;
  - RQ3 split into an overall-cohort estimand (E1) and a conditional estimand (E2, common set C with exclusions per reason);
  - planning failures and missing plans reported separately;
  - missing-data categories KNOWN_VALUE / KNOWN_ABSENCE / NOT_APPLICABLE / UNKNOWN;
  - pregnancy-variable scope verified (P_DEMO codebook);
  - the 16-combination cap withdrawn, replaced by exhaustive evaluation plus SCENARIO_EVALUATION_INCOMPLETE;
  - cohort criteria prespecified and frozen, with justification;
  - paired-design intervals (Tango score; paired bootstrap);
  - a single confirmatory primary test;
  - overall vs conditional estimands made explicit.
- **Superseded rev-2 elements:** D-M6-13 (cap); "primary family = two tests (RQ2 B0 vs B2, RQ3 B0 vs B5)", now a single primary test (RQ3 B0 vs B5); the unpaired-style "Newcombe" wording for paired differences.

- **Rev 3.1 (narrow review):**
  - E1 primary = success under **all** admissible scenarios; E1-any (at least one) as sensitivity; SCENARIO_DEPENDENT status added; statuses partition N_elig; set C exclusions sum to N_elig;
  - target population stated explicitly; age rationale given independently of PCE (comparator alignment, RIDAGEYR top-coding at 80 verified in P_DEMO, PROGRESS transfer); eligibility unchanged;
  - CARE-LG patient-level comparison withheld until D-M6-12 and D-M6-14 are resolved; table n not treated as patient counts.

**Next step, only after authorization (M6.2):** F1–F8 documentation checks, then a size-approved small download, the mapping tables, the 100-patient feasibility pilot (§4.5) and a harness skeleton with tests. No full benchmark.
