# Phase 10 — M6.2 Decision Resolution: D-M6-18 (confirmatory evaluation set and Option A)
**Project:** Sec-CARE · **Date:** 2026-12-08 · **Status:** **ACCEPTED (user, 2026-12-08): Option A.** The confirmatory comparison remains infeasible; no replacement confirmatory test. M6.2 closed. *(Previous status: PROPOSED, pending independent review.)*
- Documentation and feasibility audit only.
- No change to M1–M5, CARE-LG or the frozen M6.1 plan; no amendment made.
- No data download, simulation, benchmark or B5; no M6.3.
- D-M6-08, D-M6-19, D-M6-20 and D-M1-ESCAL-PROVISIONAL keep their existing statuses.

**Evidence tags:** [C] code-supported · [P] protocol-supported · [D] documentation-supported · [A] assumption · [U] unresolved.

## Summary
- **Specified:** the frozen confirmatory comparison is methodologically specified and internally consistent [P].
- **Not executable as specified:** its common set C is defined inside S0, and **S0 is empty with certainty** under the frozen definitions and the available NHANES data. So **C = ∅** [C, D, P].
- **No alternative is demonstrated feasible:**
  - every amended confirmatory set either conditions on model outputs (B), is restricted by D-M6-19 and D-M6-20 to an undemonstrated, unrepresentative subgroup (B-struct), or changes the estimand (C);
  - none has a size, a B5 comparator or an invariance check;
  - an S2 assumption-based primary would contradict D-M6-07.
- **Recommendation: retain Option A.** Record that the prespecified confirmatory comparison is **not executable under the frozen protocol and currently established evidence**. Report E1 and the other prespecified descriptive estimands; make no confirmatory claim.
- An amendment remains **permitted** by the freezing rule (a required variable does not exist), but it is **not recommended now**. Any later amendment must be decided and logged before any outcome is computed.

## 1. Decision question
Given the NHANES feasibility limitations, can the prespecified confirmatory comparison (B0 vs B5, predicted attainment at k3 on C) be executed without changing the frozen M6.1 protocol? If not, should Option A be retained, should an amendment be proposed, or is the evidence insufficient to choose?

## 2. Frozen protocol requirements [P] (`research/phases/phase10_m6_plan.md`, rev 3.1)
| Element | Exact frozen wording (location) |
|---|---|
| Freeze | "The cohort, endpoints, statistical plan and research decisions below are frozen; changes require a logged protocol amendment." (line 2) |
| S0 | "patients with no outcome-relevant UNKNOWN (no branch needed)" (§4.4, line 159) |
| S1 | "patients needing ≥ 1 branch, evaluated **exhaustively** over all admissible combinations of their required branch values (`BRANCH_VALUES`). **No arbitrary cap**" (line 160) |
| S2 | "S1 under declared, labelled single assignments (only if D-M6-07 / D-M6-15 approve them); secondary" (line 161). D-M6-07: "allow only as labelled secondary analyses" (line 340) |
| E1 | "(# patients with patient-level status PLANNED_VERIFIED_TARGET_MET … in S0 under their single evaluation; in S1 under **all** admissible scenarios) / N_elig" (RQ3-overall, line 82); overall-cohort estimand (§9.1) |
| E2 | "paired differences on the **common analysis set C** (§9.2): predicted attainment at k3, attainment stage, burden, changes"; "primary inferential comparison: B0 vs B5 attainment at k3" (RQ3-conditional, line 83) |
| C | "C = patients in S0 for whom **every** method in the comparison (primary: B0 and B5) returns an M4-evaluable trajectory" (§9.2) |
| C sensitivity | "C extended with scenario-invariant S1 patients for whom every compared method returns an M4-evaluable trajectory under **all** admissible scenarios (all-scenario semantics)" (§9.2) |
| Confirmatory test | "**Primary:** predicted attainment at k3, B0 vs B5 | paired binary | C | **McNemar** … Tango score interval" (§9.3); "**Primary family:** one confirmatory test (B0 vs B5 attainment on C), α = 0.05" (§9.4) |
| Paired E1 differences | "between-method **paired** differences, descriptive only" (§9.3) |
| B0 | Sec-CARE (M3 + M4 + M5), reference (§5.2) |
| B5 | "guideline-protocol heuristic … add one class per stage until the predicted target is met or no admissible successor; then maintain … **direct, primary RQ3-conditional comparator**"; "implemented in the M6 harness by reusing M1 admissibility and M2 predictions" (§5.2) |
| Power | "no power calculation is claimed; N is fixed by data availability" (§9.5) |
| Freezing rule | "Criteria may change only if F1–F8 show a required variable does not exist. Any amendment is logged with its reason **before** any outcome is computed. Cohort definitions are never tuned on observed results" (§4.3) |
| Known risk | "S0 may therefore be small. F3/F5 quantify this before any download decision." (§4.4) |

