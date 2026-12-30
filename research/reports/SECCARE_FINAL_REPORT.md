# Sec-CARE: Sequential Causal Algorithmic Recourse with Temporal Answer-Set Verification
**Final research report** · Sec-CARE project · December 2026

> **Research software. NOT for clinical use.** Every Sec-CARE output is a **model-based prediction** derived from
> population-average, trial-anchored effect estimates under declared assumptions. **No result below is evidence of
> clinical effectiveness, of a causal treatment benefit, or of benefit for any individual patient.** No result is
> clinician-validated. Predictive, associational and causal evidence are reported separately and labelled.

## 1. Abstract

**Background.** Algorithmic recourse tells a person what to change to obtain a different decision, but clinical
recourse must additionally be *sequential* (therapy is escalated over visits), *safe* (every intermediate state
must respect clinical limits), and *honest about missing data*. Existing recourse systems, including the CARE-LG
baseline this work extends, return a single counterfactual point and neither verify it against clinical rules nor
state what they could not establish.

**Methods.** Sec-CARE is a neuro-symbolic planner that produces a **staged** three-visit antihypertensive and lipid
trajectory and submits it to an **independent** verifier. Clinical knowledge is encoded as temporal answer-set rules
in Clingo over integer-scaled quantities, separating hard safety constraints, escalation requirements and
model-assumption bounds. Missing inputs are never imputed: each unknown that is *relevant to the patient's own
outcome* becomes a branch, and all resulting scenarios are enumerated exhaustively and evaluated independently. A
four-way variance decomposition with ellipsoidal uncertainty sets classifies each certified plan as robust or
uncertainty-sensitive at two scalings. The system was evaluated on NHANES 2017–2020 (15,560 records; 2,905 eligible
participants aged 40–79) under a protocol frozen before execution, with a target of SBP < 130 mmHg over three
stages.

**Results.** The full cohort ran in 11 h 18 m with **zero** evaluation errors. Of 1,570 representable participants,
35,106 scenarios were enumerated exhaustively (median 24 per patient, max 216; the approved 256-scenario budget was
never reached) and every one of the 34,038 scenarios that yielded a plan was re-checked **VERIFIED** — there were no
verification failures. A target-met, independently verified plan exists under *all* admissible scenarios for
**36.1 % of eligible participants (95 % CI 34.4–37.9)**, and under at least one for 40.9 %. The binding constraint
is representational, not inferential: **43.9 %** of eligible participants are non-representable, most often because
beta blockers lie outside the modelled four-class action space. Refusals are exactly explainable — baseline
diastolic pressure below the 60 mmHg safety floor accounts for the no-admissible-trajectory group with **44/44**
agreement, and severe treatment-naive hypertension for all specification conflicts. Under a 2 σ uncertainty set only
61.4 % of plans remain robustly verified and just 4.0 % of target attainments are goal-robust; **22.7 % (95 % CI
21.2–24.2)** of eligible participants obtain a plan that is both successful under every scenario and robust
throughout.

**Conclusions.** A neuro-symbolic planner can produce staged, independently verified, uncertainty-aware treatment
trajectories at full-cohort scale, and — more importantly for clinical deployment — can say precisely *which*
patients it cannot plan for and *why*. The prespecified confirmatory comparison was found to be inexecutable and
**no substitute was introduced**, so all results are **descriptive**. This work is not clinical validation and
provides no evidence of causal clinical effectiveness or of benefit for any individual.

---

## 2. Introduction and research objectives

**Algorithmic recourse** asks what a person can do to change an unfavourable model decision. In clinical
cardiovascular prevention the question is sharper: a recommendation is only useful if it is *clinically
admissible*, *temporally ordered*, and *honest about uncertainty*. The baseline system of this project, **CARE-LG**,
answers a related but different question — it finds the nearest real patient with lower predicted risk and reports
the feature differences. That target is another person's profile, not a treatment plan for this patient.

**Sec-CARE** (Sequential Causal Algorithmic Recourse) replaces "the nearest lower-risk real patient" with an
explicit **treatment trajectory** for the patient: a staged sequence of guideline-admissible regimens over weeks
12, 24 and 52, predicted with trial-anchored effect estimates, re-checked by an independent verifier, and labelled
for robustness to uncertainty.

### 2.1 Objectives
1. **O1 — Representation.** Encode guideline-directed stepped care as a finite, exhaustively searchable action
   space over 16 canonical antihypertensive states, statin tiers and a glycaemic menu, with temporal rules in ASP.
2. **O2 — Causal prediction.** Attach trial-anchored structural effect estimates to each staged transition rather
   than inferring effects from observational neighbours.
3. **O3 — Verification.** Re-check every selected trajectory with an independent verifier, and prove infeasibility
   by `UNSAT` refutation over the finite action space rather than by failure to find a path.
4. **O4 — Uncertainty.** Propagate measurement, within-patient, heterogeneity and effect-size uncertainty, and
   classify each verified plan's robustness.
5. **O5 — Honest missingness.** Never impute an outcome-relevant unknown. Enumerate it exhaustively as a branch
   and require success under **all** admissible branch combinations.
6. **O6 — Evaluation.** Apply the system to a real population cohort (NHANES 2017–March 2020 pre-pandemic) under a
   protocol frozen before any data was downloaded, and report descriptively.

