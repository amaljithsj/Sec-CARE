# Phase 10 — Milestone 1 Report: Knowledge Base & Symbolic Rules
**Project:** Sec-CARE · **Date:** 2026-12-04 (correction pass 2026-12-05) · **Status:** **M1 READY FOR ACCEPTANCE with documented limitations.** **Milestone 2 NOT started.**

## 0. Correction pass (2026-12-05): current state
Implemented CR-1…CR-12 (`phase10_m1_correction_plan.md` §8, `phase10_m1_correction_plan_review.md`) under the adopted decisions in `research/clinical/m1_decision_register.md`. Sections 1–6 below are the original 2026-12-04 report, kept as history.

**Corrections implemented**
| Area | Change | Files |
|---|---|---|
| Tri-state inputs (D-M1-MISSING-TRISTATE, CR-3/4/5) | `PatientProfile` values are value / `False` (known absence) / `UNKNOWN`; `None` = contract violation where relevant; relevance-gated unknowns need an explicit branch (`k_band`, `egfr_band`, `click_loop`, `aki`, `dialysis`, `fibrate`, `alt3x`, `hepatic_failure`, `pregnant`, `stage2`, `combo`, `diabetic`, `metformin_status`, `asthma`, `asthma_control`, `compelling_indication`), otherwise `INSUFFICIENT_INFORMATION`; illegal/contradictory branches rejected. ASP is fail-closed: `status/3` facts plus guards; unresolved unknown or undeclared required variable → UNSAT; every branch is shown as `assumed/3` | `guidelines.py`, `rules_temporal.lp` |
| Silent defaults removed (audit m2) | baseline BP state and statin tier are required facts | `rules_temporal.lp` |
| ALT (D-M1-ALT-SENS, D-M1-D3, CR-2) | `C-STAT-LIVER` superseded → `C-STAT-LIVER-K72` (hard, label-verified) + `R-STAT-ALT3X` (scenario `hard`/`warn`); ALT and patient-specific ULN in U/L; exact `A > 3*U` on ×1000 integers | lp, registry, `guidelines.py` |
| Statin/fibrate (D-M1-STATFIB-L3, D-M1-D2, CR-1) | fenofibrate: no new/escalated tier 2; baseline tier 2 → disjoint scenarios `maintain` (2,2,2) / `stepdown` (1,1,1), review-flagged; gemfibrozil → tier 0; unknown type → branch; former UNSAT (audit M6) resolved | lp, registry, DDI matrix |
| Metformin (D-M1-MET-45, CR-10) | initiation blocked 30 ≤ eGFR ≤ 45 (inclusive); continuation review 30 ≤ eGFR < 45 | lp, registry |
| CLICK (D-M1-D5, audit m8) | per-variable branches (loop dose, AKI, K⁺); `click_branch` / `loop_dose_unknown` removed; `CLICK-INITIATION-EXTRAPOLATION` label | lp, `guidelines.py` |
| Dialysis (CR-8; **targeted correction 2026-12-05**) | separate tri-state input; **no eGFR inference**; `R-MET-DIALYSIS` (MA, evidence U); `R-DIALYSIS-GATE`: eGFR value not used, so neither `C-HCTZ-CKD` nor CLICK eligibility is evaluated (CLICK not applicable: neither permits nor forbids); **no thiazide is prohibited by dialysis alone**; D-containing states get review flag `R-DIALYSIS-GATE` + label `DIALYSIS-THIAZIDE-NO-TRIAL-EVIDENCE`; RAS flag; warning for dialysis + eGFR ≥ 30. *Withdrawn:* the first version disabled class D on dialysis (reusing 7/41), which applied an eGFR < 30 agent rule via dialysis | lp, registry, `guidelines.py` |
| Escalation (D-M1-D4, CR-11/12) | target required when relevant; relevance gating (SBP0 ≥ 160 needs no target); `COMBO-DBP-CRITERION-NOT-EVALUATED` warning | lp, `guidelines.py` |
| Validation (CR-6/7, m3/m4) | plausibility bounds (engineering, not clinical); `risk10_unit="percent"` required (no fraction heuristic); contiguous stage values; unlisted beta-blockers rejected in ASP | `guidelines.py`, lp |
| Registry (D-M1-HCTZ/K, CR-9/10) | `decision_id` column; `C-HCTZ-CKD` → conditional + MA; `C-RAS-HYPERK` → model assumption; `C-BB-NONSEL-ASTHMA` → partially verified (4 oral labels); `C-MET-CKD-NOINIT` → partially verified; validator forbids `clinical_contraindication` with an unverified claim; 14 new sources; `ada2026sec10` citation-verified | CSVs, `references.*` |

