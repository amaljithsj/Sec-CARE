# Phase 10 — Milestone 5 Report: Uncertainty Propagation and Robustness
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Specification:** `phase10_m5_plan.md` revision 3.1 (unchanged by this implementation) · **Status:** **M5 implemented and verified; acceptance-review corrections R1–R5 applied (§9). Awaiting user acceptance. M6 not started.**

> Research software, not for clinical use.
> - All M5 outputs are model quantities under declared, labelled assumptions with population-average treatment effects (`ITE_EQUALS_CONDITIONAL_AVERAGE`).
> - They are not patient-specific causal effects, clinical probabilities, or statements of clinical effectiveness or real-world infeasibility.
> - **The M4 verdict is authoritative and is never changed.**

## 1. Pre-implementation checks
| Check | Result |
|---|---|
| Plan, HANDOFF and research-state read | done |
| Week-0 remediation equations (§5.1) | consistent with M2/M3/M4: the anchored form telescopes to M2's `simulate` (tested to 1e-9 on 4 remediation cases; the plan's worked examples 133.42 and 149.7/141.2 reproduced) |
| TC criterion (§4.7, §6) | consistent: the M2 lipid model is multiplicative, so R_k is independent of baseline TC (tested) |
| DBP drift (§4.4) | Keenan Table 3 values 7.2 / 13.3 / [24.5, 26.7] mmHg² match the registry |
| M2 golden master | captured **before** any M2 change (`tests_seccare/fixtures/m2_golden_master.json`: 762 `simulate` cases + 54 effect cases) |
| Material contradiction | none found. Implementation interpretations are listed in §6 |

## 2. Files
| File | Status | Content |
|---|---|---|
| `sec_care/scm/effects.py`, `sec_care/scm/model.py` | **modified (documented M2 change, D-M5-02)** | optional `overrides` on `bp_effect`, `lipid_effect` and `simulate`. `None`/empty takes the unchanged default code path. Overridden parameters are fixed for that call (degenerate interval); unknown ids and non-finite values raise; the cached registry is never mutated |
| `sec_care/uncertainty/__init__.py` | new | public API |
| `sec_care/uncertainty/sources.csv` | new | 7 sources (DOI/PMID; Crossref-verified 2026-12-06; access level) |
| `sec_care/uncertainty/parameters.csv` | new | 18 components with value, locator, verification status, population, transfer labels and use class (`anchor` / `sensitivity_anchor` / `sensitivity_range`) |
| `sec_care/uncertainty/registry.py` | new | loader/validator (anchors must be primary-text-verified; sensitivity ranges carry no value or source). M1 BP thresholds are **parsed from the M1 rule text** |
| `sec_care/uncertainty/propagation.py` | new | latent model with remediation anchoring; Θ / B₀ / 𝓜 set propagation; heterogeneity and drift sets; lipid ratios |
| `sec_care/uncertainty/robustness.py` | new | `analyse()`, classification, individual layer, observed ranges, lipids, evidence grades |
| `sec_care/uncertainty/montecarlo.py` | new | optional Monte Carlo (off by default; justified distributions required) |
| `tests_seccare/m2_golden_master.py`, `fixtures/m2_golden_master.json` | new | golden-master generator and fixture |
| `tests_seccare/test_m2_golden_master.py` | new | 772 tests (816 snapshot records; see §5) |
| `tests_seccare/test_uncertainty.py` | new | 59 tests (39 initial + 20 for R1–R5) |

**Not modified:** M1 rules and registry, `sec_care/planner/`, `sec_care/verification/`, every existing test file, the M5 plan, and CARE-LG.

## 3. Implemented components
1. **Parameter uncertainty (§4.1).**
   - Θ is the CI box of the Law class × dose values, Law slope and Wald ratio used by the trajectory.
   - One θ per evaluated world is shared by all stages (rule N2; for a maintained regimen the robust velocity is exactly 0).
   - No CI is converted into a distribution or a prediction interval.
