# Milestone 1 — Candidate Contraindications & Rule Conflicts Pending Approval
**Project:** Sec-CARE · **Phase:** 10 / Milestone 1 · **Date:** 2026-12-04
**Status:** Documentation only. **None of the items in §2 are encoded** in `sec_care/rules/rules_temporal.lp`. Each needs a separate user decision.

> **ERRATUM (2026-12-05). Read before the original text below, which is kept unchanged for the record.**
> 1. **"N6" was misidentified.** §1 says no list labelled "N6" exists. That is wrong. N6 was defined in the pre-implementation inspection report of 2026-12-04 as the eight CARE-LG contraindication rows (ACEi angioedema, GLP-1 RA MTC/MEN 2, SGLT2i dialysis/ESRD/T1D, metformin on dialysis, thiazides with gout). They are archived verbatim in `m1_original_D1-D5_N6_definitions.md`. Decision: D-M1-N6-SELECTIVE (`m1_decision_register.md`). None of the eight is encoded.
> 2. **Renaming.** Items "N-1…N-6" below are a *different* list. They are renamed **CAND-1…CAND-6**, to avoid collision with N6 and with the original interpretations N1–N8. New items from the audit and planning: CAND-7 (statin tier-2 + fenofibrate UNSAT → D-M1-STATFIB-L3), CAND-8 (label-level ACEi/ARB contraindications outside the spec: aliskiren in diabetes, neprilysin inhibitors), CAND-9 (rosuvastatin ≤ 10 mg at CrCl < 30), CAND-10 (anuria → no class-D agent).
> 3. **Heading correction.** The statement "None of the items in §2 are encoded" is accurate only for the *additions*:
>    - additions, not encoded: CAND-1, CAND-2, CAND-4, CAND-8, CAND-9, CAND-10;
>    - **encoded spec rules under review**: CAND-3 (ALT trigger → now D-M1-ALT-SENS) and CAND-5 (unknown fibrate → now D-M1-D2 / D-M1-STATFIB-L3);
>    - **structural behaviours**: CAND-6 (BP baseline UNSAT → D-M1-CAND6-DEFER) and CAND-7.
> 4. Interpretations I-2 and I-5 in §3 are superseded by D-M1-MET-45 and D-M1-MISSING-TRISTATE respectively.

---

## 1. Scope and how this list was built

The Milestone 1 approval said: *"Do not automatically import all N6 contraindications. First document their applicability and conflicts; leave unresolved additions out of the implementation until separately approved."*

**No list labelled "N6" exists anywhere in `research/`, `research-state.md` or the handoff.** In its place, this document lists every contraindication or restriction that is one of the following:
- (a) mentioned in the approved spec text but has no classified rule ID in spec §5 / RECONCILIATION_REPORT §2.4;
- (b) surfaced by the M1 source verification as differing from what the spec encodes;
- (c) a structural conflict found while encoding.

If "N6" refers to a different list (for example from an external review), that list still needs to be supplied. These items are separate from the D1–D5 decisions, which have not been seen yet.

Encoded rules are limited to the classified set in spec §5 + REC-4 (see `sec_care/knowledge/guidelines_validated.csv`).

---

## 2. Candidate items (NOT encoded)