## 3. Current feasibility evidence
| Finding | Tag | Source |
|---|---|---|
| Acute hepatic failure is always required and its UNKNOWN is always outcome-relevant (no relevance gate) | [C] | `guidelines.py` lines 341–347; `rules_temporal.lp` lines 120–122, 134, 145; compatibility audit §1.1 |
| NHANES has no acute-hepatic-failure variable and no ALT upper limit of normal | [D] | feasibility report §3 (F2) |
| ⇒ every eligible patient needs `branch:hepatic_failure` ⇒ **S0 = ∅** with certainty, so **C = ∅** | [C, D, P] | compatibility audit Verdict, §2 |
| Hepatic / ALT branches act only in the statin domain; BP-outcome and primary-endpoint invariance across them established by code trace (empirical confirmation pending) | [C], [U] | structural invariance audit; final B-struct verification |
| Dialysis: KIQ022 = 2 (skipped) and KIQ025 = 1 lack documentary support. Most participants need `branch:dialysis`. At eGFR < 30 the branch **changes thiazide admissibility** (C-HCTZ-CKD / CLICK not evaluated on dialysis) | [D], [C], [U] (D-M6-19) | D-M6-19 report §3–4 |
| Risk input: risk10 = UNKNOWN; untreated patients with SBP 130–139 and DBP < 90 need `branch:stage2`, which **changes BP admissibility** (R-ESCAL-STAGE2). The rule's threshold is unverified | [C], [P], [U] (D-M1-ESCAL-PROVISIONAL) | D-M6-20 report §2, §2.1, §5 |
| Pregnancy: women 45–79 need `branch:pregnant`, which forbids ACEi / ARB in the "yes" scenario | [P], [C] | M6.1 §4.4; compatibility audit §1.4 |
| Dose: no dose data. Baseline doses are labelled assumptions per §4.3 (D-M6-08, proposed) | [D], [P] | D-M6-08 report |
| **B5 is not implemented**; no `sec_care/eval/` harness exists | [C] | final B-struct verification §3; repository listing |
| No cohort counts are available (no data downloaded) | [D] | — |

## 4. Option A executability assessment
**Option A** (compatibility audit §3): "keep C ⊆ S0; report infeasible". It retains **all** frozen definitions unchanged, with "a logged statement that the confirmatory comparison is infeasible" [P].

| Level | Assessment |
|---|---|
| **Methodologically specified** | **Yes** [P]. All sets, estimands, tests and multiplicity rules are defined and internally consistent (compatibility audit §2) |
| **Operationally executable: confirmatory comparison** | **No** [C, D, P]. C ⊆ S0 = ∅, so McNemar / Tango have no data. This holds regardless of D-M6-19 / D-M6-20 (hepatic failure alone empties S0) and regardless of B5 |
| **Operationally executable: other prespecified estimands** | **Defined, not yet executable** [C, U]: E1 for B0, status distribution (RQ1), RQ2a, RQ4, RQ5, RQ7 need the M6 harness and the input mapping (not written). Any B0-vs-B5 quantity (paired E1 differences, the §9.2 C-sensitivity set) additionally needs B5, which does not exist. Exhaustive S1 evaluation also needs the D-M6-16 budget from the pilot |
| **Adequately powered / informative** | **Confirmatory: uninformative** (no observations) [P]. **Descriptive E1:** precision unknown without N [U]; the protocol claims no power (§9.5) [P]. Interpretation is conditioned by the scenario semantics (pregnancy, dialysis, stage2 artefacts act through the all-scenario rule) [C, P] |

**What Option A permits concluding** [P]:
- E1 (B0) and E1-any as overall-cohort descriptive proportions with Wilson CIs;
- status distribution, including SCENARIO_DEPENDENT and SCENARIO_EVALUATION_INCOMPLETE;
- conformance (RQ2a);
- descriptive violation profiles (RQ2b) and M5 class distributions (RQ4);
- runtime;
- descriptive subgroups (RQ7);
- once B5 exists: paired E1 differences (**descriptive only**), and the prespecified §9.2 sensitivity set reported as a sensitivity analysis with its selection caveat.

