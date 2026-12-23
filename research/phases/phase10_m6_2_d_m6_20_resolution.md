# Phase 10 — M6.2 Decision Resolution: D-M6-20 (risk input vs PCE)
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Status:** **Supported for the native primary evaluation, subject to the clarifications below (review corrections applied 2026-12-08). D-M1-ESCAL-PROVISIONAL and D-M6-19 remain unresolved. B-struct not currently demonstrated feasible.**
- Read-only code inspection and official documentation only (NHANES HTML codebooks; Crossref record of the PCE guideline).
- No data download, no simulation, no benchmark.
- No change to M1–M5, CARE-LG or the frozen M6.1 plan; no amendment made.

Evidence is tagged **[C]** code-supported, **[P]** frozen protocol, **[D]** official documentation, **[A]** assumption that would be required.

## Decision (supported for the native primary evaluation, subject to the clarifications in items 2 and 5)
1. **PCE is not required anywhere in the frozen native primary evaluation** [C, P]. For every participant, the mapping sets `risk10_percent = UNKNOWN` (explicit token, never `None`, never a PCE substitute).
2. **The input always stays `UNKNOWN`.** It is never converted into a known value. M1's existing tri-state readiness then decides its *status* (no change to the implementation) [C]:
   - **treated baseline** (BP state ≠ "0"): readiness marks risk10 `not_needed` (`guidelines.py` lines 441–444: a supplied UNKNOWN value is recorded as `not_needed`);
   - **treatment-naive with known SBP ≥ 140 or DBP ≥ 90**: the Stage-2 trigger is known true and readiness marks risk10 `not_needed` (lines 426–429);
   - **treatment-naive with SBP 130–139 and DBP < 90** (the only eligible subgroup affected): branch `stage2` ∈ {yes, no} is required and evaluated exhaustively in S1 under the frozen §4.4 rules.
