# Phase 9 — Detailed Architecture and Experimental Blueprint

**To:** Lead Researcher  
**From:** Senior Academic Research Collaborator & Technical Architect  
**Project:** CARE-LG Research Extension — **Sec-CARE** (Sequential Causal Algorithmic Recourse)  
**Status:** Architecture & Experimental Blueprint Complete | **Execution Halted for User Review & Sign-Off**  
**State Tracking:** Synchronized in [research-state.md](file:///C:/AI_Research/research-state.md)

---

# 1. Architecture Design

Sec-CARE extends the neurosymbolic paradigm of CARE-LG into a multi-stage, causally grounded, and temporally verified recourse framework. It operates as an independent software layer (`sec_care/`) that interacts with the frozen CARE-LG models without modifying a single original file.

```
══════════════════════════════════════════════════════════════════════════════════════════════════════
                                    Sec-CARE SYSTEM ARCHITECTURE
══════════════════════════════════════════════════════════════════════════════════════════════════════

   [Patient Query x0 (Recorded Features, ICD-10 Concepts, Baseline Meds, Age, Sex)]
                                         │
                                         ▼
   ┌──────────────────────────────────────────────────────────────────────────────────────────────┐
   │ 1. CLINICAL SCM MODULE (sec_care/scm/)                                                       │
   │    • Abduction Engine: Estimates background exogenous noise ε = (ε_BMI, ε_SBP, ε_TC, ...)    │
   │    • Structural Equations: Biological dependencies (BMI -> SBP, Lipids, Glycemia)           │
   │    • Counterfactual Inference: Computes potential outcome distributions under do(A)          │
   └──────────────────────────────────────────────────────────────────────────────────────────────┘
                                         │
                                         ▼
   ┌──────────────────────────────────────────────────────────────────────────────────────────────┐
   │ 2. CAUSAL INTERVENTION ENGINE (sec_care/intervention/)                                       │
   │    • Action Space: Lifestyle (DASH, Exercise, Weight), Single Drugs (Statin, ACEi, CCB, etc.)│
   │    • Pharmacological Response Functions: Dose-response & typical clinical effect intervals   │
   │    • Surgical do-Operators: Intervenes on treatment nodes while preserving downstream SCM     │
   └──────────────────────────────────────────────────────────────────────────────────────────────┘
                                         │
                                         ▼
   ┌──────────────────────────────────────────────────────────────────────────────────────────────┐
   │ 3. SEQUENTIAL MULTI-STAGE PLANNER (sec_care/planner/)                                        │
   │    • Discrete Stages: k = 0 (Baseline), k = 1 (12 Weeks), k = 2 (24 Weeks), k = 3 (52 Weeks) │
   │    • Dynamic Programming / Forward Tree Search over Action Combinations                      │
   │    • Escalation Ordering: Lifestyle first -> Monotherapy titration -> Combination therapy    │
   └──────────────────────────────────────────────────────────────────────────────────────────────┘
                                         │
                                         ▼
   ┌──────────────────────────────────────────────────────────────────────────────────────────────┐
   │ 4. TEMPORAL ASP VERIFIER (sec_care/verifier/)                                                │
   │    • Temporal Clingo Program (rules_temporal.lp): Evaluates stages 0..K                      │
   │    • State Invariants: Physiological safety floors (SBP >= 90, DBP >= 60, HbA1c >= 5.5%)     │
   │    • Rate-of-Change Bounds: Maximum safe velocity per stage (|ΔSBP| <= 25 mmHg / 12 wks)     │
   │    • Dynamic Drug-Drug Interactions (DDIs): Forbids ACEi + ARB, Statin + Gemfibrozil, etc.   │
   │    • Dynamic Contraindications: Inherited down ICD-10-CM hierarchy                           │
   └──────────────────────────────────────────────────────────────────────────────────────────────┘
                                         │
                                         ▼
   ┌──────────────────────────────────────────────────────────────────────────────────────────────┐
   │ 5. THREE-TIER CAUSAL RECOURSE ENGINE (sec_care/recourse/)                                    │
   │    • Tier 1: Certified Sequential Causal Recourse (ASP Certified, SCM Valid, f_oracle < τ)   │
   │    • Tier 2: Guided Synthetic Causal Recourse (Relaxed optimization if Tier 1 infeasible)   │
   │    • Tier 3: Certified Infeasibility with Diagnostic (Proof of model/clinical ceiling)       │
   └──────────────────────────────────────────────────────────────────────────────────────────────┘
                                         │
                                         ▼
   ┌──────────────────────────────────────────────────────────────────────────────────────────────┐
   │ 6. EVALUATION & REPORTING MODULE (sec_care/eval/ & sec_care/reporting/)                      │
   │    • Metric Suite: Causal consistency, rate-of-change safety, DDI violation rate (0.0%)      │
   │    • Retraining Robustness Audit: 5-seed oracle refits                                       │
   │    • Observational Survival Analysis: Cox Proportional Hazards on Linked Mortality Files     │
   │    • Traceable Patient Cards: End-to-end provenance tags linking interventions to citations   │
   └──────────────────────────────────────────────────────────────────────────────────────────────┘
                                         │
                 ┌───────────────────────┴───────────────────────┐
                 ▼                                               ▼
   ┌───────────────────────────────┐               ┌───────────────────────────────┐
   │ FROZEN CARE-LG BASELINE       │               │ FROZEN RISK ORACLE            │
   │ (CARE-LG/experiment_final/)   │               │ (MLP / XGBoost from Phase 4)  │
   │  • Tier 1 Latent Graph (CALG) │               │  • Unaltered input/output     │
   │  • Tier 2 Genetic Search      │               │  • Computes r0 and τ(x0)      │
   │  • Static ASP Verification    │               │  • Identical 80/20 test split │
   └───────────────────────────────┘               └───────────────────────────────┘
```

### Component Interactions & Modularity
- **Decoupled Invocation:** Sec-CARE imports the trained `RiskClassifier` and dataset scalers from `CARE-LG/experiment_final/src/` strictly as read-only artifacts.
- **Oracle Independence:** The risk oracle $f(x)$ is unchanged. It serves as the decision boundary judge: a multi-stage plan is valid if and only if the final state satisfies $f(x_K) < \tau(x_0)$.
- **Parallel Baseline Execution:** The original CARE-LG pipeline executes independently; its results are cached in `CARE-LG/experiment_final/results/tables/` and compared head-to-head against Sec-CARE without any code collision.

---

# 2. Mathematical Specification

### A. Structural Causal Equations (SCM)
Let $x \in \mathbb{R}^D$ be a patient vector partitioned into:
- Exogenous demographics: $U_{\text{demo}} = \{\text{Age}, \text{Sex}, \text{Race}\}$
- Baseline comorbidity indicators: $Z = \{Z_{\text{DM}}, Z_{\text{CKD}}, Z_{\text{HTN}}, Z_{\text{Smk}}\}$
- Mutable biomarkers: $X = \{\text{BMI}, \text{SBP}, \text{DBP}, \text{TC}, \text{HDL}, \text{HbA1c}\}$
- Treatment assignment: $A = (A_{\text{Life}}, A_{\text{Pharm}})$

Under an Additive Noise Model (ANM), the biological mechanisms are formalized as:
$$\begin{aligned}
\text{BMI} &= f_{\text{BMI}}(U_{\text{demo}}, A_{\text{Life}}) + \epsilon_{\text{BMI}} \\
\text{SBP} &= f_{\text{SBP}}(U_{\text{demo}}, Z, \text{BMI}, A_{\text{Pharm}}, A_{\text{Life}}) + \epsilon_{\text{SBP}} \\
\text{DBP} &= f_{\text{DBP}}(U_{\text{demo}}, Z, \text{BMI}, \text{SBP}, A_{\text{Pharm}}, A_{\text{Life}}) + \epsilon_{\text{DBP}} \\
\text{TC}  &= f_{\text{TC}}(U_{\text{demo}}, Z, A_{\text{stat}}, A_{\text{Life}}) + \epsilon_{\text{TC}} \\
\text{HDL} &= f_{\text{HDL}}(U_{\text{demo}}, \text{BMI}, A_{\text{Life}}) + \epsilon_{\text{HDL}} \\
\text{HbA1c} &= f_{\text{HbA1c}}(U_{\text{demo}}, Z, \text{BMI}, A_{\text{DM}}, A_{\text{Life}}) + \epsilon_{\text{HbA1c}}
\end{aligned}$$
where $\epsilon = (\epsilon_{\text{BMI}}, \dots, \epsilon_{\text{HbA1c}}) \sim P(\epsilon)$ denotes exogenous latent biological variations.

### B. Pearlian Abduction-Action-Prediction Semantics
For a query patient with baseline features $x_0$ and observed treatments $A_0$:
1. **Abduction:** The patient-specific latent background noise $\hat{\epsilon}$ is uniquely determined by inverting the structural equations:
   $$\hat{\epsilon}_j = x_{0, j} - f_j(\text{Parents}(X_j), A_{0, j})$$
2. **Action:** A set of clinical interventions $\mathcal{A} = (a_1, \dots, a_K)$ is enacted via Pearl's $do$-operator:
   $$do(A = a)$$
   which replaces the natural treatment assignment functions with fixed interventions $a$.
3. **Prediction:** Under intervention $a$, the counterfactual biomarker vector $x'$ is computed deterministically given $\hat{\epsilon}$:
   $$x'_j = f_j(\text{Parents}(X'_j), a_j) + \hat{\epsilon}_j$$

