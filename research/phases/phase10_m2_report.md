# Phase 10 — Milestone 2 Report: SCM & Trial-Anchored Treatment Efficacy
**Project:** Sec-CARE · **Date:** 2026-12-05 · **Status:** **M2 implemented and verified. Stopped for review before M3.**
**Roadmap:** `phase10_m2_execution_plan.md` (WP0–WP7). **M1 untouched** apart from additive source records (`references.bib/.csv`).

> Research software, not for clinical use. All SCM outputs are **population-average expected effects conditional on baseline level**, applied to an individual under the explicit assumption `ITE_EQUALS_CONDITIONAL_AVERAGE`. No individual treatment effect is estimated.

## 1. Deliverables
| Path | Content |
|---|---|
| `sec_care/scm/parameters.csv` | 61 provenance-labelled parameters: source, population, intervention, effect, units, follow-up, estimand, CI, locator, verification status, evidence type, use |
| `sec_care/scm/parameters.py` | loader/validator (non-assumption parameters must have a registered source + locator; value within CI; vocabulary) |
| `sec_care/scm/effects.py` | BP model (Law 2003 Table 2 + baseline-slope centring; Wald 2009 additivity; triple γ) and lipid model (tier → regimens; STELLAR default, FDA-label alternative) with uncertainty envelopes |
| `sec_care/scm/model.py` | SCM: structural equations for SBP, DBP, TC and HDL at k = 1..3; non-double-counting kinetics; treated baselines; provenance and assumption flags; structural trajectory validation; M1 export (`to_m1_stage_values`) |
| `tests_seccare/test_scm.py` | 50 tests |
| `references.bib/.csv` | + Law 2003, Wald 2009, STELLAR (citation-verified); VOYAGER spec citation recorded as not found |

## 2. Evidence verification (WP0)
| Source | Existence | Claim check | Result |
|---|---|---|---|
| Law 2003 BMJ (PMID 12829555) | verified | PMC162261 full text: Table 2, Table 4, text | **Verified**: class × dose SBP/DBP falls with 95 % CIs; centre 154/97 mmHg (90 % range 139–170 / 87–106); slope 1.0 (0.7–1.2) SBP and 1.1 (0.8–1.4) DBP per 10 mmHg; 24-h averages. Internal consistency check: half/standard proportional differences reproduced |
| Wald 2009 Am J Med (PMID 19272490) | verified | abstract | **Verified**: overall observed/expected incremental ratio 1.01 (0.90–1.12); class ratios; doubling dose ≈ 0.22 of adding a class. Factorial trials did not include ARBs |
| STELLAR 2003 Am J Cardiol (PMID 12860216) | verified | abstract only | Population and HDL ranges verified. **Table 3 TC values not accessible (paywall)**: kept as `spec_reported_unverified` (default source per D-P9.6-TC-STELLAR) |
| FDA atorvastatin / rosuvastatin labels | retrieved (openFDA) | Table 8 / Table 10 | **Verified** TC/HDL % dose-response (6 weeks; small arms; not placebo-subtracted). Used as alternative source and for envelopes. Atorvastatin label: "maximum response … within 4 weeks" (supports statin steady state by stage) |
| CLICK (already verified in M1) | — | — | Recorded (−10.5 mmHg ambulatory), **not applied** (add-on, ambulatory, 12 weeks) |
| VOYAGER (spec: Eur J Cardiovasc Prev Rehabil 2010;17:666–673) | **not found** | — | Citation unverified; rosuvastatin 5 mg excluded (not in any tier) |

**Errors found in the approved spec** (`treatment_response_models.md`; amendment notice added, original text kept):
- **Law Table 2:**

  | Value | Spec | Source |
  |---|---|---|
  | Thiazide half dose, DBP | 4.4 | 3.7 |
  | ACEi half dose, DBP | 4.7 | 3.7 |
  | ACEi double dose, DBP | 5.4 | 5.7 |
  | ARB half dose, DBP | 5.0 | 4.5 |
  | ARB double dose | 13.0 / 6.4 | 12.3 / 6.5 |
  | CCB half dose, SBP | 6.8 | 5.9 |
  | CCB double dose | 10.7 / 7.8 | 11.7 / 7.9 |
  | Beta-blocker half dose, DBP | 5.5 | 5.6 |
  | Beta-blocker double dose | 11.2 / 8.0 | 11.1 / 7.8 |
  | SBP slope CI | 0.07–0.13 | 0.07–0.12 |

- **STELLAR** author list ("Contreras HD") is incorrect.
- **VOYAGER** citation could not be found.

**The SCM uses the verified source values.**

## 3. Model (WP2–WP5)
- **BP:**
  - Per drug component c at dose d: F = Table2(c, d) + β·(BP₀ − centre), with β_SBP = 0.10 and β_DBP = 0.11; clamped at ≥ 0 (flag).
  - Dual: F = (F₁ + F₂)(1 + r)/2, r = 1.01.
  - Triple: dual(two largest) + γ·smallest, γ = 0.85 [0.80, 1.00].
  - Class effect applied to every agent of the class.
- **Lipids:** tier effect = mean over the tier's spec regimens (tier 1: atorvastatin 10/20, rosuvastatin 10; tier 2: atorvastatin 40/80, rosuvastatin 20/40). Envelope = min/max over the tier's regimens across STELLAR and label values.
- **SCM:**
  - SBP_k = SBP₀ − [F(b_k) − F(b₀)].
  - TC_k = TC₀ · (1 + p(s_k)/100) / (1 + p(s₀)/100).
  - Maintenance → 0 incremental change; titration → difference of steady states; treated baselines handled relative to the baseline regimen.
  - Deterministic; no noise term (M5).