2. **Baseline measurement uncertainty (§4.2, §4.7).**
   - BP: B₀ = |L₀ − Y₀| ≤ c·s₀, with s₀ = σ_w (Keenan: 9.66 / 5.76 mmHg per occasion), reported at c = 1 and 2.
   - √m only with `assume_occasion_independence=True` (A-MU-IND).
   - Lipids: CV_T = √(CV_I² + CV_A²/n_A), with m_s scaling only under A-L-IND. B₀^TC uses the exact inversion of the multiplicative model.
3. **Longitudinal drift (§4.4).**
   - SBP τ² 14.4 / 37.6 / [84.3, 97.0] and DBP τ² 7.2 / 13.3 / [24.5, 26.7] mmHg². Brackets are never interpolated.
   - Drift is in the latent path only. Visit variation w enters only observed (reading-level) outputs and the baseline set.
4. **Response heterogeneity (§4.5).**
   - H1–H3 are labelled sensitivity scenarios only, with the Bell anchor (abstract-only; `BELL_ABSTRACT_ONLY`, `EXTRAPOLATED_BEYOND_ACEI`).
   - `POSSIBLE_OVERLAP_U_DRIFT` is set whenever drift is included.
   - Tipping points are reported. H0 is the population layer.
5. **Evidence/model uncertainty (§4.6).**
   - γ ∈ {0.80, 0.85, 1.00} when a triple state occurs; lipid source × tier regimen.
   - Evidence grades: population layer `verified_primary_text`, individual layer `abstract_only` in the examples.
   - Transfer labels on every report.
6. **Sequential propagation (§5).**
   - Anchored latent equations (a = b₀ or r) with no double counting of effects or heterogeneity (tested).
   - Set-based by default: exhaustive **corner** (vertex) enumeration over Θ × {B₀ endpoints, Law centre, clamp kinks} × γ.
   - Exactness is **certified per criterion** (R1, §9). A deterministic 48-point interior sampling is a **diagnostic only** and never establishes robustness.
   - Monte Carlo is off by default.
7. **Robustness reporting (§6).**
   - Classes: `NOMINALLY_VERIFIED` → `ROBUSTLY_VERIFIED` (all safety criteria hold **and** are certified) / `UNCERTAINTY_SENSITIVE` (concrete witness) / `ROBUSTNESS_NOT_ESTABLISHED` (no witness, not certified), per c (BP safety: M1 floors and velocity caps on the latent path).
   - M4 statuses are passed through unchanged.
   - BP goal: `GOAL_ROBUST` (certified) / `GOAL_NOMINAL_ONLY` (witness) / `GOAL_NOT_MET` / `ROBUSTNESS_NOT_ESTABLISHED`.
   - TC goal over 𝒰_TC (source × regimen) on R₃ only. Absolute TC/HDL ranges are reported separately.
   - The individual layer (H1–H3, drift, observed SBP ranges) never changes a class (tested with c_u = 10, c_D = 5).

## 4. Examples (from tests)
- **Treatment-naive, SBP 150/95, AC → ACD → ACD, target 145:**
  - ROBUSTLY_VERIFIED at c = 1 and 2; GOAL_ROBUST (worst latent SBP₃ 144.33 over 𝒰_BP);
  - with target 130: GOAL_NOMINAL_ONLY;
  - the H1 safety tipping point is σ_u ≈ 0.78 mmHg at c_u = 1 (k1 velocity).
- **SBP 185/100, CD maintained:**
  - M4 VERIFIED (nominal k1 SBP fall 23.92 mmHg ≤ 25), but UNCERTAINTY_SENSITIVE;
  - worst k1 fall 30.06 (c = 1) and 32.52 (c = 2) over Θ × B₀; R-VEL-DBP is also sensitive at c = 2;
  - the M4 verdict is unchanged.
- **Pregnant on ACEi, remediated to CCB at week 0, CD maintained, target 140:**
  - ROBUSTLY_VERIFIED, GOAL_NOT_MET;
  - L₀ᵣ range [139.0, 160.4] (c = 1).