### C. Sequential State Transitions
Cardiovascular care is modeled across $K=3$ discrete clinical encounter stages:
- $k=0$: Baseline encounter ($t = 0$ months)
- $k=1$: 12-week review ($t = 3$ months)
- $k=2$: 24-week review ($t = 6$ months)
- $k=3$: 52-week consolidation ($t = 12$ months)

The state at stage $k \in \{1, \dots, K\}$ evolves according to:
$$x_k = x_{k-1} + \Delta x(x_{k-1}, a_k; \hat{\epsilon})$$
where $\Delta x$ represents the stage-specific causal biomarker delta produced by intervention $a_k$ under the abducted background profile $\hat{\epsilon}$.

### D. Optimization Objective
Sec-CARE solves a constrained multi-objective sequential optimization problem:
$$\min_{\mathcal{A} = (a_1, \dots, a_K)} \sum_{k=1}^K \left[ \text{Effort}(a_k) + \lambda_{\text{smooth}} \|x_k - x_{k-1}\|_{1,\text{MAD}} + \lambda_{\text{sparse}} \|x_k - x_{k-1}\|_0 \right]$$
subject to:
1. **Target Risk Reachability:**
   $$f_{\text{oracle}}(x_K) < \tau(x_0) = \min(c_{a(x_0)}, r_0)$$
