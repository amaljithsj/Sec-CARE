# Treatment Response Models & Trial-Anchored Pharmacology
**Project:** Sec-CARE Research Extension  
**Date:** November 2026  
**Status:** Approved Pharmacological Specification (Pre-Implementation)

> **M2 VERIFICATION NOTICE (2026-12-05). Original text below kept unchanged; the M2 implementation uses the verified values.** See `research/phases/phase10_m2_report.md` §2 and `sec_care/scm/parameters.csv`.
> - **Law 2003 Table 2 (verified, PMC162261):** these spec values differ from the source:
>
>   | Value | Spec | Source |
>   |---|---|---|
>   | Thiazide half dose, DBP | 4.4 | 3.7 |
>   | ACEi half dose, DBP | 4.7 | 3.7 |
>   | ACEi double dose, DBP | 5.4 | 5.7 |
>   | ARB half dose, DBP | 5.0 | 4.5 |
>   | ARB double dose | 13.0 / 6.4 | 12.3 / 6.5 |
>   | CCB half dose, SBP | 6.8 | 5.9 |
>   | CCB double dose | 10.7 / 7.8 | 11.7 / 7.9 |
>   | Beta-blocker half dose, DBP | 5.5 | 5.6 |
>   | Beta-blocker double dose | 11.2 / 8.0 | 11.1 / 7.8 |
>   | SBP slope CI | 0.07–0.13 | 0.07–0.12 |
>
>   The 154 mmHg centre (and 97 mmHg DBP) and β = 0.10 are verified. A DBP slope of 0.11 (0.08–0.14) is reported by the source.
> - **Wald 2009:** 1.01 (0.90–1.12) verified.
> - **STELLAR:** existence and HDL ranges verified. Table 3 TC values not accessible (kept, labelled unverified). The author list in §3.1 is incorrect ("Contreras HD"; PubMed: McKenney JM, Miller E).
> - **VOYAGER citation** (Eur J Cardiovasc Prev Rehabil 2010;17:666–673) not found in PubMed. Rosuvastatin 5 mg is not used.

---

## 1. Antihypertensive Efficacy: Law et al. (2003) Table 2

### 1.1 Meta-Analysis Overview
- **Citation:** Law MR, Wald NJ, Morris JK, Jordan RE. Value of low dose combination treatment with blood pressure lowering drugs: analysis of 354 randomised trials. *BMJ*. 2003; 326(7404):1427. doi:10.1136/bmj.326.7404.1427.
- **Evidence Base:** 354 randomised, double-blind, placebo-controlled trials across 5 major antihypertensive drug classes involving 56,000 individuals.
- **Dose Standardization:** Doses are standardized relative to standard daily doses (Table 1: Chlorthalidone 25 mg, Hydrochlorothiazide 25 mg, Atenolol 50 mg, Metoprolol 100 mg, Enalapril 10 mg, Lisinopril 10 mg, Losartan 50 mg, Valsartan 80 mg, Amlodipine 5 mg).

### 1.2 Exact Published Blood Pressure Reductions (Table 2)
Universal multipliers ($0.8\times$ for half dose, $1.2\times$ for double dose) are avoided. Table 2 provides exact observed blood pressure drops (SBP / DBP in mmHg) across classes and doses:

| Drug Category | Half Dose (mmHg)<br>SBP / DBP | Standard Dose (mmHg)<br>SBP / DBP | Double Dose (mmHg)<br>SBP / DBP | Half/Std Ratio | Double/Std Ratio |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Thiazides (Class D)** | **7.4 / 4.4** | **8.8 / 4.4** | **10.3 / 5.0** | 0.841 | 1.170 |
| **Beta-blockers (Class BB)** | **7.4 / 5.5** | **9.2 / 6.7** | **11.2 / 8.0** | 0.804 | 1.217 |
| **ACE Inhibitors (Class A)** | **6.9 / 4.7** | **8.5 / 4.7** | **10.0 / 5.4** | 0.812 | 1.176 |
| **ARBs (Class B)** | **7.8 / 5.0** | **10.3 / 5.7** | **13.0 / 6.4** | 0.757 | 1.262 |
| **CCBs (Class C)** | **6.8 / 3.9** | **8.8 / 5.9** | **10.7 / 7.8** | 0.773 | 1.216 |
| *All 5 Combined Mean* | *7.1 / 4.7* | *9.1 / 5.5* | *10.9 / 6.5* | *0.780* | *1.198* |

