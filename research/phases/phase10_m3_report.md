# Phase 10 — Milestone 3 Report: Action Space & Sequential Planner
**Project:** Sec-CARE · **Date:** 2026-12-05 · **Status:** **M3 implemented and verified; targeted corrections applied and verified (§8). Stopped for review before M4.**

> Research software, not for clinical use. Planner outputs are **population-average model predictions** under declared assumptions (`Plan.disclaimer`), not individual clinical outcomes or treatment recommendations.

## 1. Files changed
| File | Change |
|---|---|
| `sec_care/rules/rules_m3_extensions.lp` | **new**: mode-gated ASP extensions loaded with M1 (M1 file unchanged): week-0 baseline remediation (`R-M3-BASELINE-REMEDIATION`; originally the k = 1 switch edge `R-M3-CONTRA-SWITCH`, see §8), extended glycemic menu (`R-M3-GLYC-EXTENDED`) |
| `sec_care/planner/action_space.py` | **new**: action types (initiate, initiate_dual, add_class, add_class_with_dose_reduction, titrate_up/down, switch, discontinue, maintain; statin initiate/escalate/step_down/stop; glycemic initiate/add_agent), Python switch-edge mirror, structural path enumeration, burden |
| `sec_care/planner/m1_bridge.py` | **new**: minimal Clingo bridge (admissible sets per domain, derived facts, forced-trajectory verification, bound-violation localisation). No certificates, no PCE (M4) |
| `sec_care/planner/planner.py` | **new**: sequential planner, objectives, rejected alternatives with reasons, joint M1 verification |
| `sec_care/planner/__init__.py` | **new** |
| `sec_care/scm/model.py` | **minimal additive M2 change** (concrete M3 dependency): optional `extra_first_edges` for switch edges in `simulate()` / `validate_trajectory()`; default behaviour unchanged; flag `CONTRA_SWITCH_EFFECT_FROM_CLASS_TABLE` |
| `tests_seccare/test_planner.py` | **new**: 82 tests (57 initial + 25 from the §8 corrections) |

`rules_temporal.lp`, the M1 registry and all M1/M2 tests are unchanged.

## 2. Resolution of the M3-deferred decisions
| Item | Resolution | Evidence status | Effect on canonical bounds |
|---|---|---|---|
| **D1 glycemic menu** | Canonical six-sequence whitelist **kept as default** (422,400 preserved). The four omitted monotone sequences are available in an explicit **extended mode** (`glyc_extended`, 10 sequences) labelled `GLYC-EXTENDED-MENU-MODEL-ASSUMPTION`. M1 metformin rules apply automatically to the extended sequences. Metformin-independent SGLT2i/GLP-1 RA tiers are **not** added (not in the approved ontology; ADA 2026 text unverified) | model assumption | none by default |
| **CAND-6 switch edges** *(superseded by §8.1: week-0 remediation)* | `R-M3-CONTRA-SWITCH`: only when the **baseline** BP state is forbidden for the patient. Switch at k = 1 to a non-forbidden state that keeps every still-admissible baseline class, has no more classes, and is standard-dose or untreated. Review flag + `CONTRA-SWITCH-PROTOCOL-MODEL-ASSUMPTION`. Mode `allow_switch` (planner default on) | model assumption (no switching-protocol source) | none: edges exist only for contraindicated baselines (tests show 110/24/7/41/71/13/17 and joint 70,400 unchanged with extensions loaded) |
| Removals | Canonical graph has no removal edges (class persistence). Removals occur only via contraindication switches (`discontinue`/`switch`) and the M1 statin scenarios (step-down / stop under prohibition) | — | — |

**Derived switch counts** (initial k = 1 switch semantics, superseded; corrected counts in §8.1):
- pregnant on ACEi (A) → targets {0, C, D}, 23 paths;
- pregnant on AC → {C, CD}, 7 paths;
- hyperkalemic on ACD → {CD}, 1 path;
- eGFR < 30, thiazide excluded, on D → {0, A, B, C}, 39 paths.

## 3. Planner
**Pipeline:**
1. Tri-state readiness (INSUFFICIENT_INFORMATION short-circuit).
2. M1-admissible BP paths (Clingo) vs structural candidates (canonical graph + switch edges). Every rule-rejected path gets reasons named from M1's own derived facts: C-RAS-HYPERK, C-ACE-PREG, C-HCTZ-CKD, R-CHLOR-CLICK, R-ESCAL-STAGE2, R-ESCAL-COMBO.
3. M2 `simulate()` for each admissible path. Predicted stage values are re-checked by M1 floors and velocity caps; bound-rejected paths are localised (`R-BP-FLOOR-S/D@k`, `R-VEL-SBP/DBP@k`) by probing M1 (thresholds stay in M1).
4. Lexicographic objective.
5. Lipid / glycemic / lifestyle by declared policy.
6. **Joint verification of the chosen trajectory against all M1 rules.** A failure raises; it is never hidden.

