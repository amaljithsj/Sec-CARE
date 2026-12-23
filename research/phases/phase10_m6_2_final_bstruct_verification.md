# Phase 10 — M6.2 Final B-struct Confirmatory Endpoint Verification
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Status:** **Audit only. For independent review.**
- Read-only inspection of code, tests and the frozen M6.1 plan.
- No NHANES download, no simulation, no benchmark.
- No change to M1–M5, CARE-LG or M6.1; no amendment.

Reference: `phase10_m6_2_structural_invariance_audit.md`. Its §3 wording on pairing is corrected in §4.3 below.

## Final verdict
**B-struct is valid only after additional stated conditions and an amendment** (§5). The B0 side is established by code trace. The B5 comparator **does not exist** in the code base (no harness, no `sec_care/eval/`; a search of `sec_care/` finds no B5, guideline-protocol or greedy implementation), so B0/B5 compatibility is **unresolved**.

---

## 1. Candidate ranking (M3)
**Code:** `sec_care/planner/planner.py`:
- `_bp_key` (lines 213–224);
- the candidate loop (lines 280–294: `sim(bp)`, bound check);
- `keyed.sort` (line 330);
- the lazy verification loop (lines 336–347);
- `_domain_policies` (lines 393–430);
- `bp_burden` in `sec_care/planner/action_space.py` (lines 110–111).

| Ranking element | Inputs | Dependence on hepatic / ALT scenario |
|---|---|---|
| Score `key` (line 222) | `met_p`, `met_c`, `sbp3`, `exposure`, `burden3`, `attain`, `cum`, `changes`, `remed_sbp`, `r`, `path` | all are computed from the BP plan `bp` and the M2 BP stage values `states` (line 290: `sim(bp)` uses the default statin path `(t0,)*3`, and SBP/DBP never depend on statins: `model.py` lines 135–139) → **none** |
| Medication-count tie-breakers | `burden3 = bp_burden(path[2])`, `cum` (lines 218–219): number of **BP** classes and double doses | statins are not counted → **none** |
| Treatment-change tie-breaker | `changes` (line 220): BP state changes (+ remediation) | statin changes not counted → **none** |
| Candidate set | M1-admissible BP plans (line 273) passing the bound check (line 294; `force` pins BP only) | statin domain always satisfiable (structural audit §1) → **none** |
| Verification filter (lines 336–347) | each candidate trajectory = BP plan + `statin, glyc, life` fixed **once** by `_domain_policies` (line 317) before the loop | the statin path is M1-admissible in its own scenario, so verification passes or fails identically on the BP part → **verified subset and order identical** |
| **Selected BP trajectory** | first verified candidate (line 357) | **invariant** |
| **Selected complete trajectory** | BP path + statin path (+ glycemic, lifestyle) | statin path from `_domain_policies` lines 401–410: under prohibition `{(0,0,0)}`, otherwise least change `(t0,t0,t0)` → **varies when baseline statin tier t0 > 0**; invariant when t0 = 0 |
| Alternatives list | verified candidates ranked by the same key | **invariant** (BP); their statin component varies as above |

**Conclusion:** candidate scores, ranking, tie-breakers and the selected BP trajectory are invariant. This follows because every ranking input is BP-only and the statin path is fixed outside the ranking, not merely because the BP model is independent of statins. The complete trajectory is invariant only for t0 = 0.

## 2. M5 outputs
**Code:** `sec_care/uncertainty/robustness.py`.