### 2.2 Research questions actually answered in this report
Of the protocol's prespecified questions, this report answers the **descriptive** ones that the authorised
configuration supports: **RQ1** (status distribution), **RQ3-overall** (E1 and E1-any for B0), **RQ4** (M5
robustness classes), **RQ5** (runtime) and the approved exploratory treated/untreated breakdown. The
**comparative** questions (RQ2b, RQ3-conditional) and the confirmatory comparison are **not** answered, for reasons
given in §10.4 and §12 — no comparator is authorised, and the confirmatory common set is empty. **No substitute
analysis was invented.**

---

## 3. Related work and the research gap

**Counterfactual explanation and recourse.** Methods such as DiCE, FACE, Growing Spheres and C-CHVAE generate
feature-space counterfactuals subject to proximity, plausibility or data-manifold constraints. They optimise
geometric or density objectives; none of them encodes clinical admissibility, and none produces a temporally
ordered intervention.

**Clinically constrained recourse — CARE-LG.** CARE-LG combines (i) a learned risk model, (ii) a variational
autoencoder defining a latent manifold, (iii) a Clinical Action Latent Graph with a Riemannian pullback metric,
(iv) Dijkstra shortest-path search, and (v) a Clingo ASP program enforcing first-order clinical rules over an
ICD-10-CM ontology. It returns one of three recourse tiers (§8) together with a contraindication-filtered list of
intervention classes.

**The gap.** A full audit of CARE-LG (project phases 1–9.6.1) identified eight structural limitations, of which
four define the gap Sec-CARE addresses:

| Gap | CARE-LG | Consequence |
|---|---|---|
| **G1 Static one-step jumps** | one target vector, applied instantaneously | no stages, no titration, no reassessment |
| **G2 Observational dependency** | recourse navigates between *existing records* | the recommendation is another patient's profile, not a treatment |
| **G3 No causal effect model** | feature deltas mapped to classes *after* the target is chosen | no expected effect, no time-to-effect |
| **G4 No uncertainty** | risk drop treated as deterministic | ignores measurement error, biological variability, effect-size uncertainty |

Two further limitations motivated specific engineering choices: **ad-hoc floating-point ASP semantics** (Sec-CARE
uses scaled integer arithmetic, ×1000) and **unverified knowledge tables** (Sec-CARE carries an explicit
evidence-gap register and refuses to invent thresholds).

**Positioning.** Sec-CARE is a *neuro-symbolic sequential recourse engine*. The novelty is not a new optimiser but
the combination of a finite stepped-care action space, trial-anchored structural effects, temporal ASP verification
with integer arithmetic, formal infeasibility proofs, and exhaustive branch enumeration over missing data.

---

## 4. Sec-CARE architecture

```mermaid
flowchart TD
    RAW["NHANES XPT files<br/>(SHA-256 verified on every load)"] --> ING["M6 ingest.py<br/>merge on SEQN, Multum drug classification"]
    ING --> COH["M6 cohort.py<br/>frozen §4.3 cohort rules"]
    COH --> MAP["M6 mapping.py<br/>raw record to PatientProfile + provenance"]
    MAP --> ENUM["M6 scenarios.py<br/>exhaustive branch enumeration"]
    ENUM --> M1["M1 knowledge<br/>rules_temporal.lp, 16 BP states,<br/>scaled integers x1000"]
    M1 --> M3["M3 planner<br/>staged search k=1,2,3"]
    M2["M2 SCM<br/>trial-anchored effects"] --> M3
    M3 --> M4["M4 verifier<br/>independent re-check"]
    M4 --> M5["M5 robustness<br/>uncertainty propagation"]
    M5 --> AGG["M6 status.py + estimands.py<br/>per-patient aggregation, Wilson CIs"]
    AGG --> OUT["patients.jsonl, tables/*.csv,<br/>manifest.json"]
```

| Module | Role | Key artefacts |
|---|---|---|
| **M1 Knowledge** | tri-state patient inputs (value / known-absence / UNKNOWN), 16 canonical BP states, statin tiers 0–2, glycaemic menu, relevance gating via `readiness()` | `knowledge/guidelines.py`, `knowledge/ontology.py`, `rules/rules_temporal.lp` |
| **M2 Effects** | structural causal model; BP efficacy anchored in Law et al. (2003, *BMJ*, 354 trials) with baseline-SBP scaling centred at 154 mmHg | `scm/model.py`, `scm/parameters.py`, `scm/effects.py` |
| **M3 Planner** | staged planner over the finite action space, lexicographic objective, week-0 remediation | `planner/planner.py`, `planner/action_space.py`, `planner/m1_bridge.py` |
| **M4 Verifier** | independent verification of the selected trajectory; `UNSAT` refutation proves infeasibility | `verifier/` |
| **M5 Robustness** | 4-way variance decomposition (Senn 2016), AR(1) multi-stage sensitivity, ellipsoidal uncertainty sets, robustness and goal classes at c = 1 and 2 | `uncertainty/robustness.py`, `propagation.py`, `montecarlo.py`, `registry.py` |
| **M6 Evaluation** | ingestion, cohort rules, input mapping, scenario enumeration, B0 adapter, statuses, estimands, runner | `eval/` |