| # | Candidate | Origin | Applicability | Conflict / interaction with encoded rules & bounds | Evidence status | Decision needed |
|---|---|---|---|---|---|---|
| N-1 | **Statin intolerance / rhabdomyolysis history → statins prohibited** | Spec `clinical_guidelines_and_rules.md` §3.4 prose; used as a column ("Joint w/ Statin Intolerance") in RECONCILIATION_REPORT §2.2 | Lipid domain only (`N_lipid = 1`) | Has no rule ID and is missing from the §5 classification and REC-4. Would reuse the `statin_prohibited/1` mechanism; BP counts unaffected. The tabulated joint counts (7,040 / 1,536 / 448) are reproducible either way, because `DDI-STAT-GEM` gives the same `N_lipid = 1`. | No source cited in spec | Assign ID, classification and source; approve encoding |
| N-2 | **Decompensated cirrhosis → statins contraindicated** | FDA atorvastatin/rosuvastatin labels (openFDA set_ids in `references.csv`): "Acute liver failure or decompensated cirrhosis" | Lipid domain | `C-STAT-LIVER` currently covers only acute hepatic failure (K72) + ALT > 3× ULN. NHANES may not capture cirrhosis status. | Label text verified | Approve as an addition to `C-STAT-LIVER`, or not |
| N-3 | **ALT > 3× ULN trigger of `C-STAT-LIVER`** (encoded as specified, but flagged) | M1 verification | Lipid domain | Current FDA labels do **not** list ALT > 3× ULN as a contraindication (they report it as an observed adverse finding). The 2018 guideline Executive Summary lists > 3× ULN transaminase elevation as an "infrequent" adverse effect; the full guideline was not accessible. Downgrading it to a review flag would change lipid counts for affected patients (1 → 10). | Spec claim not supported by accessible text | Keep as hard constraint / downgrade to review flag / require guideline citation |
| N-4 | **Hypokalemia with thiazide at eGFR ≥ 30** | Spec applies K⁺ < 3.5 only inside `R-CHLOR-CLICK` (eGFR < 30) | BP domain, class D | Not encoded at eGFR ≥ 30. Adding it would prune class-D states and change the canonical 110/24/71/13/17 counts for hypokalemic patients. | No source gathered | Out of spec; decide whether to research it |
| N-5 | **Unknown fibrate identity (NHANES)** | Spec `R-STAT-FENO` row: "treated under conservative caution assumption" | Lipid domain | Ambiguous: "conservative" could mean the gemfibrozil ban (`N_lipid = 1`) or the fenofibrate caution (`N_lipid = 4`). **Encoded: fenofibrate-caution branch** (`fibrate_unknown → tier ≤ 1`), following the spec row's wording. | Spec ambiguity | Confirm the branch, or run both as a sensitivity analysis |
| N-6 | **Baseline medication that becomes contraindicated** (e.g. pregnant on ACEi, hyperkalemic on ARB, eGFR < 30 on HCTZ) | Structural conflict found by test `test_pregnant_on_baseline_ace_is_unsat` | BP domain | The approved adjacency has **no de-escalation or switch edges**, so every such patient is formally `UNSAT` (no admissible trajectory). That is sound as a certificate, but probably not the clinical intent (which would be a switch). Adding switch edges would change the canonical graph and all path bounds. | Design gap | Accept UNSAT + clinical-review routing, or authorise a graph amendment (re-derivation of bounds required) |

### 2.1 Gaps noticed but not examined (no evidence gathered — listed only as questions)
These were **not researched** in M1. No clinical claim is made about them here. They are recorded so that their absence is a known, deliberate scope boundary.
- Class-specific contraindications outside the spec list for ACEi/ARB, CCB and thiazides. Examples of the *type* of question: prior angioedema, bilateral renal artery stenosis, gout or hyponatremia with thiazides.
- Agent-specific renal thresholds for the SGLT2i and GLP-1 RA tiers of the glycemic menu (the spec encodes metformin thresholds only).
- Any interaction between beta-blocker use (via `bb_use/3`) and the BP state graph. Beta-blockers are outside the primary-HTN action space.

---

## 3. Interpretations made while encoding approved rules (encoded; please confirm)

| ID | Interpretation | Effect |
|---|---|---|
| I-1 | `C-RAS-HYPERK` applied at **any eGFR** (spec text says "with eGFR ≥ 30", but reconciled CKD Cases 4a/4b also exclude A/B under hyperkalemia) | Reproduces the spec counts 24 / 7 / 13 |
| I-2 | `C-MET-CKD-NOINIT` band = **30 ≤ eGFR < 45** (label: "between 30 to 45"; continuation wording "falls below 45") | eGFR exactly 45 → initiation allowed (6 sequences) |
| I-3 | `R-ESCAL-COMBO` applied only to a **treatment-naive baseline** (`'0'`), because the spec says "initiates" | Treated baselines are unaffected |
| I-4 | `R-ESCAL-COMBO` relaxation when no admissible dual state remains → **standard monotherapy** at k = 1 | e.g. eGFR < 30 + hyperK + thiazide excluded → `C` only (3 paths, derived) |
| I-5 | Missing loop-diuretic dose at eGFR < 30 with no sensitivity branch supplied → **CLICK-excluded** (conservative default) | 7 instead of 24 paths unless `click_branch = eligible` |
| I-6 | K⁺ < 3.5 and the AKI flag in `R-CHLOR-CLICK` are classified as **model assumptions**. CLICK withheld titration only at K⁺ < 3.0 and did not list a K⁺ < 3.5 exclusion in the text checked. | Classification only; logic as specified |
| I-7 | Model-assumption bounds (SBP/DBP floors, velocity caps, BMI floor) apply to **k = 1..3** only. Baseline k = 0 is used only for the first velocity difference. | Baseline values below a floor do not make a patient UNSAT |
| I-8 | `R-STAT-MONO` exempts de-escalation when statins are prohibited (spec: "without documented adverse events") | Baseline statin + gemfibrozil → (0,0,0) allowed |
| I-9 | Rule IDs created in M1 for spec rules that had none: `C-DUAL-RAS`, `R-BB-FIRSTLINE`, `R-GLYC-NONDIAB`, `R-HBA1C-NOFLOOR`, `R-STAGE1-ENTRY`, `R-CLASS-PERSIST`, `R-LIFE-PERSIST`, `R-STAT-MONO`, `FLAG-RAS-CKD-MONITOR`, `SBP-WARN-100` | Naming only |
