# Milestone 1 Decision Register (Post-Audit Decision Freeze)
**Project:** Sec-CARE · **Frozen:** 2026-12-05 · **Decided by:** project lead (user), message of 2026-12-05.
**Status:** **Adopted modelling policies — IMPLEMENTED 2026-12-05** (correction pass CR-1…CR-12; 276/276 tests pass; see `research/phases/phase10_m1_report.md` §0). *(Previous status: "Not yet implemented; implementation awaits approval…")*
**Implementation notes:** dialysis implemented as a separate input with `R-MET-DIALYSIS` and `R-DIALYSIS-GATE` (no eGFR inference; supersedes the `C-MET-Z992` assessment in §3); other N6 rows remain deferred. **Targeted correction (2026-12-05):** dialysis no longer disables thiazides. eGFR-based agent rules (`C-HCTZ-CKD`, CLICK eligibility) are simply not evaluated on dialysis; CLICK eligibility is applied only within its own population and governs chlorthalidone only; D-containing states on dialysis are review-flagged. Recalculated dialysis counts: BP 110 / 24 (K⁺ ≤ / > 5.0); joint 70,400 (non-diabetic and diabetic) / 15,360 (hyperK). Evidence gaps are tracked in `research/clinical/m1_evidence_gap_register.md`.
**Supersedes:** where stated, classifications in `clinical_guidelines_and_rules.md` §3–§5 and `RECONCILIATION_REPORT.md` §2.4. Those documents are annotated, not rewritten.
**Inputs:** `phase10_m1_acceptance_audit.md`, `phase10_m1_post_audit_resolution_plan.md`, `m1_original_D1-D5_N6_definitions.md`.

> These are **research-model policies**, not clinical recommendations. Where a rule remains "provisional / unverified", it is used only as a labelled model assumption and must not be described as an established clinical contraindication in any output, paper or report.

Evidence status vocabulary:
- **V**: verified against primary text (quote recorded in `references.csv` / audit);
- **P**: partially verified;
- **U**: source exists, claim unverified;
- **MA**: model assumption with no external source.

---

## 1. Clinical-rule decisions

### D-M1-ALT-SENS: ALT > 3× ULN is a sensitivity variable
- **Policy:**
  - ALT > 3× ULN is **not** an established universal statin contraindication.
  - It is evaluated in two labelled scenarios: (a) **hard restriction** (statins tier 0) and (b) **review warning** (statins allowed, flag raised).
  - Patient-specific **ULN is required**; there is no default ULN (with D-M1-D3).
  - The acute-hepatic-failure (K72) trigger stays a hard contraindication.
- **Rationale:** current statin labels contraindicate "acute liver failure or decompensated cirrhosis" only. They describe persistent ALT > 3× ULN as an observed adverse finding. The 2018 guideline Executive Summary lists it as "infrequent". The full guideline was not accessible.
- **Evidence:** K72 trigger **V** (atorvastatin and rosuvastatin labels). ALT trigger **U** (as a contraindication).
- **Implementation implications:**
  - Split `C-STAT-LIVER` into `C-STAT-LIVER-K72` (hard) and `R-STAT-ALT3X` (scenario-dependent).
  - Add a scenario parameter `alt_scenario ∈ {hard, warn}`.
  - ALT input becomes {ALT value + ULN value} or known-absent / unknown under D-M1-MISSING.
- **Conflict with current code:** `rules_temporal.lp:191` makes ALT a hard ban; `guidelines.py` accepts a pre-computed `alt_x_uln` ratio without ULN.

### D-M1-HCTZ-RECLASS: HCTZ below eGFR 30 is a conditional restriction / model assumption
- **Policy:**
  - `C-HCTZ-CKD` is reclassified from *clinical contraindication* to **conditional restriction + model assumption**.
  - It must never be described as an established absolute contraindication.
  - Agent-specific distinctions are preserved:
    - HCTZ: excluded at eGFR < 30 by model rule;
    - chlorthalidone: CLICK-conditional;
    - other thiazide-like agents (indapamide, metolazone): out of scope, and **CLICK is not extended to them**.
- **Rationale:** the single-agent labels for HCTZ, chlorthalidone and indapamide carry the same renal text: "use with caution in severe renal disease"; contraindicated in anuria. The model distinction rests on CLICK's evidence for chlorthalidone and on an **unverified** absence of equivalent HCTZ evidence.
- **Evidence:** label wording **V**; the efficacy-loss rationale for HCTZ **U**.
- **Implementation implications:** registry category and verification note change. The ASP logic is unchanged (counts 7/41/24 unchanged). Ontology documentation states agent-specific admissibility at eGFR < 30.
- **Conflict with current code:** registry row 5 says `clinical_contraindication`.

