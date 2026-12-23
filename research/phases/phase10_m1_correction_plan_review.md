# Phase 10 — M1 Correction Plan: Independent Approval Review
**Project:** Sec-CARE · **Date:** 2026-12-05 · **Type:** review only. No implementation, ASP, ontology or test file was modified. M2 not started.
**Reviewed:** `research/clinical/m1_decision_register.md`, `research/clinical/m1_original_D1-D5_N6_definitions.md`, `research/phases/phase10_m1_correction_plan.md`, `research/phases/phase10_m1_acceptance_audit.md`.
**Caveat:** the reviewer also authored the plan. To reduce self-confirmation, every recommendation below rests on re-retrieved primary text (openFDA labels, CLICK full text, PubMed records) or is explicitly labelled as a model assumption.

Evidence labels: **V** = verified against primary text this session; **P** = partially verified; **U** = unverified; **MA** = model assumption (no external source required or available).

---

## 1. Outstanding approval items and recommendations

| # | Item (plan §7) | Decision required | Why it matters | Recommended research-model policy | Implementation / testing impact |
|---|---|---|---|---|---|
| A1 | Approve §4 code changes, especially (a) statin/fibrate scenario semantics and (b) the physiological range table | (a) exact behaviour of the two L3 scenarios; (b) data-validation bounds | (a) As written, the "step-down" scenario only *permits* step-down, so it would also contain the "maintain" trajectory: the scenarios overlap and RT-SF-2 would fail. (b) Bounds that are too narrow reject valid data; heuristics such as the risk-fraction guard reject genuine low risks | **Approve with corrections CR-1…CR-12 (§3).** (a) Make the scenarios **disjoint**. `maintain` = baseline high-intensity tier kept (2,2,2) with review flag. `stepdown` = **one mandatory** 2 → 1 step at k = 1, then (1,1,1), with review flag. No re-escalation. Gemfibrozil keeps statins at tier 0. All of this is **MA**: labels require only a benefit–risk judgement (**V**) and set no intensity cap. (b) Adopt the ranges as **engineering plausibility bounds, not clinical thresholds**; replace the risk-fraction heuristic with an explicit unit field; map raw NHANES sentinel codes to *unknown* at ingestion, never into `PatientProfile` | RT-SF-1/2 become well-defined (1 path each). RT-VAL-1/2 revised. No canonical count changes |
| A2 | Optional N6 item `C-MET-Z992` (dialysis ⇒ eGFR < 30) | Whether and how dialysis enters the model | An eGFR inference would assign a pseudo-eGFR to dialysis patients and silently drive every eGFR-based rule (metformin, HCTZ, CLICK, RAS flag) | **Decline the inference form.** Represent **dialysis as a separate tri-state input**, with an **independent** metformin rule `R-MET-DIALYSIS` (see §2) | New input + 1 rule + 2 eGFR-gating rules; new tests RT-DIA-1…6 replace RT-N6-1/2 |
| A3 | N7 stale-figure annotations (phase 9.6.1 §1.4 item 2; phase 9.6 §1.4) | Approve non-destructive annotations | Both figures contradict canonical results (RAS at "eGFR < 30 or K⁺ > 5" superseded by REC-2; 3 lipid sequences / 4,608 vs canonical 4 / 6,144). Future readers could re-import stale values | **Approve** as documentation-only annotations (original text kept) in the correction pass | Docs only; no tests |
| A4 | Asthma-control spec default superseded by D-M1-MISSING (C11) | Confirm that unknown asthma control branches or yields insufficient information | Keeps the tri-state policy free of exceptions | **Confirm**, with **relevance gating** (CR-5): asthma control is required only when asthma = yes **and** a cardioselective beta-blocker is proposed (`bb_use`). Beta-blockers are outside the 16-state action space, so practical impact is nil in M1 | RT-MD-BB-1/2 only; no change to BP counts |
| A5 | Retrieval of blocked guideline texts (user-supplied PDFs) | Authorise evidence work that cannot be automated | 6 rules remain provisional (EG-01…EG-04, EG-06, EG-07, EG-09, EG-10) | **Recommend yes, but not as a blocker** for the correction pass (the rules are labelled provisional). Priority: (1) 2025 AHA/ACC + its 6 corrections; (2) 2018 cholesterol guideline full text; (3) KDIGO 2021 BP-in-CKD, KDIGO 2024 CKD, **KDIGO 2022 Diabetes in CKD (PMID 36272764)**; (4) ADA 2026 Sec. 9/11 | Registry status updates only, after reading; no code dependency |