**Design invariants enforced in code.** Scaled integer arithmetic throughout the ASP layer; `to_scaled` refuses to
round a value with more than three decimals; nothing is reported as planned-and-verified without an independent M4
re-check; an unresolved decision fails closed; only authorised methods can be configured.

---

## 5. Dataset and cohort construction

**Source.** NHANES **2017–March 2020 pre-pandemic** combined release (the cycle whose documentation states the
2019–March 2020 data were combined with 2017–2018 to form a nationally representative pre-pandemic sample).
Eleven XPT files were used — DEMO, BPXO, TCHOL, HDL, GHB, BIOPRO, RXQ_RX, KIQ_U, BPQ, DIQ and the RXQ_DRUG
ingredient/category file — together with their codebooks. Each file's URL, size and SHA-256 are recorded in
`phase10_m6_3_4_raw_manifest.json` and re-verified on **every** load.

**Cohort rules (frozen §4.3, fixed before download).** MEC-examined adults aged 40–79 with mean SBP ≥ 130 mmHg
**or** currently taking a BP-lowering drug. Only core-input exclusions apply: no valid BP reading, missing total
cholesterol, missing HDL. Regimens outside the 16 canonical BP states are **NON_REPRESENTABLE but remain in the
denominators** — they are not quietly dropped.

**Operationalisations, each approved before any outcome was computed** (deviation log DL-01…DL-04):

- **DL-01** — "currently taking a BP-lowering drug" = a drug of an established antihypertensive class in the
  prescription list, **or** BPQ050A = 1. Non-response is never read as absence.
- **DL-01a** — Multum category membership establishes an antihypertensive indication **only** for categories 42
  (ACE inhibitors), 56 (angiotensin II inhibitors), 48 (calcium channel blockers) and 156 (thiazides), plus the
  corresponding ingredients of 55 (antihypertensive combinations). This followed a defect found during validation:
  the first classifier treated every category under "cardiovascular agents" as antihypertensive, which wrongly
  counted tamsulosin and acetazolamide. Other BP-affecting agents still block representability; a participant whose
  relevance would rest *solely* on such an agent is reported as **undetermined**, outside the eligible cohort.
- **DL-02** — explicit reason codes for baselines Sec-CARE cannot represent (fenofibric acid; non-metformin
  antidiabetic regimens; lipid agents other than statins and gemfibrozil/fenofibrate; thiazide-type agents other
  than hydrochlorothiazide and chlorthalidone; ARNI).
- **DL-03** — an exploratory treated/untreated descriptive breakdown.
- **DL-04** — the per-patient scenario budget value, 256 (§9.3).

**Derived inputs.** eGFR uses CKD-EPI 2021 (Inker et al., 2021); the NHANES creatinine method documentation states
it is standardised against ID/MS, which the equation requires. Mean BP and eGFR are rounded to three decimals
because M1 refuses to round further.

**Missing-data discipline.** Every mapped input is categorised as KNOWN_VALUE, KNOWN_ABSENCE, NOT_APPLICABLE or
UNKNOWN, with its source variables recorded. Pregnancy is UNKNOWN for women ≥ 45 because the codebook releases
RIDEXPRG only for ages 20–44; the documentation's population statement about pregnancy prevalence is **not**
individual knowledge and was not used. Dialysis is UNKNOWN wherever the NHANES skip pattern does not establish it.

### 5.1 Cohort flow (final, approved decisions applied)
| Step | n |
|---|---|
| Source participants | 15,560 |
| Not MEC-examined | 1,260 |
| Age outside 40–79 | 8,927 |
| Not BP-relevant | 1,649 |
| Relevance undetermined — medication use unknown | 266 |
| Relevance undetermined — indication not established (DL-01a) | 141 |
| No valid BP reading | 209 |
| Total cholesterol missing | 203 |
| HDL missing | 0 |
| **Eligible cohort (N_elig)** | **2,905** |

Within the eligible cohort: **EVALUABLE 1,570**, NON_REPRESENTABLE 1,276, INSUFFICIENT_INFORMATION 59. Counts
reconcile exactly to 15,560; ingestion reported 0 data-contract errors and 0 invalid M1 profiles, and re-running it
reproduces all outputs **byte-identically**.

---

## 6. Risk classification and the VAE (CARE-LG component — contextual)

These components belong to the **frozen CARE-LG baseline**, not to Sec-CARE; they are described because the research
gap is defined relative to them, and their figures below are CARE-LG's own published results, reported as
**contextual** and never recomputed or compared here.

- **Risk label.** On NHANES, CARE-LG's label is 10-year ASCVD risk ≥ 7.5 % computed with the Pooled Cohort
  Equations from the same features. The classifier therefore learns to reproduce an equation rather than to predict
  observed events: logistic regression already attains AUC 0.960 and the selected MLP 0.964. This is a measurement
  property of the baseline, not a criticism of its implementation.
- **Recourse validity depends on the trained model.** After retraining with a different seed, 15.1 % of Tier 1 and
  36.5 % of Tier 2 targets on pooled NHANES no longer achieve the target risk.
- **VAE latent space.** A 4-dimensional learned latent space with the decoder's pullback metric supplies the
  distances. Those distances are **geometric**, not measures of clinical effort or treatment effect, and computing
  the metric requires decoder Jacobians for every graph edge, which scales poorly.

