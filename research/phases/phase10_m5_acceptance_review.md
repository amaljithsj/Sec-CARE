# Phase 10 — M5 Acceptance Review (clarifications)
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Reviewed:** M5 implementation (`sec_care/uncertainty/`, M2 override hook, `tests_seccare/test_uncertainty.py`, `test_m2_golden_master.py`) against `phase10_m5_plan.md` rev 3.1.
**Scope:** review only. No implementation code, M1–M4, plan, project state or CARE-LG was changed.
- **Probe scripts (read-only, scratchpad):** `exact_probe.py`, `exact_probe2.py`, `exact_probe3.py`.
- **Source copy used:** Keenan 2009 PMC XML downloaded during planning (PMC2675695).

## Summary
| Point | Finding | Severity |
|---|---|---|
| 1. Robustness classification | Vertex enumeration is **provably exhaustive only under conditions** (no component fall reaching zero inside Θ × B₀, plus inequalities on the current γ and Wald ranges). Outside them it is **not** exhaustive: a concrete counterexample shows a vertex-search shortfall of 0.013 mmHg that the 48-point interior check did not detect. The current code labels ROBUSTLY_VERIFIED / GOAL_ROBUST without checking these conditions | **material**: correction required before acceptance |
| 2. DBP drift provenance | Values re-read from Keenan Table 3 (structured table cells). Registry values are taken **directly from the variance column** (mmHg²); no SD→variance conversion was performed. Reproduced exactly as var(difference) − 2 × 33.2. One source-internal rounding inconsistency (15 months: SD 5.1 vs √26.7 = 5.17) | minor (documentation) |
| 3. Golden-master accounting | 772 tests = 762 per-case simulate tests + 10 other tests. 816 snapshot records (762 simulate + 54 effect), holding 41,580 leaf values; **all** are compared by exact deep equality in 763 assertions. Parameter/flag sets are compared by SHA-256 digests | reconciled (wording correction) |
| 4. WP0 evidence status | No WP0 evidence closure was performed during implementation. Only Crossref metadata checks were done then. All numeric values were transcribed from planning-stage extractions; this review re-extracted Keenan Tables 2–3. No evidence grade was upgraded. Two reporting omissions: the lipid evidence grade is not reported, and the H3 A–B correlation is taken from an ACEi–**beta-blocker** pair but is not flagged in reports | minor (reporting) |

**Readiness (at review time):** not yet ready for acceptance; R1 required. **Update:** R1 (without the interval-bound extension) and R2–R5 were authorized and applied. See §7.

---

## 1. Robustness classification: is the worst-case search exhaustive?

### 1.1 What the code does
For each quantity q ∈ {SBP, DBP} and each c:
- it enumerates every vertex of the CI box Θ (the Law class × dose values, Law slope and Wald ratio used by the trajectory);
- × the reference values L₀ ∈ {B₀ endpoints, Law centre if inside, clamp kinks computed at that vertex};
- × γ ∈ {0.80, 0.85, 1.00} when a triple state occurs.

Then 48 deterministic interior points (golden-ratio sequence) are evaluated, and any value beyond the vertex extremes is adopted and flagged. The TC criterion enumerates a finite set (source × regimen) and is exhaustive by construction.

### 1.2 Structure of the criterion functions
Per component i, the M2 fall is f_i = max(0, t_i + s·(L₀ − c₀)). Regimen falls:

| Regimen type | F(b) |
|---|---|
| mono | f |
| dual | (f₁ + f₂)(1 + r)/2 |
| triple | (top-two sum)(1 + r)/2 + γ·(smallest) |

The criterion functionals are:
- stage values: L_k = L₀ − F(b_k) + F(b₀) (telescoped, also with remediation);
- velocities: |F(b_k) − F(b_{k−1})|, or |F(b₁) − F(b₀)| at k = 1;
- the SBP goal: max L₃.

### 1.3 Sufficient conditions for exactness (proof sketch)
A function that is monotone in each coordinate attains its maximum and minimum over a box at a vertex: move each coordinate to the favourable endpoint in turn. Multilinear functions are such functions.

