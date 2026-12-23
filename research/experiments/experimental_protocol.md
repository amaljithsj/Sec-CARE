# Experimental Design & Evaluation Protocol
**Project:** Sec-CARE Research Extension  
**Date:** November 2026  
**Status:** Approved Experimental Specification (Pre-Implementation)

---

## 1. Research Hypotheses

Sec-CARE formulates four prespecified, falsifiable research hypotheses:

- **Hypothesis 1 ($H_1$ — Feasibility & Guideline Admissibility):**  
  *Claim:* Sequential, trial-anchored causal recourse achieves a statistically significant increase in clinically admissible recourse paths compared to CARE-LG and standard baselines, eliminating static single-step jumps and reducing the 41.3% female recourse gap to $< 5.0\%$.  
  *Evaluation:* Paired McNemar tests on recourse validity across male vs. female cohorts ($\alpha = 0.01$).

- **Hypothesis 2 ($H_2$ — Off-Target Biomarker Preservation):**  
  *Claim:* Structural causal intervention preserves non-targeted physiological biomarkers on the empirical data manifold significantly better than unconstrained latent-space gradient perturbations in CARE-LG (measured via Local Outlier Factor 95th-percentile calibration).  
  *Evaluation:* Wilcoxon signed-rank test on LOF plausibility scores ($\alpha = 0.01$).

- **Hypothesis 3 ($H_3$ — Exhaustive Infeasibility Certification):**  
  *Claim:* When a patient cannot achieve the target 10-year risk reduction within guideline constraints, temporal ASP in Clingo proves `UNSAT` with 100% mathematical soundness over the finite action space, providing an interpretable certificate of infeasibility that static shortest-path heuristics cannot guarantee.

- **Hypothesis 4 ($H_4$ — Longitudinal Robustness under Stochastic Uncertainty):**  
  *Claim:* Recourse trajectories identified by Sec-CARE maintain a certified target risk reduction probability $\mathbb{P}(\mathcal{R}(\mathbf{x}_3) \le \tau) \ge 0.85$ across the prespecified longitudinal sensitivity spectrum $\rho \in [0.0, 0.75]$ and individual treatment response bounds $\sigma_{\text{ITR}} \in [0.0, 2.5]\text{ mmHg}$.

---

## 2. Dataset Provenance & Cohort Definition

### 2.1 Audited NHANES Pooled Cohort
Sec-CARE uses the exact NHANES dataset harmonized by the CARE-LG authors across 10 continuous survey cycles (1999–2018):
- **Raw Pooled NHANES Cohort:** $N = 32,786$ participants (cycles 1999–2018).
- **Public-Use Mortality Linked Cohort:** $N = 24,518$ participants (cycles 1999–2016).
  - All-cause deaths: 4,544 deaths.
  - Cardiovascular (CVD) deaths: 1,329 deaths.
  - Follow-up duration: Up to 220 months (median $\approx 120$ months).

### 2.2 Resolution of the 2017–March 2020 Mortality Linkage
- **CDC Public-Use LMF Audit:** Direct verification of the official CDC FTP directory (`ftp.cdc.gov/pub/health_statistics/nchs/datalinkage/linked_mortality/`) confirmed that `NHANES_2017_2020_MORT_2019_PUBLIC.dat` **does not exist as a public-use file**.
- **Restricted-Use Status:** The CDC 2022 Linked Mortality File for the 2017–March 2020 Pre-Pandemic cycle (`P_` files) is restricted-use only, accessible strictly through an approved application at an NCHS Research Data Center (RDC).
- **Scientific Protocol:** To maintain 100% open-science reproducibility without unverified claims, all survival and mortality calibrations in Sec-CARE are locked strictly to the **verified public-use cohort ($N = 24,518$, cycles 1999–2016)**.

---

## 3. Comparative Baselines & Benchmark Suite

