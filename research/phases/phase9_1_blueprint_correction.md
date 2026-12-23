# Phase 9.1 — Scientific and Technical Blueprint Correction

**To:** Lead Researcher  
**From:** Senior Academic Research Collaborator & Technical Architect  
**Project:** CARE-LG Research Extension — **Sec-CARE**  
**Status:** Comprehensive Scientific Corrections Completed | **Execution Halted for User Review & Sign-Off**  
**State Tracking:** Synchronized in [research-state.md](file:///C:/AI_Research/research-state.md)

---

## Executive Overview of Blueprint Corrections
In accordance with your review, I conducted a forensic audit of the Phase 9 blueprint. We have corrected critical conceptual errors across causal identification, dataset provenance, sequential transition modeling, clinical escalation guidelines, SCM abduction logic, and certification semantics.

Most importantly:
1. **We renounce the claim that causal treatment effects can be identified purely from cross-sectional NHANES regressions.** In cross-sectional data, treatment assignment and biomarker values are observed simultaneously; confounding by indication is severe. Instead, treatment response functions are **anchored in authoritative clinical trial meta-analyses** (e.g., Law et al., 2009; BPLTTC; CTT Collaboration), while NHANES provides the empirical joint distribution of baseline covariates and long-term observational survival follow-up.
2. **We correct the clinical escalation policy.** A rigid "lifestyle-first" policy is clinically contraindicated for high-risk patients. Under the 2017 ACC/AHA and 2024 ADA guidelines, patients with Stage 2 hypertension ($\text{SBP} \ge 140$ or $\text{DBP} \ge 90$) and 10-year $\text{ASCVD} \ge 10\%$ require **immediate concurrent pharmacotherapy alongside lifestyle changes**, and patients with $\text{BP} > 20/10\text{ mmHg}$ above goal require prompt two-drug combination therapy.
3. **We expose the algebraic identity fallacy in SCM abduction testing.** Verifying $\hat{\epsilon} = x_0 - f(x_0, A_0)$ and $f(x_0, A_0; \hat{\epsilon}) \equiv x_0$ is a mathematical tautology ($a - b + b = a$), not a proof of causal validity. Causal plausibility must be evaluated through out-of-distribution density testing and clinical trial consistency.
4. **We correct all dataset claims.** We remove the unsupported claim of an existing "Synthea-CVD 10,000 benchmark," clarifying that Synthea is an open-source tool used to generate an in-house synthetic cohort for trajectory mechanics validation. We document the exact 4–7 year examination intervals of the Framingham Offspring Cohort, acknowledging that it cannot directly validate 12-week outpatient titration.

Below is the complete, scientifically corrected architecture, mathematical specification, and experimental protocol.

---

# 1. Causal Identification Reassessment

### A. The Limits of Cross-Sectional NHANES
In NHANES, each participant is examined once. We observe $(U_{\text{demo}}, Z, X_{\text{obs}}, A_{\text{obs}})$ at a single snapshot in time $t$. 
- **The Confounding by Indication Barrier:** Sicker patients (those with severe chronic vascular disease) are preferentially prescribed medications. In unadjusted NHANES cross-sectional data, adults taking antihypertensives exhibit higher mean systolic blood pressure ($134.2\text{ mmHg}$) than untreated adults ($122.8\text{ mmHg}$).
- **The Timing Failure:** To identify the causal effect of treatment $A$ on outcome $X$ via G-computation or Inverse Probability Weighting (IPW), one requires the **conditional exchangeability assumption**:
  $$X(a) \perp A \mid W$$
  Crucially, $W$ must represent **pre-treatment baseline covariates**. In cross-sectional NHANES, we do not observe pre-treatment blood pressure; we only observe post-treatment blood pressure. Conditioning on post-treatment covariates introduces collider bias or conditions away the treatment effect. Conditioning only on non-treatment covariates leaves baseline disease severity unmeasured.
- **Scientific Conclusion:** **Cross-sectional observational surveys cannot identify causal pharmacological treatment effects without unsupportable assumptions.**

### B. Separation of Predictive, Associational, and Interventional Claims
We establish strict epistemic boundaries across all project claims:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ 1. PREDICTIVE CLAIM (Statistical)                                                      │
│    • Statement: "f_oracle(x') < τ(x0)"                                                 │
│    • Provenance: Black-box classifier mapping feature space to PCE 10-year risk proxy.  │
│    • Meaning: If a patient possessed vector x', the model would output low risk.       │
│    • Validity: Purely statistical mapping; does not imply real-world survivability.     │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ 2. ASSOCIATIONAL CLAIM (Observational Epidemiology)                                    │
│    • Statement: "Patients with feature profile x' have lower 10-year CVD mortality."   │
│    • Provenance: Cox Proportional Hazards regression on NHANES Linked Mortality Files.  │
│    • Meaning: High-risk participants whose biomarkers fall below target levels exhibit │
│      lower observed cardiovascular hazard ratios (HR < 1.0) over 120 months.           │
│    • Strict Disclaimer: Confounding by unmeasured lifestyle/genetics cannot be ruled   │
│      out; this association DOES NOT prove that actively lowering biomarkers causes     │
│      the identical survival trajectory.                                                │
├────────────────────────────────────────────────────────────────────────────────────────┤
│ 3. INTERVENTIONAL CLAIM (Causal Recourse)                                              │
│    • Statement: "Enacting clinical plan A produces post-intervention state x*."        │
│    • Provenance: Structural Causal Model parameterized by randomized trial meta-       │
│      analyses (Law et al. 2009; BPLTTC; CTT Collaboration), NOT cross-sectional data.  │
│    • Meaning: Based on aggregated RCT evidence, prescribed pharmacotherapies produce   │
│      expected physiological reductions within bounded confidence intervals.            │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

### C. Formal Causal Assumptions & Sensitivity Analysis
When evaluating causal recourse under an intervention $do(A = a)$:
1. **Trial-Anchored Effect Invariance:** The conditional causal effect $\mathbb{E}[X_{k} - X_{k-1} \mid do(A_k = a_k), X_{k-1}]$ is bounded by randomized controlled trial (RCT) meta-analytic distributions rather than observational regressions.
2. **Positivity:** Interventions are restricted strictly to guideline-indicated treatments ($P(A=a \mid \text{Indication}) > 0$). Contraindicated combinations have probability zero by clinical design.
3. **Sensitivity to Unmeasured Confounding:** We report the **VanderWeele-Ding E-value** for every recourse recommendation:
   $$\text{E-value} = RR + \sqrt{RR(RR - 1)}$$
   which establishes the minimum relative risk an unmeasured confounder must have with both the intervention and the risk outcome to explain away the predicted clinical benefit.

---

# 2. Dataset Feasibility and Provenance

### A. NHANES Cohort & Mortality Linkage Verification
- **Primary Cohort:** Pooled continuous NHANES across 11 cycles (1999–2000 through August 2021–2023). Total unweighted participants: $N=119,555$.
- **Filtering Protocol:** Complete cases aged 40–79 (the validated Pooled Cohort Equations age range) with valid demographics, body measures (BMX), blood pressure (auscultatory/oscillometric), lipid panel (TCHOL, HDL), glycated hemoglobin (HbA1c), and questionnaire modules (BPQ, DIQ, SMQ) yield exactly **$N=32,786$ participants** (PCE high-risk prevalence: $49.9\%$, $N=16,360$).
- **Linked Mortality Files (LMF):** The NCHS 2019 Public-Use Linked Mortality Files link participants through December 31, 2019. In the CARE-LG harmonized cohort (`DATA_PROVENANCE_pooled.md`), mortality linkage is complete for cycles 1999–2016 ($N=24,518$ participants, $4,544$ all-cause deaths, $1,329$ verified cardiovascular deaths under ICD-10 UCOD codes I00–I09, I11, I13, I20–I51, and I60–I69). Cycles 2017–2020 and 2021–2023 use altered pre-pandemic sequence IDs (`P_` files) that do not match the public 2019 LMF and are treated as right-censored at zero follow-up.

### B. Framingham Heart Study (FHS) Reality Check
- **Offspring Cohort Structure:** $N=5,124$ adult offspring of the original cohort enrolled in 1971.
- **Examination Intervals:**
  - Exam 1: 1971–1975 ($N=5,124$)
  - Exam 2: 1979–1983 ($N=3,863$; 8-year interval)
  - Exam 3: 1983–1987 ($N=3,796$; 4-year interval)
  - Exam 4: 1987–1991 ($N=3,998$; 4-year interval)
  - Exam 5: 1991–1995 ($N=3,799$; 4-year interval)
  - Exam 6: 1995–1998 ($N=3,532$; 3-to-4-year interval)
  - Exam 7: 1998–2001 ($N=3,539$; 3-to-4-year interval)
  - Exam 8: 2005–2008 ($N=3,021$; 6-to-7-year interval)
- **Clinical Mismatch:** Framingham examination cycles occur **every 4 to 7 years**. *They do not measure intermediate 12-week or 24-week drug titration dynamics.* Claiming that Framingham directly validates 12-week clinical recourse transitions is scientifically false.
- **Access Requirements:** Access is governed by NIH NHLBI via dbGaP (Study Accession: `phs000007.v32.p13`) or BioData Catalyst. Requires an institutional IRB-approved protocol, signed Data Use Certification, and NIH Data Access Committee approval.

### C. Synthea Synthetic Cohort Protocol
- **Correction:** There is no standard published "Synthea-CVD 10,000-patient benchmark."
- **In-House Generation Protocol:** We utilize the open-source **Synthea Patient Generator** (Walonoski et al., *JAMIA 2018*, Apache 2.0 license) executed locally in Java. We parameterize Synthea's cardiovascular disease and hypertension modules (`hypertension.json`, `cardiovascular_disease.json`) to generate an in-house simulation cohort of $N=10,000$ synthetic adult patient lifespans with **simulated 3-month and 6-month primary-care encounters**.
- **Role:** This cohort is strictly used to validate the **computational mechanics of the sequential planner and temporal ASP verifier** (e.g., verifying that state transitions, action logging, and rate-of-change checkers function without software deadlocks), **NOT** as empirical evidence of real-world human clinical response.

### D. Dataset-to-Experiment Mapping

| Dataset | Nature | Exact Role in Sec-CARE | What it CAN Validate | What it CANNOT Validate |
| :--- | :--- | :--- | :--- | :--- |
| **Pooled NHANES (1999–2023, $N=32,786$)** | Repeated Cross-Sectional Population Survey | Primary benchmark for baseline risk scoring, cross-sectional recourse reachability, and ablation studies. | Distributional plausibility of baseline profiles; statistical risk reduction under black-box oracles. | Cannot validate intermediate temporal biomarker trajectories ($x(t)$). |
| **NHANES 2019 Linked Mortality ($N=24,518$)** | Right-Censored Survival Registry (120+ mo) | Long-term observational survival association analysis. | Whether individuals matching the recourse profile exhibit lower observed cardiovascular mortality hazard ($HR < 1.0$). | Cannot prove that intervening to change biomarkers causally causes the survival benefit. |
| **In-House Synthea Simulation ($N=10,000$)** | Generated Synthetic Primary Care Records | Trajectory execution mechanics and software integration stress-testing. | Algorithmic state-space traversal; Clingo temporal solver efficiency; sequential escalation logic. | Cannot provide empirical human clinical response evidence. |
| **Framingham Offspring (dbGaP phs000007)** | Multi-Decadal Prospective Panel ($N=5,124$) | Secondary multi-year trajectory benchmark (if access granted). | Long-term multi-year biomarker drift (4-year examination windows). | Cannot validate acute 12-week or 24-week titration intervals. |

---

# 3. Sequential Model and Transition Estimation

### A. Clinical Encounter Structure
In outpatient cardiology, clinical titration is encounter-based:
- **Stage 0 ($t = 0$ weeks):** Initial evaluation and risk stratification.
- **Stage 1 ($t = 12$ weeks / 3 months):** First therapeutic evaluation (assessing lifestyle adoption and initial pharmacotherapy tolerance).
- **Stage 2 ($t = 24$ weeks / 6 months):** Second review (dose titration or addition of a complementary first-line drug class).
- **Stage 3 ($t = 52$ weeks / 12 months):** Annual consolidation (long-term stabilization or escalation to combination therapy).

### B. Pharmacological Grounding of Treatment Transitions
Because neither NHANES nor Framingham provides 12-week observational deltas, treatment transitions are parameterized directly from authoritative clinical trial meta-analyses:

$$\Delta X_k = g_{\text{trial}}(a_k, X_{k-1}) + \eta_k$$

where $\eta_k \sim \mathcal{N}(0, \sigma^2_{\text{trial}})$ reflects documented trial response variance:
1. **Antihypertensive Classes (Standard Dose):**
   - Law et al. (*BMJ 2009*, meta-analysis of 354 randomized trials, $N > 56,000$): Each standard-dose blood pressure-lowering class (Thiazide, Beta-blocker, ACEi, ARB, CCB) reduces SBP by an average of **$9.1\text{ mmHg}$** ($95\%\text{ CI: } 8.8\text{--}9.3$) and DBP by **$5.5\text{ mmHg}$** ($95\%\text{ CI: } 5.4\text{--}5.7$) from a baseline SBP of $150\text{ mmHg}$.
   - Effects are largely additive when combining classes of different mechanisms.
2. **Lipid-Lowering Therapy:**
   - Cholesterol Treatment Trialists' (CTT) Collaboration (*Lancet 2012*, meta-analysis of 26 statin trials, $N > 170,000$): Moderate-intensity statin therapy reduces LDL-C by $30\%\text{ to }49\%$ and Total Cholesterol by approximately **$20\%\text{ to }25\%$**; high-intensity statin therapy reduces Total Cholesterol by **$25\%\text{ to }30\%$**.
3. **Lifestyle Interventions:**
   - 2017 ACC/AHA Hypertension Guidelines (Whelton et al., *JACC 2018*, Table 15):
     - Dietary Approaches to Stop Hypertension (DASH) diet: mean SBP reduction **$11\text{ mmHg}$** in hypertensive adults.
     - Aerobic physical activity ($90\text{--}150\text{ min/week}$): mean SBP reduction **$5\text{ to }8\text{ mmHg}$**.
     - Weight reduction: approximately **$1\text{ mmHg}$ SBP reduction per $1\text{ kg}$ weight lost**.

---

# 4. Clinical Knowledge & Risk-Stratified Escalation

### A. Overturning the "Mandatory Lifestyle-First" Policy
The previous blueprint enforced that Stage 1 must exclusively prescribe lifestyle modifications. **This is clinically dangerous and contradicts established medical guidelines.**

According to the **2017 ACC/AHA/AAPA/ABC/ACPM/AGS/APhA/ASH/ASPC/NMA/PCNA Guideline for High Blood Pressure** (Whelton et al., *JACC 2018*, Section 8.1.2):
- **Stage 1 Hypertension ($\text{SBP } 130\text{--}139$ or $\text{DBP } 80\text{--}89\text{ mmHg}$) with estimated 10-year $\text{ASCVD risk} < 10\%$:** Non-pharmacological therapy alone is recommended with repeat BP evaluation in 3–6 months.
- **Stage 1 Hypertension with estimated 10-year $\text{ASCVD risk} \ge 10\%$:** Non-pharmacological therapy **AND** blood pressure-lowering medication (Class I recommendation) are initiated concurrently.
- **Stage 2 Hypertension ($\text{SBP} \ge 140$ or $\text{DBP} \ge 90\text{ mmHg}$):** Non-pharmacological therapy **AND** blood pressure-lowering medication are initiated concurrently regardless of estimated ASCVD percentage.
- **Severe Stage 2 Hypertension ($\text{SBP} \ge 160$ or $\text{DBP} \ge 100\text{ mmHg}$, or $> 20/10\text{ mmHg}$ above goal):** Prompt initiation of **2 first-line agents of different classes** (Class I recommendation) is indicated.

Similarly, under the **ADA 2024 Standards of Care** (Section 10), adults with Type 2 Diabetes and established cardiovascular disease or multiple risk factors require immediate organ-protective pharmacotherapy (SGLT2 inhibitors or GLP-1 RAs) regardless of lifestyle duration.

### B. Corrected Risk-Stratified Escalation Logic
Sec-CARE's escalation planner is corrected to be dynamically risk-stratified:
1. **Low Baseline Risk ($r_0 < 0.10$ and SBP $< 140$):** Stage 1 enforces lifestyle interventions alone; pharmacotherapy is reserved for Stage 2 if goals are unmet.
2. **High Baseline Risk ($r_0 \ge 0.10$ or SBP $\ge 140$):** Stage 1 initiates lifestyle modifications **concurrently with one first-line medication**.
3. **Very High Baseline Risk ($\text{SBP} \ge 160$ or $\text{SBP} > \text{Target} + 20$):** Stage 1 initiates lifestyle modifications **concurrently with dual combination pharmacotherapy**.

### C. Clinical Justification for Safety Bounds
- **Maximum SBP Velocity Bound ($|\Delta \text{SBP}| \le 25\text{ mmHg}$ per 12-week stage):** Rapid blood pressure reductions exceeding $25\text{ mmHg}$ over short intervals precipitate orthostatic hypotension, syncope, reflex tachycardia, and acute pre-renal azotemia in elderly patients (SPRINT Research Group, *NEJM 2015*; JNC 8).
- **Absolute SBP Floor ($\text{SBP} \ge 90\text{ mmHg}$):** SBP below $90\text{ mmHg}$ defines systemic clinical hypotension and organ hypoperfusion (ACC/AHA 2017).
- **Absolute DBP Floor ($\text{DBP} \ge 60\text{ mmHg}$):** Coronary perfusion occurs during diastole; lowering DBP below $60\text{ mmHg}$ in patients with coronary disease induces myocardial ischemia ("J-curve" phenomenon; Vidal-Petiot et al., *Lancet 2016*).
- **HbA1c Hypoglycemia Floor ($\text{HbA1c} \ge 5.5\%$ in diabetic patients):** Aggressive glucose-lowering driving HbA1c below $5.5\text{--}6.0\%$ in patients on sulfonylureas or insulin triggers severe neuroglycopenia and fatal arrhythmias (ACCORD Study Group, *NEJM 2008*; ADA 2024).

---

# 5. SCM Mathematics and Abduction Integrity

### A. Additive Noise SCM Assumptions
The baseline structural model assumes:
$$X_j = f_j(\text{Parents}(X_j), A_j) + \epsilon_j$$
where:
1. **Causal Sufficiency:** All unobserved common causes are captured within the background error distribution $P(\epsilon)$.
2. **Exogeneity:** $\epsilon_j \perp \text{Parents}(X_j)$.
3. **Invertibility:** For continuous variables under additive noise, the mapping $\epsilon_j = X_j - f_j(\text{Parents}(X_j), A_j)$ is uniquely bijective.

### B. The "Reconstruction Test" Fallacy
In Phase 9, we claimed that verifying:
$$\hat{\epsilon} = x_0 - f(x_0, A_0) \implies f(x_0, A_0) + \hat{\epsilon} = x_0$$
demonstrated "mathematical reconstruction."

**This claim is completely tautological.** Evaluating $f(x) + (x - f(x)) = x$ is an identity of elementary algebra. It proves nothing about:
- Whether $f$ represents the true physical causal mechanism;
- Whether the DAG topology is correct;
- Whether the counterfactual prediction under intervention $do(A = a^*)$ reflects human biology.

### C. Independent Evaluation of Causal Validity
To rigorously evaluate causal validity without tautologies:
1. **Empirical Off-Manifold Testing:** We evaluate whether the counterfactual state $x^*$ lies within the support of the observed population joint distribution using a **Local Outlier Factor (LOF)** estimator trained on unperturbed healthy participants. Counterfactuals with $\text{LOF}(x^*) > 1.5$ are flagged as clinically implausible anomalies.
2. **Biological Correlation Preservation:** We test whether downstream covariances are preserved: e.g., if BMI drops, systolic blood pressure must exhibit concordant directional adjustment. We measure the Frobenius norm error between the empirical covariance matrix $\Sigma_{\text{real}}$ and the counterfactual transition covariance $\Sigma_{\text{CF}}$:
   $$\mathcal{E}_{\text{cov}} = \|\Sigma_{\text{real}} - \Sigma_{\text{CF}}\|_F$$
3. **Trial Concordance Score:** For each continuous biomarker, the predicted delta $\Delta x_j$ under intervention $a$ must lie within the $95\%$ confidence interval reported in the corresponding Cochrane / clinical trial meta-analysis.

---

# 6. Tier-3 Certification and Completeness

### A. The Action Space Must Be Finite
To provide an authentic, mathematically sound certificate of infeasibility:
- The clinical action space $\mathcal{A}$ must be **strictly discrete and finite**:
  - Lifestyle classes: $\mathcal{A}_{\text{Life}} = \{\text{DASH Diet}, \text{Aerobic Exercise}, \text{Weight Reduction}, \text{Smoking Cessation}\}$ (Active/Inactive binary).
  - Medication classes: $\mathcal{A}_{\text{Pharm}} = \{\text{Statin}, \text{ACEi}, \text{ARB}, \text{CCB}, \text{Thiazide}, \text{Metformin}, \text{SGLT2i}, \text{GLP1RA}\}$ (Discrete tiers: $0 = \text{None}, 1 = \text{Standard Dose}, 2 = \text{High Dose}$).
- The planning horizon is strictly bounded to $K=3$ stages.
- The state space transitions deterministically under the trial-anchored response model.

### B. Mathematical Completeness vs. Heuristic Search Failure
We strictly distinguish between heuristic search failure and certified infeasibility:
- **Heuristic Failure ("No Solution Found"):** A stochastic algorithm (e.g., genetic algorithm or gradient search with early stopping) exhausts its iteration budget without discovering a valid point. *This does not prove that no solution exists; a larger budget or different seed might succeed.*
- **Mathematical Infeasibility (Tier-3 Clingo Certificate):** Because the action space $\mathcal{A}$ is finite and discrete, the Clingo Answer Set Programming solver constructs the complete ground program over the $K$-stage search space. When Clingo returns **`UNSAT`**, it represents an **exhaustive mathematical proof** that no combination of allowed, non-contraindicated clinical actions in $\mathcal{A}$ can satisfy the temporal constraints while reaching $f_{\text{oracle}}(x_K) < \tau(x_0)$.

### C. What the Certificate Actually Guarantees
The Tier-3 certificate guarantees:
1. **Exhaustive Discrete Preclusion:** Given the codified action space, the trial-anchored transition equations, and the black-box risk oracle, there exists zero valid paths.
2. **Active Constraint Attribution:** The certificate outputs the exact blocking predicates (e.g., "Contraindicated: Beta-blocker with Asthma J45" or "Physiological Ceiling: Maximum allowable antihypertensive titration achieves minimal risk $r_{\min} = 0.58 > 0.55$").

---

# 7. Corrected Experimental Design

### A. Data Leakage Prevention Protocol
To guarantee strict statistical independence:
1. **80/20 Stratified Outer Split:** Repeated over 5 random seeds (0–4) identical to CARE-LG.
2. **Complete Isolation:**
   - Feature scalers (StandardScaler) are fit **strictly on training folds**.
   - Risk oracles (MLP, XGBoost) are trained **strictly on training folds**.
   - Exogenous noise distributions and baseline SCM parameters are estimated **strictly on training folds**.
   - Test patients ($20\%$) are strictly held out until the final evaluation phase.
3. **Fixed vs. Retrained Components:**
   - **Fixed across all seeds:** The causal DAG topology, the validated clinical knowledge tables (`guidelines_validated.csv`, `ddi_matrix.csv`), and the temporal logic program (`rules_temporal.lp`).
   - **Retrained per seed:** StandardScaler parameters, RiskClassifier neural weights, XGBoost decision trees, and SCM baseline regression weights.

### B. Core Experiments Reassessment

| Exp ID | Revised Objective | Methods Compared | Primary Metrics | Statistical Evaluation Protocol |
| :--- | :--- | :--- | :--- | :--- |
| **EXP-1** | **Biological Joint-Distribution Plausibility** | Sec-CARE vs. CARE-LG Tier 1 vs. CARE-LG Tier 2 vs. C-CHVAE | Local Outlier Factor (LOF); Biological dependency discordance rate; Covariance error $\mathcal{E}_{\text{cov}}$. | Paired Wilcoxon signed-rank tests across high-risk test patients over 5 seeds; Holm-Bonferroni correction ($\alpha = 0.01$). |
| **EXP-2** | **Multi-Stage Sequential Effort Distribution** | Sec-CARE (3-Stage) vs. Static Recourse (1-Stage One-Shot) | Peak single-stage effort ($\max_k \|\Delta x_k\|_{1,\text{MAD}}$); Cumulative MAD-$L_1$; Sparsity ($L_0$). | Paired difference tests; 95% BCa percentile bootstrap confidence intervals (2,000 resamples). |
| **EXP-3** | **Temporal Safety & DDI Invariant Enforcement** | Sec-CARE vs. Baselines | Rate of velocity violations ($|\Delta \text{SBP}| > 25\text{ mmHg}$); Rate of DDI occurrences (ACEi+ARB, Statin+Gemfibrozil). | Exact count enumeration (Sec-CARE target: strictly 0 violations). |
| **EXP-4** | **Stability Under Oracle Model Retraining** | Sec-CARE vs. CARE-LG Tier 1 vs. Tier 2 | Recourse validity retention rate after retraining oracles with new initialization seeds. | McNemar's test for paired binary proportions across retrained models. |
| **EXP-5** | **Observational Long-Term Survival Association** | Patients matching Sec-CARE targets vs. Non-recourse high-risk peers | Hazard Ratio ($HR$) for cardiovascular death on NHANES Linked Mortality Files ($N=24,518$). | Multivariable Cox Proportional Hazards regression adjusting for baseline age, sex, and comorbidities; VanderWeele-Ding E-values. |

---

# 8. Corrected Implementation Roadmap

Implementation is structured into **six modular, independently verifiable milestones**. No repository files are altered; all code resides in the parallel package `sec_care/`.

```
[M1: Validated Knowledge Layer & Temporal Clingo Program]
                          │
                          ▼
[M2: Clinical SCM & Trial-Anchored Transition Module]
                          │
                          ▼
[M3: Risk-Stratified Sequential Planner (3-Stage Search)]
                          │
                          ▼
[M4: Temporal Neurosymbolic Verifier & Certificate Generator]
                          │
                          ▼
[M5: Three-Tier Recourse Pipeline Integration]
                          │
                          ▼
[M6: Benchmarking Suite, Baseline Comparison & Statistical Audit]
```

### Milestone 1: Validated Knowledge Layer & Temporal Clingo Program
- **Objective:** Build the validated clinical tables and temporal Answer Set Programming engine.
- **Inputs:** Authoritative guideline parameters (ACC/AHA 2017, ADA 2024, KDIGO 2024, Law et al. 2009).
- **Outputs:** `sec_care/knowledge/guidelines_validated.csv`, `sec_care/knowledge/ddi_matrix.csv`, `sec_care/knowledge/rules_temporal.lp`.
- **Unit Tests:** `tests_seccare/test_temporal_asp.py` (asserts `UNSAT` on injected ACEi+ARB co-prescriptions, SBP drops $>25\text{ mmHg}$, and floor breaches).
- **Acceptance Criteria:** Clingo solver returns `UNSAT` on 100% of synthetic clinical violations; zero heuristic `verify=1` tags remain.

### Milestone 2: Clinical SCM & Trial-Anchored Transition Module
- **Objective:** Implement the clinical causal DAG, baseline background noise abduction, and trial-anchored transition operators.
- **Inputs:** `CARE-LG/data/nhanes_real_full.csv` (unaltered training split).
- **Outputs:** `sec_care/scm/dag.py`, `sec_care/scm/abduction.py`, `sec_care/scm/transitions.py`.
- **Unit Tests:** `tests_seccare/test_scm_transitions.py` (verifies that forward treatment deltas fall within published RCT meta-analytic confidence intervals).
- **Acceptance Criteria:** Noise abduction computes finite continuous error vectors for 100% of training rows; forward drug responses strictly conform to Law et al. (2009) and CTT (2012) bounds.

### Milestone 3: Risk-Stratified Sequential Planner
- **Objective:** Implement the discrete 3-stage forward search algorithm enforcing risk-stratified escalation.
- **Inputs:** Patient state $x_0$, abducted noise $\hat{\epsilon}$, discrete action space.
- **Outputs:** `sec_care/planner/actions.py`, `sec_care/planner/escalation.py`, `sec_care/planner/tree_search.py`.
- **Unit Tests:** `tests_seccare/test_planner_escalation.py` (verifies that Stage 2 HTN initiates immediate concurrent pharmacotherapy; verifies low-risk patients initiate lifestyle first).
- **Acceptance Criteria:** Tree search evaluates 3-stage trajectory combinations in $< 200\text{ ms}$ per patient without memory growth.

### Milestone 4: Temporal Neurosymbolic Verifier & Certificate Generator
- **Objective:** Connect the sequential planner to `rules_temporal.lp` via the Python-Clingo API to emit formal certificates.
- **Inputs:** Trajectory candidates from Milestone 3.
- **Outputs:** `sec_care/verifier/temporal_clingo.py`, `sec_care/verifier/certificate.py`.
- **Unit Tests:** `tests_seccare/test_certificates.py` (verifies exhaustive discrete proof generation on known infeasible profiles).
- **Acceptance Criteria:** 100% deterministic separation between verified feasible trajectories and certified infeasible cases.

### Milestone 5: Three-Tier Recourse Pipeline Integration
- **Objective:** Assemble SCM, Planner, and Verifier into the end-to-end `Sec-CARE` execution engine.
- **Inputs:** Test patients from pooled NHANES seeds 0–4.
- **Outputs:** `sec_care/recourse/engine.py`, `sec_care/reporting/trajectory_card.py`.
- **Unit Tests:** `tests_seccare/test_end_to_end.py` (evaluates 100 test patients across all three tiers).
- **Acceptance Criteria:** Zero runtime exceptions; every patient receives either a certified sequential plan or an honest certificate of infeasibility.

### Milestone 6: Benchmarking Suite, Baseline Comparison & Statistical Reporting
- **Objective:** Execute full 5-seed comparative benchmarks against frozen CARE-LG baselines; generate tables, figures, and statistical tests.
- **Inputs:** Pooled NHANES test splits (Seeds 0–4) and 2019 Linked Mortality Files.
- **Outputs:** `results_seccare/tables/`, `results_seccare/figures/`, `sec_care/eval/statistical_tests.py`, `sec_care/eval/survival_analysis.py`.
- **Unit Tests:** `tests_seccare/test_benchmark_reproducibility.py`.
- **Acceptance Criteria:** Automated generation of all 5 experiments; Wilcoxon-Holm tests; Cox PH regression; zero modification of original CARE-LG files.

---

# 9. List of Unresolved Scientific Risks

We explicitly record all remaining scientific risks and their mitigation boundaries:

1. **Unmeasured Confounding in Cross-Sectional Data:** Observational data cannot rule out hidden genetic or lifestyle biases.  
   *Boundary / Mitigation:* We state plainly in all outputs that SCM transitions reflect **trial-anchored interventional models**, while NHANES provides baseline covariate distributions. We report VanderWeele-Ding E-values for all recommendations.
2. **Observational Nature of Mortality Validation:** The Linked Mortality Files capture survival under unobserved real-world clinical care, not an experimental trial of Sec-CARE.  
   *Boundary / Mitigation:* We explicitly label mortality findings as **observational associations**, disclaiming that algorithmic recourse alone causes the observed survival benefit.
3. **Discrete Discretization of Clinical Actions:** Real-world pharmacology involves continuous dose titrations.  
   *Boundary / Mitigation:* Sec-CARE models discrete, guideline-recommended doses (standard vs. high dose), which mirrors clinical practice while preserving the finite action space required for mathematical certification.

---

# STOP & CHECKPOINT NOTICE

In strict accordance with your mandate:
> *"STOP after producing the revised blueprint. Wait for my approval before implementation."*

Execution is completely halted. No code has been implemented, and no files in the repository have been modified.

### Action Items for Your Review:
1. **Review Causal Identification Corrections:** Verify the trial-anchored transition model and the separation of predictive, associational, and interventional claims.
2. **Review Clinical Escalation Grounding:** Verify the alignment of Stage 1 concurrent pharmacotherapy with 2017 ACC/AHA and 2024 ADA guidelines.
3. **Inspect State Tracking:** Review the synchronized [research-state.md](file:///C:/AI_Research/research-state.md).
4. **Provide Approval to Proceed:** Upon your sign-off, we will commence Milestone 1 (building the validated clinical knowledge tables and temporal Answer Set Programming engine).