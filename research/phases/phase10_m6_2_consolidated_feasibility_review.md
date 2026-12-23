# Phase 10 — M6.2 Consolidated Remaining Feasibility Review
**Project:** Sec-CARE · **Date:** 2026-12-08 · **Status:** **M6.2 closed, documentation-complete (user, 2026-12-08).** Closure recommendation accepted; D-M6-08 and D-M6-18 accepted; D-M6-19 and D-M1-ESCAL-PROVISIONAL remain unresolved; D-M6-20 remains supported with clarifications. M6.3 not started and not authorized. *(Previous status: For independent review.)*
- Documentation-only.
- No data download, simulation, benchmark or B5; no M6.3.
- No change to M1–M5, CARE-LG or the frozen M6.1 plan; no amendment made.
- No new clinical threshold or assumption.

**Evidence tags:** [C] code · [P] frozen protocol · [D] official / primary documentation · [DR] primary-guideline content as reported by the reviewer (2026-12-08 correction pass); **not retrieved verbatim in this session** (full text HTTP 403; not in PMC; abstract has no recommendations) · [D2] secondary professional-society summary (not the guideline full text) · [A] assumption · [U] unresolved.

*Correction pass 2026-12-08:* §2.2 and the related wording below were corrected to separate the guideline's stage-1 initiation criteria from its stage-2 combination recommendation, and to state precisely which M1 thresholds enter the native evaluation. No decision status changed.

## Summary
- **Methodological specification:** the frozen M6.1 protocol is complete and internally consistent [P].
- **Confirmatory comparison:** **not executable** (C ⊆ S0 = ∅) [C, D, P]. Option A remains the protocol position (D-M6-18).
- **Descriptive evaluation** (E1 and the other prespecified descriptive estimands): **executable in principle without an amendment**, once the M6 harness, the input mapping and the pilot-derived scenario budget exist. Comparator quantities additionally need B5 and the other baselines [C, P, U].
- **D-M6-19:** remains **unresolved**. No new evidence was found. It does not block descriptive evaluation, because the frozen §4.4 default (UNKNOWN → exhaustive branch) applies [P].
- **D-M1-ESCAL-PROVISIONAL:** remains **unresolved**. Compared with the 2025 AHA/ACC guideline [DR, D2], M1's escalation rules are **not equivalent** (§2.2):
  - **Stage 1:** the guideline starts medication at BP ≥ 130/80 with clinical CVD, previous stroke, diabetes, CKD, or PREVENT 10-year CVD risk ≥ 7.5 %. M1's trigger has none of these qualifiers and uses risk10 ≥ 10 % (PCE oracle).
  - **Stage 2:** the guideline (SBP ≥ 140 or DBP ≥ 90) recommends two first-line agents of different classes. M1 requires only *some* treatment at k1 at 140/90, and requires combination only at SBP ≥ 160 or > target + 20.
  - **In the native evaluation:** only the **risk disjunct** (risk10 ≥ 10 %) never enters, because risk10 is UNKNOWN (D-M6-20). M1's 140/90 trigger thresholds and the R-ESCAL-COMBO thresholds **do** enter for treatment-naive patients [C]. No guideline-concordance claim is made.
- **Recommended closure:** close M6.2 (pre-download feasibility) as **complete with documented unresolved dependencies**.
  - No formal amendment is needed to proceed with the descriptive programme under Option A.
  - Deviation-log entries are required before any outcome is computed.
  - Proceeding to M6.3 still needs explicit authorization and the prerequisites in §8.