- **(C1) No clamping inside Θ × B₀.** Then f_i = t_i + s(L₀ − c₀).
  - **Mono and dual regimens:** every functional is multilinear in (t, s, r, L₀), so it is vertex-exact.
  - **Triple regimens:** the ordering of the components depends only on the t_i, because the s(L₀ − c₀) term is shared. Within each ordering region the functional is multilinear.
    - The coefficients on r and γ have a **uniform sign** for every functional that occurs on canonical paths: top-two sum ≥ any pair sum, and the smallest fall is ≥ 0. So r and γ are at fixed endpoints at the optimum.
    - At those endpoints, the slope in a shared t_i is the difference of the two regimens' coefficients:
      - triple vs dual: {0, γ − (1 + r)/2}, never changing sign;
      - triple vs **mono** (a treated monotherapy baseline later reaching a triple): {1 − (1 + r)/2, 1 − γ}. Its sign is uniform at the optimum only because (1 + r_lo)/2 ≤ 1, γ_lo ≤ 1 (maxima) and (1 + r_hi)/2 ≥ 1, γ_hi ≥ 1 (minima).
- **(C2) Registry inequalities:** r_lo ≤ 1 ≤ r_hi and γ_lo ≤ 1 ≤ γ_hi. They hold now (r ∈ [0.90, 1.12], γ ∈ [0.80, 1.00]), but **γ_hi = 1.00 is exactly on the boundary**, so a registry change could break exactness silently.
- **Functionals with a single nonzero F** (naive baseline b₀ = 0, stage criteria and the k = 1 velocity): F is monotone in every coordinate even with clamping, so they are exact without C1.

### 1.4 When C1 fails: a non-exhaustive counterexample
- With clamping, a functional containing **two** nonzero F's (treated baseline, or later-stage velocities) can be non-monotone in the slope coordinate. For example, with L₀ below the Law centre, as s increases the thiazide fall clamps first, and the functional's slope in s can change sign at that clamp point.
- **Counterexample** (`exact_probe3.py`): treated baseline C, path CD → CD → CD, Y₀ = 140/55 mmHg, c = 2, DBP.

  | Search | max L₁ |
  |---|---|
  | M5 vertex + kinks + 48 interior points | 66.6206 |
  | multistart coordinate search | **66.6338** |
  | shortfall | **0.0133 mmHg** |

  The interior check did not flag it. (Max DBP L_k is not itself a classification criterion; the case demonstrates that the method is not exhaustive in general.)
- **Probes where no shortfall was found:** 5 random-search cases (40,000 draws each), 6 refined-vertex cases including treated mono → triple paths, and the clamp-reachable SBP goal, floor and velocity cases. These are consistent with §1.3 but **do not prove** exhaustiveness outside C1.

### 1.5 Where C1 fails in practice
Clamp points are L₀ = c₀ − t_lo/s_hi, from the M2 registry CIs:

| Component | SBP clamp at L₀ < | DBP clamp at L₀ < |
|---|---|---|
| ACEi (A) standard | 88.2 | 65.6 |
| CCB (C) standard | 84.8 | 57.0 |
| Thiazide (D) standard | 84.8 | 68.4 |

- With c = 2, B₀ extends 19.3 mmHg (SBP) / 11.5 mmHg (DBP) below Y₀.
- So C1 fails for **DBP baselines below ≈ 80 mmHg with a thiazide** (c = 2). This is common: the reference test profile has DBP 75.
- For SBP it fails for baselines below ≈ 104–108 mmHg.

### 1.6 Conclusion for point 1
- **UNCERTAINTY_SENSITIVE and GOAL_NOMINAL_ONLY** always rest on a **concrete witness** (an evaluated element of 𝒰 that violates the criterion), so they are sound.
- **ROBUSTLY_VERIFIED and GOAL_ROBUST** are mathematically established only when, for every criterion, either C1 holds or the functional has a single nonzero F, and C2 holds. The current code does not check this; outside those conditions the labels rest on corner enumeration plus sampling.
- **TC goal classes:** exhaustive (finite set).
- **Individual layer:** exact closed-form ellipsoid maxima added to the population extreme (separable sum). It is exact if and only if the population extreme is.

## 2. DBP drift provenance

