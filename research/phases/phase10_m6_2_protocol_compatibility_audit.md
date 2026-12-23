# Phase 10 — M6.2 Primary Evaluation Feasibility Audit (protocol compatibility)
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Status:** **Audit only. For independent review.**
- Read-only inspection of M1–M5 code, tests and the frozen M6.1 plan (rev 3.1), plus official documentation research.
- No NHANES data download, no benchmark, no simulation.
- No change to M1–M5, CARE-LG, the M5 plan or the M6.1 protocol.

## Verdict
**2. The primary comparison is feasible only after an amendment.**

Evidence:
1. **S0 is empty with certainty, not "may be empty".** Acute hepatic failure is a mandatory M1 input whose UNKNOWN status is always outcome-relevant (§1.1), and NHANES has no equivalent variable (feasibility report §3). Every eligible patient therefore needs the `hepatic_failure` branch and belongs to S1.
2. **The frozen confirmatory comparison is defined on C ⊆ S0** (plan §9.2, §9.3, §9.4). C is therefore empty, and the primary test (B0 vs B5 on C) cannot be performed as specified.
3. **The frozen primary E1 is unaffected.** It is an overall-cohort estimand over N_elig with all-scenario semantics (plan §3, §4.4). E1 and the confirmatory comparison use **different populations**.
4. **The available data support a scenario-based comparison.** The hepatic-failure and ALT branches act only in the statin domain (§1.3), so they cannot by themselves make the BP endpoint scenario-dependent. A comparison on S1 patients is therefore possible once the protocol is amended (§3).

So the frozen protocol is internally consistent as written, but under the available data its confirmatory set is empty. The verdict is not "infeasible with the available data": the data support amended comparison sets. The amendment choice is left to the reviewer.

---

## 1. Trace of the M1 requirements

### 1.1 Acute hepatic failure: mandatory, always outcome-relevant
| Element | Location | Content |
|---|---|---|
| Python readiness: always-required list | `sec_care/knowledge/guidelines.py`, `PatientProfile._analyse`, lines 341–342 | `for name in ("potassium", "pregnant", "diabetes_dx", "fibrate", "alt", "acute_hepatic_failure", "dialysis"): require(name, …)`. `require` (line 326) raises only for `None` (not provided); `UNKNOWN` is accepted |
| Python status / branch need | same function, line 347; `status()` defined at line 330 with default `relevant=True` | `status("hepatic_failure", self.acute_hepatic_failure, "hepatic_failure")`. **No relevance condition**, so UNKNOWN always creates a need for the branch key `hepatic_failure` |
| ASP declaration | `sec_care/rules/rules_temporal.lp` lines 120–122 | `always_required(hepatic_failure)`; `:- patient(P), always_required(V), not declared(P,V).` |
| ASP resolution | line 134; line 145 | `resolved(P,hepatic_failure) :- assume(P,hepatic_failure,_).`; `:- unknown(P,V), not resolved(P,V).` |
| Effect | lines 206, 242–246 | `acute_hepatic_failure(P) :- assume(P,hepatic_failure,"yes").`; `C-STAT-LIVER-K72: statin_prohibited(P) :- acute_hepatic_failure(P).`; `:- statin_at(P,K,T), stage(K), T > 0, statin_prohibited(P).` |
| Tests | `tests_seccare/test_missing_data.py` lines 16 (ALWAYS list), 65 (UNKNOWN → `branch:hepatic_failure`), 131–132 (branch semantics) | — |

**Classification:** mandatory, unconditional. Representable in S1 by the branch {yes, no} (`BRANCH_VALUES["hepatic_failure"]`, `guidelines.py` line 164).