---

## 2. Re-examination of the N6 dialysis proposal

### 2.1 Evidence (re-checked)
| Question | Finding | Label |
|---|---|---|
| Does the metformin label contraindicate dialysis explicitly? | **No.** Contraindication is "eGFR below 30". Dialysis appears only as treatment: "prompt hemodialysis is recommended to correct the acidosis and remove accumulated metformin"; "Metformin is dialyzable…" (openFDA set_id 011de1a5-…) | V (absence of an explicit dialysis contraindication) |
| Is dialysis within the CLICK population? | CLICK enrolled eGFR 15 to < 30. Dialysis appears only as a follow-up **outcome** ("underwent long-term dialysis") | V (dialysis patients outside the CLICK population) |
| Is the NHANES dialysis variable a current-status measure? | CARE-LG map: KIQ025 = "Received dialysis in past 12 months" → N18.6; Z99.2 | V (as mapped; CARE-LG marks the map VERIFY) |
| Is eGFR interpretable in patients on dialysis? | Not verified this session | **U**: confirm in KDIGO 2024 (PMID 38490803) |
| Dialysis-specific metformin guidance | KDIGO 2022 Diabetes in CKD (PMID 36272764) exists; text not read | **U** |

### 2.2 Why the eGFR inference is unsafe
1. **It fabricates a lab value.** Writing `severe_ckd(P) :- dialysis(P)` creates an eGFR band for a population in which the eGFR value may be undefined. Every eGFR-gated rule then fires on an invented quantity: NOINIT/CONT bands, CLICK eligibility, HCTZ, the RAS flag.
2. **It conflicts with a known eGFR.** A patient with a recorded eGFR of 35 and dialysis history would receive contradictory band facts.
3. **It hides the evidence gap.** The metformin label does not name dialysis. An inferred eGFR band would make the restriction *look* label-verified.

### 2.3 Recommended modelling approach (safest defensible)
- **Input:** `dialysis ∈ {known yes, known no, unknown}` under D-M1-MISSING-TRISTATE. **Relevance gate:** required whenever eGFR-dependent rules can fire (diabetic patients, any eGFR < 45 known or branched, CKD branches). NHANES KIQ025 = 1 means dialysis *within 12 months*. At ingestion (M6), current status → *unknown* with a branch, unless a current-status variable exists.
- **Independent metformin rule** `R-MET-DIALYSIS` (**conditional restriction + MA**): dialysis = yes → no metformin-containing tier at any stage. Evidence label: **U/MA**. The label contraindicates eGFR < 30 but does not name dialysis; KDIGO 2022 is to be verified. Hard restriction as the conservative model choice. It does **not** set any eGFR fact.
- **eGFR-rule gating when dialysis = yes:** eGFR-based rules (`C-MET-CKD-*`, `C-HCTZ-CKD`, `R-CHLOR-CLICK`, `FLAG-RAS-CKD-MONITOR`) are **not evaluated from the eGFR value**. Instead:
  - CLICK is **not applicable**: chlorthalidone not admissible (**MA**; outside the CLICK population, **V**). HCTZ not admissible (**MA**). Class D therefore disabled. This reuses the existing "thiazide-excluded" subgraphs, so BP counts are **7** (K⁺ > 5) or **41** (K⁺ ≤ 5). No new combinatorial figures.
  - The RAS monitoring flag is raised (spec Case 4c analogue, **MA**). K⁺ rules apply unchanged.
- **Contradiction rule:** dialysis = yes together with a known eGFR ≥ 30 → **validation warning, not an error** (the eGFR may predate dialysis or be invalid). The value is reported but not used.
- **Do not** use dialysis to drive SGLT2i or GLP-1 RA rules in M1 (the N6 SGLT2i rows stay deferred; metformin already blocks those tiers).

---

