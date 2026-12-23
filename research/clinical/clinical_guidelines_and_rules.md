# Clinical Guidelines, Stepped-Care Rules, and Contraindications
**Project:** Sec-CARE Research Extension  
**Date:** November 2026  
**Status:** Approved Clinical Specification (Pre-Implementation)

> **POST-M1 AMENDMENT NOTICE (2026-12-05). The text below is kept unchanged; these amendments prevail where they conflict.** Source: `research/clinical/m1_decision_register.md`.
> - `C-HCTZ-CKD` (§3.3, §5): **not** an established absolute contraindication. Reclassified as **conditional restriction + model assumption**. Agent-specific: HCTZ excluded at eGFR < 30 by model rule; chlorthalidone CLICK-conditional; CLICK not extended to other thiazide-like agents (D-M1-HCTZ-RECLASS).
> - `C-STAT-LIVER` (§3.4, §5): split. Acute hepatic failure (K72) stays a hard contraindication. **ALT > 3× ULN is a sensitivity variable** (hard-restriction vs review-warning scenarios); patient-specific ULN is required (D-M1-ALT-SENS, D-M1-D3).
> - `C-RAS-HYPERK` (§3.3, §5): retained **provisionally as an explicitly unverified model assumption**, applied at any eGFR. Not a claim of an established contraindication (D-M1-K-PROVISIONAL).
> - `R-ESCAL-STAGE2` / `R-ESCAL-COMBO` (§4.1): **provisional**. The DBP criterion is missing and the risk-gate definition is unresolved; target BP is a required input (D-M1-ESCAL-PROVISIONAL, D-M1-D4).
> - `R-STAT-FENO` (§5; reconciliation report §2.4): fenofibrate and gemfibrozil are separate scenarios. A baseline high-intensity statin with fenofibrate is evaluated as labelled scenarios "maintain + review" and "monitored step-down". Unknown fibrate type → branch or insufficient information (D-M1-STATFIB-L3, D-M1-D2).
> - `C-MET-CKD-NOINIT`: initiation blocked at **30 ≤ eGFR ≤ 45 (inclusive)**; continuation review at 30 ≤ eGFR < 45 (D-M1-MET-45).
> - Missing data (all rules): tri-state (known / known-absent / unknown). Unknown never silently normal or contraindicated (D-M1-MISSING-TRISTATE). This supersedes the `R-BB-CARDIOSEL-ASTHMA` default "uncontrolled assumed absent unless flagged".
> - N6 (CARE-LG contraindications) not imported wholesale (D-M1-N6-SELECTIVE). No BP switching edges in M1 (D-M1-CAND6-DEFER). Glycemic six-sequence whitelist preserved; omitted sequences reviewed in M3 (D-M1-D1).

---

## 1. Guideline Foundations

Sec-CARE replaces the heuristic, unverified knowledge rows of CARE-LG with formal clinical rules codified from contemporary medical guidelines:
1. **2025 AHA/ACC/multisociety Guideline for the Management of High Blood Pressure** (replacing the outdated 2017 guidance).
2. **2026 American Diabetes Association (ADA) Standards of Care in Diabetes**.
3. **2018/2025 AHA/ACC Multi-Society Cholesterol Clinical Practice Guidelines**.
4. **2019 ACC/AHA Guideline on the Primary Prevention of Cardiovascular Disease**.

---

## 2. Blood Pressure Management & The 16-State Stepped-Care Graph

### 2.1 First-Line Pharmacotherapy Classes
Following the 2025 AHA/ACC guidelines for primary hypertension, four standard drug classes constitute the first-line therapeutic armamentarium:
- **Class A:** Angiotensin-Converting Enzyme (ACE) Inhibitors (e.g., Lisinopril 10–20 mg, Enalapril 10–20 mg).
- **Class B:** Angiotensin II Receptor Blockers (ARBs; e.g., Losartan 50–100 mg, Valsartan 80–160 mg).
- **Class C:** Dihydropyridine Calcium Channel Blockers (CCBs; e.g., Amlodipine 5–10 mg).
- **Class D:** Thiazide / Thiazide-like Diuretics (e.g., Chlorthalidone 12.5–25 mg, Hydrochlorothiazide 25 mg).