**Verification (single final pass, clean process: `.venv-seccare\Scripts\python -B -m pytest tests_seccare -p no:cacheprovider`)**
- **288 passed, 0 failed, 0 skipped** after the dialysis correction (276 before it; +agent-level thiazide admissibility tests, dialysis path-set and joint cases).
- **Search spaces (`slow`, full Clingo enumeration):** 70,400; 422,400; 15,360; 1,536; 28,160; 6,144; 448, all as specified. **Dialysis (recalculated, derived 64 × 10 × N_BP × N_glyc):** non-diabetic 70,400 (BP 110); diabetic 70,400 (metformin blocked → N_glyc = 1); hyperK 15,360 (BP 24).
- **Ontology ↔ Clingo:** 55 edges / 16 states / class membership / glycemic menu identical. BP **path-set** equality with independently derived Python sets for 8 profiles (110, 24, 24, 7, 41, 71, 13, 17).
- **Dialysis correction checks:** new statements killed when removed; re-inserting the withdrawn dialysis thiazide ban fails 9 tests.
- **Mutation sweep** (153 rule statements, scratch copy): 15 initial survivors. 14 were genuine test gaps, closed with new tests and re-verified as killed. 1 is an **equivalent mutant**: the explicit `maintain` constraint is implied by `R-STAT-MONO`, and is documented in the lp.
- **Baseline-test changes:** one parameter of the original 115-test suite was retired by decision ("unknown loop dose without branch → excluded"; now INSUFFICIENT_INFORMATION, covered in `test_missing_data.py`). Decision-driven expectation change: metformin at eGFR 45 → 1 sequence (D-M1-MET-45). No test was weakened, skipped or suppressed.

**Remaining limitations:** see `research/clinical/m1_evidence_gap_register.md` (EG-01…EG-16). Provisional rules (K⁺ > 5.0, Stage-2/combination thresholds, ALT, HCTZ, fenofibrate cap, dialysis rules) are labelled model assumptions. Thiazides remain admissible on dialysis (flagged): the only label-backed thiazide contraindication relevant here is **anuria** (CAND-10), which is not encoded because no anuria input exists. Recommend deciding on CAND-10 before NHANES ingestion (M6). Structural limitations: static labs; contraindicated baseline BP medication → UNSAT (CAND-6, M3); glycemic whitelist (D1, M3).

**Critical blockers:** none.

**Authority:** `research/HANDOFF.md` §5–§7, `clinical_guidelines_and_rules.md`, `RECONCILIATION_REPORT.md`, `action_space_combinatorics.md`.

> **ERRATUM (2026-12-05).** §5 states that "N6" and D1–D5 have "no artefact … in the repository". They were defined in the pre-implementation inspection report of 2026-12-04 and are now archived in `research/clinical/m1_original_D1-D5_N6_definitions.md`. Decisions: `research/clinical/m1_decision_register.md`. Further, interpretation I-2 (metformin < 45) contradicted the announced default N3 (inclusive 45) and is superseded by D-M1-MET-45. The rest of this report is unchanged as a historical record.

> Research software. Not for clinical use. Encoded rules are research optimisation constraints. Model assumptions are kept separate from clinical recommendations in `guidelines_validated.csv` (`category`, `verification_status`).

---