| Output | Definition (code) | Invariant under hepatic / ALT scenarios? |
|---|---|---|
| **BP robustness classification** | `PopulationResult.bp_class` (line 81; computed in `analyse` from `P.population_layer`, line 222, BP-only `latent_bp`, line 205) | **yes** |
| BP goal classification | `PopulationResult.bp_goal_class` (line 82) | **yes** |
| **Cholesterol robustness classification** | `LipidResult.tc_goal_class` (line 108; `_lipids` lines 373–391): `GOAL_NOT_CONFIGURED` unless `tc_target_pct` is set | **not configured in the primary run**, so constant. If configured, it **varies** for t0 > 0 (statin path) |
| Cholesterol ranges and evidence grades | `tc_pct_range`, `tc_abs`, `hdl_abs`, `tc_goal_evidence_grade` (line 119; grade `NOT_APPLICABLE_NO_STATIN` vs graded, line 428) | **vary** for t0 > 0 |
| Combined / overall status | `RobustnessReport.bp_class()` (line 141) aggregates **BP classes only** across c; `nominal_class` (line 128) mirrors M4. **No combined BP + cholesterol robustness status exists** | **yes** (BP-only) |
| **Final primary endpoint** | **not an M5 output.** Frozen M6.1 §3: E1 / C attainment = patient-level PLANNED_VERIFIED_TARGET_MET (M4-verified plan, predicted latent SBP₃ ≤ target, all admissible scenarios). M5 classes are RQ4 (secondary) | **yes** (§1; M4 status invariant: structural audit §2) |

## 3. B5 comparator compatibility
| Question | Finding |
|---|---|
| Is B5 implemented? | **No.** Specified only in M6.1 §5.2 ("add one class per stage until the predicted target is met or no admissible successor; then maintain"; "implemented in the M6 harness by reusing M1 admissibility and M2 predictions") |
| Same hepatic / ALT scenarios? | **unresolved** (no code) |
| Same statin admissibility and policy? | **unresolved**; required by M6.1 §5.1 (same evaluator) but not implemented |
| Same missing-input handling and scenario aggregation? | **unresolved** |
| Same endpoint and denominator? | **specified** in M6.1 §9.2–9.3 (paired on C; McNemar / Tango), but not implemented |

**Required B5 specification for the amendment** (to make compatibility verifiable):
1. For each patient, enumerate exactly the scenario set used for B0, from the same `readiness()` branch needs.
2. In each scenario, take the statin, glycemic and lifestyle paths from the **same** function as B0 (`_domain_policies` semantics: M1 `admissible_statin_paths`, least change).
3. Evaluate every B5 trajectory with the same M4 `verify()` and the same `VerifierConfig`.
4. Apply the same patient-level aggregation (frozen §4.4) and the same denominator.
5. Add tests asserting identical statin / glycemic / lifestyle components between B0 and B5 per scenario.

## 4. B-struct population
### 4.1 Exact pre-outcome eligibility definition
A patient p belongs to **B-struct** if and only if all of the following hold. Every condition is evaluated from mapped inputs and M1 readiness alone, **before** any planner, verifier or M5 call.
1. **Frozen eligibility** (M6.1 §4.3): MEC-examined (RIDSTATR = 2); age 40–79 (RIDAGEYR); mean examination SBP ≥ 130 mmHg or currently taking a BP-lowering drug; valid SBP/DBP readings; TC and HDL present.
2. **Representable known baseline treatment state:**
   - RXDUSE ∈ {1, 2};
   - every BP-lowering agent maps to Sec-CARE classes A–D (no beta-blocker, loop, potassium-sparing or other class; no concurrent ACEi + ARB; ARNI per decision);
   - the baseline BP state and statin tier are fixed by the frozen labelled dose rule (§4.3; D-M6-08).
3. **Fixed mapping decisions applied before evaluation:** D-M6-19 (dialysis skip pattern), D-M6-20 (risk10), the diabetes "borderline" mapping, the fenofibric-acid mapping.
4. **Readiness condition:** with no branches and no scenarios declared, `R(p) = PatientProfile(p).readiness().missing` satisfies

   R(p) ⊆ { `branch:hepatic_failure`, `branch:alt3x`, `scenario:alt` }.

   - `readiness()` (`guidelines.py` lines 468–472) calls only `validate()` and `_analyse()`. These are pure functions of the inputs (no solver, planner or SCM). Missing entries are produced at lines 404 (`scenario:alt`), 409 (`scenario:statfib`) and 465 (`branch:<key>`).
   - `scenario:statfib` (baseline tier 2 + fenofibrate) is **not** in the allowed set. Under the frozen tier-1 dose assumption it cannot arise, but if it does, the patient is excluded.