## 3. Consistency check: corrections needed in the correction plan
| ID | Area | Problem found | Correction |
|---|---|---|---|
| **CR-1** | Statin/fibrate (§4.2-4, RT-SF-2) | `stepdown` only *exempts* monotonicity, so (2,2,2) remains admissible and the scenarios overlap. The first proposed cap constraint is subsumed by the second | Disjoint scenarios as in A1. Single cap constraint: no tier 2 at any k if baseline < 2 and fenofibrate. Scenario parameter **required only** if baseline tier 2 ∧ fenofibrate (known or branched). A statin prohibition (gemfibrozil, K72, ALT `hard`) dominates both scenarios |
| **CR-2** | ALT (§4.2-3, RT-ALT-5) | `A*1000 > 3*U*1000` double-scales values that are already ×1000. RT-ALT-5 ("ALT without ULN → ValueError") contradicts tri-state | Use `A > 3*U` on ×1000 integers. ALT known + ULN unknown → `alt3x` unknown → branch or insufficient. ValueError only if ULN has **no status**. `alt_scenario` required only if `alt3x` is true (known or branched yes) |
| **CR-3** | K⁺ branches (§4.1-2) | Two binary branches (`hyperk`, `hypok`) allow the contradictory state "yes/yes" | One 3-valued branch `k_band ∈ {lt3_5, 3_5to5_0, gt5_0}`. RT-MD-K uses it |
| **CR-4** | eGFR bands (§4.1-2, RT-MD-EGFR) | Band `ge45` contradicts D-M1-MET-45 (45 now blocks initiation). Dialysis not represented | Bands `gt45`, `30to45` (inclusive 45; NOINIT applies; continuation review applied conservatively within the branch), `15to30`, `lt15`. Dialysis handled separately (§2.3). Exact 45.000 behaviour is tested only with known values (RT-MET) |
| **CR-5** | Tri-state scope (§4.1-1/2) | Branch keys missing for metformin status, diabetes status, compelling indication and dialysis. No rule says when an unknown actually matters, so needless branching or insufficient results follow (e.g. target unknown with SBP0 ≥ 160) | Add branch keys `metformin_status: on|naive`, `diabetic: yes|no`, `compelling_indication: yes|no`, `dialysis: yes|no`. Baseline BP state and statin tier: **known required** (no branching). Add **relevance gating**: an unknown requires a branch only if it can change an outcome given the other known inputs. Gates: loop dose/AKI only if eGFR < 30 (known or branched); target only if baseline `0` ∧ SBP0 < 160; asthma control only if asthma ∧ `bb_use`; fibrate/statin scenario only if a fibrate is present; ULN only if ALT is known |
| **CR-6** | Risk units (§4.1-4) | Rejecting risk values in (0,1] as "probable fractions" would reject genuine PCE risks below 1 % | Require an explicit `risk10_unit = "percent"`; no heuristic |
| **CR-7** | Range table (§4.1-4) | NHANES codes inaudible diastolic phase V as **0** (CARE-LG `DATA_PROVENANCE_pooled.md`: "treated as missing"); a DBP ≥ 20 bound on raw data would reject them | Bounds apply to validated clinical values only. Raw sentinel codes are mapped to *unknown* at ingestion (M6). Bounds are labelled engineering plausibility limits, not clinical claims |
| **CR-8** | N6 dialysis (§4.2-9, RT-N6) | eGFR inference (`severe_ckd :- dialysis`) | Replace with §2.3 (separate input, `R-MET-DIALYSIS`, eGFR-rule gating). Tests RT-DIA-1…6 |
| **CR-9** | Registry validator vs `C-BB-NONSEL-ASTHMA` (§4.3) | The validator would reject this row (category clinical contraindication, status `source_exists_claim_unverified`). No decision covers it | Re-checked labels: "contraindicated in bronchial asthma" for **propranolol** (set_id 013a485a-…), **nadolol** (0a2acdc0-…), **labetalol** (04f9dcdf-…), **carvedilol** (010290af-…) (**V**). **Timolol**: only an ophthalmic label retrieved (contraindicates asthma; oral label not retrieved). **Sotalol**: no asthma contraindication in the label's contraindications section. → Status `partially_verified`, with agent-level notes; sotalol marked "agent evidence not found (MA)". Also record that the labetalol label states "Beta-blockers, even those with apparent cardioselectivity, should not be used in patients with a history of obstructive airway disease, including asthma". That is **counter-evidence** to the cardioselective allowance in `R-BB-CARDIOSEL-ASTHMA` (keep as conditional MA; add to EG-08) |
| **CR-10** | Metformin evidence label (§4.3) | With the inclusive 45 boundary adopted, `C-MET-CKD-NOINIT` can no longer be `verified_primary_text` (label wordings differ: "between 30 to 45" vs "30 and less than 45") | Status → `partially_verified`; note "boundary inclusion is a model choice (D-M1-MET-45)". `R-MET-CKD-CONT` (< 45) stays V |
| **CR-11** | DBP warning (§4.2-7) | `combo_evaluated/1` is undefined | Define `combo_evaluated(P) :- baseline_bp_state(P,"0"), sbp0(P,_).` (or the branched equivalent) |
| **CR-12** | Escalation insufficiency (RT-ESC-7, RT-MD-BP) | "Target missing → insufficient" is too broad; the outcome is determined when SBP0 ≥ 160. Likewise, Stage-2 is determined by any one known trigger | Apply CR-5 relevance gates; add RT-ESC-8 (SBP0 = 165, target unknown → READY, 17 paths) |

