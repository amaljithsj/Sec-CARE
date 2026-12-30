# Sec-CARE Project Handoff & Implementation Guide
**Project:** Sequential Causal Algorithmic Recourse (Sec-CARE)  
**Baseline Repository:** [CARE-LG/](file:///C:/AI_Research/CARE-LG) (Frozen Baseline)  
**Active Working Directory:** `C:\AI_Research`  
**Current Phase:** Phase 10 — Implementation (**M1–M5 accepted; M6.1 frozen; M6.2 CLOSED; M6.3-1 ACCEPTED and CLOSED; M6.3-2 implemented; M6.3-4 NHANES ingestion implemented and validated (2026-12-29) under G3/G4/G5; B5 (G2), pilot (G6), scenario budget (G7) and main run (G8) NOT authorized**)  
*(Previous value: "M1–M5 accepted; M6.1 frozen; M6.2 CLOSED; M6.3-1 ACCEPTED and CLOSED (2026-12-29); M6.3-2 implemented on synthetic records (2026-12-29); B5, NHANES download, pilot and main run NOT authorized")*  
*(Previous value: "M1–M5 accepted; M6.1 frozen; M6.2 CLOSED; M6.3-1 implemented, acceptance-reviewed and closure-verified (2026-12-29), formal closure pending the project lead; M6.3-2 specified, NOT authorized; B5, NHANES download, pilot and main run NOT authorized")*  
*(Previous value: "M1–M5 accepted; M6.1 protocol rev 3.1 accepted and frozen; M6.2 documentation-complete and CLOSED (2026-12-08); D-M6-08 and D-M6-18 (Option A) accepted; M6.3 not started and NOT authorized")*  
*(Previous value: "Phase 10 — Implementation (M1 and M2 accepted with documented limitations; **M1–M5 accepted; M6.1 protocol rev 3.1 accepted and frozen; M6.2 pre-download feasibility closed (documentation only). Protocol position: Option A; B-struct conditional. M6.3 NOT authorized**)")*  
*(Previous value: "… M2 implemented and verified … stopped for review before M3")*  
*(Previous value: "Milestone 1 corrected and verified … M2 planned, not authorized")*  
*(Previous value 2026-12-05: "…M1 correction pass awaiting approval…")*  
*(Previous value: "Milestone 1 Ready Pending Reconciliation Review")*  
**Date:** November 2026

---

## 1. Purpose of this Handoff

This document is the **definitive briefing, master implementation roadmap, and operational guide** for any senior researcher, technical architect, or AI agent continuing the CARE-LG research extension. It consolidates all scientific investigations, mathematical proofs, guideline modernizations, and implementation blueprints developed across **Phases 0 through 9.6.2**.

> [!IMPORTANT]
> **DO NOT REPEAT COMPLETED RESEARCH.**  
> Phases 0 through 9.6.2 are complete, verified, and reconciled. All theoretical questions regarding action spaces, trial evidence, guideline selections, and dataset constraints have been resolved or explicitly quarantined. The next authorized task is the execution of **Phase 10 — Milestone 1 (Knowledge Base & Symbolic Rules)** in `sec_care/knowledge/`, `sec_care/rules/rules_temporal.lp`, and `tests_seccare/`.

### 1.1 Post-M1 Decision Freeze (added 2026-12-05)
Milestone 1 was implemented (2026-12-04; `research/phases/phase10_m1_report.md`) and independently audited (`phase10_m1_acceptance_audit.md`: conditional acceptance; 6 major, 10 minor issues; no critical issues). The project lead then adopted the modelling policies recorded in **`research/clinical/m1_decision_register.md`**. These **prevail over conflicting text in this handoff and in `clinical_guidelines_and_rules.md`** (which carries an amendment notice). In brief:
- **ALT > 3× ULN:** sensitivity variable (hard vs warning scenarios), patient-specific ULN required. K72 remains a hard contraindication.
- **`C-HCTZ-CKD`:** conditional restriction / model assumption, agent-specific; not an absolute contraindication.
- **K⁺ > 5.0 (`C-RAS-HYPERK`):** provisional, explicitly unverified model assumption.
- **`R-ESCAL-STAGE2` / `R-ESCAL-COMBO`:** provisional; DBP criterion missing; risk gate unresolved; target BP required.
- **Missing data:** tri-state (known / known-absent / unknown); unknown → explicit branch or insufficient information; contradictory inputs rejected.
- **High-intensity statin + fenofibrate:** labelled scenarios (maintain + review; monitored step-down); fenofibrate ≠ gemfibrozil; unknown fibrate → branch or insufficient information.
- **D1–D5:** decided (original text archived in `research/clinical/m1_original_D1-D5_N6_definitions.md`).
- **Metformin initiation:** blocked at eGFR ≤ 45 (inclusive); continuation modelled separately.
- **N6:** not imported wholesale (selective, evidence- and input-gated).
- **BP switching edges (CAND-6):** deferred to M3.

The proposed implementation of these decisions is **`research/phases/phase10_m1_correction_plan.md`** and **requires explicit approval**. **Milestone 2 must not start** until the correction pass is approved, implemented and re-verified.

**Update 2026-12-05: correction pass implemented and verified** (plus targeted dialysis correction: no thiazide prohibition from dialysis alone; recalculated dialysis counts). **288/288** tests pass: canonical bounds, joint spaces 70,400 / 422,400, Python↔Clingo path sets, tri-state missing data, scenarios, mutation sweep (1 documented equivalent mutant). M1 is **ready for acceptance** (`phase10_m1_report.md` §0). Remaining evidence gaps: `clinical/m1_evidence_gap_register.md`. **Next:** M2 per `phases/phase10_m2_execution_plan.md`, **only after explicit user authorization**.

**Update 2026-12-05 (M2):** M1 accepted by the user; M2 authorized and implemented in `sec_care/scm/` (provenance-aware parameter registry, Law 2003 / Wald 2009 BP model, STELLAR/FDA-label lipid model, deterministic SCM with non-double-counting kinetics, parameter-uncertainty envelopes, M1 interface). 338/338 tests pass. Report: `phases/phase10_m2_report.md` (spec value corrections and limitations M2-EG-1…9). **M3 not started; requires explicit authorization.**

**Update 2026-12-05 (M3):** M1/M2 accepted by the user; M3 authorized and implemented in `sec_care/planner/` plus mode-gated `sec_care/rules/rules_m3_extensions.lp` (M1 rules unchanged; one additive optional argument in `sec_care/scm/model.py`). D1 and CAND-6 resolved as labelled model-assumption modes without changing canonical bounds. 395/395 tests pass. Report: `phases/phase10_m3_report.md` (incl. the SBP₀-200 velocity-cap vs initial-combination conflict). **M4 not started; requires explicit authorization.**

**Update 2026-12-05 (M3 targeted corrections):** (1) contraindicated baseline BP regimens are remediated at **week 0** (`R-M3-BASELINE-REMEDIATION`, replaces the k = 1 switch edge); (2) the planner reports `MODEL_SPECIFICATION_CONFLICT` (not clinical infeasibility) when escalation-requirement rules and M1 bounds jointly eliminate every candidate. 420/420 tests pass. Report §8.

**Update 2026-12-05 (M4):** M4 authorized and implemented in `sec_care/verification/`: an independent temporal verifier that checks complete trajectories (week 0, week-0 remediation, weeks 12/24/52) against the M1 rules and M3 extensions, rewritten in check mode (named violation atoms via the clingo AST), with M2 recomputation, conflict diagnosis and a structured report. It is integrated into the planner: only verified candidates are ranked, and infeasibility classifications are cross-checked. M1, M2 and the M3 rules are unchanged; `planner.py` integration only. 499/499 tests pass; 31/31 mutants killed. Report: `phases/phase10_m4_report.md`. PCE evaluation and formal UNSAT certificates from the original M4 description are **not** implemented (outside this authorization). **Acceptance pending independent review; M5 not started.**

**Update 2026-12-06 (M5 planning):** user reports M1–M4 implemented and accepted; M5 authorized for **research and planning only**. Plan: `phases/phase10_m5_plan.md`. Evidence audit: the M5 parameter values in `mathematics/uncertainty_model.md` (σ_meas 3.5, σ_bio 3.0, σ_ITR 1.8, σ_adh 2.5 mmHg; TC 8/6 mg/dL) are unsourced or unsupported. Senn 2016 (Stat Med 35:966–977, not 978–1003) contains no BP data. The located empirical anchor for response heterogeneity is Bell 2010 (Hypertension; true between-person SD 2.6/1.0 mmHg, ACEi regimens, abstract-verified). Decisions D-M5-1…8 are pending. **No M5 code written.**

**Update 2026-12-06 (M5 plan revision 2, for independent review):**
- **Evidence re-verified:**
  - Keenan 2009 BMJ (full text): observed = true + short-term variability; σ_ε² SBP 93.3 / DBP 33.2 mmHg² (mean of 2 readings); latent long-term drift τ² SBP 14.4 (3 mo), 37.6 (6 mo) … 139.3 (33 mo).
  - EuBIVAS 2018 (full text): TC CV_I 5.18 %, CV_A 0.98 %; HDL CV_I 5.67 %.
  - Bell 2010 full text inaccessible (HTTP 403), abstract-level only; its 14.9 mmHg is a change-score SD and is **not** used as visit-level noise.
- **New in the plan:**
  - formal definitions of the five sources;
  - a latent-usual vs observed BP model for weeks 0/12/24/52 with an explicit dependence structure and double-counting rules N1–N7;
  - CIs treated as parameter sets (no distribution by default);
  - the M2 override hook with golden-master regression tests;
  - outcome classes NOMINALLY_VERIFIED / ROBUSTLY_VERIFIED / UNCERTAINTY_SENSITIVE / failure, defined separately for BP and cholesterol;
  - decision register D-M5-01…17 with evidence requirements ER-1…6.
- PCE stays deferred. **No M5 code written.**

**Update 2026-12-06 (M5 plan revision 3, final planning revision):**
- **Observed vs latent:** visit-level variation w_k (measurement + short-term biology; Keenan σ_w² SBP 93.3 / DBP 33.2 mmHg² per occasion of 2 readings) affects **observed** BP only. Longitudinal drift D_k (independent increments, τ² 14.4 / 37.6 / [84.3, 97.0] mmHg² at 12 / 24 / 52 weeks) affects **latent usual** BP. Equations, covariances and moments are reconciled.
- **Baseline units:** reading, occasion and m baseline occasions are defined; no √m scaling by default (opt-in under A-MU-IND).
- **Lipids:** CV_T = √(CV_I² + CV_A²/n_A) (EuBIVAS anchors pending re-read). The latent TC % goal is invariant to baseline lipid error.
- **HANDOFF M5 roadmap:** the AR(1) ρ model and the σ values (3.5 / 3.0 / 1.8 / 2.5 mmHg; TC 8 / 6) are retired (D-M5-01, D-M5-08).
- **Register:** decisions D-M5-01…18; evidence requirements ER-1…7.
- Set-based propagation is the default; Monte Carlo is optional with justified distributions. Bell 2010 full text remains unverified (sensitivity only); PCE is deferred. **No M5 code written; awaiting M5 implementation authorization.**

**Update 2026-12-06 (M5 plan revision 3.1):**
- week-0 remediation anchoring: stages reference r and L₀ᵣ, telescoping to the b₀ form with no double counting;
- the TC % goal is evaluated over lipid source × regimen only; baseline TC is used for absolute reporting;
- Keenan Table 3 DBP drift verified (τ² 7.2 / 13.3 / [24.5, 26.7] mmHg²; no interpolation);
- document consolidated (sections 1–14).

**No M5 code.**

**Update 2026-12-06 (M5 implementation):**
- M5 implemented per plan rev 3.1 in `sec_care/uncertainty/`:
  - provenance registry and verified sources;
  - anchored latent BP model;
  - set-based propagation over Θ × B₀ × γ;
  - H1–H3 and drift as a sensitivity layer;
  - TC goal over source × regimen; absolute lipid ranges;
  - optional gated Monte Carlo;
  - M4 verdicts passed through unchanged.
- **M2 change (D-M5-02):** an optional `overrides` hook in `sec_care/scm/effects.py` and `model.py`; default outputs equal the pre-change golden master exactly.
- **Tests:** 1310 passed / 0 failed / 0 skipped (M1–M4 499 unchanged + golden master 772 + M5 39). Mutation testing 26/26 killed.
- Report: `phases/phase10_m5_report.md`. Interpretations are documented there; recommended D-M5 options are applied; ER-1…7 remain open; PCE is deferred.
- **Awaiting review and acceptance; M6 not started.**

**Update 2026-12-06 (M5 ACCEPTED, Milestone 5 closed):**
- **Acceptance:** the user accepted M5 after the independent acceptance review (`phases/phase10_m5_acceptance_review.md`) and corrections R1–R5. Final report: `phases/phase10_m5_report.md` (§9). Plan rev 3.1 unchanged.
- **Final implementation:** `sec_care/uncertainty/` (sources, parameters, registry, propagation, robustness, montecarlo) plus the M2 `overrides` hook (default outputs identical to the pre-hook golden master).
- **R1–R5 corrections:**
  - R1: per-criterion exactness certificate. ROBUSTLY_VERIFIED / GOAL_ROBUST only when certified, otherwise `ROBUSTNESS_NOT_ESTABLISHED`; witness-based UNCERTAINTY_SENSITIVE / GOAL_NOMINAL_ONLY preserved; interior sampling relabelled as a diagnostic.
  - R2: lipid evidence grades (no upgrades).
  - R3: H3 Dickerson ACEi–beta-blocker → ARB transfer flag.
  - R4: golden-master accounting (816 records = 762 + 54; 41,580 values; 763 assertions; 772 = test count; parameter/flag sets compared by hash).
  - R5: Keenan Table 3 15-month SD/variance rounding note (variance column kept).
- **Final verification:**
  - **1330 passed, 0 failed, 0 skipped**: M1–M4 499 unchanged; golden master 772; M5 59.
  - Mutation testing: 26/26 (initial M5) + **20/20** (R1–R5).
- **Open evidence gaps ER-1…ER-7:**
  - ER-1: Bell 2010 full text (heterogeneity sensitivity-only).
  - ER-2: measurement vs short-term biology split.
  - ER-3: drift covariance.
  - ER-4: EuBIVAS human re-read.
  - ER-5: class-specific σ_w.
  - ER-6: lipid drift, statin heterogeneity, lipid effect CIs.
  - ER-7: short-spacing occasion independence.
- **Limitations:**
  - `ROBUSTNESS_NOT_ESTABLISHED` is frequent for DBP baselines below ≈ 80 mmHg with a thiazide at c = 2, and SBP baselines below ≈ 104–108 mmHg.
  - **Interval-bound extension deferred** (not authorized).
  - Transfer labels apply: Keenan values from one PROGRESS population and protocol; EuBIVAS values from healthy adults on one platform.
  - CI boxes carry no joint coverage claim; effects are population averages; no patient-specific causal claims; no new clinical thresholds.
  - PCE risk guarantees remain deferred.
- **M6 NOT started; requires explicit authorization.**

**Update 2026-12-06 (M6.1 planning: experimental protocol design; PLANNING ONLY):**
- **Deliverable:** `phases/phase10_m6_plan.md`. It covers the capability inventory, RQ1–RQ7, dataset strategy (NHANES 2017–2020 primary, not present locally), baseline matrix (B0–B7), metrics, ablations A0–A10, statistical plan, threats to validity, resources, acceptance criteria, and decisions D-M6-01…11.
- **Findings recorded:**
  - Sec-CARE has no implemented risk (PCE) endpoint; native endpoints are the SBP target and the TC % target.
  - The local CARE-LG NHANES CSV lacks the inputs Sec-CARE requires.
  - The "41.3 %" sex difference in CARE-LG's pooled-NHANES table **favours women** (Tier 1: female 89.5 % vs male 48.2 %), so the problem statement in §2 and protocol hypothesis H1 misread it (correction pending, D-M6-11).
- **Not done:** no benchmark code, no data download, no experiment. M1–M5 and CARE-LG are unchanged.
- **Awaiting review and explicit authorization before any M6 implementation.**

**Update 2026-12-06 (M6.1 plan revision 2; PLANNING ONLY):**
- **Source-verified sex difference:** HANDOFF §2 item 3 corrected. CARE-LG pooled NHANES Tier 1: female 89.51 % vs male 48.23 %, a difference of 41.28 points favouring women; source `fairness_tier_split.csv`.
- **New in the plan:**
  - fair-comparison requirements per baseline (direct vs contextual comparisons);
  - NHANES feasibility checks F1–F8 before any bulk download;
  - missing-input representation and scenario sets S0 / S1 / S2, with the patient as unit;
  - the 100-patient pilot defined as a feasibility exercise only;
  - a test-per-outcome table;
  - endpoint families P / O / S / E kept separate.
- **Decisions D-M6-01…14 open.** No code, no download, no experiment.
- **M6.2 NOT authorized.**

**Update 2026-12-06 (M6.1 plan revision 3, canonical; PLANNING ONLY):**
- **Single canonical document;** rev 1–2 superseded.
- **RQ2:** split into a conformance check (2a) and a descriptive, definitional violation profile (2b, no tests).
- **RQ3:** split into an overall-cohort estimand (E1) and a conditional estimand (E2, on common set C with exclusions per reason).
- **Missing data:** categories KNOWN_VALUE / KNOWN_ABSENCE / NOT_APPLICABLE / UNKNOWN. The pregnancy-variable scope was verified from the P_DEMO codebook (released only for women 20–44).
- **Scenarios:** exhaustive evaluation with a SCENARIO_EVALUATION_INCOMPLETE rule (the 16-combination cap is withdrawn).
- **Cohort:** criteria prespecified and frozen.
- **Statistics:** paired-design intervals; a single primary test.
- **Decisions D-M6-01…17 open** (D-M6-13 superseded). **M6.2 NOT authorized.**

**Update 2026-12-06 (M6.1 ACCEPTED and FROZEN; M6.2 pre-download feasibility):**
- **M6.1:** rev 3.1 accepted and frozen. Limitations recorded:
  - PROGRESS age overlap does not establish transferability;
  - SCENARIO_EVALUATION_INCOMPLETE counts as non-success but is reported separately from evaluated failures;
  - the CARE-LG patient-level comparison stays blocked until D-M6-12 and D-M6-14 are resolved.
- **M6.2:** feasibility report `phases/phase10_m6_2_feasibility_report.md` + mapping `phases/phase10_m6_2_nhanes_to_seccare_map.csv`. Results:
  - **F1 / F2 / F6 / F8 verified** from official codebooks (≈ 41–43 MB to download).
  - **F4:** no dose variable in NHANES medication files.
  - **F7:** NCHS agreement page not retrievable (403); Multum licence notices required.
- **Blocking finding:** acute hepatic failure and the ALT upper limit have no NHANES source but are always required by M1. Every patient therefore needs branches, and the frozen primary set C (S0-based) would be empty; an amendment is needed (D-M6-18).
- **New decisions:** D-M6-18…20.
- **No raw data downloaded; no benchmark; no `sec_care/eval/`.** Awaiting review and authorization.

**Update 2026-12-06 (M6.2 protocol compatibility audit):** `phases/phase10_m6_2_protocol_compatibility_audit.md`.
- **Verdict:** primary comparison **feasible only after an amendment.**
- **Why:** acute hepatic failure is mandatory and always outcome-relevant in M1, so S0 = ∅ and the frozen confirmatory set C (⊆ S0) is empty. Frozen E1 (all-scenario, over N_elig) is unaffected.
- **Structural finding:** the hepatic-failure and ALT branches act only in the statin domain.
- **Amendment options for review:** A / B / B-struct / C; none selected.
- **Also resolved:** eGFR CKD-EPI 2021 coefficients verified (PMC8822996); ARB Multum category 56 verified; download inventory reconciled (11 required files ≈ 32.2 MB).
- **Open:** creatinine IDMS traceability, D-M6-08 / 19 / 20, ARNI / fenofibric-acid mapping.
- **No amendment, no download, no benchmark.**

**Update 2026-12-06 (M6.2 structural invariance audit):** `phases/phase10_m6_2_structural_invariance_audit.md`. **B-struct is structurally valid for the confirmatory comparison**, with a restricted, input-defined population.
- **BP-outcome and primary-endpoint invariance:** established by code trace.
- **Complete-trajectory invariance:** not established; the statin path and TC/HDL change for baseline statin users.
- **Preconditions:** empirical 6-scenario check in the pilot; D-M6-19; same per-scenario statin policy in B5; no lipid goal in the primary endpoint.
- **Recommendation (not selected):** B-struct confirmatory, Option C secondary, Option A as a fixed fallback.
- **No amendment, no download, no benchmark.**

---

## 2. Project Context & Baseline Audit Summary

### 2.1 The Baseline: CARE-LG
CARE-LG (*Clinical Actionable Recourse Explanations on Latent Riemannian Graphs*) is an algorithmic recourse framework for cardiovascular risk models (Pooled Cohort Equations, PCE). Its architecture combines:
- A Variational Autoencoder (VAE) trained on NHANES to capture the data manifold.
- A Clinical Action Latent Graph (CALG) with Riemannian metric tensors to compute actionable geodesic distances.
- Dijkstra shortest-path search to find counterfactuals.
- Answer Set Programming (Clingo) to filter candidates against static clinical constraints.

### 2.2 The 8 Identified Deficiencies in CARE-LG
Through systematic audit (documented in [phase1_7_care_lg_audit_and_proposal.md](file:///C:/AI_Research/research/phases/phase1_7_care_lg_audit_and_proposal.md)), CARE-LG was found to suffer from eight fundamental limitations:
1. **Static One-Step Jumps:** Recourse is generated as an instantaneous, single-step vector jump, ignoring clinical follow-up reality (12, 24, 52 weeks).
2. **Observational Data Density Dependency:** Recourse navigates between existing NHANES patient points rather than simulating real clinical interventions.
3. **Sex Difference in Certified-Real Recourse (corrected 2026-12-06):** In CARE-LG's pooled-NHANES results (`CARE-LG/experiment_final/results/tables/fairness_tier_split.csv`, rows `nhanes_pooled,sex`):
   - Tier 1 (certified real): **female 89.51 %** (n = 5,415) vs **male 48.23 %** (n = 9,587), a difference of **41.28 percentage points favouring women**.
   - Tier 3 (certified none): female 0.0 % vs male 5.70 %.
   - NHANES 2017–2020: female 75.58 % vs male 21.52 % Tier 1.
   - The cause of this difference has **not** been established.
   - *Previous wording (retained for traceability; incorrect): "Severe Demographic Disparity (41.3% Female Recourse Gap): Because PCE risk equations penalize post-menopausal age sharply in females, static observational recourse fails to find valid paths for 41.3% of high-risk women."*
   - The same misreading remains in `architecture/sec_care_architecture.md`, `experiments/experimental_protocol.md` (H1) and `phases/phase1_7_care_lg_audit_and_proposal.md`. Those documents are not edited here; see `phases/phase10_m6_plan.md` §0.
4. **Lack of Stepped-Care Medical Knowledge:** Does not model guideline-directed stepped-care escalation (monotherapy $\to$ dual $\to$ triple).
5. **No Pharmacological Kinetic Modeling:** Biomarkers are shifted simultaneously without steady-state kinetics or non-double-counting rules.
6. **No Longitudinal Uncertainty Representation:** Assumes counterfactual biomarker drops occur with 100% deterministic certainty.
7. **Ad-hoc Floating-Point ASP Semantics:** Used floating-point intervals in Clingo that lacked formal integer arithmetic soundness and complete infeasibility proofs.
8. **Unverified Clinical Knowledge Tables:** Contained arbitrary bounds (such as an ungrounded 5.5% HbA1c floor) without clinical trial citations.

---

## 3. The Approved Extension: Sec-CARE

Sec-CARE (*Sequential Causal Algorithmic Recourse*) transforms CARE-LG into a **multi-stage, trial-anchored sequential causal recourse engine verified by temporal Answer Set Programming**.

### Key Innovations:
1. **Discrete 3-Stage Horizon:** Replaces static counterfactuals with a 3-stage clinical encounter model ($k=1$ at 12w, $k=2$ at 24w, $k=3$ at 52w). Continuous-time Neural ODEs were evaluated and formally rejected in Phase 8 due to NHANES cross-sectional data limitations and real-world clinical consultation realities.
2. **Trial-Anchored Efficacy Engine:** Interventions are anchored in high-quality randomized trial meta-analyses:
   - SBP: **Law et al. (2003, *BMJ*)** Table 2 class-specific values, centered at the true baseline mean of $154\text{ mmHg}$ ($\text{slope } \beta = 0.10$).
   - Combination Additivity: **Wald et al. (2009, *Am J Med*)** 42 factorial trials, observed/expected ratio of $1.01$ ($95\%\text{ CI: } 0.90\text{ to } 1.12$).
   - Total Cholesterol: **STELLAR Trial (Jones et al., 2003, *Am J Cardiol*)** Table 3 direct TC reductions (with Rosuvastatin 5 mg flagged as external VOYAGER extrapolation).
   - Stage 4 CKD Chlorthalidone: **CLICK Trial (Agarwal et al., 2021, *NEJM*)** conditional eligibility for chlorthalidone below eGFR 30.
3. **Temporal Answer Set Programming:** Clingo encodes 2025 AHA/ACC stepped care, class persistence, and absolute contraindications (e.g. no dual RAS blockade) using scaled integer arithmetic ($\times 1000$) to guarantee formal `UNSAT` infeasibility certification.
4. **Multi-Source Uncertainty Model:** Decomposes total variance into measurement error ($\sigma_{\text{meas}} = 3.5\text{ mmHg}$), biological noise ($\sigma_{\text{bio}} = 3.0\text{ mmHg}$), individual treatment response ($\sigma_{\text{ITR}} \le 1.8\text{ mmHg}$ per Senn, 2016 as assumed sensitivity parameter), and adherence ($\sigma_{\text{adh}} = 2.5\text{ mmHg}$), with multi-stage $\text{AR}(1)$ persistence evaluated as a sensitivity curve $\rho \in [0.0, 0.75]$.

---

## 4. Master Document Index in `research/`

All scientific documents have been organized in the `research/` directory:

```
C:\AI_Research\research\
├── HANDOFF.md                                    # This master handoff & implementation roadmap
├── RECONCILIATION_REPORT.md                      # Phase 9.6.2 reconciliation & Git integrity audit
├── architecture\
│   └── sec_care_architecture.md                  # Comprehensive system architecture & data flow
├── clinical\
│   ├── clinical_guidelines_and_rules.md          # 2025 AHA/ACC & 2026 ADA guidelines, 16-state graph, contraindications
│   ├── treatment_response_models.md              # Law et al. (2003), Wald et al. (2009), STELLAR Table 3, kinetics
│   ├── m1_candidate_contraindications.md         # [added 2026-12-04; erratum 2026-12-05] CAND-1…CAND-10 (renamed from N-1…N-6)
│   ├── m1_original_D1-D5_N6_definitions.md       # [added 2026-12-05] verbatim archive of D1–D5, N1–N8 and the 8 N6 rows
│   ├── m1_decision_register.md                   # [added 2026-12-05] adopted post-audit modelling policies (prevail)
│   └── m1_evidence_gap_register.md               # [added 2026-12-05] living register of unverified claims (EG-01…EG-16)
├── mathematics\
│   ├── action_space_combinatorics.md             # Mathematical proofs of 64, 10, 110, 70.4k, 422.4k, pruning bounds
│   └── uncertainty_model.md                      # 4-way variance decomposition, Senn (2016) ITR, AR(1) sensitivity
├── experiments\
│   └── experimental_protocol.md                  # Hypotheses H1-H4, NHANES cohort, open pre-M6 protocol items
└── phases\                                       # Verbatim archive of all completed phase reports (Phases 0–9.6.1)
    ├── phase0_setup.md                           # Phase 0 Setup
    ├── phase1_7_care_lg_audit_and_proposal.md    # Phases 1–7 (CARE-LG Audit, Lit Review, 5 Directions, Hypotheses)
    ├── phase8_feasibility_review.md              # Phase 8 Feasibility Review (Trial evidence, ODE rejection)
    ├── phase9_architecture_blueprint.md          # Phase 9 System Blueprint
    ├── phase9_1_blueprint_correction.md          # Phase 9.1 Blueprint Corrections (Causal ID, Dataset boundaries)
    ├── phase9_2_scientific_validation.md         # Phase 9.2 Validation (2025 AHA/ACC, 2026 ADA, PCE vs PREVENT)
    ├── phase9_3_critical_audit.md                # Phase 9.3 Critical Evidence Audit (LMF, Law et al., Statins)
    ├── phase9_4_evidence_verification.md         # Phase 9.4 CDC FTP Verification & Public N=24,518 Lock
    ├── phase9_5_mathematical_consistency.md      # Phase 9.5 Action Space & Combination Review
    ├── phase9_6_search_space_audit.md            # Phase 9.6 Draft Audit (contains items superseded by 9.6.1/9.6.2)
    ├── phase9_6_1_verification_pass.md           # Phase 9.6.1 Final Verification Pass & Readiness Matrix
    ├── phase10_m1_report.md                      # [added] M1 implementation report (erratum 2026-12-05)
    ├── phase10_m1_acceptance_audit.md            # [added] M1 independent acceptance audit (erratum 2026-12-05)
    ├── phase10_m1_post_audit_resolution_plan.md  # [added] post-audit resolution plan
    ├── phase10_m1_correction_plan.md             # [added 2026-12-05] M1 correction pass (IMPLEMENTED 2026-12-05, amended §8)
    ├── phase10_m1_correction_plan_review.md      # [added 2026-12-05] approval review (CR-1…CR-12)
    ├── phase10_m2_execution_plan.md              # [added 2026-12-05] M2 execution plan
    ├── phase10_m2_report.md                      # [added 2026-12-05] M2 implementation report
    ├── phase10_m3_report.md                      # [added 2026-12-05] M3 implementation report
    ├── phase10_m4_report.md                      # [added 2026-12-05] M4 temporal verifier report
    ├── phase10_m5_plan.md                        # [added 2026-12-06] M5 uncertainty plan (rev 3.1)
    ├── phase10_m5_report.md                      # [added 2026-12-06] M5 implementation report (incl. §9 R1–R5)
    ├── phase10_m5_acceptance_review.md           # [added 2026-12-06] M5 acceptance review + corrections
    ├── phase10_m6_plan.md                        # [added 2026-12-06] M6.1 protocol rev 3.1 (ACCEPTED, FROZEN)
    ├── phase10_m6_2_feasibility_report.md        # [added 2026-12-06] M6.2 pre-download feasibility
    ├── phase10_m6_2_nhanes_to_seccare_map.csv    # [added 2026-12-06] NHANES -> Sec-CARE input mapping
    ├── phase10_m6_2_protocol_compatibility_audit.md  # [added 2026-12-06] primary-evaluation feasibility audit
    ├── phase10_m6_2_structural_invariance_audit.md   # [added 2026-12-06] B-struct invariance audit
    ├── phase10_m6_2_final_bstruct_verification.md    # [added 2026-12-06] final B-struct verification (M6.2 closeout)
    ├── phase10_m6_2_d_m6_19_resolution.md            # [added 2026-12-06] D-M6-19 dialysis skip pattern (UNRESOLVED)
    ├── phase10_m6_2_d_m6_20_resolution.md            # [added 2026-12-06] D-M6-20 risk input vs PCE (supported for native primary; corrected 2026-12-08)
    ├── phase10_m6_2_d_m6_08_resolution.md            # [added 2026-12-08] D-M6-08 dose representation (PROPOSED, pending review)
    ├── phase10_m6_2_d_m6_18_resolution.md            # [added 2026-12-08] D-M6-18 confirmatory set / Option A (PROPOSED, pending review)
    ├── phase10_m6_2_consolidated_feasibility_review.md # [added 2026-12-08] consolidated M6.2 review (closure recommendation, pending review)
    ├── phase10_m6_3_architecture.md                  # [added 2026-12-08] M6.3 evaluation architecture (refined, verified)
    ├── phase10_m6_3_1_implementation_report.md       # [added 2026-12-08] M6.3-1 synthetic-first evaluation foundation (+ acceptance review §10)
    └── phase10_m6_3_decision_register.md             # [added 2026-12-08] M6.3 decisions D-M6.3-01..04; limitation L-M6.3-01
```

---

## 5. Strict Scientific Boundaries & Implementation Constraints

When implementing Sec-CARE, the following constraints must be strictly obeyed:

1. **Absolute Repository Isolation:**
   - **DO NOT TOUCH [CARE-LG/](file:///C:/AI_Research/CARE-LG).** The baseline repository must remain 100% frozen, unmodified, and clean.
   - All Sec-CARE source code must reside in `C:\AI_Research\sec_care\` (`sec_care/knowledge/`, `sec_care/rules/`, etc.) and tests in `C:\AI_Research\tests_seccare\`.
2. **Preserve Mathematical & Combinatorial Bounds (Canonical Phase 9.6.1 / 9.6.2):**
   - Non-diabetic baseline space is strictly **70,400 trajectories** ($64 \times 10 \times 110$).
   - Diabetic baseline space is strictly **422,400 trajectories** ($64 \times 10 \times 110 \times 6$).
   - Canonical 16-state BP graph yields **110** paths from `'0'`; hyperkalemia ($K^+ > 5.0, \text{eGFR} \ge 30$) yields **24** BP paths; severe CKD ($\text{eGFR} < 30$) separates CLICK-eligible chlorthalidone (**24** w/ hyperkalemia) from thiazide-excluded branches (**7** w/ hyperkalemia, **41** w/ normal $K^+$); conditional escalations yield **71** (`R-ESCAL-STAGE2`), **13** (`R-ESCAL-STAGE2` + hyperkalemia), and **17** (`R-ESCAL-COMBO`).
3. **Clinical Rule Integrity & Provisional Model Assumptions:** *(Post-M1 note, 2026-12-05: the classifications of `C-HCTZ-CKD`, `C-STAT-LIVER` (ALT trigger), `C-RAS-HYPERK`, `R-ESCAL-*`, `R-STAT-FENO` and the metformin 45 boundary below are amended by `research/clinical/m1_decision_register.md`; see §1.1.)*
   - Dual RAS blockade (`ACEi + ARB`) is strictly prohibited in Clingo (`:-`).
   - Beta-blockers are excluded from first-line hypertension recourse without compelling cardiac indication; in asthma (`J45`), **non-selective** $\beta$-blockers are contraindicated (`C-BB-NONSEL-ASTHMA`), whereas **cardioselective** $\beta_1$-blockers (`R-BB-CARDIOSEL-ASTHMA`) are **not** a blanket ban and remain conditionally permitted when a compelling cardiac indication coexists with controlled asthma.
   - Encode threshold-stratified **Metformin CKD rules** (`C-MET-CKD-CONTRA` at $\text{eGFR} < 30$; `C-MET-CKD-NOINIT` forbidding initiation at $\text{eGFR } 30\text{--}45$; `R-MET-CKD-CONT` flagging benefit–risk reassessment for continuation at $30\text{--}45$), **Statin–Fibrate separation** (`DDI-STAT-GEM` strict ban on gemfibrozil vs `R-STAT-FENO` cautious fenofibrate allowance in Tier 1), **CLICK chlorthalidone rules** (`R-CHLOR-CLICK` limited to Stage 4 CKD $\text{eGFR } 15\text{ to } <30$, loop $\le 200\text{ mg}$ furosemide eq., 12-week evidence horizon extrapolated via sensitivity assumption), plus `C-RAS-HYPERK`, `C-ACE-PREG`, `C-HCTZ-CKD`, `C-STAT-LIVER`, `R-ESCAL-STAGE2`, `R-ESCAL-COMBO`, and model assumptions (`R-VEL-SBP` $\le 25$, `R-VEL-DBP` $\le 15$, `R-BMI-FLOOR` $\ge 18.5$).
   - No arbitrary HbA1c floor (removed per 2026 ADA).
   - **SBP/DBP Floors:** Hard model floor is $\text{SBP} \ge 90\text{ mmHg}$ (`R-BP-FLOOR-S`) and $\text{DBP} \ge 60\text{ mmHg}$ (`R-BP-FLOOR-D`); $\text{SBP} \ge 100\text{ mmHg}$ is a soft warning threshold and sensitivity scenario. Disclose explicitly as research optimization bounds, not universal clinical thresholds.
4. **Pharmacological Steady State:**
   - Maintained medications at Stage 2 and Stage 3 contribute strictly $0\%$ incremental reduction.
5. **Acknowledge Data Boundaries & Open Protocol Items:**
   - NHANES public-use linked mortality cohort is strictly $N = 24,518$ (cycles 1999–2016); 2017–March 2020 linkage is restricted-use only.
   - Experimental-protocol discrepancies (`C-CHVAE` vs `DiCE/FACE/GS`, `220 vs 240 months`, `EXP-4/5` alignment) remain open for pre-Milestone-6 reconciliation.
6. **Gated Workflow & Environment Prerequisite:**
   - Execute one milestone at a time; do not advance to Milestone 2 automatically.
   - Global Python environments currently lack `clingo>=5.8.2` and `pytest>=9.1.1`; setting up an isolated virtual environment for `sec_care/` is required once Milestone 1 unlocks.

---

## 6. Phase 10 Implementation Roadmap (Reconciled with Phase 9.2)

Phase 10 is partitioned into six discrete, test-driven milestones:

| Milestone | Module / Target | Description & Deliverables | Primary Test Verification |
| :--- | :--- | :--- | :--- |
| **Milestone 1** | **Knowledge Base & Symbolic Rules** | Codify 2025 AHA/ACC & 2026 ADA guidelines, CLICK chlorthalidone logic, drug ontology (`sec_care/knowledge/`), validated CSVs (`guidelines_validated.csv`, `ddi_matrix.csv`), and temporal ASP rules (`sec_care/rules/rules_temporal.lp`). | Tests in `tests_seccare/` verifying valid 16-state BP transitions, dual RAS blocking, contraindications, conditional escalations, and scaled integer semantics. |
| **Milestone 2** | **SCM & Trial-Anchored Causal Efficacy Engine** | Implement clinical SCM transitions (`sec_care/scm/`), Law et al. (2003) Table 2 BP response centered at 154 mmHg, STELLAR Table 3 TC response, Wald et al. (2009) 1.01 additivity, and 0% steady-state maintenance rule. | `tests_seccare/` unit tests verifying baseline-proportional scaling, 0% double-counting, and velocity bounds. |
| **Milestone 3** | **Action Space & Sequential Stepped-Care Planner** | Implement graph traversal & risk-stratified planning (`sec_care/planner/`) over the exact 16-state BP graph (110 paths), 10 lipid paths, 64 lifestyle paths, diabetic expansion (422,400), and exact pruning bounds. | Combinatorial tests verifying 70,400 non-diabetic, 422,400 diabetic, and recalculated CKD/escalation pruning bounds. |
| **Milestone 4** | **Temporal ASP Verifier & Certificate Generator** | Integrate Clingo solver with Python planner (`sec_care/verifier/`); encode patient state, actions, and scaled integer PCE evaluation; generate sound `UNSAT` certificates. | Tests verifying Clingo-Python transition isomorphism and formal `UNSAT` certification on infeasible profiles. |
| **Milestone 5** | **Multi-Source Uncertainty & Three-Tier Pipeline** | Implement 4-way variance decomposition, Senn (2016) $\sigma_{\text{ITR}}$ sensitivity, $\text{AR}(1)$ $\rho \in [0.0, 0.75]$, and integrated recourse pipeline (`sec_care/uncertainty/`, `sec_care/recourse/`, `sec_care/reporting/`). | Simulation tests verifying confidence bounds $\mathbb{P}(\text{Risk}_3 \le \tau) \ge 1 - \delta$ across sensitivity spectra. |
| **Milestone 6** | **Benchmark Suite & Statistical Evaluation** | Resolve open pre-Milestone-6 protocol discrepancies; ingest NHANES ($N = 24,518$), benchmark Sec-CARE against baselines, and compute LOF, sex disparity, and survival metrics (`sec_care/eval/`). | Reproduce benchmark tables, paired McNemar/Wilcoxon tests, and survival E-value analyses without modifying CARE-LG. |

---

## 7. How to Begin Milestone 1

When authorized by the user to begin **Phase 10 — Milestone 1**:
1. Create an isolated Python environment with `clingo>=5.8.2` and `pytest>=9.1.1` (leaving global Python and `CARE-LG/` untouched).
2. Create directory structure:
   - `C:\AI_Research\sec_care\knowledge\` (`__init__.py`, `ontology.py`, `guidelines.py`, `guidelines_validated.csv`, `ddi_matrix.csv`)
   - `C:\AI_Research\sec_care\rules\` (`rules_temporal.lp`)
   - `C:\AI_Research\tests_seccare\` (`test_knowledge.py`, `test_rules.py`)
3. Document source reference and applicability classification for every encoded rule.
4. Run `pytest tests_seccare/` and verify 100% pass rate without suppressing tests or weakening clinical constraints.
5. Update `research-state.md`, report all deliverables, and stop for user review before proceeding to Milestone 2.

**Update 2026-12-06 (M6.2 CLOSEOUT, documentation only):** final B-struct verification `phases/phase10_m6_2_final_bstruct_verification.md`.
- **Structural BP invariance:** supported by the M3/M5 code audit. Ranking inputs, tie-breakers and the selected BP trajectory are BP-only. M4 status, M5 BP classes and the primary endpoint do not change across the hepatic-failure / ALT scenarios. The complete trajectory (statin path, TC/HDL, M5 cholesterol outputs) can change for baseline statin users.
- **B5 compatibility: UNVERIFIED.** No B5 implementation exists.
- **B-struct = conditional candidate.** It requires a formal protocol amendment and all preconditions:
  - (1) amendment with a prespecified Option-A fallback;
  - (2) B5 implemented to the stated specification, with tests;
  - (3) empirical 6-scenario invariance check for B0 and B5;
  - (4) D-M6-19, D-M6-20 and the medication mappings fixed before evaluation;
  - (5) lipid "maintain", no cholesterol goal in the endpoint;
  - (6) stratified reporting, with Option C as secondary.
- **Current protocol position: Option A.** The frozen confirmatory comparison is infeasible as specified (S0 = ∅ ⇒ C = ∅) until B5 compatibility and the other preconditions are established. Frozen E1 remains the overall-cohort primary descriptive estimand.
- **M6.1 rev 3.1 unchanged (frozen; no amendment).**
- **Unresolved:**
  - D-M6-19 (dialysis skip pattern);
  - D-M6-20 (risk10 / stage2 vs PCE);
  - medication mappings (ARNI category 482, fenofibric acid, diabetes "borderline", glycemic baseline representation);
  - D-M6-08 (labelled dose assumption);
  - creatinine IDMS traceability;
  - NCHS Data User Agreement (manual);
  - D-M6-12 / D-M6-14 (CARE-LG).
- **Not done:** no B5, no NHANES download, no simulation, no benchmark code, no M6.3. M1–M5 and CARE-LG unchanged.

**Update 2026-12-06 (M6.2 decision resolution):**
- **D-M6-19 (dialysis skip): UNRESOLVED.**
  - KIQ025 = 2 → known absence (labelled at interview); refused / don't know / no record → UNKNOWN.
  - KIQ022 = 2 (skipped) and KIQ025 = 1 (past 12 months vs current) have no documentary support and stay UNKNOWN.
  - Blocker options: evidence, a labelled S2 assumption, or a structural eGFR ≥ 30 route with audit and amendment.
- **D-M6-20 (risk input vs PCE): PROPOSED, pending review** (`phases/phase10_m6_2_d_m6_20_resolution.md`).
  - PCE is not required anywhere in the frozen native primary evaluation. risk10 = UNKNOWN for all participants (explicit token).
  - R-ESCAL-STAGE2 is its only consumer. Branch `stage2` is needed only for treatment-naive SBP 130–139 and DBP < 90 (S1 × 2).
  - PCE is optional (endpoint O / labelled S2) and not valid as-is: unverified coefficients; race equations; oscillometric-only BP; ambiguous treatment / smoking / diabetes definitions; prior ASCVD not excluded.
  - No amendment is needed for the decision.
- **B-struct** *(wording superseded 2026-12-08, see the update below)*:
  - `branch:dialysis` and `branch:stage2` are outside its allowed set;
  - `stage2` changes BP admissibility, so it is not covered by the hepatic / ALT invariance argument.
- **Option A remains the protocol position.**
- M6.1 unchanged; no download, simulation, B5 or M6.3.

**Update 2026-12-08 (D-M6-20 review corrections, documentation only):**
- **D-M6-20: SUPPORTED for the native primary evaluation**, subject to these clarifications (`phases/phase10_m6_2_d_m6_20_resolution.md`):
  - risk10 input = explicit UNKNOWN for every participant; never converted to a known value;
  - readiness (unchanged) marks it `not_needed` for treated baselines and for naive patients with known SBP ≥ 140 or DBP ≥ 90;
  - branch `stage2` handles naive patients with SBP 130–139 and DBP < 90.
- **D-M1-ESCAL-PROVISIONAL: UNRESOLVED.**
  - The rule's risk threshold is unverified.
  - Whether the applicable criterion is PCE-based or PREVENT-based is unresolved.
  - No clinical validity claim for R-ESCAL-STAGE2.
- **D-M6-19: UNRESOLVED.**
- **B-struct:** not currently demonstrated to be feasible or sufficiently representative. The unresolved D-M6-19 dialysis mapping and exclusion of patients requiring the Stage-2 branch remain substantial feasibility limitations. No cohort size is estimated without NHANES data.
- **Option A remains the current protocol position.**
- M6.1, M1–M5 and CARE-LG unchanged.

**Update 2026-12-08 (D-M6-08 dose representation audit, documentation only):** `phases/phase10_m6_2_d_m6_08_resolution.md`.
- **Evidence:**
  - NHANES P_RXQ_RX / RXQ_DRUG give medication identity and class (incl. combinations; ARB category 56), but no strength, dose, frequency or adherence.
  - M1 rejects an UNKNOWN baseline BP state or statin tier; M2 effects are dose-specific.
  - The baseline BP dose affects the primary endpoint; the statin tier does not, but it affects statin rules and cholesterol outputs.
  - M5 does not model baseline-dose uncertainty.
- **D-M6-08: PROPOSED (evidence-supported), pending review.** Confirm the frozen M6.1 §4.3 rule (standard dose / statin tier 1 as labelled assumptions) with safeguards:
  - observed dose = UNKNOWN recorded separately;
  - assumed inputs labelled; statin agent-equivalence label;
  - no dose-level effect claims;
  - treated / untreated strata reported (whether that needs a logged note or an amendment is unresolved).
- **Options:** A (dose-documented only) leaves untreated patients only; B (UNKNOWN dose) is not supported without M1–M5 changes; D reduces to A for the primary analysis.
- **Unchanged:** D-M6-19, D-M1-ESCAL-PROVISIONAL and D-M6-18 unresolved; Option A protocol position. M6.1, M1–M5 and CARE-LG unchanged.

**Update 2026-12-08 (D-M6-08 clarification pass, documentation only):**
- RXDDRGID is one code per generic name, and RXDDRUG holds standard generic names. NHANES documents the same name and code covering different dosages. So there is **no dose embedded in identity and no partial recovery**.
- The frozen §4.3 wording prespecifies standard dose / statin tier 1 as labelled assumptions for the no-dose case. The first branch applies.
- Observed dose UNKNOWN vs the assumed label is kept in the per-patient mapping record (same mechanism as §4.4 `NA_BY_DEFINITION`). No M1–M5 or protocol change.
- The treated / untreated breakdown is not an RQ7 subgroup, but it is permitted as descriptive exploratory reporting (§9.4). Record it in the deviation log before outcomes; no amendment.
- **D-M6-08: PROPOSED (clarified), pending review.**
- Unresolved: dose-assumption effect; restricted-use data; statin agent equivalence; data-level RXDDRUG check.
- Other decisions unchanged; Option A remains the protocol position.

**Update 2026-12-08 (D-M6-08 final wording correction, documentation only):**
- **Corrected:** BP-untreated patients need no assumed baseline antihypertensive dose. The tier-1 statin assumption may still affect their cholesterol-related outputs. The baseline statin tier does not affect the primary BP endpoint (structural invariance audit). This supersedes the earlier "untreated stratum is dose-assumption-free" wording.
- **Treated / untreated breakdown:** confirmed descriptive / exploratory under M6.1 §9.4. No change to cohort, endpoint or estimand; no confirmatory hypothesis.
- **Deviation-log entry:** drafted in report §10.5, to be recorded before outcome computation. M6.1 is not modified.
- **D-M6-08: PROPOSED, pending independent review.**

**Update 2026-12-08 (D-M6-18 confirmatory set audit, documentation only):** `phases/phase10_m6_2_d_m6_18_resolution.md`.
- **Executability:** the frozen confirmatory comparison is methodologically specified but **not operationally executable**: C ⊆ S0 and S0 = ∅ (acute hepatic failure mandatory, no NHANES source).
- **Rest of the plan:** E1 and the other prespecified estimands stay defined. They are executable once the harness and mapping exist; any B0–B5 quantity also needs B5 (not implemented).
- **Alternatives:** B (selects on model outputs), B-struct (excluded by D-M6-19 / D-M6-20 branches that change BP admissibility; not demonstrated feasible), C (intention-to-plan estimand) and S2-primary (contradicts D-M6-07). None is demonstrated feasible.
- **D-M6-18: PROPOSED, pending review — retain Option A.**
  - Record the confirmatory comparison as not executable; no substitute confirmatory analysis.
  - Deviation-log text drafted (report §6). An amendment remains permitted by the §4.3 freezing rule only if decided before outcomes.
- **Other decisions unchanged:** D-M6-08 proposed (ready for acceptance); D-M6-19 unresolved; D-M6-20 supported with clarifications; D-M1-ESCAL-PROVISIONAL unresolved. M6.1, M1–M5 and CARE-LG unchanged.

**Update 2026-12-08 (M6.2 consolidated feasibility review, documentation only):** `phases/phase10_m6_2_consolidated_feasibility_review.md`.
- **Statuses:**
  - D-M6-08 PROPOSED (clarified);
  - D-M6-18 PROPOSED (Option A);
  - **D-M6-19 UNRESOLVED** (no new evidence; not blocking for descriptive evaluation, since the frozen §4.4 UNKNOWN → branch applies);
  - D-M6-20 SUPPORTED with clarifications;
  - **D-M1-ESCAL-PROVISIONAL UNRESOLVED.**
- **New secondary evidence (ACC 1 Oct 2025; AMA 11 Sep 2025; guideline DOIs Crossref-verified):** the 2025 AHA/ACC guideline uses PREVENT 10-year total-CVD risk ≥ 7.5 %, with CVD / CKD / diabetes qualifiers and two-drug initial therapy for most stage 2 patients. The encoded M1 gate is PCE-oracle risk10 ≥ 10 %, and R-ESCAL-COMBO is SBP ≥ 160 or > target + 20.
  - risk10 is UNKNOWN for everyone, so the gate value never enters the evaluation.
  - R-ESCAL-COMBO's possible misalignment affects treatment-naive k1 plans and is not absorbed by a branch.
  - No guideline-concordance claims. Full text and corrections still unread. M1 not changed.
- **Cross-decision check:** consistent; nothing reopened.
- **Executability:** protocol specified but not yet operationally executable (harness, mapping, baselines incl. B5, NCHS terms, pilot / budget). The confirmatory comparison is not executable.
- **Recommendation (pending review):**
  - close M6.2 as complete with documented unresolved dependencies;
  - no amendment for the descriptive programme under Option A;
  - three deviation-log entries before outcomes;
  - M6.3 needs explicit authorization.

**Update 2026-12-08 (M6.2 consolidated review: escalation-rule correction pass, documentation only):** supersedes the escalation wording of the preceding entry (kept above).
- **Primary source:** 2025 AHA/ACC multi-society guideline, *Circulation* DOI 10.1161/CIR.0000000000001356 (PMID 40811497) and *JACC* DOI 10.1016/j.jacc.2025.05.007, Crossref-verified. The full text was not retrievable in this session (HTTP 403; not in PMC), so its content is recorded as reviewer-reported and consistent with the ACC / AMA summaries. Verbatim wording, class of recommendation / level of evidence and the corrections remain unread.
- **Guideline:**
  - stage-1 medication at BP ≥ 130/80 with clinical CVD, previous stroke, diabetes, CKD, or PREVENT 10-year CVD risk ≥ 7.5 %;
  - stage 2 (SBP ≥ 140 or DBP ≥ 90): two first-line agents of different classes.
- **M1 (unchanged):**
  - R-ESCAL-STAGE2: SBP ≥ 140 ∨ DBP ≥ 90 ∨ risk10 ≥ 10 % → any treatment at k1;
  - R-ESCAL-COMBO: SBP ≥ 160 or > target + 20, no DBP criterion → dual at k1.
  - **Not equivalent**; no concordance claim.
- **Clarified:**
  - only the **risk disjunct** (risk10 ≥ 10 %) never enters the native evaluation (risk10 UNKNOWN; `stage2` branch);
  - the 140/90 BP disjuncts and the R-ESCAL-COMBO thresholds **do** enter and shape treatment-naive k1 plans.
- **D-M1-ESCAL-PROVISIONAL remains UNRESOLVED** pending explicit authorization to reopen M1. D-M6-19 remains UNRESOLVED; D-M6-08 and D-M6-18 remain PROPOSED; D-M6-20 remains SUPPORTED with clarifications.
- M1 rules / code / register and M6.1 unchanged.

**Update 2026-12-08 (M6.2 ADMINISTRATIVE CLOSURE, user decision):**
- **M6.2: documentation-complete and CLOSED.**
- **D-M6-08: ACCEPTED.** The clarified standard-dose representation (frozen §4.3 no-dose branch; labelled assumptions; observed dose UNKNOWN kept in the mapping record; treated / untreated breakdown descriptive under §9.4). Assumptions, limitations and evidence gaps preserved.
- **D-M6-18: ACCEPTED, Option A.** The confirmatory comparison remains infeasible; no replacement confirmatory test.
- **D-M6-19: UNRESOLVED.** Dialysis absence is never inferred from skipped NHANES responses.
- **D-M1-ESCAL-PROVISIONAL: UNRESOLVED.** M1 unchanged; no guideline-concordance claim.
- **D-M6-20: SUPPORTED with clarifications** (unchanged).
- **Permitted direction:** descriptive evaluation under Option A, with deviation-log entries before outcomes.
- **M6.3: NOT started; NOT authorized; not yet executable.**
- **Prerequisites:** evaluation harness, input mapping, comparators incl. B5, NCHS data-use acceptance, download authorization, pilot scenario-budget determination (D-M6-16).
- **Next milestone:** M6.3 preparation and implementation, **pending explicit user authorization**.

**Update 2026-12-08 (M6.3-1 implemented, authorized):**
- `sec_care/eval/` created: config, records, scenarios, status, methods/B0, estimands, run.
- 13 synthetic fixtures; 7 test modules.
- **76 new tests pass; full suite 1,406 passed.** Determinism byte-identical; enumeration equals brute force (12 cases).
- **Finding:** the M3 planner requires ASP patient constant `p`; handled in the harness (M1–M5 unchanged).
- Synthetic software conformance only, not clinical validation. No data, mapping, B5 or pilot.
- M1–M5, M6.1 and CARE-LG unchanged.
- **Next:** M6.3-2 (input mapping on synthetic raw records), pending authorization. Report: `phases/phase10_m6_3_1_implementation_report.md`.

**Update 2026-12-08 (M6.3-1 acceptance review):**
- End-to-end SCENARIO_DEPENDENT tested (syn14).
- INCOMPLETE / EVALUATION_ERROR / NO_ADMISSIBLE_TRAJECTORY / ordinary planning failure shown distinct; none counts as E1 or E1-any success. INCOMPLETE is non-success even when every scenario would be met.
- Record ids preserved under the M3 constant-`p` workaround; batch-order independent.
- **L-M6.3-01** (M3 hard-coded patient constant `p`) recorded in `phases/phase10_m6_3_decision_register.md`; M1–M5 unchanged.
- **Full suite 1,420 passed** (90 M6.3-1 tests); 14-patient determinism byte-identical.
- Synthetic software conformance only, not clinical validation.
- **M6.3-1 ready for acceptance; M6.3-2 not started** (pending authorization).

**Update 2026-12-29 (M6.3-1 closure verification; M6.3-2 specification; documentation only):**
- **M6.3-1:** implementation report and acceptance review agree; 1,420 tests collected (1,330 + 90); L-M6.3-01 re-verified against the code; protected files unchanged. Stale notes corrected by addendum (root Git now exists, created by the project lead 2026-12-23; architecture §7 `runtime_s`). Report: `phases/phase10_m6_3_1_closure_report.md`. **Closure-verified; formal closure awaits the project lead.**
- **M6.3-2:** specification `phases/phase10_m6_3_2_specification.md`: mapping and cohort rules; fail-closed `PENDING_*` handling for open decisions. Open decisions **D-M6.3-05…15** (fenofibric acid, ARNI, glycemic baseline, DIQ010 borderline, fibrate-use-unknown finding, BP-relevance operationalisation, valid BP reading, IDMS, deviation wording, unspecified statins, past-30-days timing) are in `phases/phase10_m6_3_decision_register.md`.
- **Implementation of M6.3-2 NOT started; requires approval.** No code changed; no data, B5, pilot or experiment.

**Update 2026-12-29 (project lead decisions):**
- **M6.3-1 ACCEPTED and CLOSED.**
- **M6.3-2 approved** for synthetic-only implementation.
- **Approved mapping decisions:**
  - D-M6.3-05: fenofibric acid → NON_REPRESENTABLE;
  - D-M6.3-06: sacubitril/valsartan → NON_REPRESENTABLE, never ARB;
  - D-M6.3-07: unsupported glycemic regimens → NON_REPRESENTABLE;
  - D-M6.3-08: DIQ010 = 3 → UNKNOWN.

**Update 2026-12-29 (M6.3-2 implemented, synthetic only):**
- `sec_care/eval/mapping.py` and `cohort.py` created; raw-record mode added to `run.py`; 18-record synthetic raw fixture.
- **92 focused tests pass; full suite 1,512 passed** (0 failed, 0 skipped; exit code 0). Raw CLI run deterministic.
- Synthetic software conformance only, not clinical validation.
- **Open:** D-M6.3-10…17, with interim rules in code. D-M6.3-16 (ezetimibe etc.) and D-M6.3-17 (other thiazide agents) are new.
- **Gates G2–G8 unchanged.** M1–M5, M6.1 and CARE-LG unchanged.
- **Next:** none authorized.

**Update 2026-12-29 (M6.3 decision resolution):**
- D-M6.3-09…17 resolved or dispositioned from NHANES documentation (P_BPQ, P_BPXO, P_RXQ_RX, RXQ_DRUG, P_BIOPRO, creatinine method files). See `phases/phase10_m6_3_decision_register.md` §R.
- **Resolved:**

| Decision | Resolution |
|---|---|
| D-M6.3-11 | BP readings: every released reading is valid; NCHS edits enforced |
| D-M6.3-12 | Creatinine "standardized against ID/MS" |
| D-M6.3-14 | Unspecified statin → tier 1 with label |
| D-M6.3-16 | Ezetimibe and other lipid agents → NON_REPRESENTABLE |
| D-M6.3-17 | Other thiazide agents stay NON_REPRESENTABLE |
| D-M6.3-10 | BP relevance = RXQ BP-lowering drug or BPQ050A = 1 |
| D-M6.3-09 | Recorded limitation |

- **Evidence gap, kept as a labelled assumption:** D-M6.3-15 (past 30 days = current use).
- **Deviation log** `phases/phase10_m6_deviation_log.md`: entries DL-01 (BP relevance), DL-02 (non-BP NON_REPRESENTABLE reasons) and DL-03 (D-M6-08 breakdown). *(Was: all PROPOSED, needing sign-off; approved 2026-12-29, see next entry.)*
- **Tests:** focused 110 passed; full suite 1,530 passed, 0 failed, 0 skipped (342.9 s); exit code 0.
- **Superseded:** the "Open: D-M6.3-10…17" line of the previous entry.
- **Gates G2–G8 unchanged.** M1–M5, M6.1 and CARE-LG unchanged.

**Update 2026-12-29 (deviation log approved, project lead):**
- **DL-01, DL-02 and DL-03 APPROVED** (2026-12-29), before any outcome was computed. Wording unchanged; documentation only.
- D-M6.3-10 and D-M6.3-13 are now fully resolved.
- No M6.3 mapping decision remains open.
- **Carried, not blocking:** D-M6-19, D-M1-ESCAL-PROVISIONAL, L-M6.3-01.
- **Next required gates (M6.3-4 ingestion):** G3 (pandas, D-M6-10), G4 (NCHS data-use terms, accepted by the project lead personally) and G5 (download authorization). G2 (B5) and G6–G8 are also unchanged and not authorized.

**Update 2026-12-29 (M6.3-4 NHANES ingestion, validation only):**
- **Authorizations used:** G3 (pandas pinned), G4 (NCHS terms accepted by the project lead), G5 (download).
- **Downloaded** the combined 2017–March 2020 pre-pandemic release: 11 XPT files (≈ 33.8 MB) plus 11 codebooks, all HTTP 200, hashes in `phases/phase10_m6_3_4_raw_manifest.json`. Raw data lives in `data/` and is excluded from Git.
- **New:** `sec_care/eval/ingest.py` (manifest verification, XPT loading, SEQN merge, Multum medication classification, ingestion report) and `tests_seccare/test_eval_ingest.py`. `cohort.py` / `mapping.py` are reused, not duplicated.
- **Merge integrity:** 15,560 participants; no unmatched or duplicate SEQN; no participant lost; 0 contract errors; 0 invalid M1 profiles.
- **Cohort flow (data availability, NOT outcomes):** N_elig **2,905**; EVALUABLE 1,570; NON_REPRESENTABLE 1,276; INSUFFICIENT_INFORMATION 59. Counts reconcile to 15,560.
- **Defect found and fixed (D-M6.3-18):** Multum category membership does not establish an antihypertensive indication (tamsulosin, acetazolamide). Eligibility now requires categories 42 / 56 / 48 / 156 or BPQ050A = 1; other agents still block representability; 141 participants are undetermined and flagged `PENDING_D-M6.3-18`.
- **Needs approval:** **DL-01a** (amends DL-01), PROPOSED in `phases/phase10_m6_deviation_log.md`.
- **Tests:** focused 180 passed; full suite 1,600 passed, 0 failed, 0 skipped (339.5 s); exit code 0.
- **No evaluation:** no pilot, B5 or main run; no E1 / E1-any / RQ2 / RQ3 / RQ4 and no outcome table.
- Report: `phases/phase10_m6_3_4_ingestion_report.md`. M1–M5, M6.1 and CARE-LG unchanged.

**Update 2026-12-29 (G6 preparation only — no pilot run):**
- **Proposed plan:** `phases/phase10_m6_3_5_pilot_plan.md` (M6.3-5 / gate G6): selection rule PILOT-SEL-1, pilot inputs/outputs/checks, failure criteria and the G6 approval checklist. **PROPOSED, not authorized, not executed.**
- **Reproducibility verified:** ingestion re-run from the same raw manifest into a clean directory — `raw_records.jsonl`, `mapping_records.jsonl`, `cohort_flow.csv` and `ingestion_report.json` all byte-identical (SHA-256 equal), exit code 0. Deterministic pilot selection is therefore possible with no RNG.
- **One unresolved decision blocks the pilot: D-M6.3-18 via DL-01a** (fail-closed gate in `run.evaluate_raw`; 141 records flagged). D-M6.3-02/03, D-M6.3-15, D-M6-19, D-M1-ESCAL-PROVISIONAL, L-M6.3-01 and D-M6-12/14 do **not** block it.
- **Harness gaps found (not yet implemented, need approval):** no `pilot` mode (`main` would demand the scenario budget the pilot is meant to inform); `run.write_tables` would emit E1 / CI tables, which §4.5 forbids for a pilot; ingestion writes JSONL while the runner expects `{"records": …}`.
- **Feasibility signal (counts only):** every one of the 1,570 EVALUABLE participants has 7–12 UNKNOWN mapped inputs; seven fields are UNKNOWN for all of them. Frozen §4.4's "S0 may be small" risk is live; no scenario count was enumerated.
- **No outcome computed:** no pilot, no B5/G2, no scenario budget/G7, no main run/G8; no E1 / E1-any / RQ1–RQ4 and no outcome table. Full regression not rerun.

**Update 2026-12-29 (G6 decision review + pilot implementation plan; no pilot run):**
- **ARNI conflict checked and dismissed:** DL-01a (eligibility) and the approved D-M6.3-06 (NON_REPRESENTABLE, never ARB) act on different tiers. `parse_medications` applies a product-level ARNI rule and `continue`s before the ingredient loop, so valsartan can never contribute the letter `B`. Verified on real data: 11 ARNI records, 5 ELIGIBLE, all 5 NON_REPRESENTABLE with `BP_AGENT_OUTSIDE_ACTION_SPACE:ARNI`, **0 EVALUABLE**; the other 6 excluded for core-input reasons only. *(Note: the sacubitril/valsartan approval is D-M6.3-06; D-M6.3-02 is the B5 decision.)*
- **Multum categories verified verbatim** in the downloaded `RXQ_DRUG.htm`: 42 ACE inhibitors, 56 angiotensin II inhibitors, 48 calcium channel blocking agents, 156 thiazide and thiazide-like diuretics, with 41 and 55 as the separate indication-defined categories that justify DL-01a.
- **New latent decision D-M6.3-19:** Multum category 342 RENIN INHIBITORS is unmapped (would classify as `OTHER`). **0 aliskiren rows in this release, so no count changes**; it would matter for the pooled-cycle cohort D2. Fix proposed, not implemented. Does not block G6.
- **Pilot harness implementation plan** added as §12 of `phases/phase10_m6_3_5_pilot_plan.md`: new `sec_care/eval/pilot.py`, 3-line `config.py` change, surgical `run.py` split so pilot mode never reaches `estimands`, new `tests_seccare/test_eval_pilot.py`. Not implemented.
- **Carried decisions vs gates (§13 of the plan):** only DL-01a blocks G6. D-M6-19 does not block but drives cost - `dialysis` is UNKNOWN for 1,530 of 1,570 evaluable records, so nearly every patient carries a dialysis branch. D-M1-ESCAL-PROVISIONAL, D-M6.3-15 and L-M6.3-01 affect reporting, not execution.
- **No outcome computed; nothing committed.** No pilot, B5/G2, budget/G7 or main run/G8. Full suite not rerun.

**Update 2026-12-29 (M6.3-5 pilot harness implemented; pilot NOT executed):**
- **New:** `sec_care/eval/pilot.py` (PILOT-SEL-1, validated JSONL adapter, selection freeze, pilot input builder) and `tests_seccare/test_eval_pilot.py` (33 tests).
- **Changed:** `sec_care/eval/config.py` (`MODES` gains `"pilot"`; pilot allows `scenario_budget = None` and requires `methods == ("B0",)`; wall-clock stop fields), `sec_care/eval/run.py` (`write_tables` raises in pilot mode; `pilot_patient_view` drops every E1 field; feasibility tables + `defects.json`; `PilotStopped` -> exit 3; manifest `milestone M6.3-5`), `tests_seccare/test_eval_config.py` (one case: `mode="pilot"` is now authorized, so the unknown-mode case uses `mode="dry-run"`).
- **Selection frozen (generated, not evaluated):** pool 1,570 EVALUABLE -> **100 unique ids**; stage A 28 (every fillable coverage cell, 0 unfilled), stage B 72; `selection_sha256 ac1945a405c7cdbc8c631811d6245737ecf3886c8f2b189ea30ece191d36888d`; `source_sha256 0645cdd4ff5821726714e3e4e4dee063c2e5ed0c184f6c342463939f7d5da32f`. Re-running the selector reproduced both output files byte-for-byte. Files live under `data/` (outside Git); hashes are recorded in `phases/phase10_m6_3_5_pilot_plan.md` §14.
- **No-outcome guarantee is structural:** pilot mode never reaches `estimands` (`write_tables` raises), `pilot_patients.jsonl` carries no `e1_success` / `e1_any_success`, and tests assert no `e1*.csv`, no `status_distribution*.csv` and no stratum table is produced.
- **Tests:** focused 33 + 218 passed; full regression **1,633 passed in 396.5 s, exit 0** (one clean run).
- **Still blocking execution:** **DL-01a approval** (the fail-closed gate refuses a non-synthetic run while 141 records carry `D-M6.3-18`) and the one-line `cohort.process` flag removal that follows it. D-M6.3-19 open and latent.
- M1-M5, the frozen M6.1 plan and CARE-LG unchanged; nothing committed. No pilot, B5/G2, budget/G7 or main run/G8.

**Update 2026-12-29 (G6 100-patient feasibility pilot EXECUTED; stopped for G7):**
- **Executed** `run.py` in `pilot` mode on the 100 frozen ids: **exit 0, 42 m 30 s, 100/100 patients, stop rule did not fire**. Report: `phases/phase10_m6_3_5_pilot_report.md`.
- **Applicability: S0 = 0, S1 = 100.** Every selected patient needs at least one branch; frozen §4.4's "S0 may be small" risk is observed fact.
- **Scenarios:** 2,226 total; min 6, median 24, max 216 (24 covers 94 % of patients, 48 → 98 %, 72 → 99 %). Enumeration alone takes 0.7 s for 100 patients.
- **Runtime:** per patient median 17.1 s, mean 25.5 s, max 545.3 s; per scenario mean 1.14 s. **The scenario count is a poor proxy for runtime** — the 545 s patient has 48 scenarios while the 216-scenario patient took 90 s. Key input to G7.
- **Defects:** 0 evaluation errors, 0 statuses outside frozen §6, 0 `VERIFICATION_FAILED`, 0 contract errors; 2,166 scenarios independently M4-re-checked as VERIFIED. **One model-specification finding:** `seqn-109712` (SBP 199/120, treatment-naive) returns `MODEL_SPECIFICATION_CONFLICT` in all 12 scenarios — a legitimate §6 status, recorded for G7/G8 scoping, not diagnosed (M1 is frozen).
- **Correction recorded:** DL-01a does **not** block the pilot. The fail-closed gate scans the run's own input, and none of the 100 selected records is pending; all 141 DL-01a-affected records carry an unestablished BP agent and so could never be EVALUABLE (overlap with the selection: 0). **DL-01a is still required before G8.**
- **Fixed before execution:** `pilot_input.json`'s `selection_sha256` was computed in SEQN order instead of selection order, so the input was not bound to the frozen selection (`pilot.py`; new test; selection regenerated — the 100 ids and `ac1945a4…` unchanged). **Fixed after execution:** the manifest's hard-coded `input_kind: "synthetic_raw_records"`, now `real_raw_records` for pilot/main; the executed manifest still shows the stale label.
- **No outcome produced:** no `e1*.csv`, no `status_distribution*.csv`, no stratum table, no `e1_success` field (0 matches), no CI, no comparator, no hypothesis test.
- **Outstanding:** the §9.5 determinism re-run (not yet done, ~42 min), DL-01a, D-M6.3-19, D-M6-19, and the **G7 budget value**. G2 and G8 remain closed.

**Update 2026-12-29 (G7 scenario-budget recommendation; nothing executed):**
- **Cohort-wide scenario enumeration** (M1 `readiness()` only — no planner, verifier, M5, status or outcome): all **1,570 EVALUABLE records in 12.5 s**. **S0 = 0, S1 = 1,570.** Scenarios: min 6, median 24, mean 22.4, **max 216**, **total 35,106**. Distribution: 6×19, 12×632, 18×2, 24×760, 36×3, 48×141, 72×1, 96×1, 108×2, 144×1, 216×8.
- **Branch keys:** `alt3x` 1,570, `hepatic_failure` 1,570 (the frozen §4.4 ALT-ULN gap), `dialysis` 1,530 (**D-M6-19**), `pregnant` 721, `stage2` 299, `diabetic` 55, `aki` 21, `egfr_band` 11, `k_band` 11.
- **Cost:** 1.14 s/scenario and 25.5 s/patient from the pilot both project to **≈ 11.1 h single-threaded** for the main run. **Exhaustive enumeration is feasible; no patient need be excluded.**
- **Recommendation: budget = 256 scenarios/patient** (0 of 1,570 incomplete; all 35,106 scenarios evaluated; 1.19× headroom over the observed max). Alternatives 216 (zero headroom) and 864 (4×). Any value >= 216 gives an identical evaluation, so the decision is low-risk. 24 would make **157 records (10.0 %)** INCOMPLETE and 48 would make **13 (0.83 %)**; both are rejected as unnecessary given feasibility, and the 13 heavy records are named in the recommendation.
- **Runtime caveat:** runtime is **not** proportional to scenario count (the 545 s pilot patient had 48 scenarios; the 216-scenario patient took 90 s), so a count budget bounds per-patient work, not wall time.
- **No partial evaluation possible:** an over-budget patient has **zero** scenarios evaluated (`run.evaluate_patient` guards the loop), and `status.aggregate_patient` raises if an INCOMPLETE patient carries any scenario; E1 and E1-any are both False. Test-pinned.
- Document: `phases/phase10_m6_3_6_scenario_budget_recommendation.md`. **No budget set; G7 awaits approval. G8 not requested.** Frozen protocol and estimands unchanged.

**Update 2026-12-30 (G8 main evaluation EXECUTED; Phases 3–5 complete; nothing committed):**
- **Executed** under explicit project-lead approval: `run.py --config …/main/main_config.json --patients …/main/main_input.json --out …/main/run`. **11 h 18 m 20 s, exit 0.** Artefacts in `data/processed/nhanes_2017_2020/main/run/` (outside Git): `manifest.json`, `run_info.json`, `patients.jsonl` (148 MB), `mapping_records.jsonl`, 5 tables.
- **Reproduced readiness exactly:** 15,560 records → N_elig **2,905** → **1,570** EVALUABLE / 1,276 NON_REPRESENTABLE / 59 INSUFFICIENT; **35,106** scenarios (median 24, max 216); **0** over the 256 budget, **0** incomplete.
- **Zero defects:** 0 evaluation errors, **0 VERIFICATION_FAILED** (34,038/34,038 plans re-verified), 0 out-of-vocabulary statuses, `pending_decisions []`. All 7 output hashes recomputed identically; frozen md5 `e076fcc2…` unchanged; CARE-LG `git status --porcelain` → 0.
- **E1 0.3614 [0.3442, 0.3791]; E1-any 0.4086 [0.3909, 0.4266]** over N_elig. **E2 not computed** (no comparator **and** C = ∅ because S0 = 0) — D-M6-18 Option A, no replacement invented, **no confirmatory result reported**. S2 unavailable.
- **M5:** 61.4 % robustly verified at c = 2 (82.2 % at c = 1); goal-robust 4.0 % of target-met scenarios at c = 2; **robust-and-successful 658/2,905 = 0.2265 [0.2117, 0.2421]** — the key qualification.
- **Failure boundaries are exact:** baseline DBP < 60 ⇔ NO_ADMISSIBLE_TRAJECTORY (44/44); all MODEL_SPECIFICATION_CONFLICT patients treatment-naive with severe hypertension. `violated_rules` empty → mechanisms read from rule text, not the artefact; UNSAT-core export is future work #2.
- **DL-05 recorded:** manifest milestone/disclaimer inherited the M6.3-1/M6.3-2 raw-mode defaults. Metadata only; executed artefact preserved; `run.py` fixed + `test_main_mode_manifest_is_labelled_m6_3_7_not_synthetic` added. **No re-run.**
- **Documents:** `phases/phase10_m6_3_7_g8_results.md` (new, Phase 3); `reports/SECCARE_FINAL_REPORT.md` abstract/§11/§13 written; `reports/SECCARE_SLIDES.md` (new, 18 slides); `reports/SECCARE_VIVA_QA.md` §F (Q27–Q38); `COMPLETION_CHECKLIST.md` G8 evidence block; `phase10_m6_deviation_log.md` DL-05.
- **Still open:** D-M6.3-19 (latent, 0 participants), D-M6-19, D-M1-ESCAL-PROVISIONAL, D-M6.3-15, L-M6.3-01, comparator/B5 design. **G2/B5 and target-140 remain closed.** Nothing committed or pushed.