Sec-CARE is benchmarked against four representative recourse paradigms:
1. **CARE-LG (Original):** The frozen baseline system utilizing VAE latent projection, CALG Riemannian metric tensor distances, and static Clingo rules.
2. **DiCE (Diverse Counterfactual Explanations; Mothilal et al., 2020):** Optimization-based counterfactual generator optimizing distance, diversity, and sparsity.
3. **FACE (Feasible and Actionable Counterfactual Explanations; Poyiadzi et al., 2020):** Density-based path-following over nearest-neighbor graphs.
4. **Growing Spheres (Laugel et al., 2018):** Heuristic hypersphere expansion searching for decision boundary crossings.

---

## 4. Quantitative Evaluation Metrics

1. **Recourse Validity Rate ($\%$):** Proportion of high-risk patients ($\text{PCE} \ge 7.5\%$) for whom a valid recourse trajectory is found that lowers risk below the target threshold ($\text{PCE} < 7.5\%$).
2. **Path Plausibility (Local Outlier Factor, LOF):** Proportion of sequential intermediate and terminal points that fall within the 95th-percentile LOF boundary of the empirical NHANES population.
3. **Guideline Stepped-Care Compliance ($\%$):** Percentage of generated paths that strictly obey 2025 AHA/ACC stepped escalation, drug persistence, and contraindication constraints.
4. **Demographic Recourse Disparity:** Absolute difference in recourse validity rate between biological sexes:
   $$\Delta_{\text{sex}} = \left| \text{Validity}_{\text{male}} - \text{Validity}_{\text{female}} \right|$$
5. **Computational Latency (seconds):** Total wall-clock time required to generate recourse or certify infeasibility per patient.

---

## 5. Statistical Analysis & Testing Plan

1. **Validity Comparison:** Two-sided paired McNemar tests comparing Sec-CARE against CARE-LG on the paired cohort ($N = 24,518$).
2. **Plausibility & Distance:** Wilcoxon signed-rank tests for continuous score comparisons.
3. **Multiple Testing Correction:** Bonferroni-Holm adjustment across all secondary subgroup comparisons.
4. **Sensitivity Curves:** Reporting recourse success probability as a continuous function over $\rho \in [0.0, 0.75]$ and $\sigma_{\text{ITR}} \in [0.0, 2.5]\text{ mmHg}$.

---

## 6. Methodological Boundary

**Explicit Disclosure:** Sec-CARE generates simulated sequential recourse trajectories grounded in clinical trial efficacy meta-analyses. While the baseline population distributions and mortality calibrations are derived from NHANES, Sec-CARE **does not claim that NHANES contains observed longitudinal intervention trajectories**. Longitudinal trajectory validity is validated against published trial distributions, and this distinction must be clearly documented in the research manuscript.

---

## 7. Open / Unresolved Protocol Discrepancies (Deferred to Pre-Milestone-6)

The following differences between this summary document and [phase9_2_scientific_validation.md](file:///C:/AI_Research/research/phases/phase9_2_scientific_validation.md#L279-L290) are **explicitly recorded as OPEN** and must not be treated as settled until reconciled before Milestone 6 (benchmark execution):
1. **Baseline Comparator Set:** `DiCE`, `FACE`, `Growing Spheres` (Section 3 above) vs. `C-CHVAE` and `CARE-LG Tier 1 / Tier 2` (`phase9_2` `EXP-1`).
2. **NHANES Max Follow-Up Duration:** Section 2.1 above states "Up to 220 months (median $\approx 120$ months)" whereas `phase9_2` Cycle 1999–2000 table reports `240` months max follow-up; verify exact max `PERMTH_EXM` / `PERMTH_INT` from the underlying disk file prior to `EXP-5`.
3. **Experiment Matrix Coverage:** Align `EXP-1` through `EXP-5` (including `EXP-3` safety velocity counts, `EXP-4` oracle retraining stability across seeds 0–4, and `EXP-5` observational Cox PH + VanderWeele-Ding E-value).