### 1.2 ALT upper limit of normal: conditional on ALT being known
| Element | Location | Content |
|---|---|---|
| ALT itself | `rules_temporal.lp` line 120; `guidelines.py` line 342 | `always_required(alt)`: ALT must be a value or UNKNOWN |
| ULN requirement | `guidelines.py` lines 389–404 | if ALT is known: `require("alt_uln", …)` (line 393) and `status("alt_uln", …, "alt3x")`. ULN UNKNOWN → branch `alt3x`. If ALT is UNKNOWN → branch `alt3x` as well (line 402). If the alt3x branch can be "yes" → `scenario:alt` required (lines 403–404) |
| ASP | lines 132–133, 207–208, 293–296 | `resolved(P,alt/alt_uln) :- assume(P,alt3x,_)`; `alt3x(P) :- alt(P,A), alt_uln(P,U), A > 3*U` or the branch; `statin_prohibited(P) :- alt3x(P), scenario(P,alt,hard)`; `review(P,0,"R-STAT-ALT3X") :- alt3x(P), scenario(P,alt,warn)`; scenario mandatory when alt3x |
| Tests | `test_missing_data.py` lines 30, 63–64, 137–140, 247 | ULN required when ALT is known; UNKNOWN → `branch:alt3x`; `scenario:alt` required when alt3x = yes |

**Classification:**
- Conditional: required whenever ALT is known. NHANES supplies ALT for most participants (LBXSATSI), so ULN is effectively required for them. With ALT unknown, the same branch applies.
- **Not avoidable:** either way the `alt3x` branch is needed (S1).
- Combinations: alt3x = no (1), or alt3x = yes × scenario {hard, warn} (2), giving 3 states.

### 1.3 Scope of influence: statin domain only (scenario-invariance analysis)
- **Rule trace:** every rule that consumes `acute_hepatic_failure`, `alt3x` or `statin_prohibited` concerns statins: `rules_temporal.lp` lines 243, 245–246, 294–296, 301–302, 306, 324. No BP-domain rule (stepped-care transitions, contraindications for classes A–D, escalation requirements, value bounds) and no M3 extension rule references them (grep of `rules_temporal.lp` and `rules_m3_extensions.lp`).
- **Planner:** the lipid domain is chosen separately (`planner.py` `_domain_policies`, line 393; maintain policy lines 409–410). Under `statin_prohibited` the all-zero statin path is admissible (R-STAT-MONO exemption, line 324), so a verified BP plan is not blocked by these branches.
- **Consequence:** for the BP endpoint (plan status, predicted SBP-target attainment, M4 BP violations, M5 BP robustness) the hepatic-failure and alt3x branches cannot by themselves create scenario dependence.
  - They do change the statin path and statin review atoms.
  - They could change a TC-% goal if `lipid_mode = "target"`, which is not the primary endpoint.
- **This is a structural argument from the rules, to be confirmed empirically** (identical BP outputs across these branches) in the pilot.
- Comparators must apply the same statin policy per scenario (plan §5.1 fair-comparison requirement).

### 1.4 Other branches that **can** affect the BP endpoint
| Branch | When | BP-domain effect |
|---|---|---|
| `pregnant` | all women aged 45–79 (RIDEXPRG not released; plan §4.4), and women 40–44 with code 3 / missing | `forbidden_class(ace_inhibitor/arb)` (C-ACE-PREG). Can change plans and attainment, giving **scenario-dependent** outcomes |
| `k_band` | potassium missing | C-RAS-HYPERK |
| `egfr_band` | creatinine missing | thiazide agent rules (C-HCTZ-CKD / CLICK) |
| `dialysis` | per D-M6-19 | eGFR evaluation gate (R-DIALYSIS-GATE), metformin |
| `stage2` | treatment-naive, SBP < 140 and DBP < 90 with risk10 UNKNOWN (§4.2) | R-ESCAL-STAGE2 (no deferral at k1) |

**Scenario-invariant cases are possible:** any S1 patient whose only outcome-relevant UNKNOWNs are hepatic failure and ALT ULN is BP-endpoint-invariant by §1.3. Other patients may still be invariant, but this can only be decided by evaluation.