**Source:** Keenan K et al., *BMJ* 2009;338:b1492, PMC2675695, Results → "Diastolic blood pressure", **Table 3**.
- Title: "Long term variability of diastolic blood pressure for those receiving dual treatment; calculated from difference from on treatment baseline measurement 80 mm Hg (SD 10) to each subsequent time point".
- Column headers (verbatim): "Time (months) | No of patients | Difference from baseline (mm Hg) Mean (95% CI) | Variance | Long term variance* (mm Hg2) | Long term SD† (mm Hg)".
- Footnote: "*Estimated by subtracting twice short term variance (33.2 mm Hg) from variance of difference". The unit should read mm Hg²; the text says "short term variance was estimated to be 33.2 mm Hg² (that is, SD 5.8 mm Hg)".

| Months | Variance of difference | − 2 × 33.2 | **Long-term variance (table)** | √variance | SD (table) | SD² |
|---|---|---|---|---|---|---|
| 3 | 73.6 | **7.2** | **7.2** | 2.683 | 2.7 | 7.29 |
| 6 | 79.7 | **13.3** | **13.3** | 3.647 | 3.6 | 12.96 |
| 9 | 90.9 | **24.5** | **24.5** | 4.950 | 4.9 | 24.01 |
| 15 | 93.1 | **26.7** | **26.7** | 5.167 | **5.1** | 26.01 |

**Findings:**
- **Registry values** (`TAU2_DBP_K1/K2/K3` = 7.2, 13.3, [24.5, 26.7] mmHg²) equal the table's **variance column** and are reproduced exactly as variance of difference − 2 × 33.2.
  - **No SD→variance conversion was performed**, so no conversion error is possible.
  - The 52-week bracket [24.5, 26.7] is the 9- and 15-month variances (no interpolation). 52 weeks = 12 months lies between them (`DRIFT_TIME_MAPPING_APPROX`).
- **Source-internal discrepancy:** at 15 months the table SD 5.1 does not match √26.7 = 5.17 (which rounds to 5.2). SD-derived variances would be [24.01, 26.01]. The variance column is retained: it is the primary quantity, reproduced exactly from the table's own arithmetic, and it is the conservative (wider) choice. Recommend documenting this (R5).
- **SBP (Table 2, same checks):** var(difference) − 2 × 93.3 gives 14.3 / 37.5 / 84.2 / 97.0 against the table's 14.4 / 37.6 / 84.3 / 97.0, a ±0.1 rounding of the short-term variance. Registry values equal the table column.
- **Unit check:** variance in mmHg², SD in mmHg; σ_w² is 33.2 mmHg² (DBP) and 93.3 mmHg² (SBP) per occasion (mean of two readings).

## 3. Golden-master accounting
**Snapshot** (`tests_seccare/fixtures/m2_golden_master.json`):

| Content | Count |
|---|---|
| `simulate` cases | 762 (592 BP-path, 162 lipid-path, 6 remediation-edge, 2 kidney-flag) |
| — of which stage records | 2286 (3 per case) |
| — of which leaf values | 41,148 (18 per stage: k, weeks, BP state, statin tier, 12 floats, 2 digests) |
| Effect records | 54 (48 `bp_effect` = 16 states × 3 reference BPs; 6 `lipid_effect` = 3 tiers × 2 sources) |
| — of which leaf values | 432 |
| **Total snapshot records** | **816** (762 + 54) |
| **Total leaf values** | **41,580** |

**Tests** (`test_m2_golden_master.py`):

| Test | Count | What it compares |
|---|---|---|
| `test_default_simulate_equals_golden_master` (parametrized) | 762 | each compares all 3 stage records of one case (exact deep equality) |
| `test_default_effects_equal_golden_master` | 1 | all 54 effect records in one deep-equality assertion |
| `test_fixture_covers_the_declared_grid` | 1 | case-set and record-count check |
| hook behaviour: None/{} identity, registry-value overrides, dependent-only changes, registry not mutated | 4 | — |
| invalid overrides (parametrized) | 4 | — |
| **Total** | **772** | |

