# Phase 10 — Milestone 5 Plan: Uncertainty Propagation and Robustness
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Revision:** 3.1 (final planning revision) · **Status:** **PLANNING ONLY. Awaiting final review and M5 implementation authorization.** No production code was written or changed. M1–M4 are accepted and not reopened. M6 is not started.

> Research software, not for clinical use.
> - M2 effects remain population-average effects conditional on baseline level (`ITE_EQUALS_CONDITIONAL_AVERAGE`). Nothing in this plan is a patient-specific causal response claim.
> - No clinical threshold is introduced: M1 thresholds are used unchanged.
> - Set-based propagation is the default. Probability statements exist only in an optional layer and require explicitly justified distributional assumptions.
> - PCE risk guarantees remain deferred (D-M5-16).

---

## 1. Current representation in M1–M4
| Layer | Uncertainty today |
|---|---|
| **M2** | `Interval(point, low, high)` per stage. **BP:** Law 2003 Table 2 values, Law slopes, the Wald ratio and γ at their CI/range extremes (interval arithmetic; one parameter set shared by all stages via `Interval.__sub__`). **Lipids:** min/max over tier regimens × {STELLAR, FDA label}; no CIs exist |
| **M3** | "Conservative attainment" (SBP₃ upper envelope ≤ target) as one ranking criterion. M1 bounds on point predictions |
| **M4** | Bounds verified on point predictions; envelopes reported only |