**Sec-CARE uses neither the risk model nor the VAE.** It does not classify risk; it plans treatment under encoded
rules and predicts effects with a structural causal model. The Pooled Cohort Equations are *not* required anywhere
in its primary evaluation, and the 10-year risk input is carried as an explicit UNKNOWN for every participant.

---

## 7. CALG graph construction and shortest-path reasoning (CARE-LG component — contextual)

CARE-LG builds a **Clinical Action Latent Graph** over patient records, prunes edges by clinical rules, weights
them with the latent Riemannian metric, and runs Dijkstra to the nearest admissible lower-risk record.

Two audited properties matter for the gap:

1. **Source-relative admissibility collapses the path.** Because every node on a path must be admissible directly
   from the source patient, Tier 1 succeeds exactly when a valid target is reachable in one hop (Proposition 1 of
   the audit); the observed mean path length is **1.05 hops**. The "sequential" appearance of a graph path is
   therefore not sequential care.
2. **Dijkstra selects a person, not a therapy.** The output identifies which real patient is closest; converting
   that into actions happens afterwards, by mapping feature differences to intervention classes.

**Sec-CARE's replacement.** The search space is not a graph over observed patients but the **finite action space of
guideline-directed stepped care**: 16 canonical BP states (0, A, B, C, D and their admissible combinations, where
A = ACE inhibitor, B = ARB, C = dihydropyridine calcium-channel blocker, D = thiazide), statin tiers 0–2, a
glycaemic menu and lifestyle, searched over three stages with adjacency, persistence and escalation constraints.
Infeasibility is proved by `UNSAT` over that space, not inferred from a failed path search.

---

## 8. The three recourse tiers (CARE-LG — contextual, reported as published)

CARE-LG returns one of three tiers:

| Tier | Meaning | Mechanism |
|---|---|---|
| **Tier 1 — certified real** | a path to a real, recorded lower-risk patient | Dijkstra on the rule-pruned latent graph, certified by a Clingo program |
| **Tier 2 — guided synthetic** | no real patient reachable; a new valid, plausible profile is searched | genetic search |
| **Tier 3 — certified none** | proof that no admissible real target exists, with the closest miss | refutation + nearest-miss report |

**CARE-LG's published figures** on pooled NHANES 1999–2023 (15,002 high-risk test patients, 5 seeds): **96.4 %
admissible recourse (Tier 1 + Tier 2), 63.1 % Tier 1, 3.6 % Tier 3**. A sex disparity is reported in the same
tables: Tier 1 **89.5 % for women vs 48.2 % for men** (a 41.28-point difference favouring women) and Tier 3 0 % vs
5.7 %. CARE-LG reports this disparity but does not address it.

**Three statements are required for honesty here.**
1. These numbers are **CARE-LG's**, from its own repository and seeds. They are reported as contextual background,
   as the frozen protocol requires, and they are **not** compared with any Sec-CARE number — the two systems answer
   different questions, on different cohorts, with different outputs.
2. Sec-CARE **does not produce recourse tiers.** Its per-patient outputs are the protocol's status categories
   (§10.2). Any table pairing "Tier 1 %" with "E1 %" would be a category error, and none is produced.
3. The project's earlier framing of the sex gap as "41.3 % of high-risk women have no recourse" was **incorrect**
   and was corrected during the audit: the figure is a 41.28-**point** difference in Tier 1 attainment *favouring*
   women. The original wording is retained in the project history for traceability. **No claim is made that
   Sec-CARE closes this gap**; that was a design aspiration in the architecture specification, and it has not been
   tested.

---

## 9. Neuro-symbolic reasoning and clinical constraints

### 9.1 The symbolic layer
Clinical knowledge is encoded as a temporal ASP program (`rules_temporal.lp`, with M3 extensions) over stages
k = 0…3 (weeks 0, 12, 24, 52). Rule families:

- **Contraindications** (label-sourced), e.g. RAS-blocker rules in pregnancy, metformin on dialysis, thiazide
  behaviour under reduced eGFR, cardioselectivity requirements in asthma.
- **Structural / stepped-care rules**: adjacency between BP states, persistence, monotonic escalation, and
  prompt-dual-therapy and immediate-pharmacotherapy requirements at severe baselines.
- **Conditional restrictions** with explicit review flags, e.g. chlorthalidone with a loop diuretic at low eGFR.

**Arithmetic soundness.** All comparisons use integers scaled by 1000, eliminating the floating-point interval
semantics the baseline relied on. `PatientProfile.to_scaled` **refuses** to round a value carrying more than three
decimals rather than silently truncating it.

### 9.2 Exhaustive treatment of missing data
`readiness()` is a pure function that performs **relevance gating**: it reports which unknowns actually matter for
*this* patient's outcome. Each relevant unknown becomes a **branch**; the harness enumerates every admissible
combination by depth-first search, drops branches that later assignments render irrelevant, de-duplicates leaves,
and re-verifies every leaf. Analysis sets follow the frozen protocol: **S0** = no outcome-relevant unknown; **S1** =
at least one branch, evaluated exhaustively; **S2** = single declared assumptions, permitted only as a labelled
secondary analysis.

**Success semantics (frozen, conservative).** An S1 patient is a success only if an M4-verified plan meets the
predicted target under **every** admissible scenario. "Target met under at least one scenario" is reported
separately as **E1-any** and is never used as a primary result.

