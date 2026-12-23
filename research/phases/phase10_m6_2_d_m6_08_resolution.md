# Phase 10 — M6.2 Decision Resolution: D-M6-08 (dose representation and feasibility)
**Project:** Sec-CARE · **Date:** 2026-12-08 · **Status:** **ACCEPTED (user, 2026-12-08); M6.2 closed.** Assumptions, limitations and unresolved evidence gaps (§8, §10) are preserved unchanged. *(Previous status: PROPOSED, pending independent review.)* Recommendation evidence-supported; clarification pass and final wording correction applied 2026-12-08 (§10, §10.5).
- Documentation and read-only code audit only.
- No NHANES data downloaded (HTML codebooks only); no simulation, benchmark or experiment.
- No change to M1–M5, CARE-LG or the frozen M6.1 plan; no amendment.
- D-M6-19, D-M6-20 and D-M1-ESCAL-PROVISIONAL are not touched.

**Evidence tags:** [C] code-supported · [P] protocol-supported · [D] documentation-supported · [A] assumption · [U] unresolved.

## Summary
- **NHANES records medication identity, not dose** [D]. P_RXQ_RX has no strength, dose, frequency or adherence variable. The codebook itself notes that records with the same generic name may be "different forms or dosages of the same product (e.g. … Risperidone '2 mg' vs. '4 mg')".
- **Sec-CARE cannot represent an UNKNOWN baseline dose** [C]:
  - M1 rejects a baseline BP state or statin tier that is not a concrete value;
  - every BP state carries a fixed dose;
  - M2 effects are dose-specific.
- **Baseline BP dose affects the primary endpoint** [C], through M2's baseline-relative prediction, the M3 successor set and the M3 tie-breakers.
- **Baseline statin tier does not affect the primary endpoint** [C], but it does affect statin-domain rules and cholesterol outputs.
- **Recommendation:** confirm the frozen M6.1 §4.3 rule (standard dose / moderate intensity as **labelled assumptions**) as the prespecified handling, with the provenance and reporting safeguards in §7.
  - No mapping from NHANES to dose is claimed.
  - No dose-level treatment-effect estimation is supported.
  - Every treated-patient result rests on an unverified assumption.

## 1. Decision question and scope
**Question:** can NHANES 2017–March 2020 medication records be mapped to the dose and intensity representations that M1–M5 require, without unsupported assumptions?

**Frozen rule** [P] (`phase10_m6_plan.md` line 126; D-M6-08 at line 342): "if F4 finds no dose data: BP agents at standard dose, statins at moderate intensity (tier 1), labelled assumptions. If dose data exist: mapped by a prespecified table reviewed **before** outcomes are computed."

**Scope:** baseline BP regimen (classes A–D, dose), baseline statin tier, combinations, multi-drug regimens and adherence. Glycemic, fibrate and ARNI mappings are separate open items (feasibility report row X7) and are not decided here.

## 2. NHANES medication fields and evidence [D]
Sources: P_RXQ_RX codebook (2017–March 2020); RXQ_DRUG codebook (1988–2020; first published Aug 2007, last revised Sep 2021).