**Comparisons:**
- 763 equality assertions cover **all 41,580 snapshot leaf values** (762 + 1). Floats are compared with exact `==`, with no tolerance.
- Parameter and flag **sets** are compared through SHA-256 digests (truncated to 16 hex characters) of their sorted lists, not element-by-element. The collision probability is negligible, but it is a digest comparison and should be stated as such (R4).

**Pre-hook capture:**
- `m2_golden_master.json` modified 13:01:11 and `test_m2_golden_master.py` 13:01:29.
- `sec_care/scm/model.py` (hook edit) modified 13:01:57.
- `effects.py` shows 13:12:30 because the mutation harness rewrites restored files; its content was md5-verified identical to the post-hook version.
- The session log also records the capture step (762 + 54 cases) before the hook edit.

**Scope:** every **captured** default output was compared. The golden master covers the declared grid, not every possible M2 input.

## 4. WP0 evidence status

| Evidence item | Planning (rev 2 / 3 / 3.1) | Implementation | This review | Not independently verified |
|---|---|---|---|---|
| Keenan σ_w² SBP 93.3 / DBP 33.2 | full text (PMC XML), quotes | values transcribed from planning; Crossref metadata verified | re-extracted, quotes reproduced | — |
| Keenan Table 2 (SBP τ²) | full text | transcribed | structured re-extraction; arithmetic ±0.1 | — |
| Keenan Table 3 (DBP τ²) | full text (rev 3.1) | transcribed | structured re-extraction; arithmetic exact; SD rounding note | — |
| EuBIVAS CV_I / CV_A (TC, HDL) | repository PDF, multi-column extraction | transcribed; Crossref verified | not re-read | **yes**: human re-read of Table 1 pending (ER-4); status stays `partially_verified` |
| Bell 2010 σ_u 2.6 / 1.0 | abstract (PubMed); full text refused (403) | DOI/PMID check (Crossref title lacks subtitle) | — | **yes**: full text (ER-1); status `abstract_only`, sensitivity-only |
| Dickerson 1999 r_AB 0.5, r_CD 0.6 | abstract | Crossref verified | — | **yes**: abstract only. **Discrepancy:** Dickerson's "B" is a **beta-blocker**, but Sec-CARE's B is an ARB. The A–B correlation is applied to ACEi–ARB. This is noted in `parameters.csv` but **not flagged in reports** (R3) |
| Webb 2010, Bell 2009 | abstract | Crossref verified | — | yes (abstract only); not used numerically |
| Senn 2016 | full text (no BP data) | Crossref verified | — | — (method only) |
| Muntner 2019 (measurement error) | located; numeric content not checked | — | — | **yes** (ER-2) |
| HANDOFF erratum (Senn pages; retired σ values) | recorded in HANDOFF update entries | — | — | erratum not added to `mathematics/uncertainty_model.md` itself |
| ER-1…ER-7 closure (plan WP0) | — | **not performed** (stated in M5 report §6.9) | — | all open |

**Evidence grades:**
- **No upgrades:** Bell `abstract_only`, Dickerson `abstract_only`, EuBIVAS `partially_verified`; Keenan `verified_primary_text` (full text).
- **Omission:** the report gives population and individual grades but **no lipid grade**. The TC goal uses STELLAR values (`spec_reported_unverified`) and FDA-label values (`verified_primary_text`); absolute lipid ranges use EuBIVAS (`partially_verified`) (R2).
- **Note on an inherited M2 label:** the Wald ratio is labelled `verified_primary_text` with locator "Abstract". This M2 classification was not changed by M5.