### 9.3 The scenario budget
The protocol requires a prespecified per-patient budget so that computation cannot silently truncate an analysis.
Its **type** is a deterministic scenario count (not wall time, so that byte-identical reproducibility holds on any
machine) and its **value** was fixed before the main run from pilot evidence: **256 scenarios per patient**
(DL-04). Because the measured cohort-wide maximum is 216, **no patient is excluded by this budget**.

A patient exceeding the budget is `SCENARIO_EVALUATION_INCOMPLETE`: counted in the denominator, non-success for
both E1 and E1-any, its own RQ1 category, excluded from invariance summaries, and **evaluated over zero
scenarios** — the code guards the evaluation loop so that no partial scenario set ever exists, and summarising one
raises an error.

### 9.4 Uncertainty (M5)
Verified plans are analysed under a four-way variance decomposition (Senn, 2016) covering measurement error,
within-patient variability, between-patient heterogeneity and effect-size uncertainty, with AR(1) multi-stage
sensitivity and ellipsoidal uncertainty sets. Robustness and goal classes are reported at c = 1 and c = 2;
within-occasion variability uses Keenan's σ_w (9.66 / 5.76 mmHg). Exactness is **certified per criterion**;
interior sampling is a diagnostic only and never establishes robustness.

---

## 10. Experimental methodology

### 10.1 Protocol governance
The protocol (`phase10_m6_plan.md`, revision 3.1) was **frozen on 2026-12-06, before any data was downloaded**
(md5 `e076fcc2610b29ae528f30a68e5c31a9`, unchanged since). Cohort rules, endpoints, estimands and the statistical
plan are fixed; any operationalisation is a dated deviation-log entry approved **before outcomes are computed**, and
every open question is tracked in a decision register with a fail-closed default.

### 10.2 Outcome definitions
Each patient receives exactly one status per method, and the statuses partition the eligible cohort:
`PLANNED_VERIFIED_TARGET_MET`, `PLANNED_VERIFIED_TARGET_NOT_MET`, `NO_ADMISSIBLE_TRAJECTORY`,
`MODEL_SPECIFICATION_CONFLICT`, `VERIFICATION_FAILED`, `INSUFFICIENT_INFORMATION`, `NON_REPRESENTABLE`,
`SCENARIO_DEPENDENT`, `SCENARIO_EVALUATION_INCOMPLETE`.

**E1** = patients with `PLANNED_VERIFIED_TARGET_MET` ÷ N_elig. **E1-any** = the sensitivity variant where an S1
patient counts if the target is met under at least one admissible scenario. Every other status, including
`SCENARIO_EVALUATION_INCOMPLETE`, counts as non-success in both. Proportions are reported with Wilson 95 %
intervals; no hypothesis test is performed.

### 10.3 Authorised configuration
Mode `main`; target SBP 130 mmHg (the prespecified primary; 140 is a prespecified sensitivity that was **not**
authorised and not run); method **B0 only**; scenario budget 256; lipid mode `maintain`; baseline remediation on;
M5 enabled at c ∈ {1.0, 2.0}. `AUTHORIZED_METHODS = ("B0",)` is enforced in code: a configuration naming any other
comparator is rejected.

### 10.4 What was deliberately **not** done
- **No comparator** (B2, B3, B4, B5, B6, CARE-LG B1, counterfactual baselines). The comparator gate was never
  opened, and its four design choices remain undecided with no defaults.
- **No confirmatory analysis.** The prespecified confirmatory comparison (B0 vs B5 on a common set C) is not
  executable: C is defined inside S0, and S0 was **measured empirically as empty** for all 1,570 evaluable patients.
  Decision D-M6-18 accepted this and adopted **no replacement test**. None was invented.
- **No E2.** E2 is defined as paired differences on set C; with no comparator and C = ∅, its required conditions
  are unsatisfied, so it is not computed.
- **No S2 sensitivity set.** It requires an approved declared assumption, which does not exist, and the harness
  implements S0/S1 only.
- **No target-140 run, no pooled-cycle secondary cohort, no subgroup hypothesis tests.**

### 10.5 Feasibility pilot (reported separately)
A 100-patient feasibility pilot preceded the main run, under a prespecified deterministic selection rule
(coverage-driven, then ascending participant id; no randomness) frozen with its own hash. It measured runtime,
scenario counts, applicability and defects, produced **no** outcome statistic, and supplied the budget evidence.
The protocol's determinism requirement was satisfied by re-running it: all deterministic outputs were
**byte-identical**, across two different code states.

---

## 11. Actual results and analysis

Full numeric detail, including every table reproduced from the run artefacts, is in
`research/phases/phase10_m6_3_7_g8_results.md`. This section states the findings and what they mean.

### 11.1 Execution

The main evaluation ran on 2026-12-30, 08:56:53 → 20:15:14 IST (**11 h 18 m 20 s**, exit code 0) over all 15,560
NHANES records, on Python 3.13.2 with clingo 5.8.3. Input, configuration and all seven output hashes were recorded
in the manifest and recomputed identically afterwards; the frozen protocol's md5 was unchanged; the CARE-LG
baseline repository remained untouched. `n_evaluation_errors = 0` and `pending_decisions = []`.

The cohort flow recomputed from source inside the run reproduced the pre-registered figures **exactly** — 2,905
eligible participants, of whom 1,570 EVALUABLE, 1,276 NON_REPRESENTABLE and 59 INSUFFICIENT_INFORMATION — which
confirms that the run derived the cohort rather than inheriting it.