## 1. Summary
- An isolated venv `.venv-seccare` (Python 3.13.2) with pinned `clingo==5.8.3` and `pytest==9.2.0` from PyPI. Global Python is untouched.
- Knowledge base: ontology, a validated rule registry (29 rules: 4 verified from primary text, 8 partially verified, 6 with the source confirmed to exist but the claim unverified, 11 model assumptions), a DDI matrix, and a source registry (21 sources).
- Temporal ASP program covering the 16-state stepped-care graph, every spec §5 contraindication and conditional restriction, and the model-assumption bounds, all in ×1000 scaled-integer arithmetic.
- **115 / 115 tests pass** (39 knowledge, 76 rules). A mutation check removed 10 rules one at a time, and every removal made at least one test fail.
- Out of scope, not done: treatment simulation, SCM/efficacy, planning, longitudinal evaluation, solver/certificate integration, `git init`.
- `CARE-LG/` was verified unchanged (`git status` empty, HEAD `4de18189c7c173d5439c92069d18ef4dc67da968`).

## 2. Source verification (before encoding)
Method: PubMed E-utilities retrieval → `citation-verification` (Crossref/OpenAlex; retraction check) → claim check against abstracts, PMC full text, or FDA label text (openFDA).

| Result | Items |
|---|---|
| Exist and match metadata; none retracted | All 11 `.bib` entries (one title fixed: full subtitle of the 2025 guideline) |
| Claim verified from primary text | CLICK eGFR 15–<30, >200 mg furosemide exclusion, 12 wk, −10.5 mmHg; ONTARGET (no added benefit, more hypotension/syncope/renal dysfunction); ACEi/ARB fetal-toxicity boxed warning; metformin eGFR <30 / 30–45 / falls below 45; statin + gemfibrozil avoid/not recommended; statin contraindicated in acute liver failure |
| Weaker than spec wording | ALT > 3× ULN is not a label contraindication; HCTZ in severe renal disease = "caution"; statin + fenofibrate = benefit–risk consideration; ALTITUDE is indirect (aliskiren); CLICK K⁺ < 3.5 is not a trial criterion; CLARIFY DBP < 60 is an observational association in CAD |
| Not accessible (HTTP 403/404) | 2025 AHA/ACC guideline full text (thresholds for `R-ESCAL-STAGE2`, `R-ESCAL-COMBO`, `C-RAS-HYPERK`), 2018 cholesterol guideline full text, ADA 2026 full text, FDA 2016 DSC page, GINA 2024, WHO TRS 854 |

The rules whose claims could not be checked are still encoded as specified, labelled `source_exists_claim_unverified`, and listed below. The 2025 guideline has at least 5 published corrections (e.g. PMIDs 42189957, 41973840); these have not been reviewed.

## 3. Test results (`.venv-seccare\Scripts\python -m pytest tests_seccare`)
`115 passed in ~8 s`. Spec bounds reproduced through Clingo:

| Profile | Spec | ASP |
|---|---|---|
| Untreated baseline (with Stage-1 breakdown 39/11/11/16/16/3/3/3/3/5) | 110 | 110 ✓ |
| Baseline ACEi (`A`) | 24 | 24 ✓ |
| Hyperkalemia | 24 (11/6/6/1) | 24 ✓ |
| eGFR < 30 + hyperK + CLICK-eligible | 24 | 24 ✓ |
| eGFR < 30 + hyperK + thiazide excluded | 7 (4/3) | 7 ✓ (5 exclusion routes) |
| eGFR < 30 + K⁺ ≤ 5 + thiazide excluded | 41 (18/6/6/9/1/1) | 41 ✓ |
| `R-ESCAL-STAGE2` (SBP, DBP, risk triggers) | 71 | 71 ✓ |
| `R-ESCAL-STAGE2` + hyperK | 13 | 13 ✓ |
| `R-ESCAL-COMBO` | 17 (3/3/3/3/5) | 17 ✓ |
| Lipid / baseline Tier 1 / gemfibrozil or liver / fenofibrate | 10 / 4 / 1 / 4 | ✓ |
| Lifestyle | 64 | 64 ✓ |
| Glycemic: non-diabetic / diabetic / Met-blocked | 1 / 6 / 1 | ✓ |

Other test coverage:
- Exact scaled boundaries (K⁺ 5.000 vs 5.001, eGFR 30 vs 29.999, SBP 90 vs 89.999, velocity 25.000 vs 25.001, BMI 18.5 vs 18.499, ALT 3.0 vs 3.001, HbA1c 6.5 vs 6.499).
- Clingo-Python isomorphism of adjacency (55 edges), class membership and glycemic menu.
- Dual RAS is absent from all models and is blocked even when an A+B node is injected.
- The beta-blocker asthma rules.
- Registry ↔ program rule-ID coverage.
- The scaled converter refuses to round.