- **Statins 0 → 1 → 1, TC target −25 %:** GOAL_ROBUST (tier-1 regimens × sources give −36.0 … −28.1 %). The class is identical for baseline TC 180 and 300; absolute ranges scale with baseline.

## 5. Verification
| Suite | Tests |
|---|---|
| M1 (75 + 39 + 101 + 53 + 20) | 288 |
| M2 | 50 |
| M3 | 82 |
| M4 | 79 |
| **M1–M4 subtotal** | **499, unchanged and passing** |
| M2 golden master (new) | 772 tests |
| M5 (new) | 59 |
| **Total** | **1330 passed, 0 failed, 0 skipped** (clean process, `-p no:cacheprovider`, no marker filter; 217 s; after R1–R5. Before them: 1310) |

- **Golden master (corrected accounting, R4):**
  - **Snapshot records:** 816 = 762 `simulate` records + 54 effect records.
  - **Individual values:** 41,580 = 41,148 from the 2286 stage records + 432 from effects.
  - **Assertions:** 763 comparison assertions (762 per-case + 1 for all effect records) compare **every** captured value.
  - **Exact vs hash comparison:** numbers and labels are compared by **exact** equality; parameter and flag **sets** are compared by **SHA-256 digests** (16 hex characters) of their sorted lists, not element by element.
  - **"772"** is the **number of tests** in `test_m2_golden_master.py` (762 per-case + 1 effects + 1 coverage + 4 hook-behaviour + 4 invalid-override). It is not the number of records or assertions.
  - **Coverage:** the declared grid, not every possible M2 input.
  - **Result:** all equal after the hook was added.
  - `overrides=None` ≡ `{}` ≡ default.
  - Registry-value overrides leave points unchanged.
  - Overrides change only dependent outputs; invalid overrides raise; the registry is unchanged after override calls.