### 11.2 Exhaustiveness

35,106 admissible scenarios were enumerated over 1,570 patients (min 6, median 24, mean 22.4, max 216). **No patient
reached the approved 256-scenario budget**, so `SCENARIO_EVALUATION_INCOMPLETE` is 0 and no result in this report is
summarised from a partial scenario set. This matters: the budget existed precisely so that an over-budget patient
would be declared incomplete rather than silently sampled, and the empirical maximum of 216 shows the
relevance-gated branching does collapse a nominal 786,432-way product to a tractable size.

### 11.3 Primary outcome

| Estimand | k / n | Estimate | 95 % CI (Wilson) |
|---|---|---|---|
| **E1** — target met and verified under **all** admissible scenarios | 1,050 / 2,905 | **0.3614** | 0.3442 – 0.3791 |
| **E1-any** — under at least one scenario | 1,187 / 2,905 | 0.4086 | 0.3909 – 0.4266 |
| E1, representable patients only *(descriptive)* | 1,050 / 1,570 | 0.6688 | 0.6451 – 0.6916 |

The denominator is every eligible participant, so non-representable and information-insufficient patients count as
non-successes. **E1 is therefore a joint measure of coverage and planning success**, and the gap between 0.3614 and
0.6688 is precisely the cost of limited model coverage. The 137-patient gap between E1-any and E1 is exactly the set
of scenario-dependent patients with at least one success — the price of demanding success under *every* completion
of the missing data, which is the conservative choice and the one the protocol pre-specified as primary.

Exploratory stratification (DL-03) gives E1 = 0.588 (95 % CI 0.554–0.622) in 811 already-treated and 0.755
(0.723–0.784) in 759 untreated representable participants. This is **descriptive and unadjusted**: the strata differ
in baseline pressure, comorbidity and agent count, and the contrast must not be read as an effect of treatment
status.

### 11.4 Verification

Of the 34,038 scenarios that produced a plan, **34,038 were independently re-checked `VERIFIED`**;
`VERIFICATION_FAILED` is 0 at both patient and scenario level, across 35,106 evaluations. The verifier is not a
rubber stamp — it is a separate re-derivation from the rule layer, and the design intent is that it *could* fail.
That it never did is evidence of planner–verifier consistency on real data, not evidence of clinical correctness.

### 11.5 Where and why the system refuses

Two refusal modes, both exactly explainable:

- **`NO_ADMISSIBLE_TRAJECTORY` (876 scenarios, 44 patients).** Baseline DBP partitions this status perfectly:
  **all 44** patients with baseline DBP < 60 mmHg are affected, and **none** of the 1,526 with DBP ≥ 60.
  R-BP-FLOOR-D requires DBP ≥ 60 at every stage, so these participants — mean SBP 122.2 with mean DBP 55.4,
  the wide-pulse-pressure pattern of isolated systolic hypertension — are *already below the floor at baseline* and
  no action, including inaction, satisfies the bound. The system declines rather than returning a plan its own
  safety rule rejects.
- **`MODEL_SPECIFICATION_CONFLICT` (192 scenarios, 11 patients).** All are treatment-naive; the 9 conflicting in
  every scenario have mean SBP 189.8 / DBP 101.3 and all lie within the 25 treatment-naive participants with
  SBP ≥ 180. Escalation requirements demand dual initiation while the velocity bound (≤ 15 mmHg DBP per stage) and
  the diastolic floor forbid the destination. The system reports the contradiction instead of silently preferring
  one rule, and thereby states plainly that a three-stage horizon under these provisional bounds does not represent
  severe untreated hypertension.

Non-representability (1,276 patients, 43.9 %) is the dominant limitation. Its largest single cause is that **beta
blockers (716 patients) lie outside the modelled A/B/C/D action space**, followed by glycaemic regimens outside the
model (512) and, by the project lead's approved DL-01a operationalisation, agents whose antihypertensive indication
is not established (337). The honest summary is that Sec-CARE's reach is limited by **action-space breadth, not by
reasoning capability**.

### 11.6 Robustness under uncertainty (RQ4)

Every one of the 34,038 planned scenarios is `NOMINALLY_VERIFIED`, but robustness is a far stronger property:

| Class | c = 1.0 | c = 2.0 (= conservative aggregate) |
|---|---|---|
| ROBUSTLY_VERIFIED | 82.2 % | **61.4 %** |
| UNCERTAINTY_SENSITIVE | 14.9 % | 33.8 % |
| ROBUSTNESS_NOT_ESTABLISHED | 2.9 % | 4.8 % |

Goal robustness is scarcer still: of 25,386 target-met scenarios, attainment itself is certified robust in 13.0 % at
c = 1 and only **4.0 %** at c = 2. At the patient level, 658 of the 1,050 E1 successes (62.7 %, 95 % CI 59.7–65.5)
are robust in every scenario. Combining both requirements, **22.7 % (95 % CI 21.2–24.2) of eligible participants
obtain a plan that is target-met under every admissible scenario and robustly verified under every uncertainty
scaling** — about a third below E1, and the single most important qualification in this report. Reaching 130 mmHg
is, in this model, usually a *nominal* property rather than a robust one.