**Objective (lexicographic; no weights invented):**
1. SBP₃ point ≤ target;
2. conservative attainment (upper envelope ≤ target);
3. if unmet: lowest SBP₃, then lowest cumulative predicted SBP over stages (prevents "delay treatment" plans);
4. fewest classes, then double doses, at k = 3;
5. earliest attainment;
6. lowest cumulative burden;
7. fewest changes;
8. label tie-break (deterministic; ACEi- vs ARB-based ties are broken alphabetically, which is arbitrary but documented).

**Policies:**
- **Lipid:** `maintain` (default: least change; risk-based statin indication belongs to M4) or `target` (TC % target: point, then conservative, then earliest attainment, then lowest intensity).
- **Glycemic:** least-change admissible sequence (no effect model).
- **Lifestyle:** baseline maintained / configured (no effect model).

**Outputs (`Plan`):**
- status: PLANNED / PLANNED_GOAL_NOT_MET / NO_ADMISSIBLE_TRAJECTORY / MODEL_SPECIFICATION_CONFLICT (§8.2) / INSUFFICIENT_INFORMATION;
- week-0 `remediation` record when the baseline regimen is contraindicated (§8.1); `conflict` record for model-specification conflicts;
- per-stage actions and types, predicted SBP/DBP/TC/HDL intervals, M2 provenance flags;
- ranked alternatives and rejected alternatives with reasons;
- M1 review / warning / assumption atoms and branch labels;
- policy notes; disclaimer.

## 4. Verification
- **M3 tests (57):**
  - action types;
  - switch edges Python = ASP (5 cases);
  - switch counts;
  - switch off → M1 UNSAT preserved;
  - canonical counts unchanged with extensions;
  - glycemic modes (6 / 10 / metformin-blocked);
  - joint 70,400 unchanged (`slow`);
  - planner feasibility and objective;
  - structural / admissible / feasible partition with complete attribution (no "unattributed" rejections);
  - named hyperkalemia and Stage-2 reasons;
  - bound localisation (floor vs velocity);
  - switch-not-delay behaviour;
  - M2 equality and provenance;
  - temporal consistency (weeks, action classification, lifestyle persistence, statin monotone);
  - branch labels propagate;
  - insufficient information;
  - lipid maintain / target policies;
  - glycemic least change and extended label;
  - dialysis flag;
  - configuration errors;
  - deterministic reproducibility (identical `Plan` objects).