**Membership is a function of inputs and prespecified rule structure only.** It is independent of plan existence, the selected treatment, the M4 verdict and M5 results.

### 4.2 Estimand
- Among NHANES 2017–March 2020 participants meeting the frozen eligibility rules whose only outcome-relevant missing safety inputs are acute hepatic failure and the ALT upper limit, the **paired difference between B0 and B5** in the proportion with an M4-verified plan whose model-predicted latent SBP at week 52 is ≤ 130 mmHg.
- Each method's outcome is required to hold under all admissible scenarios; by §1–§2, for B0 it is identical across them (to be confirmed empirically).
- This is a model-based contrast (population-average, trial-anchored effects under declared assumptions); no clinical-effectiveness claim.

### 4.3 External validity and selection bias (corrected wording)
- **Excluded groups:** B-struct excludes all women aged 45–79 (pregnancy status not released), treatment-naive patients with SBP 130–139 and DBP < 90 unless risk10 is resolved, eGFR 15–<30 patients, patients with missing laboratory values or unknown medication use, and (depending on D-M6-19) most patients without a dialysis answer.
- **Composition:** the subgroup is predominantly male, with women aged 40–44.
- **Correction to the structural audit §3:** it stated that the composition restriction "does not bias the paired within-patient comparison". The correct statement is:
  - Pairing ensures both methods are compared on **the same patients with the same inputs**, so the contrast is not confounded by differences between the groups each method sees.
  - Pairing does **not** remove selection bias relative to the full eligible cohort. The B-struct estimate is the contrast **within a selected subpopulation**.
  - If the B0–B5 difference varies with excluded characteristics (sex, age, CKD stage, untreated mild hypertension), the B-struct estimate will differ from the full-cohort contrast and **cannot be generalized** to excluded patients.
  - Results must be labelled as applying to the B-struct population, with included-vs-excluded characteristics reported.

## 5. Conditions for using B-struct as the confirmatory population
| # | Condition | Status |
|---|---|---|
| 1 | Protocol amendment: redefine C's base set (M6.1 §9.2) as B-struct (§4.1), with the restricted estimand (§4.2) and a prespecified **Option A fallback** (if B-struct is empty or any condition below fails, report the confirmatory comparison as infeasible; no substitute population chosen after seeing results) | not done (requires authorization) |
| 2 | B5 implemented to the specification in §3, with tests demonstrating identical scenario sets, statin / glycemic / lifestyle components, verifier, aggregation and denominator | **unresolved** (B5 does not exist) |
| 3 | Empirical confirmation in the pilot that, for B0 **and** B5, the primary-endpoint status is identical across the six hepatic / ALT scenarios | pending (pilot not authorized) |
| 4 | D-M6-19, D-M6-20, the diabetes "borderline" mapping and the fenofibric-acid / ARNI mappings fixed before evaluation (they determine membership) | open |
| 5 | Primary run with `lipid_mode = "maintain"`; no cholesterol goal in the confirmatory endpoint | specified (frozen); confirm in the amendment |
| 6 | Stratified reporting (sex, pregnancy-branch dependence) and included-vs-excluded characteristics; Option C as a prespecified secondary (Holm) | recommended |

**If conditions 1–4 are not met, retain Option A** (confirmatory comparison reported as infeasible). E1 remains the overall-cohort primary descriptive estimand.

## 6. Carried limitations
- M5 ER-1…ER-7 and limitations.
- PROGRESS age overlap does not establish transferability.
- M1 EG-01…EG-16; M2-EG-1…9.
- PCE unverified; creatinine IDMS traceability unresolved.
- B5 not implemented; the invariance proof is structural (code reading).

**Not done:** no amendment, no download, no simulation, no benchmark, no `sec_care/eval/`, no M6.3.