**What Option A does not permit concluding:**
- any confirmatory statement that B0 outperforms, matches or underperforms B5;
- any p-value for the primary hypothesis;
- any treatment-performance claim on a complete-information set;
- any clinical-effectiveness claim (excluded in every option) [P].

## 5. Alternative-options comparison
| | **B: C on scenario-invariant S1** | **B-struct: endpoint-relevant complete set** | **C: all eligible, paired all-scenario success** | **S2-primary: declared assumptions (e.g. hepatic failure absent)** |
|---|---|---|---|---|
| Resolves C = ∅? | possibly, if invariant patients exist [U] | only if eligible members exist [U]. Under D-M6-19 (skip → UNKNOWN), most participants need `branch:dialysis` and are excluded. `stage2`-branched and women 45–79 are excluded too [C, D] | **yes**: no conditioning; denominator N_elig [P] | yes, by assumption |
| Assumptions / restrictions introduced | selection on **post-evaluation outputs of both methods** (invariance) [P] | input-defined restriction; relies on the structural hepatic / ALT invariance proof plus an empirical check; **cannot** extend to dialysis or stage2 because they change BP admissibility [C] | none new. Inherits scenario artefacts that act on both arms: pregnancy (women 45–79), dialysis-yes at eGFR < 30, stage2 [C, P] | unverified clinical assumptions as **primary** inputs [A] |
| Changes estimand / cohort / endpoint / inference? | estimand → attainment among scenario-stable patients; cohort restricted post hoc; test unchanged | estimand → contrast within a selected subpopulation (mostly men and women 40–44); test unchanged | estimand → "intention-to-plan" contrast (feasibility + verification + attainment); paired E1 differences move from descriptive to confirmatory | primary analysis rests on assumptions |
| Formal amendment? | yes (§9.2 / §9.3 / §9.4) [P] | yes (§4.4 / §9.2) plus B5 specification [P] | yes (§3, §9.3, §9.4; INCOMPLETE rule) [P] | yes, and it **contradicts D-M6-07** ("only as labelled secondary analyses") [P] |
| Feasibility demonstrated? | **no**: no counts; B5 absent; invariance unknown [U] | **no**: "not currently demonstrated to be feasible or sufficiently representative" (D-M6-20 §6.3); B5 absent; invariance check pending [U] | **no**: B5 absent; scenario budget unknown; no counts [U] | not applicable (methodologically excluded) |
| Main methodological risk | outcome-dependent selection | non-representativeness; dependence on unresolved D-M6-19 / D-M6-20 | estimand differs from the prespecified treatment-performance question; artefacts from suppressed / unknown inputs | assumption-driven primary result |

**On D-M6-19 and D-M6-20:** neither branch is a harmless missing-data case.
- `dialysis` (at eGFR < 30) and `stage2` change the BP-admissible action set [C]. They can therefore change plans and attainment between scenarios.
- They cannot be absorbed into B-struct by the hepatic / ALT invariance argument. Under B they would tend to make patients scenario-dependent, i.e. excluded by an output-based rule. Under C they enter through the all-scenario criterion.
- B-struct is **not** recommended on the strength of the hepatic / ALT invariance result.

## 6. Recommended decision
**Option A: retain the current protocol position.** Explicitly record that the prespecified confirmatory comparison is **not executable** under the frozen M6.1 definitions and the currently established evidence (C ⊆ S0 = ∅). No amendment is made.

Justification (methodological validity before executability):
1. **No post hoc change to the primary analysis** [P]. A is the frozen protocol's own consequence; the confirmatory question is reported as unanswerable rather than replaced.
2. **No alternative is demonstrated feasible** [U]. Every amended confirmatory set lacks a size estimate, a B5 implementation and (for B, B-struct) an invariance check.
3. **Each alternative changes the scientific question** [P]:
   - B selects on model outputs;
   - B-struct restricts to an unrepresentative subgroup tied to unresolved decisions;
   - C answers a different, intention-to-plan question;
   - S2-primary contradicts D-M6-07.
   Choosing among them now would trade validity for executability.
4. **The prespecified descriptive programme remains intact** [P]. E1 (overall cohort, primary descriptive estimand) and the other descriptive estimands are unaffected.

