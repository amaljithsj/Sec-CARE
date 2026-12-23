# Phase 10 — Milestone 2 Execution Plan: SCM & Trial-Anchored Efficacy Engine
**Project:** Sec-CARE · **Date:** 2026-12-05 · **Status:** **Plan only. Not authorized; no M2 code exists.**
**Authority:** `HANDOFF.md` §6 (M2 row), `clinical/treatment_response_models.md`, `architecture/sec_care_architecture.md` §2.1–2.2, `mathematics/uncertainty_model.md`; M1 interfaces as accepted in `phase10_m1_report.md` (correction pass).

## 1. Scope
**In scope (HANDOFF M2):**
- `sec_care/scm/`: deterministic structural transitions x_k = f(x_{k−1}, a_k, u) for SBP, DBP, total cholesterol (TC) and HDL-C at k = 1, 2, 3 (12/24/52 weeks).
- Law et al. (2003) Table 2 class/dose effects centred at 154 mmHg (β = 0.10).
- Wald et al. (2009) additivity (1.01).
- STELLAR Table 3 TC effects.
- The 0 % steady-state maintenance rule.
- Per-parameter provenance.

**Out of scope:**
- Planner / search (M3).
- Clingo integration and PCE in integer arithmetic (M4).
- Variance decomposition, AR(1) and confidence bounds (M5).
- NHANES ingestion and benchmarks (M6).

M2 records parameter *intervals* (trial CIs, sensitivity ranges) for M5 but does not propagate noise.

## 2. Dependencies on M1 (available)
| M1 artefact | Used by M2 for |
|---|---|
| `ontology.BP_STATES`, `BP_ADJACENCY`, `DrugClass`, dose levels (`standard` / `double`) | mapping a BP state to class-dose components (e.g. `AD` = A std + D std; `A2` = A double) |
| `ontology.STATIN_TIERS`, `GLYC_SEQUENCES`, `LIFESTYLE_COMPONENTS` | action vocabulary per stage |
| `guidelines.to_scaled` (exact ×1000) | emitting predicted SBP/DBP/BMI as scaled integers for the M1 model-assumption bounds (`sbp/3`, `dbp/3`, `bmi/3`: floors, velocity caps, warnings) |
| `PatientProfile` tri-state contract | baseline biomarkers; unknown baselines propagate as branches or INSUFFICIENT_INFORMATION (never imputed silently) |
| `rules_temporal.lp` | admissibility of an action sequence is decided by M1 *before* effects are computed; M2 never re-implements safety logic |
| `references.csv` / citation-verification workflow | provenance rows for every M2 parameter |

## 3. Work packages
| WP | Deliverable | Key rules / acceptance tests |
|---|---|---|
| **WP0 Evidence verification** (first, ~short) | Verify Law 2003 (BMJ 326:1427), Wald 2009 (Am J Med 122:290), STELLAR (Am J Cardiol 92:152), Senn 2016 and VOYAGER (Rosuva 5 mg) with citation-verification + table-level claim checks (open full text where available) | Every numeric parameter in `scm/parameters.csv` carries `source_id`, table/figure locator, `verification_status`; no unverified number is labelled trial-anchored |
| **WP1 Parameter store** | `sec_care/scm/parameters.csv` (+ loader/validator): class × dose → ΔSBP/ΔDBP; β and 154 centre; Wald ratio and CI; γ_triple range [0.80, 1.00] (default 0.85, **model assumption**); STELLAR TC/HDL % by statin and dose; tier → regimen mapping | Schema tests; CI bounds present; extrapolations flagged (Rosuva 5 mg = VOYAGER; triple = model assumption; Rosuva 80 mg excluded) |
| **WP2 BP effect model** | ΔSBP(c, dose, SBP₀) = Table2(c, dose) + β·(SBP₀ − 154); dual = 1.01 × (sum of components); triple = dual + γ·third; DBP from Table 2 | Unit tests reproduce Table 2 at SBP₀ = 154; slope test; dual additivity; triple bounds; A+B impossible (M1 graph) |
| **WP3 Lipid effect model** | TC_k = TC₀·(1 + %Δ(regimen)); HDL analogous | Tests reproduce STELLAR Table 3 values; tier-1/tier-2 regimen mapping explicit |
| **WP4 Stage kinetics (non-double-counting)** | Stage effect = steady-state(regimen_k) − steady-state(regimen_{k−1}); maintenance = 0; titration = difference of steady states | Tests: maintained regimen → 0 incremental change; A → A2 = Table2(double) − Table2(std); 20 → 80 mg atorvastatin = −6.6 % of baseline TC |
| **WP5 SCM wrapper** | `scm.transition(state_{k−1}, action_k, u) → state_k` + `simulate(profile, trajectory) → {k: biomarkers}` (deterministic, scaled output) | Determinism; output feeds `sbp/3`/`dbp/3` and is checked by M1 floors/velocity caps in a round-trip test |
| **WP6 Provenance & intervals** | Each predicted value carries a provenance record (parameter ids, extrapolation flags) and lower/upper envelopes from parameter CIs (β, Wald ratio, γ) | Tests: envelope contains point estimate; extrapolation flags propagate |
| **WP7 Integration test** | End-to-end: profile → M1 admissible trajectory → M2 biomarkers → M1 bounds re-check | Acceptance: all M1 tests still pass (258) + M2 suite; no change to M1 rules |

## 4. Open M2 modelling questions (to be decided at M2 start; none blocks WP0–WP1)
1. **Centring per component or per regimen?** Apply β·(SBP₀ − 154) once per regimen or per drug component in combinations. Spec is silent. Recommend once per regimen; record as a model assumption.
2. **DBP centring.** No DBP slope is specified. Recommend Table-2 DBP without centring (model assumption).
3. **Lifestyle and glycemic effects.** No source exists in the documents (original N8). Recommend lifestyle/glycemic effects = 0 (or excluded) in M2, explicitly flagged, until sourced.
4. **HbA1c** is not a PCE input (original N8). Glycemic actions cannot change oracle risk. Document; no workaround in M2.
5. **BMI.** No BMI effect model is specified. `R-BMI-FLOOR` stays inactive unless a sourced lifestyle model is added.
6. **CLICK effect for chlorthalidone at eGFR < 30** (−10.5 mmHg ambulatory vs Table-2 office values). Recommend using CLICK only for the CKD-4 branch, flagged as an extrapolation beyond 12 weeks (already labelled in M1).

## 5. Risks
- Table-level values in `treatment_response_models.md` have not yet been re-verified against the source tables (WP0 mitigates).
- Office vs ambulatory BP measurement differences (Law vs CLICK).
- STELLAR's population (LDL 160–250) differs from NHANES primary prevention.
- Additivity beyond two drugs is unproven (γ_triple sensitivity).

## 6. Execution order and exit criteria
WP0 → WP1 → WP2/WP3 (parallel) → WP4 → WP5 → WP6 → WP7.
**Exit:** all parameters provenance-labelled; Table 2 / STELLAR reproduction tests pass; non-double-counting tests pass; M1 suite unchanged and green; M2 report + `research-state.md` updated; stop for review before M3.