2. **Temporal ASP Satisfiability:**
   $$\text{ASP\_Verify}(x_0, x_1, \dots, x_K, a_1, \dots, a_K) = \text{SAT}$$
3. **Bounded Biomarker Velocity (Rate of Change):**
   $$|x_{k, j} - x_{k-1, j}| \le \delta_{\max, j} \quad \forall k \in \{1, \dots, K\}, \forall j \in \text{Mutable}$$
4. **Monotonic Non-Worsening:**
   $$x_{k, j} \le x_{k-1, j} + \sigma_j \quad (\text{for features where reduction is desirable})$$
5. **Sequential Escalation Compliance:**
   $$a_1 \subseteq \mathcal{A}_{\text{Life}}, \quad a_2 \subseteq a_1 \cup \mathcal{A}_{\text{SingleDrug}}, \quad a_3 \subseteq a_2 \cup \mathcal{A}_{\text{Combo}}$$

### E. Temporal ASP Verification Constraints
Encoded in first-order logic with Answer Set Programming semantics:
$$\begin{aligned}
\text{State Floor:} & \quad \leftarrow \text{val}(K, \text{sbp}, V), V < 90000. \\
& \quad \leftarrow \text{val}(K, \text{dbp}, V), V < 60000. \\
& \quad \leftarrow \text{val}(K, \text{hba1c}, V), V < 5500, \text{concept}(\text{"E11"}). \\
\text{Velocity Bound:} & \quad \leftarrow \text{delta}(K, \text{sbp}, D), D > 25000. \\
& \quad \leftarrow \text{delta}(K, \text{tc}, D), D > 80000. \\
\text{DDI Invariant:} & \quad \leftarrow \text{action}(K, \text{"acei"}), \text{action}(K, \text{"arb"}). \\
& \quad \leftarrow \text{action}(K, \text{"statin"}), \text{action}(K, \text{"gemfibrozil"}). \\
\text{Contraindication:} & \quad \leftarrow \text{action}(K, C), \text{contra}(C, N), \text{patient\_concept}(N).
\end{aligned}$$