## 1. Final status of every M6.2 decision
| Decision | Status | Changed in this review? |
|---|---|---|
| **D-M6-08** dose / intensity | PROPOSED (clarified); ready for acceptance. Frozen §4.3 no-dose branch: standard dose / statin tier 1 as labelled assumptions; observed dose UNKNOWN kept in the mapping record; treated / untreated breakdown descriptive under §9.4 | no |
| **D-M6-18** confirmatory set | PROPOSED, pending review: retain Option A; confirmatory comparison not executable; no substitute | no |
| **D-M6-19** dialysis skip pattern | **UNRESOLVED.** Assumption-free mappings: KIQ025 = 2 → known absence (labelled at interview); 7/9 or no record → UNKNOWN. KIQ022 = 2 (skipped) and KIQ025 = 1 → UNKNOWN pending evidence | no (status confirmed) |
| **D-M6-20** risk input vs PCE | SUPPORTED for the native primary evaluation, with clarifications: risk10 = explicit UNKNOWN; `not_needed` for treated baselines and known SBP ≥ 140 / DBP ≥ 90; `stage2` branch for naive SBP 130–139 and DBP < 90 | no |
| **D-M1-ESCAL-PROVISIONAL** Stage-2 / combination rules | **UNRESOLVED**, with new secondary evidence of misalignment (§2.2) | evidence added; status unchanged |
| B-struct | not currently demonstrated feasible or sufficiently representative | no |
| Other open items | D-M6-16 budget (pilot); medication mappings (fenofibric acid, ARNI, glycemic baseline, diabetes "borderline"); creatinine IDMS traceability; NCHS data-use terms (manual); D-M6-12 / D-M6-14 (CARE-LG); B5 and harness not implemented | no |

## 2. Evidence supporting each status
### 2.1 D-M6-19 (re-examined)
- **Existing evidence** (`phase10_m6_2_d_m6_19_resolution.md`) [D]:
  - P_KIQ_U routes KIQ022 = No / Refused / Don't know past KIQ025;
  - KIQ025 is asked only if KIQ022 = Yes (whole 20+ sample: KIQ025 missing 8,849 / 9,232);
  - instruments KIQ_J / KIQ_K contain no statement that skipped participants are not on dialysis;
  - KIQ025 refers to "the past 12 months", not current status.
- **This review:**
  - a targeted search of NCHS sources returned only the questionnaires and codebooks already in the record;
  - it also showed that KIQ022 routing **differs between cycles** (e.g. the 2021–2023 and 2001–2002 codebooks route "No" to different items);
  - no NCHS analytic note and no validation of the skip as identifying non-dialysis was found [D].
- **Alternatives** (unchanged; none adopted):
  - (i) evidence establishing the skip → absence;
  - (ii) a labelled S2-type assumption `DIALYSIS_ABSENCE_INFERRED_FROM_SKIP`, secondary only (D-M6-07);
  - (iii) a structural eGFR ≥ 30 route for B-struct, which needs an audit and an amendment and is moot while Option A stands.
- **Status:** UNRESOLVED [U]. **Not blocking** for descriptive evaluation: §4.4 classifies "not ascertained" as UNKNOWN, evaluated exhaustively in S1 [P]. The cost is scenario multiplicity, plus all-scenario effects for eGFR < 30 (the dialysis-yes scenario disables C-HCTZ-CKD / CLICK evaluation) [C].

### 2.2 D-M1-ESCAL-PROVISIONAL (re-examined; corrected 2026-12-08)
**Primary source:** Jones DW et al., "2025 AHA/ACC/AANP/AAPA/ABC/ACCP/ACPM/AGS/AMA/ASPC/NMA/PCNA/SGIM Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults" [D, Crossref-verified]:
- *Circulation* 2025;152(11), published 16 Sep 2025, DOI 10.1161/CIR.0000000000001356, PMID 40811497 (the record cited in the M1 register);
- co-published in *JACC* 2025;86(18):1567–1678, DOI 10.1016/j.jacc.2025.05.007, PMID 40815242;
- and in *Hypertension* 2025;82, DOI 10.1161/HYP.0000000000000249, PMID 40811516.
- Full text: HTTP 403 on all three publisher pages; not in PMC (Europe PMC: inPMC = N). The open abstract contains no recommendation text.
- PREVENT: Khan SS et al., *Circulation* 2024;149:430–449, DOI 10.1161/CIRCULATIONAHA.123.067626 [D].