### 1.3 Pre-Treatment SBP Centering Equation
The reduction in blood pressure depends directly on baseline pre-treatment SBP. The true trial mean across the 354 trials was **$154\text{ mmHg}$** (not 150 mmHg):

$$\Delta \text{SBP}_c(\text{dose}, \text{SBP}_0) = \Delta \text{SBP}_{\text{Table2}}(c, \text{dose}) + \beta \times (\text{SBP}_0 - 154)$$

- **Centering Parameter:** $154\text{ mmHg}$.
- **Slope Parameter:** $\beta = 0.10$ ($95\%\text{ CI: } 0.07\text{ to } 0.13$).
- **Cross-Class Applicability:** The 0.10 slope was pooled across all trials; class-specific regressions did not differ statistically significantly from 0.10.

---

## 2. Multi-Drug Combination Additivity: Wald et al. (2009)

### 2.1 Meta-Analysis Overview
- **Citation:** Wald DS, Law M, Morris JK, Bestwick JP, Wald NJ. Combination therapy versus monotherapy in reducing blood pressure: meta-analysis on 11,000 participants from 42 trials. *Am J Med*. 2009; 122(3):290–300. doi:10.1016/j.amjmed.2008.09.038.
- **Evidence Base:** 42 factorial randomised trials ($N = 10,968$ participants) directly comparing combination therapy against its individual component monotherapies.
- **Exact Published Additivity Ratio:**
  $$\frac{\text{Observed Incremental SBP Reduction}}{\text{Expected Additive SBP Reduction}} = \mathbf{1.01} \quad (95\% \text{ CI: } 0.90 \text{ to } 1.12)$$
  This proves near-exact 100% additivity across studied two-drug combinations.

### 2.2 Combination Restrictions and Boundaries
1. **Permitted Additive Pairs:** Additivity applies strictly to standard first-line combinations:
   - ACEi/ARB + CCB (`A+C` or `B+C`)
   - ACEi/ARB + Thiazide (`A+D` or `B+D`)
   - CCB + Thiazide (`C+D`)
2. **Prohibited Generalization:** Additivity cannot be generalized to:
   - Dual RAS blockade (`A+B`): strictly contraindicated.
   - Dual same-class drugs (e.g. two CCBs or two thiazides).
3. **Triple Combination Modeled Extrapolation:**
   - Neither Law et al. (2003) nor Wald et al. (2009) tested 3-drug combinations in factorial trials.
   - Efficacy for triple therapy (`A+C+D` or `B+C+D`) is modeled with an explicit sensitivity discount factor ($\gamma_{\text{triple}} \in [0.80, 1.00]$, default 0.85) to account for potential physiological ceiling effects:
     $$\Delta \text{SBP}_{\text{triple}} = \Delta \text{SBP}_{\text{dual}} + \gamma_{\text{triple}} \times \Delta \text{SBP}_{\text{third}}$$

---

## 3. Lipid-Lowering Efficacy: STELLAR Trial (2003) Table 3

### 3.1 Study Overview & Citation Correction
- **Full Citation:** Jones PH, Davidson MH, Stein EA, Bays HE, Contreras HD, Cain VA, Blasetto JW; STELLAR Study Group. Comparison of the efficacy and safety of rosuvastatin versus atorvastatin, simvastatin, and pravastatin across doses (STELLAR* Trial). *Am J Cardiol*. 2003; 92(2):152–160. PMID: 12860216.
- **Population:** 2,431 adults with primary hypercholesterolemia (baseline LDL-C $\ge 160$ and $< 250\text{ mg/dL}$, triglycerides $< 400\text{ mg/dL}$).
- **Duration:** 6 weeks randomized, open-label, parallel-group treatment following dietary lead-in.
- **Table Correction:** Table 2 of STELLAR reports LDL-C percentage change; **Table 3** reports secondary lipid parameters including **Total Cholesterol (TC)**.