### F. Infeasibility Certification
An exhaustive certificate of infeasibility (Tier 3) is emitted if and only if the search space of allowed interventions $\mathcal{A}_{\text{allowed}}(x_0)$ satisfies:
$$\forall \mathcal{A} \in \mathcal{A}_{\text{allowed}}(x_0): \quad \left( f_{\text{oracle}}(x_K(\mathcal{A})) \ge \tau(x_0) \right) \lor \left( \text{ASP\_Verify}(\mathcal{A}) = \text{UNSAT} \right)$$
The certificate outputs:
1. The model ceiling threshold: $r_{\min} = \min_{\mathcal{A}} f_{\text{oracle}}(x_K(\mathcal{A}))$;
2. The closest admissible trajectory miss with its active blocking rules.

---

# 3. Dataset and Experiment Protocol

### A. Exact Capabilities of NHANES (1999–2023)
To uphold strict academic integrity, we explicitly delineate what NHANES supports and what it does not:

| Analysis Type | Supported by NHANES? | Methodological Formulation | Scientific Boundaries / Disclaimers |
| :--- | :---: | :--- | :--- |
| **Cross-Sectional SCM Identification** | **YES** | Parameterize $f_{\text{SCM}}$ on unconfounded covariate strata using G-computation and IPW on the $N=32,786$ pooled cohort. | Identifies population-level counterfactual response distributions; assumes conditional exchangeability. |
| **Cross-Sectional Causal Recourse** | **YES** | Generate patient-specific multi-stage counterfactual states $x_1, x_2, x_3$ using abducted $\hat{\epsilon}$. | Demonstrates mathematical reachability and biological consistency under the SCM. |
| **Mortality Association Analysis** | **YES** | Match high-risk participants who naturally meet the recommended recourse biomarker targets vs those who do not; compute Hazard Ratios ($HR$) using Cox PH on 2019 Linked Mortality Files ($N=24,518$; $1,329$ CVD deaths). | **STRICT DISCLAIMER:** This is an *observational survival association*. It demonstrates that patients with the target profile experience lower real-world mortality, but **DOES NOT** prove that intervening on an individual causes that mortality reduction (due to potential unmeasured confounding and lack of randomized assignment). |
| **Sequential Trajectory Validation** | **NO** | Tracking the *same individual's* intermediate biomarker transitions over 12, 24, and 52 weeks. | **NHANES CANNOT DO THIS.** Each NHANES cycle measures a distinct, cross-sectional cohort. There are zero repeated biomarker measurements over time for any participant. |

### B. Secondary Longitudinal Dataset Specification
To validate actual intermediate biomarker trajectories, Sec-CARE incorporates a secondary longitudinal evaluation:
- **Designated Cohort:** **Framingham Heart Study (FHS) Offspring Cohort (Exams 1–8, $N=5,124$).**
  - *Data Structure:* Prospective panel with repeat clinic examinations every 4 years spanning 30+ years.
  - *Validation Protocol:* For participants initiating antihypertensive or lipid-lowering therapy at Exam $t$, compare Sec-CARE's predicted counterfactual state $x_1$ against the patient's actual recorded biomarker state at Exam $t+1$.
- **Open Benchmark Contingency:** If formal dbGaP data access takes several months, we utilize an open longitudinal primary care simulation benchmark (**Synthea-CVD Longitudinal Cohort**, $N=10,000$ synthetic patient panels with 3-month follow-up visits) to validate trajectory mechanics, while reserving NHANES for all primary headline results.

---

# 4. Baseline Preservation