## 5. Recommended minimal corrections (not applied; awaiting authorization)
| ID | Correction | Type |
|---|---|---|
| **R1 (required)** | **Exactness certificate per criterion.** Compute (a) C1, an exact check that no component fall can reach zero within Θ × B₀ (the fall is linear in t, bilinear in s·L₀, so the minimum is at a vertex), and (b) C2, the registry inequalities. A criterion is **certified** if C2 holds and either C1 holds or its functional contains a single nonzero F. ROBUSTLY_VERIFIED and GOAL_ROBUST are reported **only** when all relevant criteria are certified. Otherwise the result is the new label **`ROBUSTNESS_NOT_ESTABLISHED`** (UNCERTAINTY_SENSITIVE and GOAL_NOMINAL_ONLY remain, witness-based). The method is reported per criterion (`EXHAUSTIVE_VERTEX_CERTIFIED` / `VERTEX_APPROXIMATION`), and interior sampling is relabelled as a diagnostic only. **Tests:** certificate true for the existing examples; false for a DBP 75 + thiazide case at c = 2, which becomes NOT_ESTABLISHED; the §1.4 counterexample reproduced; witness-based classes unchanged | code + tests |
| R1-opt (alternative / extension) | Recover robust claims when C1 fails with a **sound interval enclosure**: each F(b) is coordinate-monotone, so its range is exact; criterion enclosures follow by interval arithmetic and are conservative. Robust if the enclosure satisfies the criterion; sensitive if a witness exists; otherwise NOT_ESTABLISHED. This keeps common low-DBP cases classifiable | code + tests (larger) |
| R2 | Add a **lipid evidence grade** (TC goal: weakest of the sources enumerated; absolute ranges: EuBIVAS `partially_verified`) | code + test |
| R3 | Flag **`H3_AB_CORRELATION_FROM_ACEI_BETABLOCKER_PAIR`** in H3 results (or drop the A–B term from H3) | code + test |
| R4 | Correct the M5 report wording: "772 tests = 762 + 10; 816 records / 41,580 values compared; parameter/flag sets by digest; grid-based coverage" | docs |
| R5 | Document the Keenan Table 3 15-month SD/variance rounding inconsistency, and the choice of the variance column | docs |

Plan rev 3.1 is unchanged by these proposals: R1 implements the plan's own requirement that robust claims be "for all values in the declared sets" (§5.5), and the plan's D-M5-17 allows vertex plus a reported-resolution method.

## 6. Constraints honoured
- No implementation code, M1–M4, M5 plan, HANDOFF, research-state or CARE-LG was modified.
- The probe scripts are in the session scratchpad.
- M6 not started.

## 7. Corrections applied (2026-12-06, after authorization: R1 alone + R2–R5)
| ID | Status | Evidence |
|---|---|---|
| R1 | **applied.** Per-criterion certificate (unchanged regimen / single effect / C1 + C2 + pair structure). `ROBUSTLY_VERIFIED` / `GOAL_ROBUST` only when certified; otherwise `ROBUSTNESS_NOT_ESTABLISHED`; witness-based classes preserved; interior sampling relabelled as a diagnostic; method and limitation stated in `method_notes` | tests: exactness-condition unit tests; C2-failure test; DBP 55 counterexample regression (66.6206 corner vs 66.6338 interior); all classification branches (robust, not established, witness-sensitive, goal robust / not established); 7-case panel asserting no uncertified robust label; velocity certificate reference; interior-contradiction guard |
| R1-opt | **not implemented** (as instructed) | — |
| R2 | **applied.** Lipid evidence grades; no upgrade (`spec_reported_unverified` with STELLAR TC; `partially_verified` for HDL / CV-only) | test `test_lipid_evidence_grades_not_upgraded` |
| R3 | **applied.** `H3_AB_CORRELATION_FROM_ACEI_BETABLOCKER_PAIR` + `TRANSFER_DICKERSON_CLASS_MISMATCH` (H3 and Monte Carlo H3) | test `test_h3_flags_dickerson_class_mismatch` |
| R4 | **applied** (M5 report §5) | — |
| R5 | **applied** (registry note + report §9) | test `test_keenan_15_month_rounding_documented_and_variance_column_kept` |

**Verification after corrections:**
- Full suite: **1330 passed, 0 failed, 0 skipped**:
  - M1–M4: 499, unchanged;
  - golden master: 772 tests, all 816 records equal;
  - M5: 59.
- Correction mutants: **20/20 killed** (2 initial survivors closed with tests).
- M1–M4 code, the M5 plan and CARE-LG are unchanged; M6 not started.

**Remaining limitation:** robustness is `ROBUSTNESS_NOT_ESTABLISHED` wherever the corner search is not certified. This is frequent for low DBP with a thiazide at c = 2; recovering those cases would need the (not authorized) interval-bound extension.