### 3.2 Observed Trial Values vs. Modeled Extrapolations

| Statin Regimen | Daily Dose | Observed in STELLAR? | Total Cholesterol (TC) % Change (Table 3) | LDL-C % Change (Table 2) | HDL-C % Change (Table 3) | Classification in Sec-CARE |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Atorvastatin** | 10 mg | **Yes** | **$-28.1\%$** | $-36.8\%$ | $+5.7\%$ | Core Trial-Anchored Moderate Tier |
| **Atorvastatin** | 20 mg | **Yes** | **$-32.3\%$** | $-42.6\%$ | $+4.8\%$ | Core Trial-Anchored Moderate Tier |
| **Atorvastatin** | 40 mg | **Yes** | **$-36.0\%$** | $-47.8\%$ | $+4.4\%$ | Core Trial-Anchored High Tier |
| **Atorvastatin** | 80 mg | **Yes** | **$-38.9\%$** | $-51.1\%$ | $+2.1\%$ | Core Trial-Anchored High Tier |
| **Rosuvastatin** | 5 mg | **NO** | *[$-31.0\%$]* | *[$-44.8\%$]* | *[$+7.9\%$]* | **Modeled Extrapolation (VOYAGER)** |
| **Rosuvastatin** | 10 mg | **Yes** | **$-33.4\%$** | $-45.8\%$ | $+7.7\%$ | Core Trial-Anchored Moderate Tier |
| **Rosuvastatin** | 20 mg | **Yes** | **$-37.8\%$** | $-52.4\%$ | $+9.5\%$ | Core Trial-Anchored High Tier |
| **Rosuvastatin** | 40 mg | **Yes** | **$-40.2\%$** | $-55.0\%$ | $+9.6\%$ | Core Trial-Anchored High Tier |
| **Rosuvastatin** | 80 mg | **Yes (Trial only)** | **$-45.9\%$** | $-62.5\%$ | $+8.2\%$ | **Excluded (Unapproved Toxicity)** |

**Explicit Methodological Disclosures:**
1. **Rosuvastatin 5 mg is an Extrapolation:** Rosuvastatin 5 mg was not an arm in STELLAR. Its values are derived from the VOYAGER individual patient data meta-analysis (Karlson et al., *Eur J Cardiovasc Prev Rehabil* 2010; 17:666–673) and FDA clinical pharmacology labels.
2. **Rosuvastatin 80 mg is Excluded:** Rosuvastatin 80 mg was an experimental arm in STELLAR but was withheld from clinical marketing due to excess risks of rhabdomyolysis and renal toxicity.

---

## 4. Multi-Stage Pharmacological Kinetics & Non-Double-Counting

In real-world clinical pharmacology, statin and antihypertensive therapies achieve full steady-state biological efficacy within 4 to 6 weeks:
- **Stage 1 ($k=1$, 12 weeks):** Initiated drugs achieve 100% of their trial-anchored steady-state efficacy ($\Delta \text{biomarker}_1$).
- **Stage 2 ($k=2$, 24 weeks):** If medication is maintained at the identical dose, the incremental biological drop is **strictly $0$**:
  $$\delta \text{biomarker}_2 = 0, \quad \text{biomarker}_2 = \text{biomarker}_1$$
- **Dose Titration:** If a drug is escalated (e.g., Atorvastatin 20 mg $\to$ 80 mg), the incremental drop is the difference between their respective baseline steady states:
  $$\delta \text{biomarker}_2 = \text{Drop}(80\text{mg}) - \text{Drop}(20\text{mg}) = -38.9\% - (-32.3\%) = -6.6\% \text{ of baseline TC}$$

This formal non-double-counting rule prevents the erroneous accumulation of trial drops across multi-stage recourse trajectories.