## 2. Reconciliation of the frozen M6.1 definitions (rev 3.1)
| Term | Frozen definition (location) |
|---|---|
| S0 | "patients with no outcome-relevant UNKNOWN (no branch needed)" (§4.4) |
| S1 | "patients needing ≥ 1 branch, evaluated **exhaustively** over all admissible combinations" (§4.4) |
| E1 (primary) | patients with status PLANNED_VERIFIED_TARGET_MET (S0 single evaluation; S1 under **all** admissible scenarios) / N_elig (§3) |
| E1-any | as E1, but S1 counts if met under ≥ 1 scenario; sensitivity only (§3, §4.4) |
| C | "patients in S0 for whom every method in the comparison (primary: B0 and B5) returns an M4-evaluable trajectory" (§9.2) |
| C sensitivity | "C extended with scenario-invariant S1 patients … under all admissible scenarios" (§9.2) |
| E2 | paired differences on C (§3 RQ3-conditional) |
| Confirmatory primary | B0 vs B5 predicted attainment at k3 on C, McNemar + Tango interval; single confirmatory test (§9.3, §9.4) |

**Answer to the key question:** yes. With S0 = ∅, C = ∅, so E2 and the confirmatory primary comparison are impossible, although E1 (an all-scenario, overall-cohort estimand on N_elig) remains fully defined and estimable. The two use different populations by design: E1 is over N_elig; the confirmatory comparison is over C ⊆ S0. The frozen §9.2 C-sensitivity set (scenario-invariant S1) would be estimable, but it is not confirmatory.

## 3. Protocol options (not implemented, not selected)
| | **A: keep C ⊆ S0; report infeasible** | **B: C on scenario-invariant S1 patients, all-scenario success** | **C: primary comparison over all eligible patients, all-scenario criterion** |
|---|---|---|---|
| Population / denominator | C = ∅ under NHANES; no denominator | C_B = S0 ∪ {S1 patients for whom both B0 and B5 return M4-evaluable trajectories in every admissible scenario and whose BP-endpoint outcome is scenario-invariant for both methods}; exclusions per reason, summing to N_elig | all of N_elig (S0 ∪ S1) |
| Estimand | none | paired difference in all-scenario predicted attainment at k3 among patients with scenario-stable outcomes | paired difference in **overall verified all-scenario success** (E1 under B0 minus E1 under B5) |
| Interpretation | confirmatory question unanswered; E1 and descriptives remain | treatment-performance comparison where the outcome does not depend on missing inputs | combines plan feasibility, verification and attainment ("intention-to-plan"); not a pure treatment-performance contrast |
| Selection-bias risks | none (no analysis) | **substantial:** invariance is determined by model outputs of both methods (selection on post-evaluation behaviour). It systematically excludes patients whose plans depend on BP-relevant unknowns, notably **women aged 45–79** (pregnancy suppressed in NHANES) when ACEi/ARB matter, and patients with missing potassium / creatinine, so C_B would be sex- and age-skewed | **low selection bias** (no conditioning), but **measurement artefact:** for women aged 45–79 the pregnancy-yes scenario forbids ACEi/ARB, so all-scenario success is harder for them for a reason caused by data suppression, not patient characteristics. This artefact already affects frozen E1 |
| Missing plans / INCOMPLETE | — | patients with a missing plan or INCOMPLETE under either method are excluded from C_B (counted) | counted as non-success for the affected method; patients INCOMPLETE under either method need a prespecified rule: non-success (as E1) plus a sensitivity analysis excluding them |
| Compatibility with the frozen statistics | full (the test is simply not run) | McNemar / Tango apply unchanged (paired binary on a common set); the frozen §9.2 sensitivity set becomes primary | McNemar / Tango apply to paired binary all-scenario success on N_elig. Frozen §9.3 lists paired E1 differences as **descriptive**, so promoting them to confirmatory is a change |
| Amendment needed | none to definitions; a logged statement that the confirmatory comparison is infeasible | yes: redefine C (§9.2) and the primary set (§9.3 / §9.4) | yes: redefine the confirmatory estimand (§3, §9.3, §9.4) |