**Checks that passed (no correction needed):**
- Tri-state applied across all rule families (subject to CR-3/CR-5).
- ALT split K72 (hard, **V**) / ALT (sensitivity).
- Fenofibrate ≠ gemfibrozil throughout, with unknown → branch or insufficient (D2).
- Metformin NOINIT ≤ 45 and CONT < 45, with RT-MET boundaries correct (eGFR 45 naive → 1; on-metformin 45 → no review).
- CLICK per-variable branching, eGFR 15/14.999, loop 200/200.001, K⁺ 3.5/3.499, initiation-extrapolation flag.
- Provisional labels on `C-RAS-HYPERK`, `R-ESCAL-*`, `C-HCTZ-CKD`, ALT.
- Canonical bounds untouched.
- RT-ESC-5 (target 115) does exercise rule L211.

---

## 4. Remaining scientific and technical risks
1. **Provisional rules dominate pruning.** K⁺ > 5.0 (110 → 24), Stage-2 (→ 71) and combo (→ 17) rest on unverified thresholds. Results must be reported as conditional on these model assumptions until A5 is completed.
2. **Branch explosion.** With n unknown relevant variables, up to ∏|branches| scenario runs (CKD + diabetic + fibrate + ALT can exceed 50). M1 tests single-variable branches only. Joint-branch enumeration and reporting belong to M4/M5 and need a cap and a reporting design.
3. **Data observability.** ULN, AKI, loop dose, asthma control and current dialysis status are largely unobserved in NHANES. Many patients will be INSUFFICIENT_INFORMATION or heavily branched; the M6 ingestion mapping must be specified.
4. **Static labs.** K⁺/eGFR do not change across stages (audit m5); RAS- or diuretic-induced changes are not modelled.
5. **Structural UNSAT cases remain by decision** (CAND-6: contraindicated baseline BP medication). They must be reported as "no admissible trajectory under the model", not as clinical infeasibility.
6. **Evidence tension** for the cardioselective beta-blocker allowance (labetalol label wording, CR-9).
7. **Self-review limitation.** Plan, audit and review share one author. An external clinical reviewer is advisable before results are published.

---

## 5. Implementation-readiness assessment
**Ready to implement after the plan is amended with CR-1…CR-12 and A1–A5 are resolved as recommended.** No correction requires a graph change, alters a canonical bound, or weakens an existing test. The only expectation changes are the decision-driven ones listed in correction plan §5.3, plus RT-SF-2 / RT-ALT-5 / RT-N6 redefinitions from CR-1/CR-2/CR-8.

| Gate | Status |
|---|---|
| Decisions frozen (register) | ✓ (dialysis approach pending A2) |
| Plan internally consistent | ✗ → ✓ after CR-1…CR-12 (amendment appended to the plan as §8) |
| Evidence labels honest | ✓ after CR-9/CR-10 |
| Tests specified for every change | ✓ (+ RT-DIA-1…6, RT-ESC-8) |
| CARE-LG untouched / no root Git / M2 not started | ✓ |

**Implementation of the M1 correction pass will not begin without explicit authorisation.**