### 2.2 Resolution of the 16-State vs. 10-Label Stage 1 Transition Discrepancy
In Phase 9.6.1, a table listed 10 state labels at Stage 1 while asserting a 16-state total clinical graph. This distinction is mathematically and clinically precise:

```mermaid
flowchart TD
    subgraph Total_Graph ["Complete 16-State Clinical Graph"]
        S0["0: Untreated (1 state)"]
        S_MONO["A, B, C, D: Standard Monotherapy (4 states)"]
        S_MONO2["A2, B2, C2, D2: Double-Dose Monotherapy (4 states)"]
        S_DUAL["AC, AD, BC, BD, CD: Standard Dual Therapy (5 states)"]
        S_TRIPLE["ACD, BCD: Standard Triple Therapy (2 states)"]
    end

    subgraph Stage1_Reachability ["Reachable at Stage 1 from Untreated Root '0' (10 States)"]
        R0["'0' (Untreated)"]
        R_MONO["'A', 'B', 'C', 'D' (4 Standard Monotherapies)"]
        R_DUAL["'AC', 'AD', 'BC', 'BD', 'CD' (5 Dual Therapies)"]
    end

    subgraph Stage2_3_Reachability ["Reachable at Stages 2 and 3 Only (6 States)"]
        R_MONO2["'A2', 'B2', 'C2', 'D2' (Titrated Double Doses)"]
        R_TRIPLE["'ACD', 'BCD' (Triple Therapy)"]
    end

    S0 --> R0
    S_MONO --> R_MONO
    S_DUAL --> R_DUAL
    S_MONO2 --> R_MONO2
    S_TRIPLE --> R_TRIPLE
    R_MONO --> R_MONO2
    R_DUAL --> R_TRIPLE
```

- **The Complete Graph Consists of 16 States ($1 + 4 + 4 + 5 + 2 = 16$):**
  1. `0` (Untreated baseline)
  2. `A` (ACEi std dose)
  3. `B` (ARB std dose)
  4. `C` (CCB std dose)
  5. `D` (Thiazide std dose)
  6. `A2` (ACEi double dose)
  7. `B2` (ARB double dose)
  8. `C2` (CCB double dose)
  9. `D2` (Thiazide double dose)
  10. `AC` (ACEi + CCB std dose)
  11. `AD` (ACEi + Thiazide std dose)
  12. `BC` (ARB + CCB std dose)
  13. `BD` (ARB + Thiazide std dose)
  14. `CD` (CCB + Thiazide std dose)
  15. `ACD` (ACEi + CCB + Thiazide std triple)
  16. `BCD` (ARB + CCB + Thiazide std triple)

- **Why Stage 1 Lists Exactly 10 Reachable State Labels:**
  A patient who is medication-naive at baseline (`0`) can, at Stage 1 (12 weeks), either remain untreated (`0`), initiate standard monotherapy (`A`, `B`, `C`, `D`), or initiate dual therapy (`AC`, `AD`, `BC`, `BD`, `CD` if Stage 2 hypertension).  
  **Clinical Rule:** Patients starting from untreated `0` *cannot jump directly to double-dose monotherapy (`A2`, `B2`, `C2`, `D2`)* or *triple therapy (`ACD`, `BCD`)* at the initial 12-week encounter. Starting a treatment-naive patient on maximum double doses or triple therapy violates guideline safety principles (risk of acute first-dose hypotension, acute kidney injury, syncope).  
  Therefore, exactly **10 states** are reachable at Stage 1, while the remaining **6 states** become reachable at Stages 2 and 3 through stepped titration or escalation.

---

### 2.3 Stepped-Care Transition Adjacency Table
The directed edges $E$ in the blood pressure state graph enforce clinical stepping:

| Current State ($s_k$) | Permitted Subsequent States ($s_{k+1}$) | Out-Degree | Clinical Justification & Guideline Citation |
| :--- | :--- | :---: | :--- |
| `0` | `0`, `A`, `B`, `C`, `D`, `AC`, `AD`, `BC`, `BD`, `CD` | 10 | Maintain lifestyle; initiate standard monotherapy or dual therapy if Stage 2 HTN (2025 AHA/ACC). |
| `A` | `A`, `A2`, `AC`, `AD` | 4 | Maintain; titrate A to double dose; or add complementary 2nd agent C or D. |
| `B` | `B`, `B2`, `BC`, `BD` | 4 | Maintain; titrate B to double dose; or add complementary 2nd agent C or D. |
| `C` | `C`, `C2`, `AC`, `BC`, `CD` | 5 | Maintain; titrate C; add A, B, or D. |
| `D` | `D`, `D2`, `AD`, `BD`, `CD` | 5 | Maintain; titrate D; add A, B, or C. |
| `A2` | `A2`, `AC`, `AD` | 3 | Maintain A2; or add second agent at standard dose (AC or AD). |
| `B2` | `B2`, `BC`, `BD` | 3 | Maintain B2; or add second agent at standard dose (BC or BD). |
| `C2` | `C2`, `AC`, `BC`, `CD` | 4 | Maintain C2; or add second agent at standard dose. |
| `D2` | `D2`, `AD`, `BD`, `CD` | 4 | Maintain D2; or add second agent at standard dose. |
| `AC` | `AC`, `ACD` | 2 | Maintain dual therapy; or escalate to triple therapy (ACD). |
| `AD` | `AD`, `ACD` | 2 | Maintain dual therapy; or escalate to triple therapy (ACD). |
| `BC` | `BC`, `BCD` | 2 | Maintain dual therapy; or escalate to triple therapy (BCD). |
| `BD` | `BD`, `BCD` | 2 | Maintain dual therapy; or escalate to triple therapy (BCD). |
| `CD` | `CD`, `ACD`, `BCD` | 3 | Maintain dual therapy; or add A (ACD) or B (BCD). |
| `ACD` | `ACD` | 1 | Maintained at triple therapy (ceiling of standard primary stepped care). |
| `BCD` | `BCD` | 1 | Maintained at triple therapy (ceiling of standard primary stepped care). |

---

## 3. Strict Absolute Contraindications

1. **Dual RAS Blockade Prohibition:**
   - **Rule:** Combining an ACE inhibitor with an ARB (`A + B`) is strictly forbidden across all stages.
   - **Evidence:** ONTARGET Trial (*N Engl J Med* 2008; 358:1547–1559) and ALTITUDE Trial (*N Engl J Med* 2012; 367:2204–2213) demonstrated that dual renin-angiotensin system blockade produces no additional cardiovascular benefit while significantly increasing the incidence of syncope, severe hyperkalemia, and acute renal failure requiring dialysis.
   - **Clingo Integrity Constraint:**
     ```prolog
     :- bp_action(P, K, S), contains_class(S, ace_inhibitor), contains_class(S, arb).
     ```

2. **Beta-Blocker First-Line Restriction:**
   - **Rule:** Beta-blockers are excluded from first-line recourse in primary prevention of uncomplicated hypertension.
   - **Evidence:** 2025 AHA/ACC Guidelines and Cochrane Meta-Analyses (Wiysonge et al., 2017) demonstrate that beta-blockers provide inferior stroke prevention compared to CCBs, Thiazides, and ACEi/ARBs, and worsen insulin sensitivity and lipid profiles.
   - **Exception:** Permitted only when a patient has a compelling cardiac indication (documented secondary ASCVD, post-myocardial infarction, stable angina, or heart failure with reduced ejection fraction / HFrEF).