**Variant of B ("endpoint-relevant S0", B-struct):**
- **Definition:** C_B-struct = patients whose only outcome-relevant UNKNOWNs are inputs **proven by rule trace** not to affect any BP-endpoint quantity (currently hepatic failure and ALT ULN, §1.3), and for whom both methods return evaluable trajectories in all such scenarios.
- **Advantages:**
  - It does **not** condition on observed method outputs (eligibility is decided from inputs and rule structure before evaluation).
  - It preserves the original intent of C (complete information for the endpoint).
  - Statin-domain scenarios are still evaluated and reported.
- **Requirements:** an amendment to §4.4 / §9.2, plus an empirical check that BP outputs are identical across those scenarios.
- **Remaining bias:** women aged 45–79 (pregnancy UNKNOWN) and patients with missing potassium / creatinine / dialysis status / risk10 are still excluded, so C_B-struct would over-represent men and women aged 40–44. This must be reported (characteristics of included vs excluded).

**Least-disruptive, defensible candidates for the reviewer** (no selection made):
1. **B-struct as the confirmatory set**, with the frozen all-scenario semantics. It is the smallest change, avoids outcome-based selection, and keeps §9.3 tests unchanged.
2. **Option C as a prespecified secondary** (or co-primary with Holm), because it has the least selection bias and directly extends frozen E1.
3. In all options, report E1 and the comparison **by sex and by pregnancy-branch dependence**, and keep D-M6-15 (a declared absence for women ≥ 45 in S2 only) as a labelled secondary sensitivity analysis.

## 4. Other M6.2 uncertainties
| Item | Finding | Status |
|---|---|---|
| **D-M6-08 class vs dose** | Drug class is **observed** (RXQ_RX generic name + RXQ_DRUG Multum category; KNOWN_VALUE). Dose / intensity is **UNKNOWN** (no variable; feasibility report §2 F4). M1 requires a concrete baseline BP state and statin tier (`guidelines.py` validate; `rules_temporal.lp` lines 147–151), and these are **not branchable inputs** (`BRANCH_VALUES` has no dose key). So the frozen §4.3 rule (standard dose; tier 1) is a structurally required **labelled assumption**, never an observed value. An alternative (harness-level enumeration of A vs A2, tier 1 vs 2) would be a protocol amendment | open (confirm the frozen labelled assumption) |
| **D-M6-20 risk10 / PCE** | `guidelines.py` lines 411–426: risk10 is required (value or UNKNOWN) **only for treatment-naive baselines**. It is `not_needed` when SBP ≥ 140 or DBP ≥ 90 is known; otherwise the `stage2` branch is needed. ASP: `stage2_value(P) :- risk10(P,R), R >= 10000` (line 215); effect only R-ESCAL-STAGE2 (line 310). **PCE is not required by the native pipeline**: in the eligible cohort only naive patients with SBP 130–139 and DBP < 90 need the `stage2` branch. PCE (D-M6-01) would resolve the branch but is optional | open (branch vs PCE) |
| **Dialysis skip pattern** | P_KIQ_U: KIQ025 is asked only when KIQ022 = 1 (KIQ022 "No" skips to KIQ026). Options: (i) UNKNOWN → `dialysis` branch for nearly all participants (a BP-domain effect via the eGFR gate for low-eGFR patients, plus metformin); (ii) derived KNOWN_ABSENCE, labelled as an inference from the skip logic | open (D-M6-19) |
| **eGFR equation** | **Verified** from the primary full text (Inker 2021 NEJM, PMC8822996). Formula: eGFR = 142 × min(Scr/κ,1)^α × max(Scr/κ,1)^−1.200 × 0.9938^age × 1.012 [if female]; κ = 0.7 (F) / 0.9 (M); α = −0.241 (F) / −0.302 (M) (Table 2: "2021 CKD-EPI creatinine … 142 (139 to 144) F: −0.241 …; M: −0.302 … −1.200 … 0.9938 … 1.012"; Methods: "κ is 0.7 for female participants and 0.9 for male participants") | verified |
| **Creatinine calibration** | P_BIOPRO: creatinine by an enzymatic method on the Roche Cobas 6000 (c501). The codebook does **not** state IDMS traceability (laboratory method file not yet read). Bridging (Deming) equations are recommended only when combining 2017–2018 with earlier cycles (relevant to D2, not D1) | **unresolved** (read the laboratory method file) |
| **ARB mapping** | **Verified:** Multum "40 CARDIOVASCULAR AGENTS 56 ANGIOTENSIN II INHIBITORS" (RXQ_DRUG Appendix 3). Category 482 "angiotensin receptor blockers and neprilysin inhibitors" (sacubitril/valsartan) is separate; Sec-CARE has no ARNI class, so its mapping is undecided | ARB verified; ARNI open |
| **Fenofibric acid** | Present as a distinct generic (`d07371 FENOFIBRIC ACID`, RXQ_DRUG Appendix 2), alongside `FENOFIBRATE`. Mapping to M1 `fenofibrate` is a clinical mapping decision | open |
| **File inventory and sizes** | **Strictly required for Sec-CARE inputs and eligibility (11 files):** P_DEMO 3.4 MB, P_BPXO 1015.5 KB, P_TCHOL 287.1 KB, P_HDL 287.1 KB, P_GHB 163.7 KB, P_BIOPRO 3.3 MB, P_RXQ_RX 15.4 MB, RXQ_DRUG 3.2 MB, P_KIQ_U 1.1 MB, P_BPQ 878.4 KB, P_DIQ 3.2 MB, ≈ **32.2 MB**. **Optional:** P_SMQ 1.4 MB (PCE / descriptive), P_MCQ 7.2 MB (comorbidity descriptives; no hepatic-failure item), P_BMX 2.4 MB (BMI descriptive). The feasibility report's "≈ 40.8 MB" = 11 required + P_SMQ + P_MCQ (**13 files**); "≈ 43.2 MB" adds P_BMX (**14 files**). Its "13 files totalling about 41–43 MB" summary conflated the two. The listing's KB/MB units are as published (base not stated) | reconciled |
| D-M6-12 / D-M6-14 (CARE-LG) | unchanged; not resolved by assumption | open (block only patient-level CARE-LG use) |