### 11.7 Computational cost (RQ5)

99.98 % of wall time was spent inside patient evaluation. Per scenario: median 0.81 s, mean 1.16 s, max 18.8 s —
within 2 % of the pilot's 1.14 s mean, which validates the budget evidence. Per patient: median 16.5 s, mean 25.9 s,
p99 216 s, max 734 s. Cost is **not** proportional to scenario count (the slowest patient is not the one with 216
scenarios); difficulty is driven by individual ASP instance hardness, giving a heavy tail with p99 at 13× the
median. Single-patient interactive use is therefore feasible; a full-cohort rerun is an overnight single-core job.

### 11.8 Descriptive versus inferential status

Every quantity above is **descriptive**. The prespecified confirmatory estimand E2 — paired B0-vs-B5 differences on
the common set C — is **not computed**, for two independent reasons: no comparator is authorised (B5 is prohibited
and the configuration gate refuses it), and C is empty because S0 was measured as **0** for all 1,570 evaluable
records. This is the accepted outcome of decision D-M6-18 (Option A), which explicitly defines **no replacement
confirmatory test**; none was invented here. The S2 analysis set is likewise unavailable, requiring an assumption
that was never approved. **This study therefore reports no confirmatory inferential result**, and its confidence
intervals quantify the sampling variability of proportions, not tests of any hypothesis.

---

## 12. Limitations and threats to validity

These are **not** caveats added after the fact: each is tracked in the project's evidence-gap and decision
registers, and most are enforced by the code rather than merely acknowledged.

### 12.1 Construct validity — what the numbers are
- **All outcomes are model-based predictions.** "Target met" means the structural causal model, under declared
  parameters, predicts the target and an independent verifier confirms the trajectory is admissible. It does **not**
  mean a patient's blood pressure would fall.
- **Effect transfer is not established (`TRANSFER_PROGRESS_POPULATION`).** Trial-anchored effects and the
  uncertainty parameters σ_w and τ² come from trial populations. Age overlap with those populations is a rationale
  for the cohort's age range only — it does **not** establish that the estimates transfer to NHANES participants.
- **Population-average effects, applied per patient.** Nothing in the model individualises response beyond the
  declared heterogeneity term.

### 12.2 Measurement and data
- **Single examination occasion.** BP comes from one visit; a single occasion does not reveal usual BP, which M5
  treats as within-patient variability rather than ignoring.
- **Baseline doses are unobserved.** NHANES records drug names, not doses. Treated baselines carry the labelled
  assumption `STANDARD_DOSE_ASSUMED`, and `OBSERVED_DOSE_UNKNOWN` applies to every evaluable patient; a consequence
  is that no participant presents a double-dose baseline state. Statin intensity is likewise assumed
  (`STATIN_TIER1_ASSUMED`) where only the class is known.
- **"Past 30 days" treated as current use (D-M6.3-15).** The prescription instrument's reference period is the
  past 30 days with no current-use statement. This remains an **open evidence gap**, carried as the labelled
  assumption `MEDS_PAST_30_DAYS`, which applies to every evaluable patient.
- **Dialysis skip pattern unresolved (D-M6-19).** No NCHS statement establishes that participants routed past the
  dialysis question are not on dialysis, so dialysis is UNKNOWN for the great majority and is **branched**, never
  assumed absent. This is conservative but roughly doubles the scenario space.
- **ALT upper limit of normal has no NHANES source.** Every patient therefore requires a hepatic branch, which is
  the main reason S0 is empty.
- **Two analysing laboratories** are named in the biochemistry documentation without reconciliation; recorded, not
  resolved.
- **Latent mapping gap (D-M6.3-19).** One Multum category (renin inhibitors) is unmapped. **No participant in this
  release uses such a product**, so no number here is affected, but it must be fixed before any pooled-cycle
  analysis.

### 12.3 Clinical-knowledge validity
- **R-ESCAL-STAGE2 is provisional (D-M1-ESCAL-PROVISIONAL).** Its risk threshold is unverified and whether the
  applicable criterion is PCE- or PREVENT-based is unresolved. **No clinical-validity claim is made for that rule.**
  It affects the patients requiring the `stage2` branch.
- **No clinician validation.** No cardiologist, pharmacist or guideline committee has reviewed the encoded rules or
  any output.
- **Scope of the encoded rules.** Drug–disease contraindications, stepped-care structure, selected laboratory
  gates. Drug–drug interactions beyond those encoded, titration pharmacokinetics and monitoring schedules are not
  modelled; diabetes is treated as type 2.

### 12.4 Internal validity and selection
- **Representability exclusions remain in the denominator.** Patients whose baseline regimen Sec-CARE cannot
  represent are reported as NON_REPRESENTABLE **inside** the eligible cohort, never silently dropped, so E1 is not
  inflated by excluding difficult patients.
- **Undetermined eligibility is reported, not resolved.** Participants whose BP relevance cannot be established are
  counted and reported outside the cohort in both directions — neither included nor excluded.
- **No tuning, no training on these data.** Sec-CARE is not fitted to NHANES; the protocol, cohort rules, target
  and configuration were frozen beforehand, and the primary comparison was fixed in advance.
- **Researcher degrees of freedom** are constrained by the freezing rule: every amendment is logged and dated
  before outcomes.