**Guideline recommendations relevant to M1** ("initiation of pharmacological BP treatment" and "initial monotherapy vs combination therapy"):

| # | Guideline content | Tag |
|---|---|---|
| G1 | **Stage-1 medication initiation:** BP ≥ 130/80 mmHg **with** clinical CVD, previous stroke, diabetes, CKD, **or** PREVENT 10-year CVD risk ≥ 7.5 % → initiate pharmacological treatment | [DR]; consistent with [D2] (AMA: lifestyle-alone applies to patients with "no history of cardiovascular disease or chronic kidney disease or diabetes" and PREVENT "< 7.5%"; ACC: "10-year risk of total cardiovascular disease", PREVENT instead of PCE) |
| G2 | Stage 1 without these conditions and PREVENT < 7.5 %: lifestyle first; pharmacotherapy if BP stays elevated after 3–6 months | [D2] (ACC; AMA) |
| G3 | **Stage 2** (SBP ≥ 140 or DBP ≥ 90): initiate **two first-line agents of different classes** (single-pill combination favoured) | [DR]; consistent with [D2] (AMA: "two first-line agents of different classes in a single pill") |
| — | Verbatim wording, recommendation numbers, class of recommendation, level of evidence, and the content of the published corrections (Circulation PMIDs 41212942, 41973840, 42189957; Hypertension 41259465, 41984986, 42160500) | **[U]**: not read |

**M1 rules as encoded** [C] (`sec_care/rules/rules_temporal.lp`; record status `source_exists_claim_unverified` in `guidelines_validated.csv`):
- **R-ESCAL-STAGE2** (lines 213–219, 309–310). `stage2_value` ⇐ sbp0 ≥ 140 ∨ dbp0 ≥ 90 ∨ risk10 ≥ 10 % ("PCE oracle, provisional"); trigger also by branch `stage2 = yes`. Consequence: `:- bp_action(P,1,"0"), stage2_trigger(P).`, i.e. **some** BP treatment at k1 (no deferral). It does **not** require two agents.
- **R-ESCAL-COMBO** (lines 220–224, 312–318). For treatment-naive baselines: `combo_indicated` ⇐ sbp0 ≥ 160 ∨ sbp0 > target_sbp + 20 (or branch `combo = yes`). Consequence: a dual state at k1 if an admissible dual exists, else admissible standard monotherapy. **No DBP criterion** (warning `COMBO-DBP-CRITERION-NOT-EVALUATED`). With the primary target of 130 mmHg the trigger is effectively SBP > 150; with the 140 mmHg sensitivity target it is SBP ≥ 160.

**Comparison: not equivalent** (no concordance claim):

| Aspect | Guideline [DR / D2] | M1 [C] | Difference |
|---|---|---|---|
| Stage-1 initiation qualifiers | clinical CVD, previous stroke, diabetes, CKD | none | M1's trigger ignores these conditions, even where they are known inputs (e.g. `diabetes_dx`, eGFR) |
| Stage-1 risk criterion | PREVENT 10-year **total CVD** risk ≥ 7.5 % | risk10 ≥ 10 % ("PCE oracle"), placed inside the **stage-2** trigger | different calculator, outcome, threshold and rule placement |
| Stage-1 BP floor for the risk path | BP ≥ 130/80 | none in the rule (in M6, untreated eligibility requires SBP ≥ 130) | rule structure differs |
| Stage-2 action | **two** first-line agents of different classes | R-ESCAL-STAGE2: any treatment at k1 (monotherapy suffices) | M1 is weaker for SBP / DBP ≥ 140 / 90 |
| Combination criterion | stage 2 (SBP ≥ 140 **or** DBP ≥ 90) | SBP ≥ 160 or > target + 20; no DBP criterion | **not equivalent.** Naive patients with SBP 140–150 (target 130), or 140–159 (target 140), or DBP ≥ 90 below the SBP trigger, are not required to start a combination in M1 |
| Lower-risk stage 1 | lifestyle first, then medication after 3–6 months | with `stage2 = no`, deferral at k1 (week 12) is admissible | superficially similar; not established as equivalent |