### D-M1-K-PROVISIONAL: K⁺ > 5.0 retained as an explicitly unverified model assumption
- **Policy:**
  - Retain the ACEi/ARB restriction at K⁺ > 5.0 **provisionally** as an unverified model assumption.
  - Do not claim it is a universally established contraindication.
  - Document the evidence limitation.
  - The any-eGFR scope (interpretation I-1 = earlier N1) stays, because the spec's own counts require it.
- **Rationale:** ACEi/ARB labels: "Serum potassium should be monitored periodically", which is a warning, not a contraindication, and gives no threshold. The 2025 AHA/ACC guideline and KDIGO 2021 text are not accessible.
- **Evidence:** **U** (threshold); labels **V** for "monitor".
- **Implementation implications:**
  - Registry: category → `model_assumption` (or `conditional_restriction+model_assumption`); status `source_exists_claim_unverified`; logic unchanged; counts 24/7/13 unchanged.
  - K⁺ input falls under D-M1-MISSING (unknown K⁺ must branch).
- **Conflict with current code:** registry row 3 says `clinical_contraindication`. Missing K⁺ is currently treated as normal.

### D-M1-ESCAL-PROVISIONAL: Stage-2 and initial-combination thresholds stay provisional
- **Policy:**
  - `R-ESCAL-STAGE2` and `R-ESCAL-COMBO` remain provisional.
  - No claim of source verification until the full 2025 AHA/ACC guideline **and its corrections** are checked.
  - Recorded open items: (i) the missing DBP criterion in `R-ESCAL-COMBO`; (ii) the unresolved risk-gate definition (PCE ≥ 10 % per D-P9.2-PREVENT vs the guideline's method).
- **Evidence:** **U**. Guideline record verified (PMID 40811497); corrections PMIDs 41212942, 41973840, 42189957 (+ Hypertension 41259465, 41984986, 42160500) not reviewed.
- **Implementation implications:**
  - Registry notes updated.
  - Missing SBP0, DBP0, risk or target → insufficient information or explicit branch (D-M1-MISSING, D-M1-D4).
  - Add a warning atom recording that the DBP criterion is not evaluated.
- **Conflict with current code:** missing inputs silently disable both rules; no DBP-omission flag exists.

### D-M1-MISSING-TRISTATE: tri-state missing-data handling
- **Policy:** every safety-relevant variable is one of **known value**, **known absence / not applicable**, or **unknown**.
  - *Unknown* must never silently become normal and never automatically become a contraindication.
  - Unknown requires an **explicit sensitivity branch**, otherwise the result is **INSUFFICIENT_INFORMATION**.
  - Contradictory states (e.g. value + unknown) and branches without a corresponding unknown are **rejected**.
- **Scope:** variables consumed by encoded rules: eGFR, K⁺, loop-diuretic dose (only at eGFR < 30), AKI / creatinine intolerance (at eGFR < 30), fibrate type, ALT + ULN, pregnancy, SBP0, DBP0, 10-yr risk, target SBP, asthma and asthma control, compelling cardiac indication (BB rules), diabetes status / HbA1c, baseline medications.
- **Rationale:** audit §6 found permissive omissions (K⁺, eGFR, loop dose, BP/risk) and pathway-eliminating defaults (explicit-unknown loop dose; unknown fibrate).
- **Implementation implications:**
  - New input contract in `guidelines.py` (status per variable, branch map, fail-closed validation, explicit INSUFFICIENT_INFORMATION result).
  - New ASP predicates `unknown/2`, `assume/3`, `assumption/3` emitted in every model.
  - Removal of the silent defaults at `rules_temporal.lp:104–107` and `:160`.
- **Conflicts:**
  - (i) With the spec model assumption in `R-BB-CARDIOSEL-ASTHMA` ("uncontrolled assumed absent unless flagged"): under this policy, unknown asthma control must branch or report insufficient information. **This policy supersedes the spec default** (flagged in the correction plan).
  - (ii) With NHANES data availability: many variables (ULN, AKI, loop dose, asthma control) are unobserved, so most CKD/lipid cases will branch. This is accepted; per-branch reporting is a later-milestone concern.

### D-M1-STATFIB-L3: high-intensity statin with fibrate as L3 sensitivity scenarios
- **Policy:** for a baseline **high-intensity** statin with **fenofibrate**, evaluate two separately labelled scenarios:
  - (a) **maintain** the existing high-intensity statin, with a review flag;
  - (b) **monitored step-down** (2 → 1), with a review flag.
- **Fenofibrate vs gemfibrozil:** they are distinct. Gemfibrozil keeps `DDI-STAT-GEM` (statins tier 0; step-down exemption already exists).
- **Unknown fibrate type:** evaluate both fibrate scenarios (gemfibrozil and fenofibrate) or report insufficient information. **No default.**
- **Rationale:** labels require a benefit–risk judgement for statin + fenofibrate ("Consider if the benefit … outweighs the increased risk") and set no intensity cap. The current encoding makes a tier-2 baseline with fenofibrate UNSAT (audit M6).
- **Evidence:** labels **V** (caution, no cap). The tier ≤ 1 cap for new or escalated statin use is **MA**.
- **Implementation implications:**
  - `R-STAT-FENO` cap applies to initiation/escalation; scenario (a) allows maintenance of tier 2; scenario (b) exempts `R-STAT-MONO` for a single 2 → 1 step.
  - Scenario parameter `statfib_scenario ∈ {maintain, stepdown}`.
  - `fibrate_unknown` → branch over {gemfibrozil, fenofibrate}.
  - No change to untreated canonical counts (28,160 for fenofibrate, 7,040 / 1,536 for gemfibrozil).
- **Conflict with current code:** `rules_temporal.lp:136` (unknown → caution only), `:198`, `:218`.

---

## 2. D1–D5 decisions (original text: `m1_original_D1-D5_N6_definitions.md` §1)
| ID | Decision | Evidence status | Implementation implication | Conflict with current code |
|---|---|---|---|---|
| **D-M1-D1** | Preserve the six documented glycemic sequences and the mandated count (6; 422,400 joint). Investigate the omitted sequences during **M3**. Do not silently expand the graph. | MA (spec design) | none now; open item carried to M3 | none (whitelist at `rules_temporal.lp:95–101`) |
| **D-M1-D2** | Fenofibrate and gemfibrozil are separate scenarios. Unknown type must branch or yield insufficient information. | labels V (distinct DDI strength) | as D-M1-STATFIB-L3 | `fibrate_unknown` → caution only; no gemfibrozil branch |
| **D-M1-D3** | Patient-specific ULN required. | — | ALT input = value + ULN; no default | input is a ratio; ULN not represented |
| **D-M1-D4** | Target BP is a **required input**. The missing DBP criterion is explicitly documented. | U | missing target → insufficient information (or explicit branch) for the +20 criterion; warning atom for the DBP omission | target optional; +20 criterion silently skipped; no flag |
| **D-M1-D5** | Apply all documented CLICK conditions (eGFR 15–< 30; loop ≤ 200 mg furosemide-eq; no K⁺ < 3.5 [MA]; no AKI [MA]). Every unknown eligibility variable requires explicit branching. | eGFR band and loop V (CLICK full text); K⁺ < 3.5 and AKI MA | branch per unknown variable (loop dose, AKI, K⁺), not one aggregate `click_branch` | `click_branch` consulted only for `loop_dose_unknown`; omitted loop dose → eligible |

---

## 3. Additional decisions

### D-M1-MET-45: metformin initiation boundary eGFR ≤ 45 (inclusive)
- **Policy:**
  - Restore the **inclusive** boundary for new starts (30 ≤ eGFR ≤ 45 → no initiation), as announced in earlier interpretation N3, subject to source verification.
  - **Continuation** is modelled separately: review is triggered when eGFR "falls below 45" (30 ≤ eGFR < 45).
  - The contraindication stays at eGFR < 30.
- **Evidence:** single-agent label "between 30 to 45 … is not recommended" (**V**, wording compatible with inclusive). Continuation "falls below 45" (**V**, strict). One combination-product label says "between 30 and less than 45" (conflicting wording; recorded). ADA 2026 text not accessible.
- **Implication:**
  - `met_noinit_band` becomes `30000 ≤ E ≤ 45000`; a separate `met_cont_band` becomes `30000 ≤ E < 45000`.
  - At eGFR = 45.000: no initiation; continuation without review.
- **Conflict:** `rules_temporal.lp:127` (< 45). `test_metformin_noinit_upper_boundary` currently asserts 6 sequences at eGFR 45; it will assert 1 after correction. This is a decision-driven expectation change, not a weakening.

### D-M1-N6-SELECTIVE: N6 not imported wholesale
- **Policy:** accept only restrictions supported by **adequate agent-specific evidence and available patient inputs**. Defer the others pending verification.
- **Assessment against the policy** (evidence re-checked 2026-12-04/05 via openFDA labels; NHANES inputs per CARE-LG `nhanes_condition_map.csv`, itself marked VERIFY):

| N6 row | Agent-specific evidence | Patient input available? | Outcome under policy |
|---|---|---|---|
| C-MET-Z992 (dialysis → metformin) | label: contraindicated eGFR < 30 (V); dialysis → eGFR < 30 is a model mapping | yes (KIQ025) | **Eligible**: as an eGFR-band inference (dialysis ⇒ known eGFR < 30), useful when eGFR is unknown. Needs approval in the correction pass |
| C-SGLT2-Z992 (dialysis → SGLT2i) | empagliflozin label: contraindicated "Patients on dialysis" (V); not uniform across agents (dapagliflozin wording differs) | yes | **Defer**: spec tier is class-level "Met+SGLT2i"; evidence is agent-specific; currently redundant (metformin blocks the tier at eGFR < 30) |
| C-SGLT2-N186 (ESRD/eGFR < 20) | agent thresholds differ (dapagliflozin: initiation not recommended < 25; empagliflozin glycemic use not recommended < 30) (V) | partial | **Defer**: heterogeneous; redundant |
| C-SGLT2-E10 (T1D) | dapagliflozin: not recommended for glycemic control in T1D (V) | **no** (NHANES has no diabetes type) | **Defer**: vacuous on available inputs |
| C-GLP1-C73 (thyroid cancer as MTC proxy) | semaglutide: contraindicated with personal/family history of MTC or MEN 2 (V, agent-specific) | **no**: C73 = any thyroid cancer; family history not recorded | **Defer**: input inadequate (proxy over-inclusive) |
| C-GLP1-E3122 (MEN 2) | as above (V) | **no** | **Defer** |
| C-ACEARB-T783 (angioedema) | lisinopril: contraindicated with history of angioedema (V, **ACEi only**); losartan label lists no angioedema contraindication | **no** (not in NHANES map) | **Defer**. If later accepted: **ACEi-only** scope |
| C-THZ-M10 (gout → thiazide) | HCTZ label: "acute gout may be precipitated" (a warning, not a contraindication) | no | **Defer**: evidence inadequate for a restriction |

> Note: under D-M1-MISSING-TRISTATE, adding a rule whose input is never observed would force an "unknown" branch for every patient. The input-availability criterion avoids that.

> **Review note (2026-12-05):** the eGFR-inference form of `C-MET-Z992` assessed above ("dialysis ⇒ known eGFR < 30") is **not recommended**. The metformin label names no dialysis contraindication, and an inferred eGFR would drive every eGFR-gated rule. Recommended replacement, pending authorisation: dialysis as a separate tri-state input with an independent `R-MET-DIALYSIS` rule (model assumption, evidence U) and eGFR-rule gating. See `research/phases/phase10_m1_correction_plan_review.md` §2.

> **M3 resolution (2026-12-05):** D1 resolved by keeping the canonical six-sequence menu as default plus an explicit extended 10-sequence sensitivity mode (`rules_m3_extensions.lp`, model assumption). CAND-6 resolved by contraindication-driven switch edges active only when the baseline BP state is forbidden (`R-M3-CONTRA-SWITCH`, model assumption); **corrected the same day** to an explicit week-0 baseline remediation (`R-M3-BASELINE-REMEDIATION`): the contraindicated regimen is not kept until the 12-week checkpoint (report §8). Canonical bounds are unchanged. See `research/phases/phase10_m3_report.md` §2.

### D-M1-CAND6-DEFER: no BP switching edges in M1
- **Policy:** do not add switching/de-escalation edges to the 16-state BP graph in M1. Patients whose baseline BP medication becomes contraindicated (e.g. pregnant on ACEi) remain formally **UNSAT**, reported as such, routed to clinical review, and documented. The action-space question is reviewed during **M3**.
- **Evidence:** structural (MA).
- **Implication:** keep `test_pregnant_on_baseline_ace_is_unsat`. Add an explicit, documented UNSAT reason in reporting (later milestone).
- **Conflict:** none.

---

## 4. Carried-over interpretations (status after freeze)
| Interpretation | Status |
|---|---|
| I-1 / N1: K⁺ ban at any eGFR | retained under D-M1-K-PROVISIONAL |
| I-2: metformin < 45 | **superseded** by D-M1-MET-45 (≤ 45 initiation; < 45 continuation) |
| I-3: combo only for untreated baseline | retained (provisional, D-M1-ESCAL) |
| I-4: combo relaxation to standard monotherapy | retained; rule L211 must gain a dedicated test |
| I-5: missing loop dose → excluded | **superseded** by D-M1-MISSING / D-M1-D5 |
| I-6: K⁺ < 3.5 and AKI in CLICK as model assumptions | retained (D-M1-D5) |
| I-7: model floors at k = 1..3 | retained |
| I-8: statin step-down exemption | extended by D-M1-STATFIB-L3 |
| I-9: M1-created rule IDs | retained; plus new IDs `C-STAT-LIVER-K72`, `R-STAT-ALT3X` |
| N2, N4, N5 (earlier report) | retained |
| N7 stale-figure annotations | not yet approved (listed in correction plan) |
| Spec default "asthma control assumed controlled" | **superseded** by D-M1-MISSING (conflict recorded) |