## 5. Exact blockers before any data download
| ID | Blocker |
|---|---|
| P1 | **Confirmatory set C empty under the frozen protocol.** An amendment decision is required (A / B / B-struct / C), logged before any outcome is computed |
| P2 | NCHS Data User Agreement: manual review / acceptance by the user (page not retrievable automatically) |
| P3 | D-M6-19 dialysis skip-pattern handling |
| P4 | D-M6-08 confirmation of the labelled dose / intensity assumption (or an amendment to enumerate) |
| P5 | D-M6-20 `stage2` branch vs PCE (with D-M6-01) |
| P6 | Creatinine IDMS traceability: read the P_BIOPRO laboratory method file |
| P7 | ARNI (category 482) and fenofibric-acid mapping decisions; diabetes "borderline"; glycemic baseline representation |
| P8 | Multum licence notices for derived mapping tables; XPT reader dependency (D-M6-10) |

**Bias issue to address in whichever amendment is chosen:** NHANES pregnancy suppression for women aged 45–79 forces a BP-relevant branch for them. This affects frozen E1 (all-scenario) and any invariance-based set, so sex- and age-stratified reporting and the D-M6-15 sensitivity analysis are essential.

## 6. Evidence and limitations carried forward
- M5 ER-1…ER-7 and limitations (ROBUSTNESS_NOT_ESTABLISHED; interval-bound extension deferred; transfer labels).
- PROGRESS age overlap does not establish transferability.
- M1 EG-01…EG-16; M2-EG-1…9.
- PCE coefficients unverified.
- §1.3 invariance is a structural rule-based argument, still to be confirmed empirically.

**Not done:** no amendment to M6.1, no data download, no benchmark, no `sec_care/eval/`, no simulation.