### 12.5 External validity
- A single US survey cycle, ages 40–79, cross-sectional, with survey weights **not** applied in this descriptive
  analysis. Results do not generalise to other populations, care settings or eras.

### 12.6 What cannot be concluded
1. **No causal clinical effectiveness.** Nothing here shows that following a Sec-CARE trajectory improves any
   clinical outcome.
2. **No individual benefit.** No statement applies to a specific patient.
3. **No comparative superiority.** With no authorised comparator, there is no basis for any claim that Sec-CARE
   outperforms CARE-LG or any other method. The CARE-LG figures in §6–§8 are contextual background only.
4. **No confirmatory inference.** The prespecified confirmatory test is not executable (C = ∅) and no substitute
   was invented, so every quantity in §11 is **descriptive**.
5. **No fairness claim.** The architecture specification's aspiration to close the sex recourse gap was **not**
   tested.

---

## 13. Conclusion and future work

### 13.1 What this work established

Sec-CARE set out to answer whether algorithmic recourse can be made *sequential, verifiable and honest* in a
clinical setting. On the evidence of a frozen-protocol, full-cohort evaluation of 2,905 eligible NHANES
participants, the answer is a qualified yes, with the qualifications stated as precisely as the findings.

1. **Staged, verified planning works at scale.** 35,106 exhaustively enumerated scenarios were planned and
   independently re-verified in 11 h 18 m with zero evaluation errors and zero verification failures. Every plan is
   a three-visit trajectory with per-stage predicted values and intervals, not a single counterfactual point.
2. **Missing data is handled without imputation.** Relevance-gated branching collapses a nominal 786,432-way
   product to a median of 24 scenarios per patient (max 216), which makes exhaustive enumeration — and therefore the
   conservative "success under *all* completions" criterion — computationally affordable.
3. **The system knows what it does not know.** It reports `NON_REPRESENTABLE`,
   `INSUFFICIENT_INFORMATION`, `NO_ADMISSIBLE_TRAJECTORY` and `MODEL_SPECIFICATION_CONFLICT` as first-class
   outcomes. Each is explainable: diastolic pressure below the safety floor explains the no-trajectory group with
   44/44 agreement, and severe treatment-naive hypertension explains every specification conflict.
4. **Robustness is reported, not assumed.** A third of nominally verified plans cease to be certifiable under a 2 σ
   uncertainty set, and only 22.7 % of eligible participants obtain a plan that is both universally successful and
   robust throughout. A system that reported only E1 = 36.1 % would be overstating itself by a third.

The project's methodological contribution is as much procedural as technical. Decisions were frozen before
execution and recorded in a register; a fail-closed gate **refused to run the main evaluation** while a scientific
decision was unresolved; a mechanism-class mapping defect caught during ingestion *reduced* the eligible cohort from
3,012 to 2,905 because the larger figure was not defensible; and when the prespecified confirmatory comparison was
found inexecutable, it was reported as inexecutable rather than replaced. These are the behaviours that make a
negative or partial result trustworthy.

### 13.2 What it did not establish

No clinical validation, no causal effect, no individual benefit, no comparative superiority, and no confirmatory
inference. E1 measures whether the model attains its own goal under its own rules on real inputs. The CARE-LG
recourse-tier material in §6–§8 is contextual background reported as published, never a comparison. Survey weights
were not applied, so nothing here is a US-population estimate. §12 sets out the full set of threats.

### 13.3 Future work, in priority order

1. **Widen the action space.** Beta blockers alone account for 716 of the 1,276 non-representable participants.
   Adding beta blockers, loop and potassium-sparing diuretics and non-dihydropyridine CCBs — each with its own
   evidence-anchored effect estimate and safety rules — is the single highest-value extension, and would plausibly
   lift coverage past 80 % of the eligible cohort.
2. **Export UNSAT cores.** `violated_rules` is empty for no-plan scenarios, so refusal mechanisms had to be read
   from the rule text rather than from the artefact. Emitting the minimal unsatisfiable core per scenario would make
   every refusal self-explaining — essential for any clinician-facing use.
3. **Represent the isolated-systolic-hypertension phenotype.** The 44 patients with baseline DBP < 60 are not an
   edge case but a recognised clinical pattern. They need either a phenotype-specific goal formulation or an
   explicit, evidence-anchored relaxation of the diastolic floor — not a silently loosened constraint.
4. **Reconcile escalation requirements with velocity bounds for severe hypertension.** The 11 specification
   conflicts are a genuine contradiction in the provisional rule set, most likely resolved by a longer horizon or a
   stage-dependent velocity bound, both of which require clinical input rather than engineering judgement.
5. **A comparator, properly authorised.** Any future comparative claim needs a prespecified comparator, a non-empty
   common analysis set and a declared inferential plan agreed before execution. Nothing in this report licenses
   retrofitting one.
6. **Clinician review and survey-weighted estimates.** No output has been clinician-validated, and applying NHANES
   weights would turn descriptive proportions into population estimates. Both are prerequisites for any claim
   beyond the software's own behaviour.

### 13.4 Closing statement

Sec-CARE demonstrates that a neuro-symbolic system can plan staged therapy, verify it independently, quantify its
own uncertainty and — most importantly — refuse precisely and explainably when its knowledge does not reach. For
clinical decision support, the refusals are the more valuable half of the result. The system is research software
and is **not for clinical use**.