- **M5 test coverage:**
  - registry provenance and the retired-value check (no 3.5 / 3.0 / 1.8 / 2.5; σ_w is not Bell's change-score SD);
  - M1 thresholds parsed and cross-checked against the M1 solver;
  - DBP/SBP drift brackets, plus the consistency check of Keenan's Tables 2–3;
  - baseline and lipid unit scaling;
  - nominal latent path = M2 exactly;
  - remediation anchoring = telescoped M2;
  - the plan's worked examples;
  - heterogeneity cancellation (U(r)) and the maintained-regimen rule;
  - drift in L only;
  - shared θ;
  - random interior samples contained in the extremes (300 draws);
  - vertex count;
  - monotonicity in c;
  - classes (robust, sensitive, goal classes);
  - M4 pass-through for failed / conflict / insufficient-information trajectories, with the M4 report identical to an independent `verify()`;
  - individual layer exact sums and non-influence on classes;
  - heterogeneity norms;
  - observed ranges secondary;
  - TC cancellation and goal classes;
  - lipid drift and statin response not evaluated without declaration;
  - Monte Carlo gating, consistency with the set bounds, and determinism;
  - planner integration;
  - labelling and prohibited phrasing;
  - no planner import.
- **Mutation testing:** 26 mutants over anchoring, heterogeneity, the Θ/B₀ sets, the Law-centre point, drift variances and increments, H1/H3 norms, √m and CV scaling, TC goal and cancellation, classification, M4 pass-through, goal classes, drift/overlap flags, the heterogeneity multiplier, Monte Carlo justification and draw range, the M2 override path/validation/degeneracy, and M1 threshold parsing.
  - First round: 23 of 24 applied mutants killed. The survivor (the drift term zeroed in the individual layer) was killed after adding an exact-value test.
  - Two further mutants were killed.
  - **Final: 26/26 killed.** Files were restored after each run (md5 confirmed).
- **R1–R5 mutation testing:** 20 further mutants on the certificate logic (unchanged / single-effect / C1 / C2 / pair structure), classification branches, velocity reference state, the interior-contradiction guard, the H3 flag (individual and Monte Carlo) and the lipid grades.
  - First pass: 2 survivors (velocity-certificate reference; interior-contradiction guard). Both were killed after adding tests.
  - **Final: 20/20 killed.**

## 6. Deviations and implementation interpretations (the plan is unchanged)
1. **Decisions D-M5-01…18** were "open" in the plan's register. This implementation applies the plan's **recommended** option for each (e.g. HANDOFF values retired, latent-path verification, no √m by default, Monte Carlo off), treating the implementation authorization as approval of those recommendations. They remain reviewable.
2. **Multidimensional sets:**
   - The plan's "|Z| ≤ c_u" for vector Z (H2/H3) and the drift bounds are implemented as ellipsoids {z′S⁻¹z ≤ c²}, with S = I (H2), the Dickerson correlations (H3), or the independent-increment drift covariance.
   - For drift this reproduces the plan's marginal bound |D_k| ≤ c_D·τ(t_k) exactly, and gives |D_k − D_{k−1}| ≤ c_D·√(τ²_k − τ²_{k−1}) for velocities.
   - In H1 one persistent Z applies to every active regimen, so changes between active regimens add no heterogeneity.
3. **Tipping point:** computed per criterion against the population-layer worst case (0 if the population layer already fails), on the SBP scale; DBP criteria are scaled by the anchor ratio σ_u,DBP/σ_u,SBP.
4. **52-week brackets:** worst cases use the upper bracket value for stage bounds and the widest increment consistent with the brackets. Both ends remain in the registry.
5. **𝓜_BP:** contains γ only. The "BP extrapolation alternatives" of §4.6 have no alternative equations in M2 and are carried as flags.
6. **Lipid regimen alternatives:** implemented through the override hook by fixing a tier's regimen values to the selected regimen. One regimen per tier is used consistently across stages and the baseline.
7. **Lipid sensitivity factors (only if declared):** h scales the statin effect magnitude and g scales the latent level. The plan did not specify the functional form.
8. **Observed ranges:** reported for SBP only (latent population range ± c_D·τ ± c·σ_w). Observed DBP ranges are not reported.
9. **WP0 evidence closure:** not performed in M5. ER-1…ER-7 remain open (§7).

## 7. Remaining scientific limitations and evidence gaps
- **ER-1:** Bell 2010 full text unverified, so heterogeneity is sensitivity-only.
- **ER-2:** measurement error not separated from short-term biology.
- **ER-3:** drift covariance assumed (independent increments).
- **ER-4:** EuBIVAS values partially verified, pending a human re-read.
- **ER-5:** class-dependent σ_w not modelled.
- **ER-6:** no lipid drift, statin response heterogeneity or lipid effect CIs; evaluated only if you declare bounds.
- **ER-7:** occasion independence at short spacing unverified.
- **Transfer:** Keenan values come from one PROGRESS population and protocol; EuBIVAS values from healthy adults on one analytical platform.
- **Corner search exactness:** proven only under the certified conditions (R1).
  - Outside them the result is `ROBUSTNESS_NOT_ESTABLISHED`; witness-based sensitivity still applies.
  - This is common for DBP baselines below ≈ 80 mmHg with a thiazide at c = 2, and SBP baselines below ≈ 104–108 mmHg.
  - The interval-bound extension that could recover those cases was **not** implemented, as instructed.
- **CI box:** no joint coverage claim.
- **Runtime:** about 0.1–0.5 s per analysis.
- **PCE risk guarantees remain deferred.** No new clinical thresholds were introduced, and there are no patient-specific causal claims.

## 8. Repository constraints
- **M1–M4 behaviour unchanged:** the 499 tests pass unchanged, and the default M2 outputs equal the golden master exactly.
- **Verdicts:** M4 verdicts are reproduced bit-for-bit inside M5 reports.
- **Repository state:** CARE-LG is clean at `4de1818`; there is no root `.git`; no new dependencies were added.



## 9. Acceptance-review corrections (R1–R5), 2026-12-06
Review: `phase10_m5_acceptance_review.md`. Authorized: R1 alone (no interval-bound extension) and R2–R5. The plan rev 3.1 is unchanged.

| ID | Change | Files |
|---|---|---|
| **R1** | Per-criterion **exactness certificate** `certify(x, y, q, L0_lo, L0_hi)`. A criterion is certified when: the regimen is unchanged; or there is a single nonzero regimen effect; or two effects satisfy **C1** (exact check that no component fall can reach zero in Θ × B₀) + **C2** (Wald and γ ranges contain 1) + a proven regimen-pair structure. Each criterion reports `certified`, `method` (`EXHAUSTIVE_VERTEX_CERTIFIED` / `VERTEX_APPROXIMATION`) and `certificate`. **Classification:** a witness gives `UNCERTAINTY_SENSITIVE` / `GOAL_NOMINAL_ONLY`; otherwise all certified gives `ROBUSTLY_VERIFIED` / `GOAL_ROBUST`; otherwise `ROBUSTNESS_NOT_ESTABLISHED`. The interior sampling is relabelled as a diagnostic; an interior value beyond a certified extreme blocks certification and flags `CERTIFICATE_CONTRADICTED_BY_INTERIOR_DIAGNOSTIC`. A report-level `method_notes` states the method and its limitation. The individual layer is flagged `POPULATION_EXTREMES_NOT_CERTIFIED:<criteria>` when it builds on uncertified extremes | `sec_care/uncertainty/propagation.py`, `robustness.py` |
| **R2** | Lipid evidence grades: `tc_goal_evidence_grade` (weakest status of the TC % values enumerated over source × regimen; `NOT_APPLICABLE_NO_STATIN` when no statin), `tc_absolute_evidence_grade`, `hdl_absolute_evidence_grade` (+ EuBIVAS CVs). No upgrade: with STELLAR TC included the grade is `spec_reported_unverified` | `robustness.py` |
| **R3** | H3 results (and Monte Carlo with H3 heterogeneity) carry `H3_AB_CORRELATION_FROM_ACEI_BETABLOCKER_PAIR` and `TRANSFER_DICKERSON_CLASS_MISMATCH`. The transfer limitation is preserved | `robustness.py`, `montecarlo.py` |
| **R4** | Golden-master accounting corrected (§5) | this report |
| **R5** | Keenan Table 3, 15 months: table SD 5.1 vs √26.7 = 5.17 (which would round to 5.2). The variance column (26.7 = 93.1 − 2 × 33.2, exact) is kept as the primary and conservative value. Documented in the registry note of `TAU2_DBP_K3` | `sec_care/uncertainty/parameters.csv` (note column only) |

**Branch examples (tests):**

| Case | c = 1 | c = 2 |
|---|---|---|
| Treated C → CD, Y₀ 140/78 | `ROBUSTLY_VERIFIED` | `ROBUSTNESS_NOT_ESTABLISHED` (thiazide fall can reach zero; floors hold at all evaluated points) |
| Treated C → CD, Y₀ 140/72 | — | `UNCERTAINTY_SENSITIVE` (witness DBP 58.29 < 60, although uncertified) |
| Treated A → AC → ACD, Y₀ 100/80, target 125 | `GOAL_ROBUST` (certified) | goal `ROBUSTNESS_NOT_ESTABLISHED` |

- **Counterexample regression:** treated C → CD, 140/55, c = 2. Corner max 66.6206 vs interior 66.6338 mmHg; not certified.
- **Panel test (7 cases):** no `ROBUSTLY_VERIFIED` or `GOAL_ROBUST` label without certification.

**Deviation from the review proposal:** none. The C2 check is applied to **every** two-effect functional (the proof needs it only for mono-vs-triple pairs), which is the conservative choice.

**M6 not started. Awaiting acceptance.**

