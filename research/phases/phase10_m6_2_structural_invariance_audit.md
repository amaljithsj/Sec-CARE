# Phase 10 — M6.2 Structural Invariance Audit for B-struct
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Status:** **Audit only. For independent review.**
- Read-only code and test inspection.
- No NHANES download, no simulation, no benchmark.
- No change to M1–M5, CARE-LG or the frozen M6.1 plan; no amendment.

**Question:** do the acute-hepatic-failure branch (`hepatic_failure` ∈ {yes, no}) and the ALT upper-limit branch (`alt3x` ∈ {no, yes} × scenario `alt` ∈ {hard, warn}) change any quantity on which the frozen M6 primary endpoint depends?

## Verdict
**B-struct is structurally valid for the confirmatory comparison, with a restricted, input-defined population and four preconditions.**

| Invariance type | Result |
|---|---|
| **BP-outcome invariance** | **Established by code trace** (§2) |
| **Primary-endpoint invariance** (M4-verified predicted SBP-target attainment at k3; patient-level status) | **Established by code trace**, under the frozen primary configuration (lipid "maintain", SBP endpoint) (§2) |
| **Complete-trajectory invariance** | **Not established, and false in general.** For patients with a baseline statin, the statin path, the predicted TC/HDL, review and assumption atoms, and M5 lipid outputs change between scenarios (§2) |

**Preconditions:**
1. Empirical confirmation in the pilot that B0 and B5 outputs on the endpoint are identical across the six hepatic / ALT scenarios.
2. Resolution of D-M6-19. Without derived absence for the dialysis skip pattern, B-struct is nearly empty.
3. The B5 harness applies the same per-scenario, M1-admissible statin policy as B0.
4. No lipid goal in the primary endpoint.

The argument is a code-reading proof, not an execution result.

## 1. How the two inputs enter M1
| Input | Entry | Code |
|---|---|---|
| hepatic failure | branch required for every patient (always relevant) | `guidelines.py` `_analyse` lines 341–347; `rules_temporal.lp` lines 120–122, 134, 145 |
| ALT ULN | branch `alt3x` whenever ALT is known (or unknown), plus scenario `alt` when alt3x = yes | `guidelines.py` lines 389–404; `rules_temporal.lp` lines 132–133, 207–208, 296 |
| Consumers | `acute_hepatic_failure` → `statin_prohibited` (243); `alt3x ∧ alt = hard` → `statin_prohibited` (294); `alt3x ∧ alt = warn` → `review R-STAT-ALT3X` (295); `statin_prohibited` → statin tiers > 0 forbidden (246), exemption from R-STAT-MONO (324), suppresses `statfib_case` (301) | `rules_temporal.lp` |
| Readiness side effect | `prohibited_certain` decides whether `scenario:statfib` is required (only for baseline statin tier 2 + fenofibrate) | `guidelines.py` lines 406–409 |

**No coupling to other domains:** every rule mentioning `statin_at`, `statin_prohibited`, `alt3x` or `acute_hepatic_failure` is in the statin domain (`rules_temporal.lp` lines 158–159, 243–246, 294–307, 324). No rule in `rules_temporal.lp` or `rules_m3_extensions.lp` couples `statin_at` with `bp_action`, `bp_remediation`, `glyc_at` or `life_on` (grep).

**The statin domain is always satisfiable:**
- under prohibition, the path (0,0,0) satisfies lines 246, 300 (cap only for tier 2), 303/305 (`statfib_case` requires non-prohibition) and 324 (exempt);
- without prohibition, maintaining the baseline tier satisfies 246, 300, 303/305 (the scenario selects maintain (2,2,2) or step-down (1,1,1)) and 324;
- `alt = warn` adds only a review atom.