- **Full pass (clean process): 395 passed, 0 failed, 0 skipped** (M1 288 + M2 50 + M3 57). After the §8 corrections: **420 passed, 0 failed, 0 skipped** (M1 288 + M2 50 + M3 82).
- **Defects found and fixed during the pass:**
  - an undefined variable in bound localisation;
  - velocity misattribution when a floor already failed;
  - "delay treatment" plans when the target is unreachable (objective criterion added);
  - lipid escalation delay (earliest-attainment criterion added);
  - test baselines inconsistent with SCM baselines (the planner's consistency check caught it).

## 5. Findings worth review
1. **Velocity cap vs initial-combination rule.** At SBP₀ 200, R-ESCAL-COMBO requires dual therapy, but every dual lowers SBP by > 25 mmHg in one stage per M2. M1 `R-VEL-SBP` therefore rejects all 17 paths; the planner now reports **MODEL_SPECIFICATION_CONFLICT** with the conflicting rules and pathways (§8.2). Both rules are provisional model assumptions; this conflict needs a modelling decision (e.g. velocity cap as warning, or graded initiation).
2. **Target unreachable with canonical states.** From SBP 150 → target 130, no dual state suffices; the planner escalates to triple therapy by 24 weeks. Double-dose dual states do not exist in the canonical graph.
3. **ACEi vs ARB equivalence:** ties are broken alphabetically (no evidence-based preference encoded).

## 6. Limitations
- No risk objective: PCE / risk-based statin indication and UNSAT certificates are M4.
- Point predictions plus parameter envelopes only; no stochastic uncertainty or confidence bounds (M5).
- Lifestyle and glycemic actions have no effect models (not optimised).
- The remediation protocol (targets, week-0 timing, steady state by stage 1) and the extended glycemic menu are model assumptions.
- Domain independence: per-domain admissible sets are combined and then jointly verified (a failure would raise).
- Runtime ≈ 0.2–1.5 s per patient plan (one Clingo solve per admissible BP path); not yet optimised for cohort scale (M6).

## 7. Unresolved decisions (for review)
- The SBP₀-200 conflict (§5.1): now classified and reported (§8.2), but which rule should change is still a modelling decision.
- Whether to enable the extended glycemic menu in experiments.
- Whether to add double-dose dual states (action-space change; would alter canonical bounds).
- Lipid objective without risk (deferred to M4).

## 8. Targeted corrections (2026-12-05)
Scope: the two issues raised in review. M1 (`rules_temporal.lp`, registry, M1 tests) and M2 (`sec_care/scm/`, M2 tests) were **not changed** by this pass.

### 8.1 Immediate remediation of a contraindicated baseline regimen
- **Defect corrected:** under `R-M3-CONTRA-SWITCH`, a contraindicated baseline regimen (e.g. ACEi in pregnancy) stayed active until the switch at the 12-week checkpoint.
- **Correction (`rules_m3_extensions.lp`, `R-M3-BASELINE-REMEDIATION`):**
  - If the baseline BP state is forbidden, exactly one `bp_remediation(p,R)` is chosen at **week 0**. Targets keep the switch-edge conditions: R is not forbidden, keeps every still-admissible baseline class, has no more classes and is not double-dose.
  - Stage 1 must be a canonical successor of R (maintaining R included).
  - Review `R-M3-BASELINE-REMEDIATION`; assumptions `BASELINE-REMEDIATION-PROTOCOL-MODEL-ASSUMPTION` and `BASELINE-REMEDIATION-WEEK0-TIMING-ASSUMPTION`.
  - Mode fact `planner_mode(remediate_baseline)`, config `PlannerConfig.remediate_baseline` (default on). With the mode off, M1 stays UNSAT for contraindicated baselines, as accepted.
- **Stage structure preserved:** k = 1, 2, 3 at 12, 24 and 52 weeks. Remediation is a k = 0 event and not an extra stage.
- **Predictions recalculated from the corrected baseline:**
  - `Plan.remediation` reports SBP₀ᵣ = SBP₀ − [F(R) − F(b₀)], the M2 steady state under R.
  - Stage values equal SBP₀ᵣ − [F(bₖ) − F(R)]; this identity is tested. Effects keep M2's SBP₀ reference.
  - Stage-1 action types are classified relative to R.
- **Objective:**
  - The week-0 remediation is mandatory and not counted as a change; a further change at k = 1 is counted.
  - When the target is unmet, SBP₀ᵣ enters cumulative exposure.
  - A new criterion prefers the lower SBP₀ᵣ (BP coverage over weeks 0–12) before the label tie-break.
- **Timing assumptions (model assumptions, no source):**
  1. Remediation is executed at plan start, week 0.
  2. The remediated regimen reaches steady state by stage 1 (consistent with `BP_STEADY_STATE_BY_STAGE_ASSUMPTION`).
  3. The interim value SBP₀ᵣ is reported but is not an M1 stage, so it is not checked by the M1 floors or velocity caps. M1 velocity at k = 1 is measured from the measured SBP₀ and includes the remediation effect.

  Flags: `BASELINE_REMEDIATED_AT_WEEK0`, `REMEDIATION_STEADY_STATE_BY_STAGE1_ASSUMPTION`.
- **Corrected counts (hand-derived in the test file, Python mirror = ASP):**

  | Case | Targets | Plans (R, b₁, b₂, b₃) | Distinct paths |
  |---|---|---|---|
  | Pregnant on A | {0, C, D} | 44 = 24 + 10 + 10 | 30 |
  | Pregnant on AC | {C, CD} | 11 | 10 |
  | Hyperkalemic on ACD | {CD} | 1 | 1 |
  | eGFR < 30, CLICK-excluded, on D | {0, A, B, C} | 77 = 41 + 10 + 10 + 16 | 52 |

  Canonical counts (110/24/7/41/71/13/17, joint 70,400) are unchanged.
- **Example:** pregnant on ACEi, SBP 150, target 140: ACEi replaced by CCB at week 0 (predicted 149.7), thiazide added at 12 weeks (141.2, goal not met). The ACEi is not active at any stage.

### 8.2 `MODEL_SPECIFICATION_CONFLICT`
- **Definition:** no plan survives, and both conditions hold:
  1. the M1 rules alone leave admissible plans, and the M1 bounds on their M2 predictions reject all of them;
  2. some plans rejected by the rules satisfy all bounds and are rejected *only* by escalation-requirement rules (`R-ESCAL-COMBO`, `R-ESCAL-STAGE2`).

  Otherwise the status stays `NO_ADMISSIBLE_TRAJECTORY`.
- **Diagnosis:**
  - Condition 2 is checked by a **diagnostic ablation probe** (`m1_bridge.ablated_program`), which removes exactly those requirement constraints and keeps every other M1 rule.
  - It fails loudly if a statement is not found exactly once, so a change to M1 cannot silently disable it.
  - It never produces a plan: neither rule is relaxed, and no threshold is introduced.
- **Output (`Plan.conflict`):**
  - `requirement_rules` and `bound_rules`;
  - `eliminated_by_bounds`: every requirement-compliant plan, with localised reasons such as `R-VEL-SBP@k1`;
  - `within_bounds_blocked_by_requirement`;
  - a note stating that this is **not a finding of clinical infeasibility**.
- **SBP₀ 200 / DBP₀ 110:**
  - 17 requirement-compliant plans all fail `R-VEL-SBP@k1`;
  - 77 of the 93 rule-rejected plans are within the bounds, as checked against an independent numeric oracle;
  - the conflicting rules are `R-ESCAL-COMBO` and `R-ESCAL-STAGE2` (deferral paths violate both) vs `R-VEL-SBP`.
- **Similar conflicts found and tested:**
  - SBP₀ 195 (`R-VEL-SBP`; per M2, dual drop = 18.6 + 0.2·(SBP₀ − 160) > 25 above SBP₀ ≈ 192);
  - SBP₀ 165 / DBP₀ 125 (`R-VEL-DBP`; minimum dual DBP drop 15.3 > 15);
  - SBP₀ 155 / DBP₀ 125 with target 130 (combination triggered by SBP₀ > target + 20).
- **Controls:**
  - SBP₀ 190 plans normally with a dual;
  - rule exhaustion (remediation disabled) stays `NO_ADMISSIBLE_TRAJECTORY`;
  - with co-existing hyperkalemia, contraindicated plans never appear as within-bounds candidates.

### 8.3 Verification
- **Tests:** 25 new or replaced M3 tests:
  - remediation targets, Python = ASP (7 cases);
  - remediation counts;
  - stage-1 successor pinning;
  - ACEi-in-pregnancy remediated at week 0;
  - recalculation identity;
  - six contraindicated-baseline regressions;
  - change counting;
  - unremediated paths rejected with C-ACE-PREG;
  - no remediation for non-contraindicated baselines;
  - four conflict scenarios, SBP₀-200 details, co-existing contraindication, boundary control, exhaustion control;
  - `classify_infeasibility`;
  - ablation exactness and fail-loud behaviour.
- **Focused run:** 82/82 M3 tests passed.
- **Mutation check on scratch-restored files (7 mutants):**
  - Initially 4 were killed and 3 survived.
  - Two survivors exposed missing assertions: remediation change counting, and numeric bound checks for within-bounds plans. Tests were added and both are now killed.
  - The third is equivalent: removing the ablated rule pre-check is subsumed by the bounds probe, which runs under the same ablated program and still enforces every non-requirement rule. The pre-check is kept as an optimisation.
- **Clean full suite:** **420 passed, 0 failed, 0 skipped** (M1 288 + M2 50 + M3 82), 97 s.
- CARE-LG clean at `4de18189…`; no root `.git`.

### 8.4 Remaining limitations
- Remediation targets, week-0 timing and steady state by stage 1 are model assumptions; there is no switching or wash-out protocol source.
- The interim remediated value is not bound-checked as a stage.
- Effects use the measured on-treatment SBP₀ as the reference (`PRETREATMENT_BP_APPROXIMATED_BY_ON_TREATMENT_BASELINE`).
- Conflict detection covers requirement rules × M1 bounds only. Other combinations would report `NO_ADMISSIBLE_TRAJECTORY` with per-plan reasons. No formal UNSAT certificate is produced (M4).
- Requirement-rule attribution within the conflict comes from M1 derived facts; per-rule minimal conflict sets are not computed (M4).
- The conflict diagnosis costs about 7 s per affected patient (one ablated solve per rule-rejected plan).
- Which provisional rule should change in the SBP₀-200 family (velocity cap as warning, graded initiation, or no change) remains a modelling decision for review.

**M4 not started.**
