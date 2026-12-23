# CARE-LG: Existing Limitations and Proposed Sec-CARE System

*Sec-CARE research project — technical summary — December 2026*

> **Status note.** This report summarises existing work. Sec-CARE modules M1–M5 are implemented and accepted as software components. **No Sec-CARE benchmark or experiment has been run**, and no clinical-effectiveness claim is made. All Sec-CARE predictions are model-based.

## 1. Introduction

**CARE-LG** (Clinical Algorithmic Recourse via Latent Geometry) is the frozen baseline system of this project. For a patient classified as high cardiovascular risk, it returns one of three outcomes together with an ordered, contraindication-filtered list of intervention classes:

- **Tier 1, certified real:** a path to a real, recorded lower-risk patient, found with Dijkstra on a rule-pruned latent graph and certified by a Clingo logic program;
- **Tier 2, guided synthetic:** if no real patient is reachable, a genetic search for a new valid and plausible profile;
- **Tier 3, certified none:** a proof that no admissible real target exists, with the closest miss.

A learned risk model (MLP or XGBoost) and a variational autoencoder (VAE) latent graph are constrained by medical rules organised on an ICD-10-CM ontology. On pooled NHANES 1999–2023 (15,002 high-risk test patients, 5 seeds), the repository reports 96.4 % admissible recourse (Tier 1 + 2), 63.1 % Tier 1 and 3.6 % Tier 3.

## 2. Limitations of CARE-LG

The limitations below come from inspection of the CARE-LG code, its result tables and its decision log (`DECISIONS.md`). They are recorded in the project's Phase 1–7 audit.

**Risk prediction.**
- On NHANES, the classification label is *10-year ASCVD risk ≥ 7.5 %* computed with the Pooled Cohort Equations (PCE) from the same features. The classifier therefore learns to reproduce an equation, not to predict observed clinical events. Logistic regression already reaches AUC 0.960; the selected MLP reaches 0.964.
- Recourse validity depends on the trained model: after retraining with a different seed, 15.1 % of Tier 1 and 36.5 % of Tier 2 targets on pooled NHANES no longer achieve the target risk.

**VAE and latent representation.**
- Distances are defined by a 4-dimensional learned latent space and the decoder's pullback metric. These distances are geometric, not measures of clinical effort or treatment effect.
- Computing the metric requires decoder Jacobians for every graph edge, which scales poorly to large cohorts.

**CALG graph and shortest path.**
- Source-relative admissibility requires every path node to be admissible directly from the patient. Tier 1 therefore succeeds exactly when a valid target is reachable in one hop (Proposition 1); the mean path length is 1.05 hops.
- Dijkstra only selects *which* real patient is closest. The recommendation is another person's profile, not a treatment sequence for this patient.

**Static clinical constraints.**
- All guideline rows carry `verify=1`, because citations were written from memory (`DECISIONS.md`, D-REVIEW).
- Rules cover drug–disease contraindications. Drug–drug interactions, doses, titration and laboratory monitoring are not modelled, and diabetes is assumed to be type 2.
- Changes are applied as one static step bounded by an age horizon. There are no treatment stages.

**Treatment effect and causal reasoning.**
- Feature differences are mapped to intervention classes after the target is found. No structural causal model links a treatment to its expected effect.
- Time-to-effect and sequential escalation (e.g. "start, reassess, add a drug") are not represented.

**Uncertainty and robustness.**
- No uncertainty is propagated from measurement error, biological variability or effect-size uncertainty into the recommendation.
- Robustness is limited to retraining checks, which show the instability noted above. When XGBoost is the oracle, Tier 2 uses an MLP surrogate, so the two decision boundaries can differ.

**Validation and generalizability.**
- PCE-derived labels, no clinician validation and only a stub external adapter (eICU; no MIMIC-IV adapter) limit external validity.
- Detailed per-patient evaluation used a seeded sample of 1,000 high-risk test patients per seed.
- Recourse access differs sharply by sex on pooled NHANES:
  - Tier 1: women 89.5 %, men 48.2 %;
  - Tier 3: women 0 %, men 5.7 %.
  - CARE-LG reports this disparity but does not address it.

## 3. Proposed Sec-CARE System

**Motivation.** Sec-CARE (Sequential Causal Algorithmic Recourse) replaces "the nearest lower-risk real patient" with explicit **treatment trajectories** for the patient. Each trajectory is:
- admissible under encoded clinical rules at every stage;
- predicted with trial-anchored effect estimates;
- re-checked by an independent verifier;
- labelled for robustness to uncertainty.

The current scope is hypertension treatment (four first-line classes: ACE inhibitor, ARB, calcium-channel blocker, thiazide) over three stages (weeks 12, 24 and 52), with coupled statin, glycemic and lifestyle domains.

![Architecture comparison of CARE-LG and Sec-CARE](architecture.svg)