**What enters the native M6 evaluation** (clarification of the earlier statement) [C]:
- **Never enters:** the **risk disjunct** of R-ESCAL-STAGE2 (risk10 ≥ 10 %), because risk10 is UNKNOWN for every participant (D-M6-20). For naive patients with SBP 130–139 and DBP < 90 the `stage2` branch is enumerated instead, and E1's all-scenario rule spans both values. The PREVENT criterion and the guideline's stage-1 qualifiers are not encoded, so they are not evaluated at all.
- **Does enter:**
  - the **BP disjuncts** of R-ESCAL-STAGE2 (sbp0 ≥ 140, dbp0 ≥ 90): known BP makes the trigger known, forbidding deferral at k1 for naive patients at or above 140/90;
  - **R-ESCAL-COMBO's** SBP ≥ 160 / > target + 20 thresholds, for every treatment-naive patient with known SBP. These are not absorbed by any branch.
- **Consequence:** the guideline-versus-M1 difference in **stage-2 initial therapy** (two agents at ≥ 140/90 vs M1's combination trigger) directly shapes k1 plans of treatment-naive patients in the evaluation. The difference in the **stage-1 risk criterion** does not, because it is replaced by branching. This is a limitation for treatment-naive results; it is not a reason to change M1 within M6.2.

**Status:** **UNRESOLVED**, pending explicit authorization to reopen M1. M1 rules, code and the M1 decision register are unchanged. Reading the full text and corrections is still required before any rule decision.

### 2.3 D-M6-08, D-M6-18, D-M6-20
See their reports. The statuses above are unchanged and no new evidence contradicts them. D-M6-20's decision concerns the **representation** of the missing risk input and is independent of which calculator the guideline uses [C].

## 3. Cross-decision reconciliation
| Pair | Check | Result |
|---|---|---|
| D-M6-18 ↔ D-M6-19 / D-M6-20 / D-M6-08 | does S0 = ∅ depend on them? | **No.** S0 is empty because of acute hepatic failure alone [C, D]. Resolving D-M6-19 or D-M6-20 in any direction cannot make S0 non-empty. **Consistent** |
| D-M6-19 ↔ D-M6-20 | both add S1 branches; does either change BP admissibility? | **Both can.** Dialysis-yes at eGFR < 30 disables HCTZ / CLICK evaluation; stage2-yes forbids deferral at k1 [C]. Neither is covered by the hepatic / ALT invariance argument. **Consistent** with B-struct "not demonstrated feasible" and with D-M6-18 |
| D-M6-20 ↔ D-M6-08 | populations | `stage2` arises only for treatment-naive patients [C], who need **no assumed antihypertensive dose** (D-M6-08 §10.5). The statin tier-1 assumption may still affect their cholesterol outputs. **Consistent** |
| D-M6-08 ↔ D-M6-18 | treated / untreated breakdown vs confirmatory position | the breakdown is descriptive under §9.4 and needs no confirmatory set. **Consistent** |
| D-M6-20 ↔ D-M1-ESCAL-PROVISIONAL | does the guideline comparison invalidate D-M6-20? | **No.** D-M6-20 concerns only the missing risk input: risk10 stays UNKNOWN and the branch replaces the **risk disjunct**. The BP disjuncts and R-ESCAL-COMBO are outside D-M6-20's scope and remain M1 limitations (§2.2). The comparison strengthens D-M6-20's statement that no clinical validity is claimed for R-ESCAL-STAGE2. **Consistent** |
| Documentation | stale wording found (not reopened) | (a) the PDF summary report says D-M6-20 "resolution proposed" (now supported with clarifications); (b) the mapping CSV still lists the ARB category as "not captured" (verified as 56) and the dialysis row as a pending choice. Update at mapping time; **no decision content affected** |

**Conclusion:** the four decisions are mutually consistent. No decision needs reopening [C, P].

## 4. Frozen M6.1 compatibility
- **Compatible without amendment:**
  - E1 / E1-any and the other prespecified estimands;
  - UNKNOWN → S1 branches (hepatic failure, ALT, pregnancy, dialysis, stage2, others);
  - the §4.3 dose rule;
  - descriptive treated / untreated reporting (§9.4) [P].
- **Incompatible as specified:** the confirmatory comparison on C (C = ∅). Under Option A this is recorded, not replaced [P].
- **Amendment permitted but not recommended:** the §4.3 freezing rule allows changes because a required variable (acute hepatic failure) does not exist. An amendment would need to be decided before any outcome is computed (D-M6-18 §6) [P].

## 5. Is the protocol operationally executable?
| Component | Status |
|---|---|
| Data access | public files identified (≈ 40.8 MB); **NCHS data-use terms must be read and accepted manually** (403 on automated retrieval) [D, U] |
| Input mapping | specified (mapping CSV; D-M6-08, D-M6-19 default, D-M6-20); **not implemented**; small open mappings remain [U] |
| M6 harness (`sec_care/eval/`) | **not implemented** [C] |
| Comparators | B5, B2, B3, B6 **not implemented** (needed for RQ2b and any comparator quantity) [C] |
| Scenario budget (D-M6-16) | to be fixed from pilot timing before the main run [P, U] |
| Pilot | specified (§4.5); not authorized |

**Verdict:** methodologically specified, but **not yet operationally executable**. The software and the authorizations are missing, not the methodology [C, P].

## 6. Is the confirmatory comparison executable?
**No** [C, D, P]. C ⊆ S0 = ∅ (D-M6-18). This holds independently of B5, D-M6-19, D-M6-20 and D-M6-08.

## 7. What descriptive evaluation remains possible (Option A, no amendment) [P]
- **B0:**
  - E1 (primary descriptive, overall cohort, all-scenario) and E1-any;
  - status distribution including SCENARIO_DEPENDENT / SCENARIO_EVALUATION_INCOMPLETE (RQ1);
  - RQ2a conformance;
  - RQ4 M5 class distributions; RQ5 runtime; RQ7 subgroups (descriptive, Holm if tested);
  - weighted S0 estimates are **not** available (S0 = ∅);
  - treated / untreated breakdown (D-M6-08, exploratory, logged).
- **Once baselines are implemented:** RQ2b violation profiles (descriptive); paired E1 differences B0 vs B5 / B6 / B2 / B3 (descriptive only); the §9.2 sensitivity set (scenario-invariant S1), reported as sensitivity with its selection caveat.
- **Scientific validity of these descriptives** [P, C, D2]:
  - model-based only;
  - all-scenario E1 is depressed by scenario artefacts from suppressed or unknown inputs (pregnancy 45–79, dialysis, stage2), so E1-any and the scenario counts must accompany it;
  - treated-patient results depend on the labelled dose assumption;
  - escalation rules are provisional and **not equivalent** to the 2025 guideline: stage-1 qualifiers and PREVENT ≥ 7.5 % are absent; stage-2 two-agent initiation vs M1's SBP ≥ 160 / > target + 20 combination trigger (§2.2). k1 plans of treatment-naive patients are directly affected; no guideline-concordance claim;
  - no clinical-effectiveness claim.

## 8. Recommended M6.2 closure decision
**Close M6.2 (pre-download feasibility) as complete, with documented unresolved dependencies.**
- **Protocol position:** Option A. Descriptive programme as prespecified.
- **Before any outcome is computed** (deviation log; the frozen plan is not edited):
  - (i) confirmatory comparison not executable (D-M6-18 §6 text);
  - (ii) exploratory treated / untreated breakdown (D-M6-08 §10.5 text);
  - (iii) escalation-rule limitation: R-ESCAL-STAGE2 / R-ESCAL-COMBO are provisional and not equivalent to the 2025 AHA/ACC guideline (stage-1 initiation qualifiers and PREVENT ≥ 7.5 % not encoded; stage-2 two-agent initiation vs M1's combination trigger at SBP ≥ 160 or > target + 20, no DBP criterion). Treatment-naive k1 plans are affected; no guideline-concordance claims.
- **Pending user acceptance:** D-M6-08, D-M6-18 and this closure.
- **Prerequisites for M6.3** (each needs explicit authorization):
  - NCHS terms accepted;
  - download approval;
  - harness, mapping and baselines (incl. B5) implemented with tests;
  - pilot run and D-M6-16 budget fixed;
  - the data-level RXDDRUG strength check (D-M6-08).
- **Recommended but not blocking:** obtain and read the 2025 guideline full text and corrections (D-M1-ESCAL-PROVISIONAL; institutional access needed, publisher pages return 403). Whether to reopen M1 is a separate decision requiring explicit authorization; it is outside M6.2.

## 9. Is a formal protocol amendment necessary before proceeding?
- **For the descriptive programme under Option A: no** [P]. All components use frozen definitions. The confirmatory infeasibility and the exploratory breakdown are deviation-log entries, not changes to cohort, endpoint, estimand or analysis.
- **For any confirmatory comparison: yes.** No amended set is currently demonstrated feasible (D-M6-18) [P, U].
- **If D-M1-ESCAL-PROVISIONAL leads to an M1 rule change:** this would change the model under evaluation. It would need M1 reopening and re-acceptance and an assessment of whether the frozen M6.1 still applies, before any outcome is computed [U].

## Remaining unresolved dependencies
- D-M6-19 [U]
- D-M1-ESCAL-PROVISIONAL (full text + corrections) [U]
- D-M6-16 [U]
- B5 / baselines / harness / mapping implementation [U]
- NCHS terms [U]
- medication mappings [U]
- creatinine IDMS traceability [U]
- empirical hepatic / ALT invariance check (pilot) [U]
- D-M6-12 / D-M6-14 [U]
- acceptance of D-M6-08 and D-M6-18

## Files and sources inspected
**Project files:**
- `phase10_m6_plan.md` (§4.3, §4.4, §5.2, §9, §12);
- `phase10_m6_2_feasibility_report.md`;
- `phase10_m6_2_protocol_compatibility_audit.md`;
- `phase10_m6_2_structural_invariance_audit.md`;
- `phase10_m6_2_final_bstruct_verification.md`;
- `phase10_m6_2_d_m6_19_resolution.md`, `_d_m6_20_resolution.md`, `_d_m6_08_resolution.md`, `_d_m6_18_resolution.md`;
- `research/clinical/m1_decision_register.md` (D-M1-ESCAL-PROVISIONAL);
- `research/clinical/m1_evidence_gap_register.md` (EG-03, EG-04);
- `sec_care/rules/rules_temporal.lp` (lines 213–222, 309–318);
- `sec_care/knowledge/guidelines_validated.csv` (R-ESCAL-STAGE2 / COMBO);
- `research/HANDOFF.md`, `research-state.md`.

**External sources (correction pass):** Crossref records for DOI 10.1161/CIR.0000000000001356 and 10.1016/j.jacc.2025.05.007; Europe PMC records (PMIDs 40811497, 40815242, 40811516; not in PMC; abstract without recommendations); publisher full-text pages (HTTP 403).

**External sources:**
- NCHS P_KIQ_U and KIQ codebooks / questionnaires (search results; no new content);
- ACC *Cardiology Magazine* "New in Clinical Guidance: High Blood Pressure" (1 Oct 2025);
- AMA News Wire "New BP guideline: 5 things physicians should know" (11 Sep 2025);
- AHA "Top things to know" (HTTP 403, not used);
- Crossref records for DOIs 10.1016/j.jacc.2025.05.007, 10.1161/HYP.0000000000000249 and 10.1161/CIRCULATIONAHA.123.067626.