3. **Renal, Electrolyte & Pregnancy / Systemic Clinical Contraindications:**
   - **RAS Blockade in Hyperkalemia / Pregnancy / Severe Renal Risk (`C-RAS-HYPERK`, `C-ACE-PREG`):**
     - **Hyperkalemia ($K^+ > 5.0\text{ mEq/L}$) with $\text{eGFR} \ge 30$:** Classes `A` (ACEi) and `B` (ARB) are contraindicated; `C` (CCB) and `D` (thiazide/thiazide-like) remain permitted (`0, C, D, C2, D2, CD`).
     - **Pregnancy (`Z33.1`):** Classes `A` and `B` carry an FDA Boxed Warning (fetopathy, renal dysgenesis, neonatal skull hypoplasia; 2025 AHA/ACC) and are strictly forbidden.
   - **Thiazide vs. Thiazide-Like Diuretics in Severe Renal Impairment ($\text{eGFR} < 30\text{ mL/min/1.73m}^2$):**
     - **Hydrochlorothiazide Exclusion (`C-HCTZ-CKD`):** Standard hydrochlorothiazide loses natriuretic efficacy at $\text{eGFR} < 30$ and is excluded.
     - **Conditional Chlorthalidone Rule (`R-CHLOR-CLICK`):** Drawing on the **CLICK trial** (Agarwal et al., *N Engl J Med* 2021; 385:2507–2519; $N=160$, Stage 4 CKD $\text{eGFR } 15\text{ to } <30$, chlorthalidone $12.5\text{--}50\text{ mg/day}$ lowered 24h ambulatory SBP by $-10.5\text{ mmHg}$, $P<0.001$), chlorthalidone (`D`) is **not** subject to a blanket prohibition below eGFR 30. It is **conditionally permitted** when baseline hypokalemia ($K^+ < 3.5$), unmonitored loop-diuretic overload, and reversible AKI contraindications are absent; otherwise `D` is disabled (restricting hyperkalemic Stage 4/5 CKD to `0, C, C2`).
   - **Asthma & Non-Selective Beta-Blockers (`C-BB-ASTHMA`):** Non-selective $\beta$-blockers are contraindicated in active asthma (`J45`; GINA 2024, 2025 AHA/ACC).
   - **Metformin in Severe CKD (`C-MET-CKD`):** In diabetic patients (`E11`), Metformin is contraindicated at $\text{eGFR} < 30\text{ mL/min/1.73m}^2$ due to lactic acidosis risk (FDA 2016; 2026 ADA).

4. **Lipid Safety Contraindications & Drug-Drug Interactions:**
   - **Severe Hepatic Transaminitis (`C-STAT-LIVER`):** If serum $\text{ALT} > 3\times\text{ULN}$ or acute hepatic failure (`K72`), statins are prohibited (2018 AHA/ACC Cholesterol Guideline).
   - **Statin + Gemfibrozil DDI (`DDI-STAT-FIB`):** Concurrent statin and gemfibrozil is forbidden due to glucuronidation inhibition and rhabdomyolysis risk (2018 ACC/AHA; FDA Safety Warning).
   - **Statin Intolerance / Rhabdomyolysis History:** Statins are prohibited ($N_{\text{lipid}} = 1$, `None` only).

---

## 4. Conditional Escalation Restrictions, Normative Rules & Model Assumptions

1. **Conditional Hypertension Escalation Rules:**
   - **Stage 2 HTN Immediate Pharmacotherapy (`R-ESCAL-STAGE2`):** Under 2025 AHA/ACC Section 8.1 and 2026 ADA guidelines, patients with Stage 2 HTN ($\ge 140/90\text{ mmHg}$) or 10-year risk $\ge 10\%$ cannot defer pharmacotherapy (`bp_state != '0'` at Stage 1).
   - **Severe HTN Prompt Dual Therapy (`R-ESCAL-COMBO`):** When $\text{SBP}_0 \ge 160\text{ mmHg}$ or $> \text{Target} + 20\text{ mmHg}$, Stage 1 therapy initiates two compatible first-line classes (`AC, AD, BC, BD, CD`), unless contraindications leave fewer than two compatible classes (2025 AHA/ACC Section 8.1).
