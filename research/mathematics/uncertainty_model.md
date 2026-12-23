# Multi-Source Uncertainty Model & Sensitivity Parameterization
**Project:** Sec-CARE Research Extension  
**Date:** November 2026  
**Status:** Approved Mathematical Specification (Pre-Implementation)

---

## 1. Motivation & Paradigm Shift from CARE-LG

Baseline CARE-LG operated under a purely deterministic assumption: if a patient navigates to a counterfactual profile $\mathbf{x}^*$ on the latent data manifold, their risk reduction is assumed to occur with 100% certainty.

In real-world clinical medicine, patient trajectories are subject to multiple independent stochastic processes:
1. Equipment calibration and measurement noise,
2. Day-to-day and circadian biological fluctuations,
3. Individual biological response heterogeneity, and
4. Behavioral variability in medication adherence.

Sec-CARE introduces an explicit **multi-source uncertainty model** that propagates stochastic disturbances across sequential stages and certifies recourse plans with confidence guarantees:
$$\mathbb{P}\left(\mathcal{R}(\mathbf{x}_3) \le \tau\right) \ge 1 - \delta$$

---

## 2. Four-Way Variance Decomposition

Total observed variability in biomarker change across clinical visits decomposes into four distinct variance components:
$$\sigma_{\text{total}}^2 = \underbrace{\sigma_{\text{meas}}^2 + \sigma_{\text{bio}}^2}_{\text{Within-Subject Variation}} + \underbrace{\sigma_{\text{ITR}}^2}_{\text{Biological Heterogeneity}} + \underbrace{\sigma_{\text{adh}}^2}_{\text{Behavioral Fidelity}}$$

```mermaid
flowchart TD
    A["Total Stage Variance: sigma_total^2 = 30.74 (sigma = 5.54 mmHg)"]
    A --> B["Measurement Error (sigma_meas^2 = 12.25)"]
    A --> C["Biological Variation (sigma_bio^2 = 9.00)"]
    A --> D["Individual Treatment Response (sigma_ITR^2 = 3.24)"]
    A --> E["Adherence Variation (sigma_adh^2 = 6.25)"]
    B --> F["Sphygmomanometer cuff & observer error (3.5 mmHg)"]
    C --> G["Circadian & somatic short-term noise (3.0 mmHg)"]
    D --> H["Senn (2016) Treatment-by-Patient Interaction (1.8 mmHg)"]
    E --> I["Real-world pill-taking fidelity (2.5 mmHg)"]
```

### 2.1 Measurement Error ($\sigma_{\text{meas}}$)
- **Clinical Etiology:** Sphygmomanometer cuff fit, observer digit preference, auscultatory vs. oscillometric variation, laboratory assay calibration.
- **Empirical Grounding:** Well-established in hypertension measurement literature (Pickering et al., *Circulation* 2005; 111:697–716).
- **Standard Parameter:** $\sigma_{\text{meas}} = 3.5\text{ mmHg}$ for SBP; $\sigma_{\text{meas, TC}} = 8.0\text{ mg/dL}$ for Total Cholesterol.

### 2.2 Short-Term Biological Noise ($\sigma_{\text{bio}}$)
- **Clinical Etiology:** Autonomic tone, caffeine/dietary intake, sleep quality, circadian rhythms, acute psychological stress.
- **Empirical Grounding:** Repeat 24-hour ambulatory blood pressure monitoring studies demonstrate substantial within-subject biological noise.
- **Standard Parameter:** $\sigma_{\text{bio}} = 3.0\text{ mmHg}$ for SBP; $\sigma_{\text{bio, TC}} = 6.0\text{ mg/dL}$ for Total Cholesterol.

### 2.3 Individual Treatment Response ($\sigma_{\text{ITR}}$) & Grounding in Stephen Senn (2016)
- **Citation:** Senn S. Mastering variation: variance components and personalized medicine. *Stat Med*. 2016; 35(7):978–1003. doi:10.1002/sim.6739.
- **Senn's Core Finding:** Through repeated crossover trials ($A_1, B_1, A_2, B_2$), Senn proved that what clinicians often label as distinct biological "responders" and "non-responders" is overwhelmingly an artifact of within-patient biological variation and measurement error ($\sigma_{\text{within}}^2 = \sigma_{\text{meas}}^2 + \sigma_{\text{bio}}^2$), rather than stable individual treatment-by-patient interactions.
- **Crucial Classification in Sec-CARE:**
  The value **$1.8\text{ mmHg}$ is NOT an empirically identified, universally invariant biological parameter**. Cross-sectional NHANES data contains zero repeated measures and cannot identify $\sigma_{\text{ITR}}$.  
  Therefore, $\sigma_{\text{ITR}}$ is formally classified as an **assumed sensitivity parameter**. Recourse plans are audited over the sensitivity interval:
  $$\sigma_{\text{ITR}} \in [0.0\text{ mmHg}, 2.5\text{ mmHg}]$$
  with $1.8\text{ mmHg}$ used as an illustrative reference value.

### 2.4 Adherence Variability ($\sigma_{\text{adh}}$)
- **Clinical Etiology:** Real-world missed doses, timing irregularity, prescription refill delays.
- **Classification:** An **assumed behavioral parameter** modeled as $\sigma_{\text{adh}} \in [0.0\text{ mmHg}, 3.0\text{ mmHg}]$ (default $2.5\text{ mmHg}$ in real-world settings; $0.0\text{ mmHg}$ in idealized clinical trials).

### 2.5 Total Stage Standard Deviation
Under reference assumptions:
$$\sigma_{\text{stage, SBP}} = \sqrt{3.5^2 + 3.0^2 + 1.8^2 + 2.5^2} = \sqrt{12.25 + 9.00 + 3.24 + 6.25} = \sqrt{30.74} \approx \mathbf{5.54}\text{ mmHg}$$
$$\sigma_{\text{stage, TC}} \approx \mathbf{12.0}\text{ mg/dL}$$

---

## 3. Longitudinal Autoregressive Persistence $\text{AR}(1)$

Across sequential clinical stages $k \in \{1, 2, 3\}$, stochastic errors are neither completely independent white noise nor static frozen constants. They are modeled as a stationary first-order autoregressive process:
$$\boldsymbol{\epsilon}_k = \rho \boldsymbol{\epsilon}_{k-1} + \sqrt{1 - \rho^2} \boldsymbol{\nu}_k, \quad \boldsymbol{\nu}_k \sim \mathcal{N}\left(\mathbf{0}, \boldsymbol{\Sigma}_{\text{stage}}\right)$$

### 3.1 Methodological Boundary: NHANES Cross-Sectional Data Limitation
- **The Empirical Reality:** NHANES is a cross-sectional population survey with zero repeated patient visits over time. The longitudinal persistence parameter $\rho$ **cannot be empirically estimated or calibrated from NHANES data**.
- **The Scientific Protocol:** In Sec-CARE, $\rho$ is explicitly designated as a **prespecified sensitivity parameter**. All recourse success guarantees are audited across the spectrum:
  $$\rho \in [0.0, 0.75]$$
  - $\rho = 0.0$: Independent i.i.d. noise across visits (conservative zero persistence).
  - $\rho = 0.50$: Moderate physiological and behavioral persistence (reference model).
  - $\rho = 0.75$: High persistence of individual biological response.

Recourse validity is reported not as a single point estimate, but as a **robustness curve over $\rho \in [0.0, 0.75]$**.