- **Uncertainty (WP6):** envelopes from parameter CIs (Law class values and slopes, Wald ratio), the γ range and cross-source lipid ranges. These are parameter-uncertainty bounds, **not** predictive intervals.
- **Provenance:** every stage output carries the parameter IDs used and assumption flags:
  - `POPULATION_AVERAGE_EFFECT`, `ITE_EQUALS_CONDITIONAL_AVERAGE`, `NO_STOCHASTIC_TERM_M5`;
  - `BP_STEADY_STATE_BY_STAGE_ASSUMPTION`, `CLASS_EFFECT_APPLIED_TO_AGENT`, `WALD_ADDITIVITY_SYMMETRIC_ASSUMPTION`, `TRIPLE_GAMMA_MODEL_ASSUMPTION`;
  - `TIER_MEAN_REGIMEN_ASSUMPTION`, `LIPID_TC_SPEC_REPORTED_UNVERIFIED`;
  - `SBP0_OUTSIDE_LAW_90PCT_RANGE`, `NEGATIVE_FALL_CLAMPED_TO_ZERO`, `PRETREATMENT_BP_APPROXIMATED_BY_ON_TREATMENT_BASELINE`;
  - `LIFESTYLE_NO_EFFECT_MODEL`, `GLYCEMIC_NO_EFFECT_MODEL`, `CKD4_THIAZIDE_EFFECT_EXTRAPOLATED`, `DIALYSIS_THIAZIDE_EFFECT_UNSUPPORTED`.
- **M1 interface (WP7):**
  - the SCM never decides admissibility;
  - outputs export as exact 3-decimal stage values to `PatientProfile.sbp_stages/dbp_stages`, so M1 floors and velocity caps re-check them;
  - unknown baselines → `INSUFFICIENT_INFORMATION` (same tri-state policy).

### Resolution of the M2 open questions
| # | Question | Resolution |
|---|---|---|
| 1 | Centring per component or per regimen | Per component at the patient baseline, consistent with Law Table 4's own additive combination estimates (6.7 / 13.3 / 19.9) |
| 2 | DBP centring | Resolved from source (β_DBP = 0.11, centre 97) |
| 3 | Lifestyle / glycemic effects | No effect model (flagged, zero); no effect invented |
| 4 | HbA1c not a PCE input | Documented |
| 5 | BMI | No model; `R-BMI-FLOOR` inactive |
| 6 | CLICK effect | Recorded, not applied; CKD-4 thiazide flag |

## 4. Verification (one full pass, clean process)
- **`pytest tests_seccare`: 338 passed, 0 failed, 0 skipped** (M1 288 unchanged + M2 50).
- **M2 tests cover:**
  - registry provenance and validator rejection;
  - verified values against the source;
  - Table-2 internal consistency;
  - unverified/assumed labelling;
  - hand-derived BP effects at the Law centre, slope centring and envelopes;
  - extrapolation and clamping flags;
  - lipid tier means and envelopes;
  - non-double-counting (maintenance = 0, titration = difference);
  - treated baselines;
  - provenance flags;
  - missing-evidence domains flagged rather than invented;
  - CKD/dialysis flags;
  - unknown baseline → INSUFFICIENT_INFORMATION;
  - bounds and types;
  - structural trajectory validation;
  - M1 round trip (plausible trajectory accepted; SBP₀ 200 dual-therapy drop of 26.7 mmHg rejected by M1 `R-VEL-SBP`);
  - exact 3-decimal export.

## 5. Limitations and evidence gaps (M2)
| ID | Limitation | Status |
|---|---|---|
| M2-EG-1 | STELLAR TC values unverified (paywall) | default source labelled; verified FDA-label alternative + envelope |
| M2-EG-2 | Class effect applied to all agents; standard doses for chlorthalidone/HCTZ/losartan/enalapril not verified (Law lists examples only) | model assumption |
| M2-EG-3 | Law slopes are between-trial (ecological) associations used as individual adjustments | model assumption, flagged |
| M2-EG-4 | Additivity symmetric formulation; ARBs absent from Wald factorial trials; triple γ unsupported by factorial evidence | model assumption, γ range includes 1.0 |
| M2-EG-5 | BP steady state within a 12-week stage | model assumption (statins: label-supported) |
| M2-EG-6 | Office/24-h (Law) vs ambulatory (CLICK) BP; CKD-4/dialysis thiazide effects | flagged; CLICK not applied |
| M2-EG-7 | No sourced lifestyle, glycemic or BMI effect sizes | zero effect + flags |
| M2-EG-8 | Envelopes are parameter-uncertainty bounds, not predictive intervals; no within-person variability | M5 |
| M2-EG-9 | Tier-level lipid effect (mean over regimens); the agent/dose within a tier is unspecified | model assumption |

**Critical blockers:** none.

## 6. Recommendation
**M2 complete with documented limitations.** Before M3:
- (a) optionally obtain STELLAR Table 3 to lift M2-EG-1;
- (b) M3 must consume `simulate()` only for M1-admissible trajectories;
- (c) the open M3 items (glycemic whitelist D1, CAND-6 switch edges) are unchanged.

**M3 not started.**