Counts marked DERIVED in the tests are not in the spec. They are regression values only: pregnancy 24, combo + hyperK → `CD` 1, combo relaxation → `C` 3, lifestyle with baseline diet 16, eGFR < 30 & CLICK-eligible & normal K⁺ 110.

**Failures:** none. **Suppressed or skipped tests:** none. One harness bug was found and fixed during the first run: a Windows access violation from a garbage-collected `clingo.Control` in a test helper. It was a test-code fix, not a rule change.

## 4. Deviations from the specification
1. **Added files** beyond the HANDOFF §7 list: `sec_care/__init__.py`, `knowledge/references.csv`, `knowledge/references.bib`, `tests_seccare/conftest.py`, `requirements-seccare.txt`, `requirements-seccare.lock.txt`, `research/clinical/m1_candidate_contraindications.md`, this report.
2. **Interpretations I-1 … I-9** (see `m1_candidate_contraindications.md` §3), notably I-1 (`C-RAS-HYPERK` at any eGFR) and I-2 (metformin band `< 45`).
3. **Optimisation preferences (weak constraints) not encoded.** The spec gives no weights; deferred to the planner/verifier milestones.
4. **Beta-blocker rules** act only on `bb_use/3` input facts, because beta-blockers are not in the 16-state action space.
5. **Model-assumption bounds** act on externally supplied SBP/DBP/BMI stage values. M1 produces no values, so no simulation was done.
6. **Joint-space products (70,400 / 422,400)** are not tested; they belong to Milestone 3. Only the per-domain factors (64, 10, 110, 6) are tested.

## 5. Unresolved issues (need user decisions)
- **Candidate contraindications N-1 … N-6** (not encoded): statin intolerance, decompensated cirrhosis, the ALT trigger, hypokalemia at eGFR ≥ 30, unknown-fibrate branch, and **baseline-contraindicated medication → UNSAT** (no switch edges in the graph).
- **Unverified guideline thresholds:** `R-ESCAL-STAGE2` (is the 2025 risk gate PCE ≥ 10 % or PREVENT-based?), `R-ESCAL-COMBO` (≥ 160 / target+20; no DBP criterion), and the `C-RAS-HYPERK` 5.0 threshold. Resolving these needs the guideline text, supplied by the user or reached through institutional access.
- **Glycemic menu:** the 6-sequence menu is not a transition graph (e.g. `(met, met, met_sglt2i)` is absent). Sequences for a patient already on metformin are undefined; the current encoding does not constrain the menu by baseline (6 models at eGFR 30–45 with review flags).
- **CLICK applicability:** trial patients were already on ACEi/ARB/β-blocker (mean 3.4 drugs) and ambulatory BP ≥ 160/100 was excluded. Initiating from `0` and use beyond 12 weeks are extrapolations, flagged at runtime.
- **"N6" and D1–D5:** no artefact with these labels exists in the repository. Nothing in M1 presupposes their outcome.
- Carried over unchanged: pre-Milestone-6 protocol items (REC-7).

## 6. Skills used
| Skill | Where it influenced the work |
|---|---|
| `citation-verification` | Built the `.bib` only from retrieved records; ran `verify_citations.py` (11/11 verified after title fix, 0 retracted); provided the verification statuses in `references.csv` |
| `paper-lookup` | PubMed E-utilities retrieval of every source (no references from memory); its hazard guidance led to checking response shape (the PMC copy was the Executive Summary only; the ADA PMC deposit was front matter only) |
| `database-lookup` (read, `.agents` only) | openFDA label queries as the reproducible regulatory source, with `set_id`s recorded |
| `scientific-critical-thinking` (applied, not invoked) | Separated trial / label / guideline / model-assumption evidence; flagged indirect (ALTITUDE), observational (CLARIFY) and population-applicability (CLICK) limits |
| Not used | `markdown-mermaid-writing` (plain markdown was enough), `literature-review` (would re-open completed research), `clinical-reports`, `statistical-analysis`, `reproducibility-statement` (lockfile written directly) |