**What would justify revisiting** (not proposed now):
- The freezing rule permits an amendment because a required variable (acute hepatic failure) does not exist in NHANES [P, D].
- If the reviewer later wants a confirmatory comparison, the amendment must be decided and logged **before any outcome is computed**, with:
  - the chosen set and its estimand stated explicitly;
  - B5 implemented to the specification in the final B-struct verification §3;
  - D-M6-19 resolved (by evidence, or as a labelled secondary assumption);
  - the scenario budget fixed;
  - an empirical invariance check where relevant.
- On selection grounds, C has the least selection bias, but it is a different estimand. That choice belongs to the reviewer.

**Documentation requirement (if accepted):** log in the deviation log, before any outcome is computed: "Primary confirmatory comparison (B0 vs B5 on C, §9.3–9.4) not executable: C ⊆ S0 and S0 = ∅ because acute hepatic failure is a mandatory M1 input with no NHANES source. No substitute confirmatory analysis. All other estimands as prespecified." The frozen M6.1 plan is not edited.

## 7. Scientific consequences and limitations
- **No confirmatory result.** The evaluation would be descriptive (E1 and secondary descriptives), with no hypothesis-testing claim about B0 vs B5 [P].
- **E1 interpretation:**
  - It is an all-scenario success over N_elig. Patients whose outcome changes under pregnancy, dialysis or stage2 scenarios count as non-success unless the target is met in all scenarios [P, C].
  - Part of E1's shortfall can therefore reflect suppressed or unknown inputs rather than patient characteristics. This must be stated, alongside E1-any (sensitivity) and the scenario-category counts.
- E1 inherits the labelled dose assumption (D-M6-08) for treated patients and the provisional Stage-2 rule (D-M1-ESCAL-PROVISIONAL) [P, C].
- All results remain model-based; no clinical-effectiveness or causal-benefit claim [P].
- No cohort size, power or effect size is claimed [P].

## 8. Unresolved dependencies
- **[U] B5 not implemented** (needed for any B0–B5 quantity, including descriptive paired differences and the §9.2 sensitivity set).
- **[U] M6 harness and input mapping** (`sec_care/eval/`) not written; needed for every estimand.
- **[U] D-M6-19** dialysis skip pattern (unresolved).
- **[U] D-M1-ESCAL-PROVISIONAL** risk threshold (unresolved).
- **D-M6-20** supported for the native primary evaluation, with clarifications (unchanged).
- **D-M6-08** proposed, ready for acceptance (unchanged).
- **[U] D-M6-16** scenario budget (from the pilot).
- **[U]** Empirical confirmation of hepatic / ALT invariance (pilot).
- **[U]** Open mappings: fenofibric acid, ARNI, glycemic baseline, diabetes "borderline"; creatinine IDMS traceability; NCHS data-use terms.
- **[U] D-M6-12 / D-M6-14** (CARE-LG patient-level use; unaffected).

## 9. Files and sections inspected
- `research/phases/phase10_m6_plan.md`: line 2 (freeze); RQ table lines 79–87; §4.3 (lines 115–128, freezing rule); §4.4 (lines 130–178, S0 / S1 / S2, scenario semantics, known risk); §5.2 (B0, B5); §6 statuses; §9.1–9.5 (estimands, C, tests, multiplicity, power); §12 decisions D-M6-07, D-M6-08, D-M6-15, D-M6-16.
- `research/phases/phase10_m6_2_protocol_compatibility_audit.md`: Verdict; §1.1–1.4; §2 reconciliation; §3 options A / B / C and the B-struct variant.
- `research/phases/phase10_m6_2_structural_invariance_audit.md`: verdict, §1–3 (including the 2026-12-06 pairing correction).
- `research/phases/phase10_m6_2_final_bstruct_verification.md`: §3 (B5 absent), §4–5.
- `research/phases/phase10_m6_2_d_m6_19_resolution.md`: §3–4, §6.
- `research/phases/phase10_m6_2_d_m6_20_resolution.md`: §2, §2.1, §5, §6.3.
- `research/phases/phase10_m6_2_d_m6_08_resolution.md`: summary, §4, §10.
- `research/phases/phase10_m6_2_feasibility_report.md`: §3, §5 (blocking finding and options a–c), §8 blockers X1–X9.
- `research/HANDOFF.md` and `research-state.md`: M6.2 entries 2026-12-06 to 2026-12-08.