## 2. Pipeline trace
| Stage | Code | Dependency on hepatic / ALT scenario | Effect |
|---|---|---|---|
| M1 readiness | `guidelines.py` 341–409 | the branches must be declared; `scenario:alt` when alt3x = yes; statfib scenario only for tier 2 + fenofibrate | defines the 6 scenarios (hepatic {y,n} × {alt3x no; yes-hard; yes-warn}); no effect on BP inputs |
| M1 BP admissibility | `m1_bridge.admissible_bp_plans` (lines 86–89) projects `bp_action/3; bp_remediation/2` over the full program | statin atoms free; statin domain always satisfiable (§1) | **admissible BP plan set invariant** → plan existence, NO_ADMISSIBLE_TRAJECTORY invariant |
| M3 remediation targets | `planner.py` line 268 uses `_forbidden(derived)` (forbidden_class only) | none (`statin_prohibited` is not a class) | invariant |
| M2 BP predictions | `model.py` lines 135–139: SBP/DBP from `bp_effect` only | none (lipids are separate, `lipid_effect`, line 136/140) | **SBP/DBP predictions invariant** |
| M3 bound check per candidate | `planner.py` lines 290–294: `M1.models(prof_v facts, pin)` with `force(bp=…, remediation=…)` (`m1_bridge.force` lines 112–117) | statin free; always satisfiable | bound rejections invariant |
| M3 ranking | `_bp_key` (BP quantities only); `keyed.sort` line 330 | none | candidate order invariant |
| M3 lipid / glycemic / lifestyle policy | `_domain_policies` lines 393–410: `admissible_statin_paths` then least-change | **yes**: with prohibition, (0,0,0); otherwise (t0,t0,t0). Identical only if t0 = 0 | statin path invariant **only for t0 = 0** |
| M3 candidate verification (M4 gate) | lines 321–343: each candidate trajectory (BP + chosen statin path) → `verify()` | the statin path is M1-admissible in its own scenario, so no statin violation; BP checks are unchanged | **verified set identical across scenarios** → same selected BP path, same number of verified candidates |
| M3 status | line 383: PLANNED vs PLANNED_GOAL_NOT_MET from BP attainment | none | invariant |
| M3 infeasible path | lines 401–408 (fallback when the whole program is UNSAT), 449 (`diagnose_conflict`) | whole-program UNSAT ⇔ BP domain UNSAT (statin always satisfiable), so the status is NO_ADMISSIBLE in every scenario. In the conflict case the program is SAT and `stat_adm` yields an admissible statin path, so the verifier scan gives the same conflict classification | MODEL_SPECIFICATION_CONFLICT / NO_ADMISSIBLE invariant |
| M2 lipid predictions | `model.py` 136, 140 | **yes**, via the statin path | **TC/HDL predictions vary for t0 > 0** |
| M4 verification | `verifier.py` 329–338; statin-cause attribution `rules_m4_verifier.lp` 46–49 | review / assumption atoms differ (R-STAT-ALT3X, C-STAT-LIVER-K72 attribution only if violated, which does not occur for admissible paths) | status VERIFIED invariant; review flags differ |
| M5 BP layer | `robustness.py` 205 (`latent_bp`), 222 (`population_layer`): BP only | none | **BP robustness classes, goal classes and tipping points invariant** |
| M5 lipid layer | `robustness.py` 337, 373–428: uses `traj.statin_path` | **yes** for t0 > 0 | TC % ranges, absolute TC/HDL ranges and lipid evidence grades vary |
| M6 primary endpoint | frozen §3 / §9: patient-level PLANNED_VERIFIED_TARGET_MET (latent SBP₃ ≤ target, M4-verified) under all admissible scenarios; B0 vs B5 attainment at k3 | depends only on rows marked invariant above | **invariant** (given precondition 3 for B5) |

**Answers to the eight questions** (changing only the hepatic / ALT scenarios):

| # | Quantity | Changes? |
|---|---|---|
| 1 | Plan existence | **no** |
| 2 | Selected treatment trajectory | **BP component: no. Statin component: yes when t0 > 0** |
| 3 | Predicted SBP / DBP | **no** |
| 4 | Predicted cholesterol | **yes when t0 > 0** (statin path changes); no when t0 = 0 |
| 5 | SBP-target attainment | **no** |
| 6 | M4 verification status | **no** (review atoms differ) |
| 7 | M5 BP robustness class | **no**; M5 lipid outputs yes when t0 > 0 |
| 8 | Primary comparison outcome (B0 vs B5, SBP attainment on the comparison set) | **no**, provided B5 uses the same per-scenario statin policy |

**Limits of this proof:**
1. It covers the code as of M5 acceptance (hashes unchanged).
2. It assumes the primary run uses `lipid_mode = "maintain"`. A configured TC-% target would vary for t0 > 0, but it is not the primary endpoint.
3. The B5 harness is not yet written; precondition 3 must be tested.
4. An empirical check over the 6 scenarios in the pilot is required before relying on the proof.

## 3. B-struct as a comparison population
**Eligibility (input-defined, decidable before any planning):** frozen-eligible patients whose outcome-relevant UNKNOWNs (M1 readiness) are a subset of {acute hepatic failure, ALT upper limit (alt3x / alt scenario)}. This means:
- sex male, or female 40–44 with RIDEXPRG ∈ {1, 2};
- potassium and creatinine present;
- dialysis status known (KIQ025 answered, or KIQ022 = 2 **only if** D-M6-19 adopts derived absence);
- diabetes status determinable (DIQ010 ∈ {1, 2} or HbA1c known ≥ 6.5; "borderline" mapping undecided);
- RXDUSE known (also needed for the baseline regimen);
- risk10 not needed (treated, or SBP ≥ 140 or DBP ≥ 90 known), or resolved via D-M6-20;
- eGFR not in the 15–<30 band (else loop-dose and AKI branches).