**M1 — Clinical Knowledge Base and Temporal ASP Rules (implemented).**
- Guideline rules are stored with sources and an explicit evidence status; many are marked provisional or unverified.
- Rules are encoded as a temporal Clingo answer-set program over 16 canonical BP regimens, statin tiers 0–2, a glycemic menu and lifestyle components.
- Coverage includes contraindications, drug–drug interactions (e.g. ACE inhibitor + ARB, statin + gemfibrozil), kidney-function and dialysis rules, and pregnancy.
- Inputs are tri-state: known, known-absent or unknown. An unknown safety input is never assumed normal; it triggers an explicit scenario branch or an "insufficient information" status.

**M2 — Trial-Anchored Structural Causal Model (implemented).**
- BP effects come from the Law (2003) and Wald (2009) meta-analyses; lipid effects from STELLAR and drug labels.
- Every parameter carries provenance and uncertainty bounds in a registry.
- Effects are population averages under declared assumptions, not individual causal estimates.

**M3 — Sequential Action Space and Planner (implemented).**
- The planner enumerates M1-admissible three-stage trajectories and predicts them with M2.
- It ranks them lexicographically: SBP-target attainment first, then treatment burden and number of changes.
- Contraindicated baseline regimens are remediated at week 0.
- When no plan exists, the planner reports a named status (e.g. no admissible trajectory, model-specification conflict) instead of relaxing rules.

**M4 — Independent Temporal Verification (implemented).**
- A separate check-mode program re-verifies each complete trajectory (week 0 to week 52) against all M1 rules and planner extensions.
- It reports named violations. Only verified plans are returned.

**M5 — Uncertainty Propagation and Robustness (implemented).**
- Set-based propagation of measurement and short-term BP variability, longitudinal BP drift (Keenan 2009), effect-parameter intervals and lipid biological variation (EuBIVAS).
- Each verified plan is classified as robustly verified, uncertainty-sensitive or robustness not established, with an exactness certificate per criterion.

**M6 — Benchmarking and Experimental Evaluation (protocol only).**
- The frozen protocol evaluates NHANES 2017–March 2020 adults aged 40–79 (SBP ≥ 130 mmHg or treated).
- The primary estimand is the proportion of patients with an M4-verified plan whose predicted SBP is ≤ 130 mmHg under all admissible scenarios.
- It compares Sec-CARE with simpler baselines, including a guideline-protocol heuristic; CARE-LG results serve as context.
- **The protocol has not been run.**

## 4. CARE-LG vs Sec-CARE

| Aspect | CARE-LG (implemented, evaluated) | Sec-CARE (M1–M5 implemented; not yet evaluated) |
|---|---|---|
| Output | Real or synthetic lower-risk target profile + intervention classes | Three-stage treatment trajectory with predicted BP and lipids |
| Core method | Risk classifier, VAE latent graph, Dijkstra, genetic search | Temporal ASP rules + trajectory planner |
| Effect of treatment | Not modelled (profile matching) | Trial-anchored structural model (population-average) |
| Time | Single static step | Weeks 0, 12, 24, 52 |
| Clinical rules | Static drug–disease rules, unverified (`verify=1`) | Temporal rules with evidence status; drug–drug interactions; statin tiers |
| Missing data | Complete-case cohorts | Tri-state inputs; explicit scenario branches |
| Verification | Clingo certificate of the target | Independent verifier of the full trajectory |
| Uncertainty | Retraining checks only | Set-based propagation and robustness classes |
| Failure reporting | Tier 3 certificate | Named statuses; rules are never relaxed |

## 5. Current Progress and Remaining Work

**Implemented and accepted:** M1–M5. The final suite passes 1,330 tests, and M5 mutation testing detected 20 of 20 mutants.

**M6.1:** the experimental protocol (revision 3.1) is accepted and frozen.

**M6.2:** the pre-download feasibility and compatibility review is complete, with unresolved decisions:
- **Confirmatory comparison.** The frozen confirmatory set is empty: acute hepatic failure has no NHANES source, so no patient is free of unknown safety inputs. The current protocol position is to report this comparison as infeasible (Option A). A restricted alternative population ("B-struct") is a conditional candidate requiring an amendment, a comparator implementation and an empirical check.
- **Dialysis status (D-M6-19).** The NHANES skip pattern is unresolved.
- **10-year risk input (D-M6-20).** Resolution proposed: PCE is not required for the native primary evaluation.
- **Other open decisions:** medication-mapping and dose-assumption decisions; review of the NCHS data-use terms.
- **Not yet implemented:** the guideline-protocol comparator (B5).

**M6.3 (benchmarking and experiments): not started.** No NHANES data has been downloaded and no experiment has been run.

## 6. Conclusion

CARE-LG showed that a neurosymbolic system can return rule-certified recourse targets. It also exposed structural limits:
- recommendations are profiles of other people rather than treatments;
- labels are equation-derived;
- recourse is static and single-step;
- rules are unverified;
- uncertainty is not handled;
- access differs strongly by sex.

Sec-CARE is designed to address these limits with sequential, treatment-aware, rule-verified and uncertainty-labelled plans. The intended research contribution is an **auditable recourse method** in which every recommendation is:
- traceable to encoded rules and trial-anchored effect estimates;
- independently re-verified;
- reported with explicit unknowns and robustness labels.

Whether Sec-CARE improves on simpler baselines **has not yet been tested**; that is the purpose of M6. Its results will remain model-based and will not establish clinical effectiveness.