To guarantee 100% independent reproducibility:
1. **Zero Modification Rule:** The entire original CARE-LG codebase in [`CARE-LG/src/`](file:///C:/AI_Research/CARE-LG/src/) and [`CARE-LG/experiment_final/`](file:///C:/AI_Research/CARE-LG/experiment_final/) remains completely read-only and frozen.
2. **Independent Namespace:** All new code is contained within the root-level package `sec_care/`.
3. **Unified Execution Interface:** A top-level runner `scripts/run_comparison_benchmark.py` will execute both pipelines side-by-side on identical test sets across identical seeds (0–4):
   - Arm 0: Original CARE-LG Tier 1 (Latent Graph Dijkstra + SRA)
   - Arm 1: Original CARE-LG Tier 2 (Guided GA)
   - Arm 2: Original Baselines (PACE-style, C-CHVAE, Reachable Set)
   - Arm 3: Sec-CARE (Multi-Stage Causal SCM + Temporal ASP)
4. **Separate Output Directories:** Baseline results remain in `CARE-LG/experiment_final/results/tables/`; Sec-CARE results are written to `results_seccare/tables/`.

---

# 5. Software Architecture

### A. Python Package Directory Structure
```
C:\AI_Research\
├── CARE-LG\                      <--- 100% FROZEN ORIGINAL REPOSITORY
│   ├── src\
│   └── experiment_final\
│
├── sec_care\                     <--- NEW INDEPENDENT EXTENSION PACKAGE
│   ├── __init__.py
│   ├── config.yaml               <--- Sec-CARE hyperparameters and stage definitions
│   │
│   ├── scm\                      <--- Causal Modeling Module
│   │   ├── __init__.py
│   │   ├── dag.py                <--- NetworkX representation of clinical DAG
│   │   ├── structural_eqs.py     <--- Fitted semi-parametric SCM equations
│   │   ├── abduction.py          <--- Exogenous noise inverter (x0 -> epsilon)
│   │   └── counterfactual.py     <--- Interventional forward simulator
│   │
│   ├── knowledge\                <--- Validated Clinical Rules & DDIs
│   │   ├── __init__.py
│   │   ├── ontology.py           <--- ICD-10-CM graph parser (clean interface)
│   │   ├── guidelines_validated.csv <--- Validated ACC/AHA, ADA, KDIGO rules
│   │   ├── ddi_matrix.csv        <--- Drug-Drug Interaction table
│   │   └── rules_temporal.lp     <--- Temporal Clingo Answer Set Program
│   │
│   ├── planner\                  <--- Sequential Planning & Trajectory Engine
│   │   ├── __init__.py
│   │   ├── actions.py            <--- Intervention classes, doses, effect sizes
│   │   ├── escalation.py         <--- Clinical escalation logic (lifestyle -> drug)
│   │   └── sequential_search.py  <--- Multi-stage forward tree search
│   │
│   ├── verifier\                 <--- Neurosymbolic Verification Engine
│   │   ├── __init__.py
│   │   ├── temporal_clingo.py    <--- Python-clingo bridge for temporal logic
│   │   ├── rate_of_change.py     <--- Velocity bound checker
│   │   └── certificate.py        <--- Proof emitter (Tier 1 vs Tier 3)
│   │
│   ├── recourse\                 <--- Three-Tier Recourse Engine
│   │   ├── __init__.py
│   │   ├── tier1_causal.py       <--- Tier 1: Certified Sequential Recourse
│   │   ├── tier2_guided.py       <--- Tier 2: Guided Causal Search
│   │   └── tier3_infeasible.py   <--- Tier 3: Infeasibility & Closest Miss
│   │
│   ├── eval\                     <--- Metrics & Statistical Analysis
│   │   ├── __init__.py
│   │   ├── causal_metrics.py     <--- Joint distribution consistency, LOF
│   │   ├── safety_metrics.py     <--- DDI rate, rate-of-change violation count
│   │   ├── survival_analysis.py  <--- Kaplan-Meier & Cox Proportional Hazards
│   │   └── statistical_tests.py  <--- Wilcoxon-Holm, BCa Bootstrap, E-values
│   │
│   └── reporting\                <--- Clinical Cards & Explainability
│       ├── __init__.py
│       ├── trajectory_card.py    <--- Formatted multi-stage clinical care plan
│       └── html_builder.py       <--- Visual trajectory HTML report
│
└── tests_seccare\                <--- Independent Unit & Integration Test Suite
    ├── test_scm_invertibility.py <--- Verifies abduction-prediction identity
    ├── test_temporal_asp.py      <--- Verifies velocity bounds & DDI vetoes
    ├── test_rule_validation.py   <--- Validates knowledge against medical guidelines
    └── test_baseline_parity.py   <--- Ensures CARE-LG outputs match exactly
```

### B. Core Data Schemas (Dataclasses)

```python
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import numpy as np

@dataclass(frozen=True)
class PatientState:
    """Immutable patient snapshot at discrete stage k."""
    stage: int                          # k in {0, 1, 2, 3}
    time_months: float                  # e.g., 0.0, 3.0, 6.0, 12.0
    features: np.ndarray                # Continuous mutable biomarkers
    active_medications: Tuple[str, ...] # Active drug classes
    model_risk: float                   # Black-box oracle risk f(x)
    icd10_concepts: Tuple[str, ...]     # Inherited diagnosis codes

@dataclass(frozen=True)
class ClinicalAction:
    """A prescribed clinical intervention at stage k."""
    stage: int
    intervention_class: str             # e.g., "lifestyle_dash", "statin_high", "acei"
    escalation_tier: str                # "lifestyle", "single_drug", "combination"
    target_features: Tuple[str, ...]    # Features directly acted upon
    expected_delta: Dict[str, float]    # Pharmacological typical effect bounds

@dataclass
class TrajectoryPlan:
    """Complete multi-stage sequential care pathway."""
    patient_id: str
    baseline_state: PatientState
    states: List[PatientState]          # x_0, x_1, ..., x_K
    actions: List[ClinicalAction]       # a_1, a_2, ..., a_K
    tier: int                           # 1 (Certified Real), 2 (Guided), 3 (None)
    asp_certified: bool                 # Verified by rules_temporal.lp
    certificate_details: Dict           # Blocking rules or proof trace
    total_effort_mad: float             # Cumulative L1-MAD effort
    max_step_effort: float              # Peak single-stage effort
```

### C. Testing & Verification Strategy
- **SCM Invertibility Test:** For any baseline $x_0$, verifying $\hat{\epsilon} = x_0 - f(x_0, A_0)$ and $f(x_0, A_0; \hat{\epsilon}) \equiv x_0$ to numerical precision ($< 10^{-7}$).
- **Temporal Invariant Test:** Synthetically injecting an SBP drop $> 25\text{ mmHg}$ or an ACEi+ARB co-prescription and confirming that clingo returns `UNSAT` with $100\%$ determinism.
- **Rule Source Audit:** Automated verification that every row in `guidelines_validated.csv` contains a valid PubMed PMID or DOI pointing to ACC/AHA, ADA, or KDIGO guidelines.

---

# 6. Experimental Blueprint

### A. Core Experiments & Hypotheses Mapping

| Experiment ID | Title / Purpose | Methods Compared | Primary Metrics | Statistical Evaluation Protocol |
| :--- | :--- | :--- | :--- | :--- |
| **EXP-1** | **Causal Biological Consistency** | Sec-CARE vs. CARE-LG Tier 1 vs. CARE-LG Tier 2 vs. C-CHVAE | Joint distribution violation rate; Local Outlier Factor (LOF); Causal DAG likelihood. | Paired Wilcoxon signed-rank test over high-risk patients (5 seeds) with Holm-Bonferroni correction ($\alpha=0.01$). |
| **EXP-2** | **Multi-Stage Sequential Effort** | Sec-CARE (3-Stage) vs. Static Recourse (1-Stage One-Shot) | Peak single-stage effort ($\max_k \|\Delta x_k\|_{1,\text{MAD}}$); Cumulative MAD-$L_1$; Sparsity ($L_0$). | Paired difference $t$-test; 95% BCa percentile bootstrap confidence intervals (2,000 resamples). |
| **EXP-3** | **Temporal Safety & DDI Prevention** | Sec-CARE vs. Baselines | Rate of adverse biomarker velocity violations; Drug-Drug Interaction (DDI) occurrences. | Exact violation counts (Target: strictly 0 violations in Sec-CARE). |
| **EXP-4** | **Model Retraining Robustness** | Sec-CARE vs. CARE-LG Tier 1 vs. Tier 2 | Validity retention rate under oracle retraining with new seeds (0–4). | McNemar's test for paired binary proportions across retrained models. |
| **EXP-5** | **Observational Survival Concordance** | Patients meeting Sec-CARE target vs. Non-recourse high-risk peers | Hazard Ratio ($HR$) for 10-year CVD mortality; Kaplan-Meier survival curves. | Multivariable Cox Proportional Hazards regression adjusting for baseline age, sex, and comorbidities; E-value calculation. |

### B. Full Factorial Ablation Matrix
We isolate every individual mechanism via a $2^4$ factorial ablation study over pooled NHANES:
1. **Ablation A (SCM Removal):** Replace SCM abduction with linear unconstrained feature shifts (evaluates value of causal equations).
2. **Ablation B (Static Collapse):** Force $K=1$ instantaneous transition instead of 3-stage sequential titration (evaluates temporal effort distribution).
3. **Ablation C (Temporal ASP Removal):** Disable `rules_temporal.lp` and rely only on heuristic post-filtering (evaluates formal safety guarantees).
4. **Ablation D (No Escalation Ordering):** Allow immediate combination therapy at Stage 1 without lifestyle trial (evaluates guideline compliance).

### C. Negative & Failure Case Taxonomy
Sec-CARE explicitly diagnoses and categorizes failure cases:
- **Model Ceiling Failure:** Patient baseline risk is so high that even maximal allowable doses of all indicated drugs cannot bring model risk below $\tau(x_0)$.
- **Comorbidity Blockade:** Multi-morbid patients (e.g., severe CKD Stage 5 + Hyperkalemia) where all first- and second-line antihypertensives are contra-indicated.
- **Velocity Preclusion:** Patients whose target risk requires a blood pressure drop greater than the maximum safe velocity allowed within the 52-week clinical horizon.

---

# 7. Implementation Roadmap

We structure the implementation into **six independently testable milestones**. Each milestone has rigorous acceptance criteria and cannot proceed until all unit tests pass.

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ M1: Validated Knowledge Layer & Temporal ASP Program (rules_temporal.lp)              │
└────────────────────────────────────┬───────────────────────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ M2: Clinical SCM Module & Abduction Inversion Engine                                  │
└────────────────────────────────────┬───────────────────────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ M3: Sequential Multi-Stage Trajectory Planner (3-Stage Forward Search)                 │
└────────────────────────────────────┬───────────────────────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ M4: Temporal Neurosymbolic Verifier & Infeasibility Certificate Generator             │
└────────────────────────────────────┬───────────────────────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ M5: Three-Tier Recourse Engine Integration (Sec-CARE Pipeline)                         │
└────────────────────────────────────┬───────────────────────────────────────────────────┘
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ M6: Full Benchmark Execution, Baseline Comparison & Statistical Reporting              │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

### Milestone 1: Validated Knowledge Layer & Temporal ASP Program
- **Objective:** Upgrade heuristic rules into verified clinical knowledge and build the temporal clingo logic program.
- **Inputs:** ACC/AHA 2017, ADA 2024, KDIGO 2024 guideline tables; DrugBank DDI severity tables.
- **Outputs:** `sec_care/knowledge/guidelines_validated.csv`, `sec_care/knowledge/ddi_matrix.csv`, `sec_care/knowledge/rules_temporal.lp`.
- **Files to Create:**
  - `sec_care/knowledge/ontology.py`
  - `sec_care/knowledge/rules_temporal.lp`
  - `tests_seccare/test_temporal_asp.py`
- **Dependencies:** `clingo` (bundled with Python).
- **Tests:** Unit tests injecting contradictory states, rate-of-change violations, and contraindicated DDIs.
- **Acceptance Criteria:** Clingo proves `UNSAT` on 100% of synthetic violation vectors and `SAT` on valid clinical pathways; 0 heuristic citations remain.

---

### Milestone 2: Clinical Structural Causal Model (SCM) & Abduction Engine
- **Objective:** Implement the clinical causal DAG, fit structural causal equations on unconfounded baseline NHANES strata, and build the noise abduction inverter.
- **Inputs:** `CARE-LG/data/nhanes_real_full.csv` (unaltered training split).
- **Outputs:** Fitted SCM weights, abduction engine, and counterfactual prediction functions.
- **Files to Create:**
  - `sec_care/scm/dag.py`
  - `sec_care/scm/structural_eqs.py`
  - `sec_care/scm/abduction.py`
  - `sec_care/scm/counterfactual.py`
  - `tests_seccare/test_scm_invertibility.py`
- **Dependencies:** `numpy`, `scipy`, `scikit-learn`.
- **Tests:** Invertibility identity test ($\|f_{\text{SCM}}(x_0, A_0; \hat{\epsilon}) - x_0\|_\infty < 10^{-7}$).
- **Acceptance Criteria:** SCM achieves exact mathematical reconstruction on all $N=32,786$ participants; forward predictions respect pharmacological directional bounds.

---

### Milestone 3: Sequential Multi-Stage Recourse Planner
- **Objective:** Implement the discrete $K$-stage forward search algorithm mapping baseline states through sequential clinical encounters ($k \in \{0, 1, 2, 3\}$).
- **Inputs:** Patient state $x_0$, abducted noise $\hat{\epsilon}$, intervention action space.
- **Outputs:** Candidate sequential trajectory plans $(a_1, x_1) \to (a_2, x_2) \to (a_3, x_3)$.
- **Files to Create:**
  - `sec_care/planner/actions.py`
  - `sec_care/planner/escalation.py`
  - `sec_care/planner/sequential_search.py`
  - `tests_seccare/test_planner_escalation.py`
- **Dependencies:** Python standard library, `numpy`.
- **Tests:** Verify that Stage 1 strictly enforces lifestyle interventions; verify that monotherapy precedes combination therapy.
- **Acceptance Criteria:** Planner explores candidate trees in $< 200\text{ ms}$ per patient without memory leaks.

---

### Milestone 4: Temporal Neurosymbolic Verifier & Certificate Generator
- **Objective:** Bridge Python candidate trajectory plans to `rules_temporal.lp` via clingo to emit formal safety certificates.
- **Inputs:** Candidate trajectory plans from Milestone 3.
- **Outputs:** Certified valid trajectories (Tier 1), or exhaustive proof of infeasibility (Tier 3).
- **Files to Create:**
  - `sec_care/verifier/temporal_clingo.py`
  - `sec_care/verifier/rate_of_change.py`
  - `sec_care/verifier/certificate.py`
  - `tests_seccare/test_verifier_certificates.py`
- **Dependencies:** `clingo`.
- **Tests:** Exhaustive tree search verification on known infeasible test patients.
- **Acceptance Criteria:** Zero false certifications; exact agreement between Python NumPy bounds and Clingo logical solver.

---

### Milestone 5: Three-Tier Recourse Engine Integration
- **Objective:** Assemble SCM, Planner, and Verifier into the unified `Sec-CARE` execution pipeline.
- **Inputs:** Test patients from pooled NHANES seeds 0–4.
- **Outputs:** Complete recourse assignments across Tier 1, Tier 2, and Tier 3 with traceable explanation cards.
- **Files to Create:**
  - `sec_care/recourse/tier1_causal.py`
  - `sec_care/recourse/tier2_guided.py`
  - `sec_care/recourse/tier3_infeasible.py`
  - `sec_care/recourse/tiered_engine.py`
  - `tests_seccare/test_end_to_end_pipeline.py`
- **Dependencies:** Modules from Milestones 1–4.
- **Tests:** End-to-end execution on 100 test patients across all tiers.
- **Acceptance Criteria:** Every high-risk patient receives either a certified multi-stage plan or an honest certificate of infeasibility; zero unhandled exceptions.

---

### Milestone 6: Experimental Benchmarking, Baseline Comparison & Statistical Reporting
- **Objective:** Run full benchmarking suite across 5 random seeds comparing Sec-CARE against frozen CARE-LG baselines; generate tables, figures, and statistical tests.
- **Inputs:** Pooled NHANES test cohorts (Seeds 0–4).
- **Outputs:** CSV tables, figures, HTML report, LaTeX summary tables, and survival analysis models.
- **Files to Create:**
  - `sec_care/eval/causal_metrics.py`
  - `sec_care/eval/safety_metrics.py`
  - `sec_care/eval/survival_analysis.py`
  - `sec_care/eval/statistical_tests.py`
  - `sec_care/reporting/html_builder.py`
  - `scripts/run_comparison_benchmark.py`
- **Dependencies:** `pandas`, `statsmodels`, `scipy`, `lifelines` (or custom KM).
- **Tests:** Paired Wilcoxon signed-rank tests with Holm correction; Cox PH survival modeling.
- **Acceptance Criteria:** Full automated generation of all 5 experimental benchmarks with reproducible seeds; zero overwrite of original CARE-LG tables.

---

# STOP & CHECKPOINT NOTICE

In strict accordance with your mandate:
> *"STOP after producing the architecture, mathematical specification and experimental blueprint. Wait for my approval."*

Execution is completely halted. No code has been implemented, and no files in the repository have been modified.

### Recommended Next Step:
Upon your approval of this architectural blueprint and roadmap, we will proceed to **Milestone 1** (building the validated clinical knowledge tables and temporal Answer Set Programming engine in `sec_care/knowledge/`).