**Independence from outcomes:** membership depends only on input availability and M1 rule structure, not on any planner, verifier or M5 output, so there is **no selection on treatment outcomes**. (Option B, scenario invariance observed after evaluation, does not have this property.)

**Selection bias (composition):**
- excludes **all women aged 45–79** (NHANES releases pregnancy status only for ages 20–44);
- excludes treatment-naive patients with SBP 130–139 and DBP < 90 unless D-M6-20 resolves risk10;
- excludes eGFR 15–<30 patients;
- excludes patients with missing labs, KIQ022 "don't know", or unknown medication use;
- may be **almost empty** if D-M6-19 keeps the dialysis skip as UNKNOWN.

The population is therefore predominantly male, with women aged 40–44, mostly without stage-4 CKD. This limits external validity. *(Corrected 2026-12-06, see `phase10_m6_2_final_bstruct_verification.md` §4.3: pairing ensures both methods are compared on the same patients and inputs, but it does **not** remove selection bias relative to the full eligible cohort; the estimate applies only to the B-struct subpopulation.)* Original wording: "does not bias the paired within-patient comparison".

**Estimand (interpretable):**
- Among frozen-eligible NHANES 2017–March 2020 patients whose only missing safety inputs are acute hepatic failure and the ALT upper limit, the paired difference between B0 and B5 in the proportion with an M4-verified plan whose predicted latent SBP₃ ≤ 130 mmHg (all admissible scenarios; identical across them by §2).
- Model-based (population-average, trial-anchored effects); no clinical-effectiveness claim.

## 4. Comparison of options
| | A: S0-only, report infeasible | **B-struct** | C: all eligible, all-scenario E1 |
|---|---|---|---|
| Change to the frozen protocol | none to definitions (a logged statement) | small: redefine C's base set (§9.2) to "endpoint-relevant complete" patients, plus preconditions | larger: make the paired E1 difference confirmatory (now descriptive) and specify INCOMPLETE handling |
| Population | none | input-defined subgroup (restricted composition) | whole eligible cohort |
| Outcome-based selection | — | **none** | **none** |
| Composition bias | — | strong (sex / age / CKD) | none by selection, but the pregnancy-suppression artefact lowers all-scenario success for women 45–79 (it affects both arms) |
| Estimand clarity | — | treatment-performance contrast where information is complete for the endpoint | combined feasibility + attainment contrast ("intention-to-plan") |
| Fit with the frozen statistics | — | McNemar / Tango unchanged | McNemar / Tango applicable; role change from descriptive to confirmatory |
| Risks | confirmatory question unanswered | may be very small (D-M6-19); relies on a code proof plus an empirical check | mixes mechanisms; artefact for older women |

**Recommendation** (not a selection; no amendment made). The least disruptive, scientifically defensible approach is:
1. **B-struct as the confirmatory population**, with the restricted estimand above and the four preconditions stated as part of the amendment.
2. **Option C as a prespecified secondary analysis** (Holm), to cover the whole cohort.
3. A fallback rule fixed in the amendment: if B-struct is empty or a precondition fails (e.g. the empirical invariance check fails), the confirmatory comparison is reported as infeasible (Option A) and no substitute population is chosen after seeing results.

All results must be stratified by sex and pregnancy-branch dependence, and D-M6-15 (S2 declared absence for women ≥ 45) stays a labelled secondary analysis.

**Open decisions this depends on:**
- D-M6-19 (dialysis skip; critical for B-struct size);
- D-M6-20 (risk10 for naive SBP 130–139);
- diabetes "borderline" mapping;
- D-M6-08 (labelled dose assumption);
- D-M6-12 and D-M6-14 (CARE-LG; unaffected).

Other inputs that may be statin- or glycemic-only (fibrate, diabetes) could be added to B-struct **only after their own structural audit**; not done here.

## 5. Carried limitations
- M5 ER-1…ER-7 and limitations.
- PROGRESS age overlap does not establish transferability.
- M1 EG-01…EG-16; M2-EG-1…9.
- PCE unverified; creatinine IDMS traceability unresolved.
- The invariance proof is structural and must be confirmed empirically.

**Not done:** no amendment, no download, no simulation, no benchmark, no `sec_care/eval/`.
