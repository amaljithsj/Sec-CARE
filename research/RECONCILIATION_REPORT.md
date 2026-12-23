# Pre-Phase 10 Reconciliation Report (Phase 9.6.2)
**Project:** Sec-CARE (Sequential Causal Algorithmic Recourse)  
**Date:** November 29, 2026  
**Scope:** Documentation-Only Resolution of Handoff Consistency Audit Findings  
**Baseline Status:** `CARE-LG/` verified unmodified via Git from repository root (`4de18189c7c173d5439c92069d18ef4dc67da968`, working tree clean). Zero `sec_care/` code or environments created.

---

## 1. Summary of Audit Findings & Reconciled Decisions

The final handoff consistency check identified seven concrete cross-document discrepancies, omissions, and environment prerequisites. Every item has been resolved or explicitly quarantined below before Milestone 1 begins.

| ID | Issue Identified | Reconciled Decision | Authoritative Documents Updated |
| :--- | :--- | :--- | :--- |
| **REC-1** | Stale Phase 9.6 draft Stage-1 BP branch counts (`34, 52, 20, 4`) vs canonical `16`-state graph | Adopted canonical 16-state directed graph and `110` 3-stage paths (`39 + 54 + 17 = 110`). Annotated [phase9_6_search_space_audit.md](file:///C:/AI_Research/research/phases/phase9_6_search_space_audit.md) non-destructively as superseded in those lines. | `clinical_guidelines_and_rules.md`, `action_space_combinatorics.md`, `phase9_6_search_space_audit.md` |
| **REC-2** | Internal contradiction on `eGFR < 30` vs thiazides (`D`) & 24-path pruning claim | Separated hyperkalemia ($K^+ > 5.0$) from severe CKD ($\text{eGFR} < 30$). Removed blanket prohibition on thiazide-like diuretics (`D`) per CLICK trial (*NEJM* 2021); formalized conditional chlorthalidone eligibility vs HCTZ exclusion and recalculated exact BP bounds (`24`, `7`, `41`, `71`, `17`, `13`). | `clinical_guidelines_and_rules.md`, `action_space_combinatorics.md` |
| **REC-3** | Hypotension SBP floor drift (`90 mmHg` in Phase 9.2 vs `100 mmHg` in Phase 9.6.1/HANDOFF) | Retained **$\text{SBP} \ge 90\text{ mmHg}$** provisionally as the hard model floor (`R-BP-FLOOR-S`), with **$\text{SBP} \ge 100\text{ mmHg}$** designated as a warning threshold & sensitivity scenario (not universal clinical rules). | `clinical_guidelines_and_rules.md`, `HANDOFF.md` |
| **REC-4** | Nine Phase 9.2 rules missing from consolidated clinical spec | Reviewed and classified all 9 rules (`R-VEL-SBP`, `R-VEL-DBP`, `R-BMI-FLOOR`, `C-BB-ASTHMA`, `C-MET-CKD`, `C-ACE-PREG`, `DDI-STAT-FIB`, `R-ESCAL-STAGE2`, `R-ESCAL-COMBO`) with exact sources and applicability conditions. | `clinical_guidelines_and_rules.md`, `action_space_combinatorics.md` |
| **REC-5** | Milestone 1 file-path conflict (`sec_care/rules/` vs `sec_care/knowledge/`, `sec_care/tests/` vs `tests_seccare/`) | Standardized on: `sec_care/knowledge/` (Python modules & CSVs), `sec_care/rules/rules_temporal.lp`, and `tests_seccare/` for tests. | `HANDOFF.md`, `research-state.md` |
| **REC-6** | Milestone ordering swap (`HANDOFF.md` vs `phase9_2_scientific_validation.md`) | Standardized on Phase 9.2 ordering inside `HANDOFF.md`: M1 Knowledge/ASP $\to$ M2 SCM/Trial Efficacy $\to$ M3 Action Space/Planner $\to$ M4 Temporal Verifier $\to$ M5 Uncertainty/Pipeline $\to$ M6 Benchmarking. | `HANDOFF.md`, `research-state.md` |
| **REC-7** | Unresolved experimental protocol drift & missing `clingo`/`pytest` in global Python | Recorded protocol discrepancies (`220 vs 240` months, baselines, `EXP-1..5`) explicitly as **Open for Pre-Milestone-6 Resolution**. Recorded missing global `clingo`/`pytest` as Milestone 1 setup prerequisite. | `experimental_protocol.md`, `HANDOFF.md`, `research-state.md` |

---

## 2. Detailed Clinical & Mathematical Reconciliations

### 2.1 Hyperkalemia vs. Severe CKD ($\text{eGFR} < 30$) & CLICK Trial Evidence
- **Evidence Reviewed:** Agarwal R, Sinha AD, Cramer AE, Balmes-Fenwick M, Dickinson JH, Ouyang F, Tu W. Chlorthalidone for Hypertension in Advanced Chronic Kidney Disease (CLICK Trial). *N Engl J Med*. 2021; 385(27):2507–2519.
  - **Trial Population:** $N = 160$ adults with Stage 4 CKD ($\text{eGFR } 15\text{ to } <30\text{ mL/min/1.73m}^2$) and poorly controlled hypertension confirmed by 24-hour ambulatory BP monitoring.
  - **Intervention & Duration:** Chlorthalidone $12.5\text{ mg/day}$ titrated up to $50\text{ mg/day}$ vs. placebo over 12 weeks.
  - **Observed Efficacy:** Adjusted between-group difference in 24-hour ambulatory SBP reduction was **$-10.5\text{ mmHg}$** ($P < 0.001$), with a 50-percentage-point reduction in urinary albumin-to-creatinine ratio.
  - **Observed Safety Profile:** Chlorthalidone caused higher frequencies of reversible serum creatinine increases (especially with concomitant loop diuretics), hypokalemia, hyperuricemia, hyperglycemia, and dizziness/volume depletion.
- **Reconciled Model Rules:**
  1. **Hyperkalemia Restriction (`C-RAS-HYPERK`, $K^+ > 5.0\text{ mEq/L}$, $\text{eGFR} \ge 30$):** Classes `A` (ACEi) and `B` (ARB) are prohibited; `C` (CCB) and `D` (thiazide/thiazide-like) remain permitted.
  2. **Hydrochlorothiazide Exclusion vs. Conditional Chlorthalidone (`C-HCTZ-CKD` / `R-CHLOR-CLICK`, $\text{eGFR} < 30$):** Standard thiazides (hydrochlorothiazide) are excluded below $\text{eGFR } 30$ due to diminished natriuretic efficacy. Thiazide-like diuretic **chlorthalidone** (`D`) is **conditionally permitted** below $\text{eGFR } 30$ strictly when hypokalemia ($K^+ < 3.5\text{ mEq/L}$), unmonitored loop-diuretic co-administration, and acute creatinine intolerance are absent; otherwise `D` is disabled.
  3. **Disclosed Uncertainty:** Because cross-sectional NHANES records do not provide longitudinal potassium/creatinine re-checks or loop-diuretic titration stability, Sec-CARE evaluates CKD Stage 4/5 patients under both sensitivity branches (CLICK-eligible chlorthalidone permitted vs. thiazide excluded).

### 2.2 Recalculated Patient-Specific Pruning Bounds (Verified via Graph Traversal)
Using the canonical 16-state BP graph from `0`:

| Patient Restriction Profile | Admissible BP States | BP Paths (3-Stage) | Joint Non-Diabetic Space ($64 \times 10 \times N_{\text{BP}}$) | Joint w/ Statin Intolerance ($N_{\text{lipid}}=1$) |
| :--- | :--- | :---: | :---: | :---: |
| **Untreated Baseline (No restrictions)** | All 16 states | **110** | **70,400** | **7,040** |
| **Hyperkalemia ($K^+ > 5.0$, $\text{eGFR} \ge 30$)** | `0, C, D, C2, D2, CD` | **24** (`0`:11, `C`:6, `D`:6, `CD`:1) | **15,360** | **1,536** |
| **CKD $\text{eGFR} < 30$ + Hyperkalemia ($K^+ > 5.0$) + CLICK-eligible Chlorthalidone** | `0, C, D, C2, D2, CD` | **24** (`0`:11, `C`:6, `D`:6, `CD`:1) | **15,360** | **1,536** |
| **CKD $\text{eGFR} < 30$ + Hyperkalemia ($K^+ > 5.0$) + Thiazide Excluded** | `0, C, C2` | **7** (`0`:4, `C`:3) | **4,480** | **448** |
| **CKD $\text{eGFR} < 30$ + $K^+ \le 5.0$ + Thiazide Excluded (RAS allowed w/ monitoring)** | `0, A, B, C, A2, B2, C2, AC, BC` | **41** (`0`:18, `A`:6, `B`:6, `C`:9, `AC`:1, `BC`:1) | **26,240** | **2,624** |
| **`R-ESCAL-STAGE2` (Stage 2 HTN $\ge 140/90$ or Risk $\ge 10\%$; no `0` at Stage 1)** | All 16 (`0` banned at $k=1$) | **71** (`110 - 39`) | **45,440** | **4,544** |
| **`R-ESCAL-STAGE2` + Hyperkalemia ($K^+ > 5.0$, $\text{eGFR} \ge 30$)** | `0` banned at $k=1$; no `A,B` | **13** (`C`:6, `D`:6, `CD`:1) | **8,320** | **832** |
| **`R-ESCAL-COMBO` (SBP $\ge 160$ or $> \text{Target}+20$; prompt dual combo at $k=1$)** | Dual at $k=1$ only | **17** (`AC`:3, `AD`:3, `BC`:3, `BD`:3, `CD`:5) | **10,880** | **1,088** |

### 2.3 Provisional Hard Floor vs. Warning Threshold (SBP)
- **Hard Model Floor (`R-BP-FLOOR-S`):** $\text{SBP}_k \ge 90\text{ mmHg}$ (retained from Phase 9.2; below 90 mmHg reflects acute shock/hypoperfusion).
- **Sensitivity / Warning Threshold:** $\text{SBP}_k \ge 100\text{ mmHg}$ triggers a soft clinical warning flag and is evaluated as a stricter sensitivity floor in planning experiments.
- **Diastolic Floor (`R-BP-FLOOR-D`):** $\text{DBP}_k \ge 60\text{ mmHg}$ (Vidal-Petiot et al., *Lancet* 2016 CLARIFY registry; subendocardial ischemia J-curve risk).
- **Disclosure:** Both 90 mmHg and 100 mmHg are **research optimization safety bounds**, not universal individualized clinical thresholds.

### 2.4 Classification of the Nine Phase 9.2 Clinical Rules

| Rule ID | Formal Classification | Rule / Logic | Source Reference | Applicability & Interaction Conditions |
| :--- | :--- | :--- | :--- | :--- |
| **`C-BB-NONSEL-ASTHMA`** | **Clinical Contraindication** *(Clinical Rule)* | Forbid **non-selective** $\beta$-blockers (`propranolol`, `nadolol`, `timolol`, `sotalol`, `labetalol`, mixed `carvedilol`) | GINA 2024; 2025 AHA/ACC | Applies in active asthma (`J45`) due to $\beta_2$-mediated bronchospasm risk. |
| **`R-BB-CARDIOSEL-ASTHMA`** | **Conditional Restriction + Model Assumption** *(Clinical Rule + Model Assumption)* | Do **not** impose blanket ban; **cardioselective** $\beta_1$-blockers (`bisoprolol`, `metoprolol succinate`, `nebivolol`) allowed if compelling indication (HFrEF, post-MI, CAD) | GINA 2024; ESC HF Guidelines; 2025 AHA/ACC | Primary HTN already excludes $\beta$-blockers. In compelling cardiac indication + mild/controlled asthma: permitted at low dose w/ slow titration & ICS controller monitoring (uncontrolled status assumed absent unless flagged). |
| **`C-MET-CKD-CONTRA`** | **Clinical Contraindication** *(Clinical Rule)* | Forbid Metformin initiation and discontinue existing therapy | FDA Drug Safety Comm. (2016); ADA 2026 | Applies to diabetic glycemic branch (`E11`) whenever $\text{eGFR} < 30\text{ mL/min/1.73m}^2$ (lactic acidosis risk). |
| **`C-MET-CKD-NOINIT`** | **Conditional Restriction** *(Clinical Rule)* | Initiation of Metformin **not recommended** | FDA Prescribing Label (2016); ADA 2026 | Applies to Metformin-naive diabetic patients with baseline $\text{eGFR } 30\text{--}45\text{ mL/min/1.73m}^2$. |
| **`R-MET-CKD-CONT`** | **Conditional Restriction + Model Assumption** *(Clinical Rule + Model Assumption)* | Continuation of baseline Metformin when $\text{eGFR } 30\text{--}45$ requires **benefit–risk reassessment** | FDA Prescribing Label (2016); ADA 2026 | Applies only to patients already taking Metformin whose eGFR falls to $30\text{--}45$; automated recourse flags physician review (assumes stable renal trajectory if retained in sensitivity runs). |
| **`C-ACE-PREG`** | **Clinical Contraindication** *(Clinical Rule)* | Forbid ACEi (`A`) and ARB (`B`) | FDA Boxed Warning; 2025 AHA/ACC | Applies whenever pregnancy (`Z33.1`) is flagged; eliminates `A, B, A2, B2, AC, AD, BC, BD, ACD, BCD`. |
| **`DDI-STAT-GEM`** | **Clinical Contraindication** *(Clinical Rule)* | Forbid concurrent **Statin + Gemfibrozil** | 2018 ACC/AHA (Class III: Harm); FDA Labels | Strict ban across statins due to UGT1A1/1A3 glucuronidation & OATP1B1 inhibition causing severe myopathy/rhabdomyolysis. |
| **`R-STAT-FENO`** | **Conditional Restriction (Caution)** *(Clinical Rule + Model Assumption)* | Permit **Statin + Fenofibrate** cautiously with low/moderate statin (Tier 1) | 2018 ACC/AHA (Class IIb); FDA Labels | Fenofibrate lacks strong UGT1A1/1A3 or OATP1B1 inhibition; permitted cautiously only for severe hypertriglyceridemia ($\text{TG} \ge 500\text{ mg/dL}$). If fibrate agent identity is unrecorded in NHANES, treated under conservative caution assumption. |
| **`R-ESCAL-STAGE2`** | **Conditional Restriction** | Concurrent lifestyle + initial pharmacotherapy (`bp_state != '0'` at Stage 1) | 2025 AHA/ACC Sec. 8.1; ADA 2026 | Applies when Stage 2 HTN ($\ge 140/90$) or 10-yr risk $\ge 10\%$. Prunes `'0'` from Stage 1 ($110 \to 71$ BP paths). |
| **`R-ESCAL-COMBO`** | **Conditional Restriction** | Prompt 2-drug BP combo at Stage 1 (`AC, AD, BC, BD, CD`) | 2025 AHA/ACC Sec. 8.1 | Applies when $\text{SBP}_0 \ge 160$ or $\text{SBP}_0 > \text{Target}+20$ **unless** absolute contraindications leave fewer than 2 compatible classes (in which case it relaxes to maximally permitted monotherapy). |
| **`R-VEL-SBP`** | **Model Assumption** | $|\Delta \text{SBP}_k| \le 25\text{ mmHg}$ per 12-wk stage | SPRINT (*NEJM* 2015); JNC 8 safety rationale | Engineering rate cap preventing implausible acute blood pressure plunges across one 12-week interval; disclosed as a model assumption. |
| **`R-VEL-DBP`** | **Model Assumption** | $|\Delta \text{DBP}_k| \le 15\text{ mmHg}$ per 12-wk stage | SPRINT (*NEJM* 2015) safety rationale | Engineering rate cap preventing precipitous diastolic drops across one 12-week interval; disclosed as a model assumption. |
| **`R-BMI-FLOOR`** | **Model Assumption** | $\text{BMI}_k \ge 18.5\text{ kg/m}^2$ | WHO Technical Report 854 | Lower physiologic floor if lifestyle interventions affect BMI; disclosed as a normative modeling bound. |

---

## 3. Repository Integrity Verification (`CARE-LG/`)

Verified directly from the repository root `C:\AI_Research\CARE-LG`:
- **Command Run:** `Set-Location "C:\AI_Research\CARE-LG"; git status; git rev-parse HEAD; git log -1 --oneline`
- **Observed Result:**
  ```text
  On branch main
  Your branch is up to date with 'origin/main'.

  nothing to commit, working tree clean
  4de18189c7c173d5439c92069d18ef4dc67da968
  4de1818 update files
  ```
*(Note: Earlier sandboxed `git status` invocation failed due to Windows sandbox work-tree virtualization; re-running from repository root with `BypassSandbox: true` verified clean Git state.)*

---

## 4. Open / Unresolved Items Quarantined for Later Resolution

1. **Experimental-Protocol Discrepancies (Deferred to Pre-Milestone-6):**
   - Baseline comparison list (`DiCE, FACE, Growing Spheres` in `experimental_protocol.md` vs `C-CHVAE` in `phase9_2`).
   - Maximum NHANES mortality follow-up wording (`220 months` in `experimental_protocol.md` vs `240 months` in `phase9_2` Cycle 1999–2000 table).
   - Integration of `EXP-1`–`EXP-5` (specifically `EXP-4` model retraining stability and `EXP-5` NHANES Cox PH + VanderWeele-Ding E-value).
2. **Environment Prerequisite (Milestone 1 Execution):**
   - Global Python 3.13 and 3.11 installations do not currently have `clingo>=5.8.2` or `pytest>=9.1.1`. An isolated virtual environment for `sec_care/` must be created once Milestone 1 implementation begins.