3. **PCE-derived risk10 as an M1 input is not adopted.** It could at most be a future, labelled S2-type sensitivity. That requires D-M6-01 adoption, verified coefficients, the input decisions in §4 and resolution of D-M1-ESCAL-PROVISIONAL (the rule's own risk gate is unverified).
4. **Endpoint O (optional PCE) is unaffected.** It remains optional and associational under D-M6-01.
5. **D-M1-ESCAL-PROVISIONAL remains unresolved** (§2.1). This decision handles missing risk through the `stage2` branch; it does not validate the rule's risk threshold. No clinical validity claim is made for R-ESCAL-STAGE2.
6. **No protocol amendment is needed for items 1–5.** They follow from frozen §4.4 and D-M6-01. B-struct consequences are in §6.3.

## 1. Frozen protocol position [P]
| Item | `research/phases/phase10_m6_plan.md` |
|---|---|
| Implementation scope: "**Not implemented:** PCE risk, risk-threshold recourse" | line 35 |
| Family O: "optional PCE (D-M6-01) … PCE evaluated at model-predicted profiles … associational / prognostic statements" | line 70; RQ6 line 86 |
| Age 40–79 "**Independent of the optional PCE analysis**" | line 121 |
| Eligibility: SBP ≥ 130 mmHg or on a BP-lowering drug; missing safety inputs are not exclusions (handled by §4.4) | lines 122–124 |
| Missing-input sets S0 / S1 (exhaustive, no cap) / S2 (declared assumptions, secondary) | lines 159–161 |
| Primary success = target met under **all** admissible scenarios | line 173 |
| D-M6-01: "native endpoints primary; PCE optional, associational, citation-verified coefficients" | line 335 |
| "Not yet verified: PCE coefficients" | line 357 |

The primary E1 is defined on native SBP-target attainment; no endpoint or eligibility criterion references risk10 or PCE.

## 2. Code dependency trace [C]
| Element | Location | Behaviour |
|---|---|---|
| Input field | `sec_care/knowledge/guidelines.py` `PatientProfile.risk10_percent`, `risk10_unit` (lines 234–235); range 0–100 (line 185) | value requires `risk10_unit="percent"` (lines 286–287, CR-6) |
| Readiness, treatment-naive only | `_analyse` lines 411–429 | `require` sbp0, dbp0, risk10_percent (must be supplied as a value **or** UNKNOWN); thresholds sbp0 ≥ 140, dbp0 ≥ 90, risk10 ≥ 10. If any known value meets its threshold, the trigger is known: other UNKNOWNs are `not_needed`. If none does and something is UNKNOWN, `need["stage2"]`, giving `branch:stage2` (line 465) |
| Readiness, treated | lines 441–444 | never required. A supplied value is recorded as `known` if it is a number, and as `not_needed` if it is UNKNOWN. Under this decision the input is always UNKNOWN, so treated patients get status `not_needed` |
| Branch values | `BRANCH_VALUES["stage2"] = ("yes","no")` (line 166) | |
| ASP trigger | `sec_care/rules/rules_temporal.lp` lines 213–219 | `stage2_value` ⇐ sbp0 ≥ 140000 ∨ dbp0 ≥ 90000 ∨ risk10 ≥ 10000 ("PCE oracle, provisional"); `stage2_trigger` ⇐ value ∨ `assume(stage2,"yes")`; resolution lines 138–140 |
| Rule R-ESCAL-STAGE2 | `rules_temporal.lp` lines 309–310: `:- bp_action(P,1,"0"), stage2_trigger(P).` | the **only** consumer: forbids an untreated state at k = 1 |
| Rule record | `sec_care/knowledge/guidelines_validated.csv` row R-ESCAL-STAGE2 | `source_exists_claim_unverified`; "Whether the 2025 guideline's risk gate is PCE ≥ 10 % or a PREVENT-based threshold was NOT verified … PROVISIONAL (D-M1-ESCAL-PROVISIONAL)" |
| Mirrors | `sec_care/planner/m1_bridge.py` line 33; `planner.py` line 195 (rejection reason); `sec_care/verification/check_program.py` line 70 (M4 requirement) | same rule; no risk computation |
| M2 / M5 | grep of `sec_care/scm`, `sec_care/uncertainty`: no `risk10` / `stage2` / PCE reference | none |
| PCE implementation | none in `sec_care/` | — |
| Target BP | `target_sbp` (R-ESCAL-COMBO, readiness lines 431–440) | independent of risk10 |

**Answers to objective 3:**
- PCE is **not required** for native planning. M1 accepts risk10 = UNKNOWN by design.
- risk10 is relevant **only** to R-ESCAL-STAGE2, **only** for treatment-naive baselines, and **only** when SBP < 140 and DBP < 90 are both known (or one is unknown without a known trigger).
- PCE is optional for the external / associational endpoint O.
- PCE is **not required anywhere in the frozen primary evaluation**.

### 2.1 Unresolved clinical-rule limitation (D-M1-ESCAL-PROVISIONAL)
The following are kept explicitly separate:
- PCE calculation is **not required** for the native primary evaluation [C, P].
- The risk input remains **UNKNOWN** for every participant (this decision's mapping; M1 accepts the token by design [C]).
- The `stage2` branch handles the cases where missing risk matters (treatment-naive, SBP 130–139 and DBP < 90) [C].
- The rule's underlying clinical risk threshold (10-year risk ≥ 10 %) **has not been verified** against the guideline [C: rule record; project decision register]. Its evidence status is `source_exists_claim_unverified` (`guidelines_validated.csv`, R-ESCAL-STAGE2), as recorded in `research/clinical/m1_decision_register.md` (D-M1-ESCAL-PROVISIONAL) and `research-state.md` line 81.
- **Whether the applicable guideline criterion is PCE-based or PREVENT-based remains unresolved.**
- **No clinical validity claim** is made for this provisional rule. Results that depend on the `stage2` branch inherit this limitation and must be labelled.

**Stage-2 rule with NHANES data (objective 6):** the SBP and DBP criteria are directly implementable from the frozen BP derivation (mean of P_BPXO readings; thresholds 140 / 90 as encoded, no new threshold). Only the risk criterion lacks a source. It is represented **as specified**: UNKNOWN, with branch `stage2`. Nothing is relaxed, and PCE is not substituted.

## 3. Eligible subgroup affected
- Treatment-naive here means BP state "0", i.e. no Sec-CARE BP-lowering drug. Patients on non-representable drugs are NON_REPRESENTABLE, not naive.
- Eligibility requires SBP ≥ 130 for untreated patients (frozen line 122), so the affected group is **untreated, SBP 130–139 and DBP < 90**.
- No eligible-cohort count is available without data. CARE-LG's derived file gives no Sec-CARE-specific count.

## 4. NHANES 2017–March 2020 availability of PCE inputs [D]
PCE reference: Goff DC Jr et al. "2013 ACC/AHA Guideline on the Assessment of Cardiovascular Risk". *Circulation* 2014;129(25 Suppl 2). DOI 10.1161/01.cir.0000437741.48606.98 (Crossref record verified: title, first author, journal, volume, issue, 2014). **The coefficients and the input ranges were not read or verified in this session.**

| PCE input | NHANES source (P_ files) | Available? | Issue for a *valid* PCE |
|---|---|---|---|
| Age | P_DEMO RIDAGEYR | yes | PCE derived for 40–79 (matches eligibility) |
| Sex | P_DEMO RIAGENDR | yes | — |
| Race | P_DEMO RIDRETH3 (1 Mexican American 1,990; 2 Other Hispanic 1,544; 3 NH White 5,271; 4 NH Black 4,098; 6 NH Asian 1,638; 7 Other / multi-racial 1,019) | yes | equations exist only for white and African-American groups. Applying the white equation to codes 1, 2, 6, 7 is a **[A] model assumption** (guideline practice recalled, not verified here) |
| Total cholesterol | P_TCHOL LBXTC (71–446 mg/dL) | yes | input-range limits not verified |
| HDL | P_HDL LBDHDD (5–189 mg/dL) | yes | as above |
| SBP | P_BPXO BPXOSY1–3 | yes (oscillometric only) | **measurement incompatibility:** "Auscultatory BP measurement in NHANES ended after the 2017-2018 survey cycle" (P_BPXO codebook; methods comparison in Ostchega et al. 2021, NCHS Series 2). PCE cohorts used auscultatory BP. Use without calibration is **[A]** |
| BP treatment | P_BPQ BPQ050A "Now taking prescribed medicine for HBP" (asked only if BPQ020 = 1 and BPQ040A = 1); or P_RXQ_RX class-based | yes, two non-identical definitions | **ambiguous**; must be prespecified |
| Current smoker | P_SMQ SMQ020 (≥ 100 cigarettes) → SMQ040 (every day / some days / not at all) | yes | definition (cigarettes only; SMQ020 = 2 → non-smoker by skip) must be prespecified; other tobacco excluded |
| Diabetes | P_DIQ DIQ010 (1 Yes 1,445; 2 No 13,249; **3 Borderline 284**; 9 DK 8); P_GHB HbA1c | yes | "borderline" and lab-defined diabetes are **ambiguous** (same open mapping as Sec-CARE diabetes) |
| No prior ASCVD (PCE scope) | P_MCQ MCQ160c (CHD), MCQ160d (angina), MCQ160e (heart attack), MCQ160f (stroke) | yes (self-report) | PCE applies only to primary prevention. The frozen cohort **does not exclude** prior ASCVD, so PCE is **not defined** for those participants |

**Having the input variables is not the same as a valid PCE.** A defensible PCE would need:
- verified coefficients;
- a prespecified race rule;
- an oscillometric-to-auscultatory decision;
- definitions of treatment, smoking and diabetes;
- exclusion or labelling of prior ASCVD;
- input-range handling.

None of these is settled. The CARE-LG PCE implementation is frozen comparator code; it was not inspected or reused here and is not evidence for Sec-CARE.

## 5. Structural effect of the `stage2` branch [C] (not an invariance claim)
- `stage2 = yes` forbids k1 = "0" (line 310); `stage2 = no` permits it. **The M1-admissible BP set differs between scenarios** (yes ⊂ no). This is unlike the hepatic / ALT branches, which never touch the BP domain.
- Ranking (`planner._bp_key`, lines 213–224): when no k1 state meets the target, `attain` is equal for a deferral and a treat-at-k1 path, and the lower cumulative burden (`cum`) of the deferral can rank it first. **The selected BP trajectory can therefore differ between branches.**
- Whether **primary-endpoint status** can differ (target met at k3 under yes vs no) depends on stepped-care graph reachability and M4 verification. It was **not established** by this inspection.

## 6. Implications
### 6.1 Native eligibility
None. Eligibility does not use risk10 (frozen lines 121–124).

### 6.2 S0 / S1 / S2 and E1
- S0 excludes the affected subgroup (moot while S0 = ∅).
- S1 doubles the scenarios for them (× 2, `stage2`).
- E1 is well defined: success requires the target under both stage2 values; E1-any is reported separately.
- S2 (PCE as a declared single assignment) only under the frozen S2 mechanism (D-M6-07-type approval), labelled; not proposed now.

### 6.3 B-struct and the confirmatory comparison (feasibility limitation)
- `branch:stage2` is **not** in the B-struct allowed set {`branch:hepatic_failure`, `branch:alt3x`, `scenario:alt`}. The affected subgroup is therefore excluded from B-struct under the current definition. The exclusion is input-defined, so membership is still pre-outcome.
- Because the branch changes BP admissibility (§5), it **cannot** be added to the allowed set on the hepatic / ALT invariance argument. Adding it would need a dedicated audit and an amendment.
- **Conclusion (corrected 2026-12-08; [C] for the membership rule, [P] for the protocol position):** B-struct is not currently demonstrated to be feasible or sufficiently representative. The unresolved D-M6-19 dialysis mapping and exclusion of patients requiring the Stage-2 branch remain substantial feasibility limitations. Option A remains the current protocol position.
- No B-struct cohort size is estimated; that requires NHANES data.
- D-M6-20 does not change this; it only fixes how risk10 is represented.

### 6.4 Endpoint O
Unchanged. Optional, associational, PCE at model-predicted profiles, requiring D-M6-01 adoption and everything in §4. It is never a causal or benefit claim.

## 7. Amendments (identified, not made)
- **None** for this decision.
- **Would be required** for:
  - (i) including `stage2`-branched patients in B-struct (with its own audit);
  - (ii) any primary use of PCE-derived risk10 (contrary to D-M6-01; not recommended).
- An S2 PCE sensitivity requires the frozen S2 approval route, not a primary change.

## 8. Tests required later (when mapping code is authorized)
1. **Mapping:** every participant gets `risk10_percent = UNKNOWN` (token, not `None`); no PCE computed in the primary pipeline.
2. **Readiness:**
   - naive with SBP ≥ 140 or DBP ≥ 90 → no `branch:stage2`, risk10 status `not_needed`;
   - naive with SBP 130–139 and DBP < 90 → `branch:stage2`;
   - treated with risk10 = UNKNOWN → no branch; risk10 status `not_needed`; the input remains UNKNOWN (not converted);
   - `None` instead of UNKNOWN → readiness error.
3. **Rule:** stage2 = yes rejects k1 = "0" (R-ESCAL-STAGE2) in M1, the M3 rejection reason and the M4 check program; stage2 = no admits it.
4. **Scenario accounting:** affected patients have twice the scenario count; E1 requires success under both values.
5. **B-struct membership** excludes `branch:stage2` patients (current definition).
6. **If an S2 PCE sensitivity is ever approved:** coefficient tests against published reference values (after verification), and race / treatment / smoking / diabetes / ASCVD rule tests.

## 9. Limitations
- PCE coefficients and input ranges not verified.
- The guideline risk threshold and criterion (PCE vs PREVENT) are unverified; D-M1-ESCAL-PROVISIONAL remains unresolved (§2.1).
- Codebook counts are whole-sample, not eligible-cohort.
- §5 is code reading only.
- The oscillometric / auscultatory difference is not quantified here.
- All M1–M5 and M6 evidence gaps are carried forward.
- **Not done:** no download, simulation, benchmark, B5 or M6.3; D-M6-19 unchanged (unresolved).