## 2. Evidence base (verified 2026-12-06)
| Source | Access | Verified content used | Status |
|---|---|---|---|
| **Keenan K et al.** *BMJ* 2009;338:b1492 (PMID 19406886, PMC2675695) | full text | Model: "[observed follow-up blood pressure] = [true blood pressure] + [short term variability]". Short-term variability = "technical measurement error and short term biological fluctuations", estimated by a variogram. **Short-term variance per measurement occasion: SBP 93.3 mmHg² (SD 9.7), DBP 33.2 mmHg² (SD 5.8).** **Long-term variance** (individual deviation of the change in true BP from the group's mean change), SBP: 14.4 (3 mo), 37.6 (6 mo), 84.3 (9 mo), 97.0 (15 mo), 117.1 (21 mo), 126.7 (27 mo), 139.3 (33 mo) mmHg². **DBP long-term variance (Table 3):** 7.2 (3 mo), 13.3 (6 mo), 24.5 (9 mo), 26.7 (15 mo), 35.4 (21 mo), 41.9 (27 mo), 43.5 (33 mo) mmHg². Total variance of change at 3 months: 200.9 (SBP, Table 2) and 73.6 (DBP, Table 3) mmHg². **Occasion = mean of two readings**, mercury sphygmomanometer, nearest 2 mmHg. PROGRESS: 1709 patients on fixed perindopril + indapamide, stroke/TIA history, on-treatment 133/80 mmHg; mean BP unchanged over 33 months | verified (full text) |
| **Aarsand AK et al. (EuBIVAS)** *Clin Chem* 2018;64:1380–1393 (PMID 29941472) | full text (open repository copy of the published version); values extracted from a multi-column table | 91 healthy adults, 10 weekly samples, duplicate analyses, CV-ANOVA. **Total cholesterol: CV_A 0.98 % (0.93–1.03), CV_I 5.18 % (4.92–5.46). HDL-C: CV_A 0.56 %, CV_I 5.67 % (5.41–5.99).** Row assignment cross-checked against the paper's comparison column (online 2014 database: TC 5.95, HDL 7.3) | partially verified (table extraction; human re-read requested, ER-4) |
| **Bell KJ et al.** *Hypertension* 2010;56:533–539 (PMID 20625081) | **abstract only**: the publisher, the repository (hdl 2123/24535) and Europe PMC returned HTTP 403 | "true between-person variation in response … SDs for change … 2.6/1.0 mm Hg" (ACEi-based regimens, 3 months, 7 trials, 28,281 participants). The abstract's within-person 14.9/8.45 mmHg are **SDs of change scores** | **full text unverified** (ER-1). Used only as a **sensitivity anchor** for response heterogeneity |
| Bell KJ et al. *J Clin Epidemiol* 2009;62:650–659 (PMID 19108988) | abstract | no variation of BP effect of perindopril ± indapamide beyond the baseline-SBP subgroup | supports heterogeneity ≈ 0 (reference scenario) |
| Webb AJ et al. *Lancet* 2010;375:906–915 (PMID 20226989) | abstract | drug class changes the variance of follow-up SBP (variance ratio CCB 0.81 … ARB 1.16) | sensitivity only (ER-5) |
| Dickerson JE et al. *Lancet* 1999;353:2008–2013 (PMID 10376615) | abstract | within-patient response correlation A–B 0.5, C–D 0.6 | structure of one heterogeneity scenario |
| Senn S. *Stat Med* 2016;35(7):966–977 (PMC5054923) | full text | variance-component methodology; **no BP data, no 1.8 mmHg** | method only. HANDOFF citation erratum (pages) |
| Muntner P et al. *Hypertension* 2019 (PMC11409525) | exists; numeric content not checked | — | candidate for ER-2 |

**Retired values.**
- The HANDOFF / `uncertainty_model.md` values (σ_meas 3.5, σ_bio 3.0, σ_ITR 1.8, σ_adh 2.5 mmHg; TC 8.0/6.0 mg/dL) are not used. They are unsourced, or misattributed to Senn 2016 (D-M5-01). Adherence variability (σ_adh) is excluded (D-M5-15).
- The HANDOFF AR(1) model with ρ ∈ [0, 0.75] on stage noise is replaced by §5: temporal correlation is carried by latent drift D and persistent heterogeneity U; visit-level variation is independent (D-M5-08).

**Consistency check (Keenan's own tables, not an input).**
- Under §5, Var(Y₁ − Y₀) on a maintained regimen = τ²(3 mo) + 2σ_w²: SBP 14.4 + 186.6 = 201.0 (reported 200.9); DBP 7.2 + 66.4 = 73.6 (reported 73.6).
- Bell's 14.9 mmHg (SD of 3-month change, other trials) is consistent with a change score (√201 = 14.2). It is therefore **not** visit-level noise and is not used as σ_w.

## 3. Measurement units and notation
| Term | Definition |
|---|---|
| **Reading** | one BP determination (one cuff inflation), or one analytical run of one lipid sample |
| **Occasion** | one visit or sampling day. Its value is the protocol summary of its readings: for BP, the mean of n_r readings (Keenan: n_r = 2); for lipids, the mean of n_A analytical replicates of one sample (routine n_A = 1; EuBIVAS ran duplicates to estimate CV_A) |
| **Baseline occasions** | m ≥ 1 occasions before the plan starts. Ȳ₀ is their mean |
| t_k | 0, 12, 24, 52 weeks for k = 0, 1, 2, 3 |
| b_k, r | BP regimen at stage k; r is the week-0 remediation (M3) if present |
| F(b; θ, x) | M2 steady-state BP fall for regimen b, population parameters θ, reference (pretreatment) BP x |
| R_k(s, M) | M2 lipid ratio (1 + p(s_k)/100)/(1 + p(s₀)/100) for statin tiers s and lipid model alternative M |

**Unit rules.**
- **U-1:** the BP visit-level variance σ_w² is defined **per occasion as summarised by Keenan's protocol** (mean of 2 readings). It is **not** rescaled for a different number of readings per occasion: the split between reading-level and day-level variance is not sourced (ER-7). A different protocol carries `TRANSFER_MEASUREMENT_PROTOCOL`.
- **U-2:** averaging m baseline occasions reduces the variance to σ_w²/m **only** under assumption A-MU-IND:
  - occasion deviations are mutually independent (Keenan's model treats the short-term component as independent between measurements; at short spacing, e.g. days apart, this is not verified, ER-7);
  - there is no latent drift within the baseline window;
  - the same protocol is used at each occasion.

  **Default: no √m scaling** (s₀ = σ_w even if m > 1). Scaling is an opt-in assumption (D-M5-05).
- **U-3:** lipid CVs are per sample. CV_A refers to one analytical replicate on the EuBIVAS platform (ADVIA 2400); other laboratories carry `TRANSFER_ANALYTICAL_PLATFORM`.

## 4. Uncertainty sources: authoritative definitions
Each source is defined once here. §5 combines them.

### 4.1 Population parameter uncertainty (θ)
- θ = (Law class × dose values, Law slopes β_SBP and β_DBP, Wald ratio r); θ* is the unknown population mean.
- **Representation (default):** the CI box Θ = ∏_j CI_j and the statement θ* ∈ Θ.
  - A CI is parameter uncertainty about a population mean. It is never an individual prediction interval.
  - No distribution is attached by default. A box of 95 % CIs has no joint coverage claim.
- **Scope:**
  - one θ for all patients and all stages;
  - it shifts the expected latent path; it adds no between-patient or between-stage spread;
  - γ and the lipid values have no CIs and are **not** in Θ (§4.5).
- **Optional distribution (only under D-M5-09):** N(estimate, SE²) with SE = (upper − lower)/(2 × 1.96), split-normal if asymmetric, plus a uniform-within-CI sensitivity variant. Justification: asymptotic normality of inverse-variance meta-analytic estimates. Outputs are labelled "uncertainty about the population mean under a normal sampling approximation".

### 4.2 Baseline measurement error (w₀)
- Y₀ = L₀ + w₀, where w₀ is the visit-level deviation at baseline (§4.3). One occasion does **not** reveal the latent usual BP L₀.
- **Representation (default):** B₀ = {L₀ : |L₀ − Ȳ₀| ≤ c·s₀}.
  - s₀ = σ_w (U-2 default), or σ_w/√m under A-MU-IND.
  - c is a declared sensitivity multiplier (reported at c = 1 and c = 2; D-M5-18). It is not a confidence level unless D-M5-09 adopts a distribution for w.
- **Effect on the SCM:**
  - M2 conditions F on the reference BP, and today Y₀ is used as that reference.
  - M5 evaluates F at L₀ ∈ B₀, so baseline error moves both the level and the slope-adjusted effect.
  - ∂F(b; θ, x)/∂x = β·n_eff(b), with n_eff = 1 for monotherapy, (1 + r) for duals (two components × (1 + r)/2) and (1 + r) + γ for triples. Clamped (zero-fall) components contribute 0.
- **Regression to the mean** requires a population distribution for L₀. It is **off** (D-M5-06).

### 4.3 Visit-level variation (w_k) — observed level only
- w_k is the deviation of the occasion value Y_k from the latent usual BP L_k: **measurement error plus short-term biological fluctuation, combined** (Keenan's "short term variability"). The two parts are not separable with the verified evidence (D-M5-04, ER-2).
- **Properties (A-W):**
  - E[w_k] = 0; Var(w_k) = σ_w² (SBP 93.3, DBP 33.2 mmHg² per occasion, U-1);
  - w_j ⟂ w_k for occasions 12 weeks or more apart (Keenan's model, A-W-IND);
  - w is independent of θ, L₀, U and D;
  - σ_w is constant across drug classes (D-M5-13; Webb variance-ratio sensitivity, ER-5).
- **w affects observed values Y only.** It never enters L, the SCM path, or any verification criterion (D-M5-03).

### 4.4 Longitudinal biological variability (D_k) — latent level
- D_k is the individual deviation of the change in latent usual BP from the population-average change between t₀ and t_k. This is the long-term part of biological variability; the short-term part is inside w.
- **Properties:**
  - D₀ = 0; E[D_k] = 0; Var(D_k) = τ²(t_k);
  - **independent increments (A-LB-2):** Cov(D_j, D_k) = τ²(min(t_j, t_k)). This is consistent with Keenan's monotonically increasing variance of change; Keenan reports variances only, so the covariance is an assumption (ER-3).
- **Sourced values (SBP, mmHg²):**
  - τ²(12 wk) := τ²(3 mo) = 14.4;
  - τ²(24 wk) := τ²(6 mo) = 37.6;
  - τ²(52 wk) ∈ [84.3, 97.0] (9- and 15-month values bracket 12 months; **no interpolation**, D-M5-07).
- **Sourced values (DBP, mmHg²; Keenan Table 3, verified from the PMC full text on 2026-12-06):**
  - τ²(12 wk) := 7.2;
  - τ²(24 wk) := 13.3;
  - τ²(52 wk) ∈ [24.5, 26.7] (9 and 15 months; **no interpolation**).
- **Rule for any missing drift value:** if a required τ² were unavailable for a stage or quantity, it is **not** interpolated or substituted. That drift term is reported as an evidence gap and evaluated only as a user-declared sensitivity bound, with no default.
- Week ↔ month mapping: 12 wk ≈ 2.8 mo, 24 wk ≈ 5.5 mo. Labelled `DRIFT_TIME_MAPPING_APPROX`.
- **Transfer (A-LB-3):** one stable treated stroke/TIA population with zero mean change, applied to newly treated or remediated patients by assumption (`TRANSFER_PROGRESS_POPULATION`; D-M5-12).

### 4.5 Individual response heterogeneity (U) — latent level, sensitivity only
- U(b) is the patient's persistent deviation of the fall under regimen b from the conditional population mean F(b; θ*, L₀), with U(0) = 0. The same patient keeps the same U(b) whenever b is in use.
- **Evidence:** Bell 2010 abstract, true between-person SD 2.6 (SBP) / 1.0 (DBP) mmHg, ACEi-based regimens, 3 months. Full text unverified (ER-1). Whether the estimate is also net of drift D is unknown (overlap flag N4).
- **Scenarios (never a default fact):**
  - **H0:** U ≡ 0 (reference; the M2 assumption);
  - **H1:** U(b) = σ_u·Z for every active b;
  - **H2:** U(b) = σ_u·Σ_{c∈b} Z_c with independent Z_c;
  - **H3:** as H2 with Corr(Z_A, Z_B) = 0.5 and Corr(Z_C, Z_D) = 0.6 (Dickerson, small study).

  σ_u = 2.6/1.0 is the anchor value. Classes other than ACEi and combinations are extrapolated.
- **Reporting:** H0 is the reference; H1–H3 and the tipping point are always reported (D-M5-11).
- **Set form (default):** |Z| ≤ c_u (declared multiplier, D-M5-18). A distribution for Z only under D-M5-09.
- **Tipping analysis:** the smallest σ_u (at given c_u) at which a robust criterion fails. No σ_u value needs to be believed.
- Remediation and switching: U of a stopped class leaves the path (A-IH-3).

### 4.6 Evidence and model uncertainty (M)
- 𝓜 is a discrete set of model alternatives:
  - lipid source ∈ {STELLAR, FDA label};
  - γ ∈ {0.80, 0.85, 1.00};
  - tier regimen (agent/dose within tier);
  - extrapolation flags (Law 90 % range, CKD-4/dialysis thiazide, ARB absent from Wald).
- Each output carries an **evidence grade** (the weakest `verification_status` among parameters used) and the list of unverified or extrapolated inputs.
- **No variance and no probability** are attached to M. Results are computed per M and reported as a labelled range.

### 4.7 Lipid measurement (TC, HDL-C)
- **Observed vs latent:** Y_k^TC = L_k^TC·(1 + e_k), with e_k = v_k + a_k.
  - v_k is the within-person biological deviation, SD CV_I.
  - a_k is the analytical deviation of the occasion value, SD CV_A/√n_A, where n_A analytical replicates of one sample are averaged. Replicate analyses of one sample are independent by the nested CV-ANOVA design of EuBIVAS.
- **Combination (A-L-1: v ⟂ a, as in the nested biological-variation model):**
  - Var(e_k) = CV_T² = CV_I² + CV_A²/n_A.
  - With n_A = 1 and the EuBIVAS anchors: TC CV_T = √(5.18² + 0.98²) = 5.27 %; HDL-C CV_T = √(5.67² + 0.56²) = 5.70 %.
  - These are **anchored sensitivity values pending ER-4**, with transfer labels: healthy adults, weekly sampling over 10 weeks, one analytical platform.
- **Several samples:** CV of the mean of m_s samples taken on different days = √(CV_I²/m_s + CV_A²/(m_s·n_A)). This applies **only** under A-L-IND (independent within-person deviations across sampling days, no drift within the window). The default is m_s = 1 (no scaling).
- **Baseline set:** B₀^TC = [Ȳ₀^TC/(1 + c·CV_T), Ȳ₀^TC/(1 − c·CV_T)], the exact inversion of the multiplicative model for |e| ≤ c·CV_T.
- **Latent lipid path:** L_k^TC = L₀^TC·R_k(s, M), so (L_k^TC − L₀^TC)/L₀^TC = R_k − 1. The baseline cancels (multiplicative M2 model): baseline lipid uncertainty affects absolute TC predictions only, never the latent percentage change or the TC goal class (§6).
- **Follow-up observed values:** Y_k^TC/Y₀^TC = R_k·(1 + e_k)/(1 + e₀). Baseline and follow-up deviations both enter, independently under A-L-IND. This is a reading-level, secondary output only.
- **Not sourced:**
  - latent TC drift over 12–52 weeks;
  - statin response heterogeneity;
  - CIs for lipid effects.

  These are represented **only** as labelled sensitivity ranges with **no default value**: a drift factor |g_k| ≤ g_max and a statin response factor |h| ≤ h_max, both user-declared (D-M5-14).

## 5. Sequential propagation model (the single authoritative model)

### 5.1 Generative model, weeks 0 / 12 / 24 / 52
```
Latent usual BP (what M2 describes; what verification uses):
  L_0       unknown; L_0 ∈ B_0 (§4.2)
  Anchor:   a = b_0 and L_a = L_0                                           (no remediation)
            a = r   and L_a = L_0r,                                         (week-0 remediation by M3)
            L_0r = L_0 − [F(r; θ, L_0) − F(b_0; θ, L_0)] − [U(r) − U(b_0)]
  Stages:   L_k = L_a − [F(b_k; θ, L_0) − F(a; θ, L_0)] − [U(b_k) − U(a)] + D_k,   k = 1, 2, 3

Observed occasion values (reading-level outputs only):
  Y_k  = L_k + w_k,                                                         k = 0, 1, 2, 3

Lipids:
  L_k^TC = L_0^TC · R_k(s, M)            Y_k^TC = L_k^TC · (1 + e_k)
```
- **Anchoring rules:**
  - Stages reference the regimen in force at the start of stage 1: b₀ without remediation, r with remediation.
  - F is always evaluated at the reference BP L₀ (M2 convention: the effect reference stays the pretreatment baseline, also after remediation).
  - D₀ = D₀ᵣ = 0 (the remediation is at week 0).
- **No double counting:** substituting L₀ᵣ telescopes to L_k = L₀ − [F(b_k) − F(b₀)] − [U(b_k) − U(b₀)] + D_k.
  - The remediation's effect and heterogeneity terms are counted once (in L₀ᵣ); each stage adds only the change relative to r.
  - A stopped class's U(b₀) leaves the path (A-IH-3).
  - Verification velocity at k = 1 is measured from L₀ (the M1/M4 convention: the k = 0 value is the pre-remediation baseline). L₀ᵣ is reported, not bound-checked as a stage (M3 timing assumption, A-REM).
- θ ∈ Θ (one value per evaluated world); M ∈ 𝓜; U from scenario H0–H3; D_k with Cov = τ²(min(t_j, t_k)); w_k independent with σ_w²; e_k independent with CV_T².
- **Nominal path:** θ̂, L₀ = Y₀, H0, D = 0, default M. This reproduces M2 exactly.

**Algebraic consistency examples (nominal path: H0, D = 0; values from the M3 report and tests, M2 point estimates).**

| Case | Equations | Result |
|---|---|---|
| No remediation: b₀ = 0, path AC → AC → AC, Y₀ = 150 | a = 0, F(0) = 0. L_k = 150 − [F(AC) − 0] for k = 1, 2, 3 | L₁ = L₂ = L₃ = 150 − 16.58 = 133.42. F(AC) is applied **once**, not once per stage |
| Week-0 remediation: pregnant on b₀ = A, r = C, path CD → CD → CD, Y₀ = 150 | L₀ᵣ = 150 − [F(C) − F(A)] = 149.7. L₁ = L₀ᵣ − [F(CD) − F(C)] = 149.7 − 8.5 = 141.2. Telescoped: 150 − [F(CD) − F(A)] = 150 − 8.8 = 141.2 | the anchored and telescoped forms agree. The ACEi effect (F(A)) is removed once, and the CCB effect counted once |

With heterogeneity (H1–H3), the same algebra gives L₁ = L₀ − [F(CD) − F(A)] − [U(CD) − U(A)]: U(C) cancels, so it is not double counted.

### 5.2 Dependence structure
| Pair | Assumption | Basis |
|---|---|---|
| θ across stages / patients | identical | population parameter (M2) |
| U across stages | persistent per regimen | definition; A-IH-3 for stopped classes |
| D across stages | independent increments | A-LB-2; ER-3 |
| w across occasions (≥ 12 wk apart) | independent | Keenan model (A-W-IND) |
| e across lipid samples (different days) | independent | A-L-IND |
| θ ⟂ L₀, U, D, w, e | independent | population vs individual quantities |
| U ⟂ D ⟂ w | independent | separate components in Keenan and Bell. Overlap U/D unresolved (N4) |
| σ_w, τ² vs BP level / class | constant | Webb (class), Keenan appendix (log scale) suggest dependence; sensitivity (ER-5) |

### 5.3 Moments (conditional on θ and L₀; used for reporting and as a test oracle)
- **Latent:**
  - Var(L_k − L₀) = Var(U(b_k) − U(b₀)) + τ²(t_k);
  - with remediation: Var(L_k − L₀ᵣ) = Var(U(b_k) − U(r)) + τ²(t_k);
  - Var(L_k − L_j) = Var(U(b_k) − U(b_j)) + τ²(t_k) − τ²(t_j), for j < k.
- **Observed:**
  - Var(Y_k − Y_j) = Var(L_k − L_j) + 2σ_w²;
  - Var(Y_k) − Var(L_k) = σ_w².
- **Maintained regimen** (b_j = b_k): the U term vanishes, leaving τ²(t_k) − τ²(t_j) (+ 2σ_w² for observed).
- **Lipids (observed ratio, small-CV approximation used only for reporting):** Var(ln Y_k^TC − ln Y₀^TC) ≈ 2·CV_T² + drift sensitivity term.

### 5.4 Double-counting prevention
| Rule | Content |
|---|---|
| **N1** | A treatment deviation enters only via F(b_k) − F(a) and U(b_k) − U(a), with anchor a = b₀ or r (§5.1). A maintained regimen adds no new deviation; the remediation step is counted once, in L₀ᵣ |
| **N2** | One θ per world at all stages (no mixing of Θ-extremes across stages; mirrors M2) |
| **N3** | Change-score SDs (Bell 14.9/8.45; Keenan's total variance of change) are never used as σ_w |
| **N4** | Keenan's τ² (drift) and Bell's σ_u (response) are separate components. Until ER-1 shows Bell's σ_u is net of drift, H1–H3 outputs carry `POSSIBLE_OVERLAP_U_DRIFT` |
| **N5** | Trial effects apply to latent BP. w is never added to effects |
| **N6** | The M2 envelope **is** the Θ representation. No second parameter variance is added |
| **N7** | Evidence alternatives switch equations; they add no variance |
| **N8** | w (observed) and D (latent) are distinct: w is never carried over between occasions, D is never re-drawn per occasion |

### 5.5 Propagation methods
1. **Set propagation (default, distribution-free).**
   - Evaluate the deterministic SCM over the domain sets 𝒰_BP and 𝒰_TC for robust verification (§6). In the individual-variability layer, additionally over |Z| ≤ c_u and drift bounds |D_k| ≤ c_D·τ(t_k).
   - Exact bounds come from vertex enumeration where the SCM is coordinate-monotone (Law/Wald/γ terms; the slope term's sign is fixed per side of the Law centre), otherwise from a grid over L₀ with reported resolution (D-M5-17).
   - Claim: "for all values in the declared sets".
2. **Optional probabilistic layer (off by default; requires D-M5-09).**
   - Monte Carlo with a fixed seed (pure Python), and only with a per-component, explicitly justified distribution (§4.1 for θ; any distribution for w, D, Z or e must be declared and labelled).
   - Output: "model probability under assumptions …" with Monte Carlo SE.
3. **Analytic oracle:** §5.3, used in tests.

## 6. Robust verification criteria
**Outcome classes per domain:**

| Class | Definition |
|---|---|
| VERIFICATION_FAILED / INSUFFICIENT_INFORMATION / MODEL_SPECIFICATION_CONFLICT | as returned by M4 for the nominal trajectory. Robustness is not evaluated |
| **NOMINALLY_VERIFIED** | M4 `VERIFIED` on the nominal latent path (§5.1). This is today's `VERIFIED` |
| **ROBUSTLY_VERIFIED** | nominally verified, and every criterion of the domain holds for all elements of that domain's population-level set (𝒰_BP or 𝒰_TC, below) |
| **UNCERTAINTY_SENSITIVE** | nominally verified, but some element of the domain's set violates a criterion. Reported with the component, the extreme value and the tipping point. The M4 verdict is never relabelled |

- Individual-level sources (U, D, w, e) are reported in a separate individual-variability sensitivity layer. They never change these classes (D-M5-10).

**Domain sets (population-level):**
- 𝒰_BP = Θ × B₀ × 𝓜_BP, with 𝓜_BP = γ values and BP extrapolation alternatives.
- 𝒰_TC = 𝓜_TC = lipid source × tier regimen. Θ and B₀ concern BP only. B₀^TC is **not** in 𝒰_TC, because the TC % criterion does not depend on baseline TC (§4.7).

**BP (latent path):**
- **Safety:** M1 R-BP-FLOOR-S/D on L_k (k = 1..3; L₀ᵣ reported) and R-VEL-SBP/DBP on L_k − L_{k−1}, with L₀ as the k = 0 value. Thresholds unchanged.
- **Goal:** L₃ ≤ target, classified GOAL_ROBUST / GOAL_NOMINAL_ONLY / GOAL_NOT_MET, separately from safety.
- **Consistency:** at each element of B₀, the same L₀ is used as the velocity start value and the effect reference.

**Cholesterol:**
- M1 has no lipid value bounds, and none are introduced.
- The classified criterion is the planner's configured TC % target (lipid_mode = "target") on the latent ratio R₃.
  - GOAL_ROBUST: R₃(s, M) − 1 ≤ target for every M ∈ 𝒰_TC (source × tier regimen).
  - Otherwise GOAL_NOMINAL_ONLY or GOAL_NOT_MET.
- Baseline lipid measurement error cancels from R₃ and cannot change this class (§4.7). Baseline uncertainty is used only for **absolute** TC reporting: L_k^TC = L₀^TC·R_k over L₀^TC ∈ B₀^TC and M ∈ 𝒰_TC.
- With lipid_mode = "maintain", lipids are descriptive only.
- Statin rule compliance is part of nominal M4 verification.

## 7. M2 extension (retained; implementation needs authorization)
- **Change (D-M5-02):** an optional `overrides: Mapping[str, float] | None = None` on `bp_effect`, `lipid_effect` and `simulate`. `None` takes the existing code path. Overrides replace named registry values for that call only.
- **Regression tests (golden master captured before the change; must pass unchanged after it):**
  1. **Golden master:** exact equality of default `simulate()` outputs (point, low, high for SBP, DBP, TC and HDL; params; flags) over a grid. The grid covers:
     - all 16 baseline BP states × paths covering every canonical edge;
     - statin tiers 0–2 × both lipid sources;
     - SBP₀/DBP₀ ∈ {120/75, 154/97, 180/105, 200/110};
     - treated baselines, remediation edges, CKD/dialysis flags.
  2. Exact `bp_effect` / `lipid_effect` values for every state/tier at three reference BPs.
  3. `overrides=None` ≡ `overrides={}` ≡ overrides equal to the registry values.
  4. An override changes only dependent outputs (perturbing `LAW-SBP-C-STANDARD` leaves A/B/D-only regimens unchanged).
  5. An unknown id or a non-numeric value raises. The cached registry is unchanged after an override call.
  6. All M1–M4 suites (499 tests) pass unchanged.
  7. Mutation: bypassing the default-path guard fails tests 1–3.

## 8. Work packages (for the implementation authorization)
| WP | Content |
|---|---|
| WP0 | Evidence closure ER-1…ER-7 where possible (Keenan Table 3 DBP values already verified in planning); HANDOFF erratum |
| WP1 | `sec_care/uncertainty/parameters.csv` (σ_w, τ²(t), σ_u anchor, CV_I, CV_A, multipliers; source, locator, status, transfer labels). Validator: unsourced entries must be `sensitivity_range` with no default |
| WP2 | M2 override hook and the §7 tests (golden master first) |
| WP3 | Set propagation over 𝒰_BP and 𝒰_TC under N1–N8, with remediation anchoring (§5.1) |
| WP4 | Individual-variability layer: H0–H3, drift bounds, observed-value outputs, tipping points |
| WP5 | Robust verification classifier (§6) consuming M4 reports |
| WP6 | Optional probabilistic layer (only after D-M5-09) |
| WP7 | Tests (§9), mutation checks, M5 report, HANDOFF / research-state |

## 9. Test plan (for implementation)
- **Reduction:** all sets collapsed + H0 ⇒ M5 = M2 exactly. The Θ-only set ⇒ the M2 envelope exactly.
- **Rules N1–N8:**
  - zero added deviation on maintained regimens;
  - one θ per world;
  - no change-score SD in the registry as σ_w;
  - w absent from L and from verification.
- **Units:** no √m or reading-count scaling unless the A-MU-IND / A-L-IND flags are set. Lipid CV_T formula checked.
- **Moments:** if the optional MC is enabled, it matches §5.3 within MC SE, including the independent-increment covariance.
- **Classifier:**
  - nominal-pass / robust-pass;
  - nominal-pass / sensitive (component named);
  - nominal-fail (not evaluated);
  - the conflict status is passed through;
  - the TC class is invariant to the baseline TC set.
- **Monotonicity:** larger c, c_u, σ_u or c_D can only weaken robustness. Tipping points are reproducible.
- **Labelling:** prohibited phrasings are absent; scenario ids and evidence grades are present.
- **Determinism; regression:** 499 M1–M4 tests unchanged.

## 10. Decision register
| ID | Assumption / question | Recommended decision | Evidence requirement | Status |
|---|---|---|---|---|
| D-M5-01 | Retire the HANDOFF σ values (3.5/3.0/1.8/2.5; TC 8/6) | Retire. Use Keenan (σ_w, τ²), EuBIVAS (CV_I, CV_A), Bell (σ_u anchor, sensitivity only) | ER-1, ER-4 to finalise anchors | open |
| D-M5-02 | M2 parameter-override hook | Hook with §7 tests | — | approved in principle |
| D-M5-03 | Verification on latent L or observed Y | Latent L. Y outputs secondary, never criteria | — | open |
| D-M5-04 | Split w into measurement vs short-term biology | Keep combined | ER-2 | open |
| D-M5-05 | Baseline averaging: √m scaling (BP and lipids) | No scaling by default. Opt-in under A-MU-IND / A-L-IND | ER-7 | open |
| D-M5-06 | Regression to the mean (population prior for L₀) | Off | sourced population distribution | open |
| D-M5-07 | τ²(52 wk) | Bracket, no interpolation: SBP [84.3, 97.0], DBP [24.5, 26.7] mmHg² | — (Keenan Tables 2–3 verified) | open |
| D-M5-08 | Temporal correlation: replace HANDOFF AR(1) ρ ∈ [0, 0.75] | Replace with drift D (independent increments) + persistent U; w independent | ER-3 | open |
| D-M5-09 | Probabilistic layer / distributions | Off by default. If adopted: normal for θ (asymptotic) with uniform-within-CI sensitivity; any distribution for w, D, Z, e declared and labelled per component | per-component justification | open |
| D-M5-10 | Individual-level sources and verification classes | Separate sensitivity layer; no effect on classes | — | open |
| D-M5-11 | Heterogeneity reporting | H0 reference; H1–H3 + tipping point always reported; sensitivity-only | ER-1 | open |
| D-M5-12 | Transfer of Keenan / EuBIVAS values | Accept with transfer labels | population-matched sources | open |
| D-M5-13 | Class-dependent σ_w | Constant + variance-ratio sensitivity | ER-5 | open |
| D-M5-14 | Lipid drift, statin heterogeneity | Sensitivity ranges g_max, h_max, user-declared, **no default** | ER-6 | open |
| D-M5-15 | Adherence (HANDOFF σ_adh) | Exclude | — | open |
| D-M5-16 | PCE risk guarantees | Defer until PCE is authorized and implemented | PCE coefficients and verification | deferred |
| D-M5-17 | Set-propagation method | Vertex enumeration of Θ + reported-resolution grid on L₀ | — | open |
| D-M5-18 | Multipliers c, c_u, c_D | Report c ∈ {1, 2}; c_u, c_D declared per analysis | — (declared sensitivity) | open |

## 11. Evidence requirements and gaps
| ID | Gap | Current handling |
|---|---|---|
| ER-1 | Bell 2010 full text (model, CIs, whether σ_u is net of drift). Automated access refused (HTTP 403); needs a user-supplied copy or institutional access | Bell is abstract-only; σ_u sensitivity-only; `POSSIBLE_OVERLAP_U_DRIFT` |
| ER-2 | Device/observer measurement error separate from short-term biology | w kept combined |
| ER-3 | Covariance of drift (Keenan appendix 1 on bmj.com) | independent-increment assumption A-LB-2 |
| ER-4 | Human re-read of EuBIVAS Table 1 (TC/HDL rows) | CV values labelled partially verified |
| ER-5 | Class-specific within-person variance mapped to σ_w (Webb full text) | constant σ_w + sensitivity |
| ER-6 | Latent TC drift; statin response heterogeneity; lipid effect CIs | sensitivity ranges, no defaults |
| ER-7 | Independence of occasion deviations at short spacing; reading- vs day-level variance split | no √m or reading scaling by default |

## 12. Assumption index
| ID | Assumption | Defined in | Evidence status |
|---|---|---|---|
| U-1 | σ_w defined per occasion (mean of 2 readings, Keenan protocol); no reading-count rescaling | §3 | protocol-specific; ER-7 |
| U-2 / A-MU-IND | baseline occasions independent, no drift within the window, same protocol: required for σ_w/√m | §3, §4.2 | unverified at short spacing (ER-7); opt-in |
| U-3 | lipid CV_A refers to the EuBIVAS platform | §3 | transfer label |
| A-W / A-W-IND | w mean-zero, variance σ_w², independent across occasions 12 weeks or more apart and of all other sources | §4.3 | Keenan model |
| A-LB-2 | drift with independent increments, Cov = τ²(min(t_j, t_k)) | §4.4 | consistent with Keenan variances; ER-3 |
| A-LB-3 | drift transfers from PROGRESS (treated, stable) to the target use | §4.4 | transfer label (D-M5-12) |
| A-IH-3 | heterogeneity of a stopped class leaves the path | §4.5 | modelling assumption |
| A-REM | stages anchored on r after week-0 remediation; F referenced to L₀; velocity at k = 1 from L₀; L₀ᵣ reported, not stage-checked | §5.1 | M3 timing assumption (model assumption) |
| A-L-1 | biological and analytical lipid deviations independent (nested BV model) | §4.7 | standard BV model (EuBIVAS design) |
| A-L-IND | lipid samples on different days independent, no drift within the window: required for m_s scaling | §4.7 | opt-in |
| Θ box | parameter uncertainty is the CI box; no joint coverage | §4.1 | — |
| Nominal = M2 | the nominal path equals the existing M2 point prediction | §5.1 | by construction |

## 13. Limitations
- **Bell 2010:** the full text is unverified, and its heterogeneity estimate is used for sensitivity analysis only.
- **No patient-specific causal response claims;** M2 effects are population-average.
- **No new clinical thresholds;** M1 thresholds unchanged. No lipid bounds exist or are introduced.
- **PCE risk guarantees deferred.**
- **No lipid drift or statin heterogeneity estimate is used;** labelled ranges only.
- **Keenan values:** one protocol (mean of 2 readings, mercury) and one treated stroke/TIA population. Week ↔ month mapping is approximate.
- **EuBIVAS values:** healthy adults, weekly sampling, one platform.
- **CI boxes:** no joint coverage claim. Probabilistic outputs, if enabled, are conditional on declared distributions.

## 14. Revision history
- **Rev 1 (2026-12-06):** initial plan. It used Bell's change-score SD as noise and the HANDOFF σ values as sensitivity defaults; both are withdrawn.
- **Rev 2 (2026-12-06):** evidence re-verified (Keenan, EuBIVAS); five-source model; robust verification classes; decision register.
- **Rev 3 (2026-12-06, this document):**
  - visit-level variation renamed w_k and confined to observed values;
  - latent drift D_k reconciled across definitions, model, covariance and moments;
  - baseline units (reading / occasion / m) and opt-in √m scaling under explicit independence assumptions;
  - lipid CV_T = √(CV_I² + CV_A²/n_A) with consistent baseline and follow-up treatment; TC goal class shown invariant to baseline lipid error;
  - duplicate sections consolidated (one definition per source; one propagation model);
  - HANDOFF AR(1) retired (D-M5-08); decision register and gaps renumbered and consolidated.
- **Rev 3.1 (2026-12-06):**
  - week-0 remediation anchoring (anchor a = b₀ or r, telescoping proof, numeric examples);
  - per-domain robust sets (𝒰_BP, 𝒰_TC; baseline TC excluded from the TC goal);
  - Keenan Table 3 DBP drift values verified and applied (no interpolation; missing-value rule);
  - assumption index renumbered §12.