| Information | NHANES source | Classification | Evidence |
|---|---|---|---|
| Any prescription use, past 30 days | RXDUSE (1 = 24,246; 2 = 8,701; 7 = 7; 9 = 8; person-level, all ages) | **directly available** | P_RXQ_RX |
| Medication identity (generic) | RXDDRUG, RXDDRGID; multi-ingredient products list ingredients alphabetically ("Acetaminophen; Codeine") | **directly available**; some records are "unknown / refused / don't know" (20 / 46 / 156 rows) | P_RXQ_RX; RXQ_DRUG |
| Product matched to database | "nearly 96 % of all reported drugs were matched … 83 % exact matches and 13 % similar matches" | available; ~4 % edited | P_RXQ_RX QA section |
| Class-only products | e.g. "HMG-COA REDUCTASE INHIBITORS - UNSPECIFIED", "ANTIHYPERTENSIVE COMBINATIONS - UNSPECIFIED", "DIURETICS - UNSPECIFIED" | **incomplete**: class known, agent unknown | RXQ_DRUG ("released with the Multum Lexicon's therapeutic category name followed by '- unspecified'") |
| Therapeutic class | RXQ_DRUG categories per drug (RXDDCI1A–4C) and per ingredient (RXDICI1A–6C): ACE inhibitors 42; angiotensin II inhibitors **56** (verified in this audit; earlier recorded as "not captured"); CCB 48; thiazide 156; antihypertensive combinations 55 (e.g. 473 ARB + thiazide, 476 ACEi + CCB, 479 ARB + CCB); statins 173 | **directly available** | RXQ_DRUG category list |
| Combination products | ingredient-level categories; RXDINGFL (single / multiple ingredient) | **available** for class membership; the drug-level "combination" category alone "lacks information about the therapeutic effect of the individual ingredients" | RXQ_DRUG |
| **Strength** (e.g. mg per tablet) | none | **not available** | no variable in P_RXQ_RX (SEQN, RXDUSE, RXDDRUG, RXDDRGID, RXQSEEN, RXDDAYS, RXDRSC1–3, RXDRSD1–3, RXDCOUNT) or RXQ_DRUG (codes, names, ingredient flag, categories) |
| **Prescribed / taken dose** | none. Released questions: "Was any prescription medication taken …? Medication name? … container seen …? How long …? Main reason …? Number …?" | **not available** | P_RXQ_RX "Prescription Medication Questions Included in this Data Release" |
| Frequency / schedule | none | **not available** | as above |
| Duration of use | RXDDAYS (days; 99999 don't know = 495) | available; **not dose** | P_RXQ_RX |
| Container seen | RXQSEEN (1 = 21,138; 2 = 1,766; 3 pharmacy printout = 1,133) | available; supports **identity**, not dose (the entered product name is saved for quality control but not released) | P_RXQ_RX |
| Reason for use | RXDRSC1–3 (self-reported, ICD-10-CM coded; "should not be considered as diagnoses from physicians") | available, self-reported | P_RXQ_RX |
| Adherence / actual consumption | none (use in past 30 days only) | **not available** | P_RXQ_RX |
| Duplicates of one generic | "may have been different forms or dosages of the same product" | **ambiguous**: cannot be resolved into a dose | P_RXQ_RX |
| Statin agents in the drug list | e.g. atorvastatin, rosuvastatin, simvastatin, pravastatin, lovastatin, fluvastatin, pitavastatin; combinations (ezetimibe; simvastatin; amlodipine; atorvastatin; niacin; simvastatin) | identity available; **intensity not derivable** | RXQ_DRUG drug list. The list covers 1988–2020, so its presence does not show use in this cycle |
| Restricted-use (RDC) files | not inspected | **[U]** whether dose or strength exists there is unknown | — |
| Dose embedded in identity | RXDDRUG / RXDDRGID | **not available** (§10.1) | RXQ_DRUG, P_RXQ_RX |

## 3. Medication-to-M1/M2 mapping assessment
| Sec-CARE requirement | Code | NHANES support | Compatible? |
|---|---|---|---|
| Baseline BP state ∈ 16 labels, each with a fixed dose (`"0"`; A–D standard; A2–D2 double; AC, AD, BC, BD, CD and ACD, BCD all standard) | `sec_care/knowledge/ontology.py` `BPState.dose`, `BP_STATES` (lines 50–68) | class set derivable [D] | **classes yes; dose no.** Mono: standard vs double is undecidable. Dual / triple: the ontology allows only standard, so the dose is fixed by the model, not by data [C] |
| Concrete baseline required | `guidelines.py` `validate` lines 274–277: `ValueError` unless `baseline_bp_state ∈ BP_STATES` and `baseline_statin_tier ∈ STATIN_TIERS` | — | **an UNKNOWN baseline is not representable** [C]. There is no `BRANCH_VALUES` entry for baseline dose (`guidelines.py` line 156 onward) |
| Statin tier ∈ {0 none, 1 moderate (atorvastatin 10–20 / rosuvastatin 10), 2 high (atorvastatin 40–80 / rosuvastatin 20–40)} | `ontology.py` `STATIN_TIERS` lines 116–120; `effects.py` `TIER_REGIMENS` (line 20); registry regimens atorvastatin 10/20/40/80, rosuvastatin 10/20/40 only | statin presence derivable [D] | **tier no.** Non-atorvastatin / rosuvastatin agents and low-intensity regimens have no representation. Mapping them to a tier adds an **agent-equivalence assumption** on top of the dose assumption [A] |
| M2 BP effect | `effects.py` `components` (lines 88–94), `_component_fall` (line 97) (`LAW-{q}-{class}-{STANDARD|DOUBLE}`), `bp_effect` (line 143) | — | dose-specific. Half-dose parameters exist but are "no (no half-dose state)" (`parameters.csv`, `used_by_model`), so real half-standard doses cannot be represented at all [C] |
| M2 prediction | `model.py` `_apply_bp` (lines 72–75): SBP_k = baseline − (effect(state_k) − effect(baseline state)); `simulate` lines 129 and 139 | — | **the baseline dose enters every predicted value** through effect(baseline state) [C]. Treated baselines also carry `PRETREATMENT_BP_APPROXIMATED_BY_ON_TREATMENT_BASELINE` (line 115) |
| M2 lipid effect | `effects.py` `lipid_effect` (line 185): tier mean over regimens; flag `TIER_MEAN_REGIMEN_ASSUMPTION` | — | tier-level by design; agent and dose are already averaged [C] |

**Size of the dose distinction in the registry** [C] (`parameters.csv`, SBP fall at the Law centre; standard → double):
- A 8.5 → 10.0
- B 10.3 → 12.3
- C 8.8 → 11.7
- D 8.8 → 10.3 mmHg

These are registry values, not new estimates. The direction and size of the prediction error from misrepresenting a patient's baseline dose were **not established** [U].

## 4. Dose and intensity representation gaps (by module)
| Module | Dependence on baseline dose / intensity | Effect of an assumed dose |
|---|---|---|
| **M1** | the concrete baseline state is required (`validate`). Statin rules use the baseline tier: `statin_at(P,0,T)` (`rules_temporal.lp` line 158), fenofibrate cap `T0 < 2` (line 300), `statfib_case` needs tier 2 (line 301), R-STAT-MONO no decrease below baseline (line 324). BP class contraindications are dose-agnostic [C] | under the tier-1 assumption, `statfib_case` cannot arise, and the fenofibrate cap forbids tier 2 for fenofibrate users. Whether this matches the patient's true regimen is unknown [U] |
| **M3** | successor set depends on the baseline state (`BP_ADJACENCY`: A → {A, A2, AC, AD}; A2 → {A2, AC, AD}) (`ontology.py` lines 74–91). Tie-breakers count double doses (`action_space.n_double` line 25; `planner._bp_key` `burden3`, `cum`). Transitions are typed titrate-up / add-class (`action_space.py` lines 39–41) [C] | a patient truly on double dose but represented as standard can be offered "titrate to A2", an action already in place. Burden and change counts are computed against the assumed baseline [C] |
| **M4** | re-checks the trajectory against M1 rules from the given baseline [C] | verification is internally consistent with the assumed baseline; it cannot detect a wrong baseline [C] |
| **M5** | uses `profile.baseline_bp_state` / `baseline_statin_tier` as given (`robustness.py` lines 199, 374–378). Propagates parameter, measurement and drift uncertainty; **baseline-dose uncertainty is not a modelled source** [C] | robustness classes do not cover the dose assumption [C] |
| **Primary endpoint** (M4-verified, predicted SBP₃ ≤ target, all scenarios) [P] | depends on M2 BP predictions and the M3 successor set [C] | **dose-sensitive for every treated patient** [C]. The statin tier does not enter BP predictions, BP admissibility or BP ranking (structural invariance audit §1–2; `model.py` lines 135–140), so the **statin assumption does not affect the primary endpoint** [C] |
| Secondary outputs | cholesterol predictions, M5 lipid layer, double-dose counts (frozen cost metric, plan line 235) [P] | statin-tier- and dose-dependent [C] |

## 5. Consequences for eligibility and evaluation
- **BP-untreated participants** (baseline BP state "0"; RXDUSE known) need **no assumed baseline antihypertensive dose** [C, D]. If they take a statin, the moderate-intensity (tier 1) statin assumption still applies to them. Only participants with neither a BP-lowering drug nor a statin need no dose or intensity assumption at all [C]. *(Wording corrected 2026-12-08, §10.5.)*
- **Every treated participant** who is representable needs at least one dose assumption: BP standard dose and/or statin tier 1 [D, C]. This confirms feasibility report §4 (row X4).
- **Not representable regardless of dose:** baseline double-dose states A2–D2 (the rule always maps monotherapy to standard); half-standard doses; low-intensity statin regimens; non-atorvastatin / rosuvastatin agents except by agent-equivalence assumption [C, A].
- RXDUSE = 7/9 → medication inputs UNKNOWN → not evaluable (M1 needs a concrete baseline) [C, D]; status reported.
- Class-only ("unspecified") products: an unspecified statin can be mapped only by assumption. An unspecified antihypertensive combination has unknown classes, so it is not mappable to a state [D].
- Eligibility itself is unchanged: "on a BP-lowering drug of any class"; non-representable regimens are kept in denominators as NON_REPRESENTABLE [P] (plan lines 122–124).
- No count of treated vs untreated participants is given without data.

## 6. Assessment of options A–D
| | **A. Restrict to dose-documented records** | **B. Class known, dose UNKNOWN in M1–M5** | **C. Labelled standard-dose / tier-1 assumption** | **D. Exclude dose-dependent comparisons** |
|---|---|---|---|---|
| Feasibility | no record has documented dose [D], so the evaluable set becomes **untreated participants only** | **not supported** without changing M1–M5 semantics: `validate` rejects it; no dose-unknown state; no baseline-dose branch; M2 needs a dose [C]. A harness-level enumeration over {A, A2} labels would still miss half doses and dual / triple dose variants, and would itself be new design [U] | supported by existing code (concrete labels) [C] | the primary endpoint is dose-dependent for all treated patients [C], so for the primary analysis D reduces to A. Applicable to secondary outputs |
| Preserves | no dose assumption (the remaining participants take neither a BP-lowering drug nor a statin) | observed-data fidelity (in principle) | the frozen protocol, the eligible population, all treated patients | validity of reported comparisons |
| Loses | all treated patients; changes the target population and estimand | — (not implementable now) | observed / assumed separation inside M1–M5 (it must be kept in provenance); double-dose baselines | the treated population (primary) or the secondary metrics |
| Assumptions introduced | none for dose | none, but needs a semantics change | standard dose for BP agents and moderate intensity (atorvastatin / rosuvastatin-based tier mean) for statins [A], already prespecified [P] | none |
| Compatible with frozen M6.1? | **no**: eligibility includes treated patients (plan line 122) | **no** (requires M1–M5 changes, outside scope) | **yes**: it is the prespecified rule (line 126, D-M6-08) [P] | primary: no; secondary labelling or exclusion: plausibly yes [U] |
| Amendment needed? | yes | yes (plus code changes) | **no**, for use as prespecified. Making C a *sensitivity only* (with a different primary) would need one | yes for the primary; a reporting note for secondary outputs [U] |

**Note on option C as "sensitivity analysis":** in the frozen protocol, C is not a sensitivity analysis but the **prespecified primary handling** for the case "no dose data" [P]. Demoting it to sensitivity would require a primary alternative, and A, B and D are each either infeasible without an amendment or remove the treated population.

## 7. Recommended decision
**D-M6-08: confirm the frozen M6.1 §4.3 rule as the prespecified handling, with the safeguards below.**

Basis:
- F4 found no dose data [D], which triggers the rule's prespecified branch [P].
- M1–M5 cannot carry an UNKNOWN dose [C].
- The alternatives either change the population (A, D) or require semantics changes (B) [C, P].

This is chosen because it is what the protocol prespecified before any outcome was computed, not because it eases evaluation.

**Safeguards** (documentation requirements for the later mapping step; no new values):
1. **Provenance:** for every treated participant, record observed dose = UNKNOWN (source: no NHANES variable) separately from the assumed model input. Label every baseline with `ASSUMED_STANDARD_DOSE` and/or `ASSUMED_STATIN_TIER_1`. The UNKNOWN is never overwritten in the observed-data layer. [P: §4.3 requires "labelled assumptions". *Corrected 2026-12-08:* the phrase "never treated as known values" is from the M6.2 feasibility report §4, not from the protocol. See §10.2 for how this separation relates to §4.3 / §4.4.]
2. **Agent-equivalence label** for statin agents other than atorvastatin / rosuvastatin, and for "unspecified" statins, when mapped to tier 1 [A]. *(Clarified 2026-12-08: a transparency note on what the §4.3 tier-1 rule implies. It changes no input and is not part of §4.3.)*
3. **No dose-level effect claims:** NHANES does not support dose-level treatment-effect estimation. Reports must not attribute results to observed doses [D].
4. **Reporting:**
   - BP-treated vs BP-untreated strata. The BP-untreated stratum needs no assumed baseline antihypertensive dose. The statin tier-1 assumption may still affect its cholesterol outputs (§10.5);
   - double-dose cost metrics and cholesterol outputs for statin users labelled as assumption-dependent;
   - the primary endpoint for treated patients labelled as dependent on the BP dose assumption.
   - *Resolved 2026-12-08 (§10.3):* permitted as descriptive, exploratory reporting under M6.1 §9.4; no amendment; record in the deviation log before outcomes are computed.
5. **Not representable** (unchanged): baseline double-dose, half-dose and low-intensity regimens are represented only through the assumption. The resulting misclassification is a stated limitation, not corrected.

**Why the decision is supported, but limited:** it is supported in the sense that the protocol's own contingency applies and is implementable without changing M1–M5. It does **not** make treated-patient results assumption-free. Their BP predictions and planning depend on an unverifiable baseline dose [C], and M5 does not cover that uncertainty [C].

## 8. Unresolved questions and limitations
- **[U]** Effect of the standard-dose assumption on the primary endpoint for treated patients (direction and size). A dose sensitivity analysis (e.g. an alternative baseline-dose assignment) would itself be a new assumption and is **not proposed**; it requires separate approval.
- **[U]** Whether restricted-use NHANES files contain strength or dose (not inspected).
- ~~[U] Whether the treated / untreated reporting split needs a logged protocol note or an amendment.~~ Resolved in §10.3.
- **[U]** Agent-equivalence mapping for simvastatin, pravastatin, lovastatin, fluvastatin, pitavastatin and combination products. The tier definitions cover only atorvastatin / rosuvastatin.
- **Open, separate items (not decided here):** fenofibric acid; ARNI (sacubitril; valsartan); glycemic baseline representation; diabetes "borderline"; Multum licence notices.
- **Not addressed:** adherence. Past-30-day use is not consumption; Sec-CARE assumes the regimen is taken as modelled (existing M2 population-average assumption).
- Codebook counts are whole-sample (all ages; person-drug rows), not eligible-cohort counts.
- D-M6-19, D-M1-ESCAL-PROVISIONAL and D-M6-18 (confirmatory set) remain unresolved. Option A (confirmatory comparison infeasible as specified) remains the protocol position.

## 9. Files and documentation inspected
**Project documents:**
- `research/phases/phase10_m6_plan.md` (lines 109, 122–126, 235, 266, 320, 342);
- `research/phases/phase10_m6_2_feasibility_report.md` (§3, §4, row X4);
- `research/phases/phase10_m6_2_protocol_compatibility_audit.md` (D-M6-08 row);
- `research/phases/phase10_m6_2_nhanes_to_seccare_map.csv` (rows `baseline_bp_state`, `baseline_statin_tier`, `on_metformin`, `fibrate`, `loop_dose_feq_mg`);
- `phase10_m6_2_d_m6_19_resolution.md` and `phase10_m6_2_d_m6_20_resolution.md` (context only);
- `phase10_m6_2_structural_invariance_audit.md` (statin-domain independence of BP outputs).

**Code (read-only):**
- `sec_care/knowledge/ontology.py` (`CLASS_LETTER`, `EXAMPLE_AGENTS` "doses are descriptive only", `BPState`, `BP_STATES`, `BP_ADJACENCY`, `STATIN_TIERS`);
- `sec_care/knowledge/guidelines.py` (`validate` lines 274–277; fields 226–227);
- `sec_care/scm/effects.py` (`TIER_REGIMENS`, `components`, `_component_fall`, `bp_effect`, `lipid_effect`);
- `sec_care/scm/model.py` (`_apply_bp`, `_apply_lipid`, `simulate`);
- `sec_care/scm/parameters.csv` (Law dose rows, half-dose `used_by_model`, statin regimens);
- `sec_care/rules/rules_temporal.lp` (lines 149, 158, 300–301, 324);
- `sec_care/planner/action_space.py` (`n_double`, transition types);
- `sec_care/planner/planner.py` (`_bp_key`);
- `sec_care/uncertainty/robustness.py` (lines 199, 374–378).

**NHANES documentation (HTML codebooks, previously retrieved; no data):**
- P_RXQ_RX (`https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_RXQ_RX.htm`): variable list, data collection, released questions, QA, duplicate-dosage note;
- RXQ_DRUG (`https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/1988/DataFiles/RXQ_DRUG.htm`): layout, ingredient categories, combination caveat, "unspecified" products, category list (42, 48, 55, 56, 156, 173), drug list; RXDDRGID / RXDDRUG definitions and the code–name appendix (clarification pass).
- Clarification pass: `phase10_m6_plan.md` lines 87, 108, 126, 136–140 (§4.4), 300–304 (§9.4), 309 (§9.5).

## 10. Clarification pass (2026-12-08)

### 10.1 Is dose recoverable from medication identity? — No
| Question | Finding | Tag |
|---|---|---|
| Dedicated dose variable? | none in P_RXQ_RX or RXQ_DRUG (§2) | [D] |
| Does RXDDRGID identify dosage-specific products? | **No.** "Each generic drug name is associated with a unique generic drug code from Multum's Lexicon drug database" (codes `d…`; `a…`/`h…` for names not in the database; `c…` + category for "unspecified" products; RXQ_DRUG lists 1,551 codes). The code is **one per generic name**, not per product strength. P_RXQ_RX states directly that "the same generic drug name **and code** may be listed more than once … [because] the medications may have been different forms or dosages of the same product (e.g. … Risperidone '2 mg' vs. '4 mg')" | [D] |
| Does RXDDRUG contain strength? | **No.** "All reported drug names were converted to standard generic drug names for data release." The entered product name is saved for quality control but not released (§2). Of the 1,550 code–name pairs parsed from the RXQ_DRUG appendix, the only names containing digits are molecule designations (e.g. "INTERFERON ALFA-2A", "POLYETHYLENE GLYCOL 3350", "DEXTRAN 1"), not strengths. No name contains a strength unit | [D] |
| Partial recovery for some medications? | **No basis found.** No medication class or record type is documented as carrying strength. Combination products list ingredients only, alphabetically | [D] |
| Reliable enough for M2 dose-specific effects? | not applicable: there is nothing to map | [D] |

**Conclusion:** there is no dedicated dose variable, **no dose information embedded in medication identity**, and therefore no reliable or partial dose recovery. The categorical description in §2 stands; there is no "partial representability". Even a recovered strength would not establish prescribed frequency or consumed dose (no frequency or adherence data; §2).

**Residual [U]:** the released RXDDRUG values in the data file were not inspected (no download). The conclusion rests on the documented conversion to standard generic names and on the RXQ_DRUG code list. A later data-level check (count of RXDDRUG values containing strength units; expected zero) is a cheap confirmation at mapping time.

### 10.2 The frozen §4.3 rule and the observed / assumed separation
**Exact frozen wording** (`phase10_m6_plan.md` §4.3, "Dose / intensity" row, line 126): "if F4 finds no dose data: BP agents at standard dose, statins at moderate intensity (tier 1), labelled assumptions. If dose data exist: mapped by a prespecified table reviewed **before** outcomes are computed". Justification column: "prespecified (D-M6-08)". [P]
- Both the standard-dose BP assumption and the tier-1 statin assumption are **explicitly prespecified** for the no-dose case, and both are required to be **labelled assumptions**. [P]
- F4 found no dose data (§2, §10.1), so the **first branch applies**. The "prespecified table" branch does not arise. [D, P]
- §4.3 does not specify how the label is stored, and it says nothing about agent equivalence or reporting strata. This report does not add rules to §4.3.

**Can observed dose = UNKNOWN be kept separate from assumed model dose = standard without modifying M1–M5 or the protocol?** Yes, outside M1–M5:
- M1–M5 receive only the concrete baseline label (`baseline_bp_state`, `baseline_statin_tier`). They have no provenance field for dose and need none [C] (`guidelines.py` lines 226–227, 274–277).
- The separation belongs to the per-patient mapping record produced by the M6 harness (`sec_care/eval/`, not yet written), which already must record mapping categories:
  - F3 maps every field "to a variable, a cited derivation … or a missing-data category (§4.4)" [P, line 108];
  - §4.4 defines the category UNKNOWN as "not measured, **not released**, not ascertained …" [P].
- **Protocol precedent** [P]: §4.4 already passes a concrete value to M1 while recording a per-patient label: NOT_APPLICABLE → "`False`, with label `NA_BY_DEFINITION` (M1 has no separate NA state; the mapping is recorded per patient)". Recording dose as UNKNOWN with an assumed-value label uses the same mechanism.
- No M1–M5 change and no protocol change are needed. This is how §4.3's "labelled assumptions" is implemented, not a reinterpretation.

**Limit:** the label is metadata. M1–M5 compute with the assumed value, and their outputs (M4 verification, M5 robustness) do not reflect the assumption [C]. The label must therefore be carried into reporting.

### 10.3 Treated vs untreated reporting
| Question | Finding | Tag |
|---|---|---|
| Prespecified subgroup? | **No.** RQ7 subgroups are "sex, age band, race/ethnicity, CKD, diabetes" (line 87); treatment status is not listed | [P] |
| Permitted? | **Yes, as descriptive / exploratory reporting.** §9.4: "Everything else is descriptive or exploratory and labelled as such, with no confirmatory claims" (line 304) | [P] |
| Requires only descriptive reporting? | yes: proportions with CIs, labelled exploratory; not part of the RQ7 Holm family; no tests | [P] |
| Requires a clarification or amendment? | **no amendment.** The cohort, primary endpoint, estimand and analysis are unchanged. The §4.3 freezing rule concerns changes to cohort criteria, which this is not. Recommended: record the added exploratory breakdown in the protocol's **deviation log** (§9.5, line 309) before any outcome is computed, so that it is visibly not outcome-driven | [P] |
| Stratum definition (input-defined, pre-outcome) | **BP-untreated** = baseline BP state "0" from the medication mapping. This stratum needs no assumed baseline antihypertensive dose. Its primary BP endpoint therefore does not depend on a dose assumption, because the baseline statin tier does not affect the primary BP endpoint (structural invariance audit; §4) [C]. Its cholesterol-related outputs may still depend on the tier-1 statin assumption for statin users; only statin-untreated (tier 0) members are free of it (§10.5) | [C] |

### 10.4 Revised recommendation
**D-M6-08 (revised, pending review): the frozen §4.3 "no dose data" branch applies and is confirmed as prespecified.**
1. NHANES 2017–March 2020 provides **no dose information**: no dedicated variable, and none embedded in RXDDRUG / RXDDRGID [D]. There is no partial recovery to exploit.
2. Baseline BP dose = standard and statin tier = 1, **labelled assumptions** exactly as in §4.3 [P].
3. **Labelling implementation** (no M1–M5 or protocol change; per-patient mapping record as for `NA_BY_DEFINITION`): observed dose category UNKNOWN ("not released"); model input = assumed value with label [P, C].
4. **Reporting:** treated vs untreated breakdown of RQ1 / RQ3-overall as **descriptive, exploratory** reporting (§9.4), recorded in the deviation log before outcomes; no tests; no change to the primary cohort, endpoint, estimand or analysis [P].
5. **Unchanged limitations:**
   - treated-patient results depend on an unverifiable baseline dose, and M5 does not cover it [C];
   - double-dose, half-dose and low-intensity baselines are not representable [C];
   - statin agent equivalence is implied by the tier-1 rule [A];
   - no dose-level effect claims [D].

**Still unresolved [U]:**
- the size and direction of the dose-assumption effect;
- restricted-use dose data;
- statin agent equivalence;
- data-level confirmation that RXDDRUG contains no strengths.

Unrelated decisions (D-M6-18, D-M6-19, D-M1-ESCAL-PROVISIONAL, medication mappings) are unchanged.

### 10.5 Final wording correction and reporting check (2026-12-08)
**Corrected statement** (replaces any wording suggesting untreated patients' results are free of dose assumptions):
- **BP-untreated patients** (baseline BP state "0") do not require an assumed baseline antihypertensive dose [C].
- **The moderate-intensity statin assumption** (tier 1, §4.3) may still affect their cholesterol-related model outputs if they take a statin: predicted TC / HDL, the M5 lipid layer and the statin-domain rules that use the baseline tier (`rules_temporal.lp` lines 158, 300–301, 324) [C].
- **The baseline statin tier does not affect the primary BP endpoint**, per the structural invariance audit (`phase10_m6_2_structural_invariance_audit.md` §1–2; M2 SBP/DBP from BP effects only, `model.py`; BP-only ranking keys) [C].
- Only patients with **neither** a BP-lowering drug **nor** a statin need no dose or intensity assumption for any output [C].
- No claim is made that all results for BP-untreated patients are free of dose assumptions.

**Descriptive subgroup reporting: check against the frozen M6.1** [P]:

| Check | Result |
|---|---|
| Changes the frozen primary cohort? | **No.** Cohort and eligibility (§4.3) are unchanged; the breakdown partitions the same eligible cohort by an input-defined variable (baseline BP state from the medication mapping) |
| Changes the primary endpoint or estimand? | **No.** E1 and the confirmatory estimand (§9) are unchanged and are still computed on their stated denominators |
| Introduces a confirmatory hypothesis? | **No.** No test, no p-value, not part of the primary, secondary or RQ7 Holm families (§9.4) |
| Remains descriptive / exploratory under §9.4? | **Yes.** "Everything else is descriptive or exploratory and labelled as such, with no confirmatory claims" |

**Documentation requirement (before any outcome is computed)**, for the deviation log (§9.5). Proposed text; the frozen M6.1 plan is not modified:

> *Deviation-log entry (proposed, D-M6-08):* "Added exploratory descriptive breakdown, not prespecified in RQ7: RQ1 status proportions and RQ3-overall E1, reported separately for (i) BP-untreated participants (baseline BP state "0") and (ii) BP-treated participants (representable baseline BP state ≠ "0"), with NON_REPRESENTABLE participants shown as in RQ1. Proportions with 95 % CIs as for other descriptive proportions; no hypothesis tests; no confirmatory claims; not part of any Holm family. Rationale: BP-treated results depend on the §4.3 standard-dose labelled assumption. BP-untreated results need no assumed antihypertensive dose, although cholesterol-related outputs of statin users still depend on the tier-1 statin assumption. Cohort, primary endpoint, estimand and analysis unchanged. Recorded before any outcome was computed."

**Consistency:** D-M6-08 is described as **PROPOSED, pending independent review** in this report, the decision register (feasibility report row X4), `research/HANDOFF.md` and `research-state.md` until explicitly accepted.