2. **Lifestyle Persistence:** Once adopted, lifestyle interventions cannot be abandoned ($L_k \subseteq L_{k+1}$).
3. **Lipid Non-De-escalation:** Statin intensity is weakly monotonic ($s_1 \le s_2 \le s_3$).
4. **Provisional Safety Floors & Sensitivity Thresholds (Model Assumptions, Not Universal Clinical Cutoffs):**
   - **Hard SBP Floor (`R-BP-FLOOR-S`):** $\text{SBP}_k \ge 90\text{ mmHg}$ across all stages (Phase 9.2 baseline; below 90 mmHg reflects acute shock/hypoperfusion).
   - **SBP Warning & Sensitivity Threshold:** $\text{SBP}_k \ge 100\text{ mmHg}$ is retained as a soft clinical warning trigger and sensitivity scenario.
   - **Hard DBP Floor (`R-BP-FLOOR-D`):** $\text{DBP}_k \ge 60\text{ mmHg}$ (Vidal-Petiot et al., *Lancet* 2016 CLARIFY registry).
   - **Stage Velocity Caps (`R-VEL-SBP`, `R-VEL-DBP`):** $|\Delta \text{SBP}_k| \le 25\text{ mmHg}$ and $|\Delta \text{DBP}_k| \le 15\text{ mmHg}$ per 12-week stage (SPRINT *NEJM* 2015 safety rationale; model assumptions).
   - **Lower BMI Bound (`R-BMI-FLOOR`):** $\text{BMI}_k \ge 18.5\text{ kg/m}^2$ (WHO Technical Report 854; model assumption).
5. **Removal of the Arbitrary HbA1c Floor:** Removed completely per Phase 9.2 (lifestyle, Metformin, SGLT2i, and GLP-1 RA do not cause hypoglycemia without insulin/sulfonylureas; 2026 ADA).

---

## 5. Classification Hierarchy of Rules

| Rule Category | Rules Included | Enforcement in Clingo (`sec_care/rules/rules_temporal.lp`) |
| :--- | :--- | :--- |
| **Clinical Contraindications** | Dual RAS (`A+B`), `C-RAS-HYPERK`, `C-ACE-PREG`, `C-BB-NONSEL-ASTHMA`, `C-MET-CKD-CONTRA` ($<30$), `C-STAT-LIVER`, `DDI-STAT-GEM`, `C-HCTZ-CKD` | Hard integrity constraint `:- ...` (`UNSAT` if violated) |
| **Conditional Restrictions** | `R-CHLOR-CLICK` ($\text{eGFR } 15\text{ to } <30$, loop $\le 200\text{ mg}$ furosemide eq.), `C-MET-CKD-NOINIT` ($30\text{--}45$ init), `R-MET-CKD-CONT` ($30\text{--}45$ cont. review), `R-BB-CARDIOSEL-ASTHMA`, `R-STAT-FENO`, `R-ESCAL-STAGE2`, `R-ESCAL-COMBO`, monotonicity, persistence | Conditional integrity constraint `:- ..., condition(P)` + review flag |
| **Model Assumptions & Safety Bounds** | CLICK $>12$-wk extrapolation & NHANES proxy, asthma/fibrate missing-subtype conservative assumptions, `R-BP-FLOOR-S` ($\ge 90\text{ mmHg}$; 100 warning/sensitivity), `R-BP-FLOOR-D` ($\ge 60$), `R-VEL-SBP` ($\le 25$), `R-VEL-DBP` ($\le 15$), `R-BMI-FLOOR` ($\ge 18.5$) | Hard optimization floor / engineering velocity constraint + soft warning flag |
| **Optimization Preferences** | Minimizing pill burden, preferring lifestyle over pharmacotherapy | Weak optimization weights `:~ ... [W, P]` |
