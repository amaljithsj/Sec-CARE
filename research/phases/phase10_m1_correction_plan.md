# Phase 10 — Milestone 1 Correction Plan (for approval)
**Project:** Sec-CARE · **Date:** 2026-12-05 · **Status:** **IMPLEMENTED 2026-12-05 (as amended by §8).** Results: `phase10_m1_report.md` §0. *(Original status: "Proposed. Nothing in §4–§5 has been implemented.")*
**Authority for this plan:** `research/clinical/m1_decision_register.md` (adopted policies), `phase10_m1_acceptance_audit.md`, `phase10_m1_post_audit_resolution_plan.md`.
**Boundaries:** CARE-LG frozen; no `git init` at the root; no M2; tests are not weakened or removed to obtain passes. The only expectation changes are those required by adopted decisions, and each is listed explicitly in §5.3.

---

## 1. Traceability matrix (audit finding → resolution)

### 1.1 Major findings
| Finding | Decision | Resolution | Files / rules affected | Evidence still required | Tests required (IDs in §5) |
|---|---|---|---|---|---|
| **M1** ALT > 3× ULN hard ban | D-M1-ALT-SENS, D-M1-D3 | Split into `C-STAT-LIVER-K72` (hard) + `R-STAT-ALT3X` (scenario `hard`/`warn`); ALT value + ULN required | `rules_temporal.lp:190–195`; `guidelines.py` (ALT/ULN inputs, validation); `guidelines_validated.csv` row 15 → 2 rows; `references.csv` (no change) | EG-01 (2018 guideline full text, statin-safety section) | RT-ALT-1…6, RT-REG-2 |
| **M2** HCTZ category | D-M1-HCTZ-RECLASS | Registry reclassification; ontology docs agent-specific; no logic change | `guidelines_validated.csv` row 5; `ontology.py` docstrings/`EXAMPLE_AGENTS` comment | EG-05 (HCTZ efficacy at eGFR < 30: no search done) | RT-REG-1, existing 7/41/24 tests unchanged |
| **M3** K⁺ > 5.0 | D-M1-K-PROVISIONAL, D-M1-MISSING | Registry → model assumption (unverified); K⁺ tri-state | `guidelines_validated.csv` row 3; `rules_temporal.lp:125, 143–144`; `guidelines.py` | EG-02 (2025 AHA/ACC, KDIGO 2021) | RT-REG-1, RT-MD-K-*, RT-BND-K-* |
| **M4** escalation thresholds | D-M1-ESCAL-PROVISIONAL, D-M1-D4 | Keep provisional; target required; DBP-omission warning atom; missing SBP0/DBP0/risk → branch / insufficient | `rules_temporal.lp:130–134, 203–212`; `guidelines.py`; registry rows 18–19 | EG-03, EG-04 | RT-ESC-1…7, RT-MD-BP-* |
| **M5** missing-data asymmetry | D-M1-MISSING-TRISTATE, D-M1-D5, D-M1-D2 | Tri-state contract, explicit branches, INSUFFICIENT_INFORMATION, fail-closed validation | `guidelines.py` (contract), `rules_temporal.lp:104–107, 125–129, 135–136, 154–162`, new predicates `unknown/2`, `assume/3`, `assumption/3`; `conftest.py` helpers | — | RT-MD-* (whole suite), RT-VAL-* |
| **M6** statin T2 + fibrate dead end | D-M1-STATFIB-L3, D-M1-D2 | Scenario `maintain` / `stepdown`; unknown fibrate branches over gemfibrozil / fenofibrate | `rules_temporal.lp:135–136, 194–199, 218`; `guidelines.py`; registry rows 16–17, 23; `ddi_matrix.csv` row 4 | EG-06 (any intensity-specific guidance) | RT-SF-1…8 |

### 1.2 Minor findings and plan deviations
| Item | Resolution | Files | Tests |
|---|---|---|---|
| m1 L211 combo relaxation untested/redundant | keep the rule; add a test with target < 120 that exercises it (kills the surviving mutant) | `test_rules.py` | RT-ESC-5 |
| m2 ASP defaults L105–107 untested | remove the silent defaults under the fail-closed contract (baseline state and statin tier become required facts); add a raw-facts test asserting no model / insufficient information when missing | `rules_temporal.lp:104–107` | RT-VAL-8 |
| m3 validation gaps (ranges, units, contradictory inputs, unlisted BB) | range table + unit guard + contradiction checks in `PatientProfile.validate`; ASP constraint `:- bb_use(P,_,X), not bb_agent(X,_).` | `guidelines.py`, `rules_temporal.lp` | RT-VAL-1…7 |
| m4 velocity vacuous with a missing intermediate value | require stage values to be contiguous when any are supplied (validation) | `guidelines.py` | RT-VAL-6 |
| m5 static labs | documented limitation (no change in M1) | registry/report | — |
| m6 registry↔program test is textual only | add semantic checks: each hard rule ID maps to ≥ 1 test that toggles it (mutation-style coverage table) | `test_knowledge.py` | RT-REG-3 |
| m7 `ada2026sec10` unverified; guideline corrections unreviewed | run citation-verification on `ada2026sec10`; list the corrections in `references.csv` | `references.bib/.csv` | RT-REG-4 |
| m8 CLICK initiation from `0` not flagged | add `assumption(P,1,"CLICK-INITIATION-EXTRAPOLATION")` when a D-containing state is entered from `0` at eGFR < 30 | `rules_temporal.lp` | RT-CLK-7 |
| m9 candidate-doc heading | fixed by erratum (this pass, docs only) | `m1_candidate_contraindications.md` | — |
| m10 test gaps | covered by §5 | tests | — |
| Plan deviation: joint enumeration not in suite | add `slow` tests | `test_rules.py`, new `pytest.ini` / `pyproject.toml` marker | RT-JOINT-* |
| Plan deviation: path-set isomorphism | Python vs Clingo path **sets** per profile | `test_rules.py` | RT-ISO-* |
| Plan deviation: range checks [0, 500000] | per-variable physiological ranges | `guidelines.py` | RT-VAL-1 |
| Plan deviation: `transitions.lp` generation, `scaling.py` | **not required**; equality is guaranteed by tests. Optional refactor; recommend no change | — | — |
| D-M1-MET-45 | `met_noinit_band` ≤ 45; separate `met_cont_band` < 45 | `rules_temporal.lp:127, 184, 186` | RT-MET-1…6 |
| D-M1-N6-SELECTIVE | optional: `C-MET-Z992` as dialysis ⇒ eGFR < 30 inference (if approved); all others deferred | `rules_temporal.lp`, `guidelines.py` (dialysis input), registry | RT-N6-1…2 (only if approved) |
| D-M1-CAND6-DEFER | no change; keep the UNSAT test | — | existing `test_pregnant_on_baseline_ace_is_unsat` |
| Asthma-control default (spec) vs D-M1-MISSING | unknown asthma control → branch / insufficient (policy supersedes spec default) | `rules_temporal.lp:176–179`, `guidelines.py` | RT-MD-BB-* |

---

## 2. Evidence-gap register (claims still unverified)
| ID | Claim (as used in the model) | Rules | Current status | Source needed | Access |
|---|---|---|---|---|---|
| EG-01 | ALT > 3× ULN warrants statin restriction | R-STAT-ALT3X | U (labels do not contraindicate) | 2018 AHA/ACC cholesterol guideline full text (PMID 30586774), statin-safety section; NLA Statin Safety Task Force 2006 (PMID 16581336) | guideline 403; NLA record only |
| EG-02 | K⁺ > 5.0 → withhold ACEi/ARB, at any eGFR | C-RAS-HYPERK | U (labels: "monitor") | 2025 AHA/ACC full text (PMID 40811497) + corrections; KDIGO 2021 BP-in-CKD (PMID 33637192); KDIGO 2024 CKD (PMID 38490803) | 403 / record only |
| EG-03 | Stage 2 (≥ 140/90) or risk ≥ 10 % → immediate pharmacotherapy; risk-gate definition | R-ESCAL-STAGE2 | U | 2025 AHA/ACC full text + corrections (CIR PMIDs 41212942, 41973840, 42189957; HYP 41259465, 41984986, 42160500); PREVENT (PMID 37947085, PMC10910659, open) | 403; PREVENT open |
| EG-04 | Initial combination at SBP ≥ 160 or > target+20; DBP criterion missing | R-ESCAL-COMBO | U | as EG-03 | 403 |
| EG-05 | HCTZ ineffective at eGFR < 30 (basis for agent distinction) | C-HCTZ-CKD | U (labels identical for HCTZ and chlorthalidone) | trials/meta-analyses of HCTZ in CKD stage 4 (search not performed; new literature work → needs approval) | — |
| EG-06 | Tier ≤ 1 cap for statin with fenofibrate | R-STAT-FENO | MA (labels: benefit–risk, no cap) | 2018 cholesterol guideline full text (combination-therapy section) | 403 |
| EG-07 | Gemfibrozil + statin = Class III: Harm (spec wording) | DDI-STAT-GEM | P (labels: avoid / not recommended) | 2018 cholesterol guideline full text | 403 |
| EG-08 | Non-selective BB contraindicated in asthma; cardioselective conditionally allowed | C-BB-NONSEL-ASTHMA, R-BB-CARDIOSEL-ASTHMA | U | GINA 2024 report; 2025 AHA/ACC | not accessed |
| EG-09 | No HbA1c floor (no hypoglycemia without insulin/SU) | R-HBA1C-NOFLOOR | U | ADA 2026 Sec. 6/9 full text | 403; PMC front matter only |
| EG-10 | Metformin initiation boundary inclusive at 45 | C-MET-CKD-NOINIT | P (single-agent label "between 30 to 45"; combination label "30 and less than 45") | ADA 2026 Sec. 9/11 full text; FDA 2016 DSC (URL moved) | 403 / 404 |
| EG-11 | Dual RAS harm includes severe hyperkalemia / dialysis (spec wording) | C-DUAL-RAS | P (ONTARGET abstract: hypotension, syncope, renal dysfunction) | ONTARGET full text; 2025 AHA/ACC | NEJM full text not checked |
| EG-12 | DBP ≥ 60 floor; SBP ≥ 90 floor; velocity caps; BMI ≥ 18.5 | R-BP-FLOOR-*, R-VEL-*, R-BMI-FLOOR | MA / association only | none required (declared model assumptions); WHO TRS 854 existence unverified | — |
| EG-13 | CLICK K⁺ < 3.5 and AKI exclusions | R-CHLOR-CLICK | MA (not CLICK criteria) | none (declared MA) | — |
| EG-14 | N6 deferred rows (SGLT2i dialysis/ESRD/T1D, GLP-1 RA MTC/MEN 2, ACEi angioedema, thiazide-gout) | not encoded | label evidence partly V (agent-specific); inputs unavailable | per-agent labels for every agent in each tier; input availability per dataset | — |
| EG-15 | Rosuvastatin ≤ 10 mg at CrCl < 30 (CAND-9; not encoded) | — | V (label) | none (decision only) | — |

---

## 3. Conflicts between adopted decisions and the current implementation
| # | Decision | Current implementation | Location |
|---|---|---|---|
| C1 | ALT is a sensitivity variable; ULN required | ALT is a hard ban; ratio input without ULN | `rules_temporal.lp:191`; `guidelines.py:136` |
| C2 | HCTZ is not a clinical contraindication | registry category `clinical_contraindication` | `guidelines_validated.csv` row 5 |
| C3 | K⁺ > 5.0 is an unverified model assumption | category `clinical_contraindication`; missing K⁺ = normal | row 3; `rules_temporal.lp:125` |
| C4 | Target required; DBP omission documented | target optional; no warning | `guidelines.py:132`; `rules_temporal.lp:134` |
| C5 | Unknown never silently normal / contraindicated | omitted values = normal; `loop_dose_unknown` = excluded; `fibrate_unknown` = caution | `guidelines.py:129–151`; `rules_temporal.lp:104–107, 136, 160` |
| C6 | Contradictory input rejected | value + unknown accepted (unknown wins); branch without unknown silently ignored | `guidelines.py:159–176`; `rules_temporal.lp:160` |
| C7 | L3 statin/fibrate scenarios | tier-2 baseline + fenofibrate UNSAT | `rules_temporal.lp:198, 218` |
| C8 | Fenofibrate / gemfibrozil separate; unknown branches | unknown → fenofibrate caution only | `rules_temporal.lp:136` |
| C9 | Metformin initiation ≤ 45 | < 45 (test asserts 6 sequences at 45) | `rules_temporal.lp:127`; `test_rules.py:302` |
| C10 | CLICK: branch per unknown variable | one aggregate `click_branch`, loop dose only; omitted loop dose = eligible | `rules_temporal.lp:154–162` |
| C11 | Unknown asthma control must branch | spec default "controlled" applied silently | `rules_temporal.lp:176–179` |
| C12 | HANDOFF / spec wording | HANDOFF §5.3 and clinical spec §5 list C-HCTZ-CKD, C-STAT-LIVER, C-RAS-HYPERK as clinical contraindications | annotated in this pass (docs only; see §6) |

---

## 4. Proposed code changes (NOT implemented)

### 4.1 `sec_care/knowledge/guidelines.py`: input contract
1. Introduce `Status = Literal["known", "absent", "unknown"]` and, per safety variable, a `(status, value)` pair: eGFR, K⁺, loop dose, AKI, fibrate type (`none|gemfibrozil|fenofibrate|unknown`), ALT + ULN, pregnancy, SBP0, DBP0, risk10, target SBP, asthma, asthma control, compelling indication, diabetes / HbA1c, dialysis (only if N6 `C-MET-Z992` is approved).
2. `branches: dict[str, str]`: allowed keys and values per variable (e.g. `hyperk: yes|no`, `egfr_band: ge45|30to45|15to30|lt15`, `click_loop: eligible|excluded`, `aki: yes|no`, `fibrate: gemfibrozil|fenofibrate`, `alt3x: yes|no`, `pregnant: yes|no`, `stage2: yes|no`, `combo: yes|no`, `asthma_control: controlled|uncontrolled`).
3. Scenario parameters (not data): `alt_scenario: hard|warn` and `statfib_scenario: maintain|stepdown`. Both are required whenever the corresponding rule can fire.
4. `validate()` becomes fail-closed:
   - every in-scope variable must have a status;
   - `unknown` requires a branch unless the caller requests insufficient-information mode;
   - a branch without `unknown` → error;
   - value with status `absent`/`unknown` → error;
   - physiological ranges (initial proposal, to be approved: eGFR 0–200; K⁺ 1.5–9.0; SBP 50–300; DBP 20–200; BMI 10–100; HbA1c 3–20; ALT ≥ 0 with ULN > 0; loop dose 0–2000 mg feq; risk 0–100 %, with values in (0,1] rejected as probable fractions unless an `allow_low_risk=True` override is given);
   - contiguous stage values.
5. New `evaluate_readiness()` → `READY | INSUFFICIENT_INFORMATION(list of variables)`. No solving happens here; the M4 verifier will consume it.
6. `to_facts()` emits `known/absent/unknown` facts and `assume/3` for branches; ALT emits `alt(P,V)` and `alt_uln(P,U)` (scaled).

### 4.2 `sec_care/rules/rules_temporal.lp`
1. **Remove silent defaults:** L104–107; L160 (`loop_dose_unknown` default exclusion).
2. **Branch-aware predicates:** e.g.
   - `hyperkalemia(P) :- potassium(P,V), V > 5000.`
   - `hyperkalemia(P) :- unknown(P,potassium), assume(P,hyperk,yes).`
   - and equivalents for the eGFR band, loop dose, AKI, pregnancy, asthma control, stage2/combo triggers.
   - Emit `assumption(P,V,B)` for every branch used.
3. **ALT:**
   - `alt_gt3uln(P) :- alt(P,A), alt_uln(P,U), A*1000 > 3*U*1000.` (integer form, exact).
   - `statin_prohibited(P) :- alt_gt3uln(P), scenario(alt,hard).`
   - `review(P,0,"R-STAT-ALT3X") :- alt_gt3uln(P), scenario(alt,warn).`
   - The K72 trigger is unchanged.
4. **Fibrate:**
   - `fibrate(P,gemfibrozil|fenofibrate)` from known or branched values.
   - `R-STAT-FENO` cap applies to initiation/escalation: `:- statin_at(P,K,T), stage(K), T > 1, T > T0, statin_at(P,K-1,T0), fibrate(P,fenofibrate).` plus `:- statin_at(P,K,2), stage(K), baseline_statin_tier(P,T0), T0 < 2, fibrate(P,fenofibrate).`
   - Scenario `maintain`: tier 2 allowed if baseline tier 2, with review flag.
   - Scenario `stepdown`: `R-STAT-MONO` exemption for a single 2 → 1 step at k = 1, with review flag.
   - Exact formulation to be finalised and reviewed before implementation.
5. **Metformin:** `met_noinit_band(P) :- egfr(P,E), E >= 30000, E <= 45000.`; `met_cont_band(P) :- egfr(P,E), E >= 30000, E < 45000.`; NOINIT uses the former, CONT the latter.
6. **CLICK:** separate branchable inputs for loop dose, AKI and K⁺; remove `click_branch`. Add `assumption(P,1,"CLICK-INITIATION-EXTRAPOLATION")` (m8).
7. **R-ESCAL-COMBO:** `warning(P,1,"COMBO-DBP-CRITERION-NOT-EVALUATED") :- combo_evaluated(P).` If the target is unknown and unbranched → insufficient information (enforced in Python). The rule body is otherwise unchanged (provisional).
8. **BB:** `:- bb_use(P,_,X), not bb_agent(X,_).`; asthma control via branch.
9. **N6 (only if approved):** `severe_ckd(P) :- dialysis(P).` as an inference (C-MET-Z992). Nothing else.
10. No change to: BP states, adjacency, class membership, glycemic whitelist (D1), lifestyle, floors, velocity caps, dual RAS, pregnancy, CLICK eGFR band and loop thresholds.

### 4.3 `sec_care/knowledge/guidelines_validated.csv` / `ddi_matrix.csv` / `references.*`
- Row 3 `C-RAS-HYPERK` → `model_assumption` (unverified); note D-M1-K-PROVISIONAL.
- Row 5 `C-HCTZ-CKD` → `conditional_restriction+model_assumption`.
- Row 15 split → `C-STAT-LIVER-K72` (clinical_contraindication, V) and `R-STAT-ALT3X` (model_assumption, sensitivity).
- Rows 17, 23: scenario semantics.
- Rows 18–19: provisional notes, DBP omission, risk gate.
- `C-MET-CKD-NOINIT` / `R-MET-CKD-CONT`: new conditions.
- Add a `decision_id` column linking each row to the register.
- `ddi_matrix.csv` row 4: unknown fibrate → branch.
- `references.csv`: add the guideline correction records; run citation-verification on `ada2026sec10`.
- Registry validator (`guidelines.py`): forbid `clinical_contraindication` unless `verification_status ∈ {verified_primary_text, partially_verified}`. This prevents recurrence of M2/M3.

### 4.4 `sec_care/knowledge/ontology.py`
Documentation only:
- class D admissibility at eGFR < 30 is agent-specific (chlorthalidone, CLICK-conditional; HCTZ excluded by model rule);
- indapamide and metolazone are out of scope;
- statin tier-2 agent note (rosuvastatin 20–40 mg vs CrCl < 30 label cap: CAND-9, not encoded).

No behavioural change.

### 4.5 Test infrastructure
- `pytest.ini` (or `pyproject.toml`) with a `slow` marker; default run includes slow tests for the acceptance run.
- `conftest.py`: helpers to build complete profiles (all statuses explicit) and to enumerate branches.

---

## 5. Regression tests required

### 5.1 Baseline preservation
- **RT-BASE-1:** the current 115-test suite is preserved. Every test either passes unchanged, or is updated **only** where §5.3 lists a decision-driven change, with the old expectation recorded in the commit/report.
- **RT-BASE-2:** the mutation sweep (74 statements; extended to new statements) is re-run on a scratch copy. Target: 0 unexplained survivors (current survivors L105–107 removed by design; L211 killed by RT-ESC-5).

### 5.2 New tests
| ID | Test | Expected |
|---|---|---|
| **RT-JOINT-1…7** (`slow`) | joint enumeration: non-diabetic, diabetic, hyperK, hyperK + gemfibrozil, fenofibrate (untreated), baseline A + T1, eGFR < 30 + hyperK + thiazide-excl + gemfibrozil | 70,400; 422,400; 15,360; 1,536; 28,160; 6,144; 448 |
| **RT-ISO-1…8** | Python-enumerated BP path **sets** (from `BP_ADJACENCY` + admissible sets derived from class rules) equal Clingo `bp_action` path sets for: untreated, baseline A, hyperK, CKD/hyperK/thiazide-excl, CKD/normal-K/thiazide-excl, Stage-2, Stage-2 + hyperK, combo | set equality (sizes 110/24/24/7/41/71/13/17) |
| **RT-MD-1** | each in-scope variable with no status → validation error | error lists the variable |
| **RT-MD-2** | each variable `unknown` without a branch → INSUFFICIENT_INFORMATION | readiness result names the variable |
| **RT-MD-K-1/2** | K⁺ unknown, branch `hyperk=yes/no` | 24 / 110 (untreated, eGFR ≥ 30); `assumption/3` present |
| **RT-MD-EGFR-1…4** | eGFR unknown, each band branch (diabetic) | glycemic 6 / 1 / 1 / 1; class-D behaviour per band |
| **RT-MD-LOOP-1/2** | eGFR 20, K⁺ 4.5, loop unknown, `click_loop=eligible/excluded` | 110 / 41 |
| **RT-MD-AKI-1/2** | eGFR 20, loop known 0, AKI unknown → branches | 110 / 41 |
| **RT-MD-BP-1…3** | SBP0/DBP0/risk unknown → stage2 branch yes/no; target unknown → insufficient for the +20 criterion | 71 / 110; insufficient |
| **RT-MD-BB-1/2** | asthma control unknown + cardioselective BB → branches | SAT+flag / UNSAT |
| **RT-MD-PREG-1/2** | pregnancy unknown → branches | 24 / 110 |
| **RT-MD-3** | omitted value never yields the "normal" result (regression for audit probes) | validation error, not 110 |
| **RT-VAL-1** | range violations (eGFR −5, K⁺ 12, SBP 400, BMI 5, risk 150) | ValueError |
| **RT-VAL-2** | risk 0.10 (probable fraction) | ValueError unless override |
| **RT-VAL-3** | value + `unknown` for the same variable | ValueError |
| **RT-VAL-4** | branch for a variable that is known or absent | ValueError |
| **RT-VAL-5** | invalid branch value (`hyperk=maybe`) | ValueError |
| **RT-VAL-6** | non-contiguous stage values (0 and 2 only) | ValueError |
| **RT-VAL-7** | unlisted BB agent via raw ASP fact | UNSAT |
| **RT-VAL-8** | raw facts missing baseline BP state / statin tier | no model (defaults removed) |
| **RT-VAL-9** | scaling: 0.1 + 0.2, 89.9996, NaN, Inf still rejected; exact values accepted | existing behaviour preserved |
| **RT-ALT-1/2** | ALT 3.0× vs 3.001× ULN (value + ULN, integer comparison) | not triggered / triggered |
| **RT-ALT-3** | ALT > 3× ULN, scenario `hard` | lipid paths 1 |
| **RT-ALT-4** | ALT > 3× ULN, scenario `warn` | lipid paths 10, review flag present |
| **RT-ALT-5** | ALT given without ULN | ValueError |
| **RT-ALT-6** | K72 regardless of ALT scenario | lipid paths 1 |
| **RT-SF-1** | baseline T2 + fenofibrate, `maintain` | SAT; only (2,2,2); review flag |
| **RT-SF-2** | baseline T2 + fenofibrate, `stepdown` | SAT; only (1,1,1); review flag |
| **RT-SF-3** | untreated + fenofibrate (both scenarios) | 4 lipid paths (no escalation to 2) |
| **RT-SF-4** | baseline T1 + fenofibrate | (1,1,1) only; no escalation to 2 |
| **RT-SF-5** | gemfibrozil (any baseline) | (0,0,0) |
| **RT-SF-6** | fibrate unknown, branch gemfibrozil / fenofibrate | 1 / 4 (untreated) |
| **RT-SF-7** | fibrate unknown, no branch | INSUFFICIENT_INFORMATION |
| **RT-SF-8** | untreated + fenofibrate joint (`slow`) | 28,160 preserved |
| **RT-MET-1…6** | eGFR 29.999 / 30 / 44.999 / 45 / 45.001 (naive); 44.999 / 45 (on metformin) | 1 / 1 / 1 / **1** / 6; review flag at 44.999, **no** review flag at 45 (on metformin) |
| **RT-CLK-1…6** | eGFR 15/14.999; loop 200/200.001; K⁺ 3.5/3.499 at eGFR 20 (K⁺ ≤ 5) | eligible/excluded pairs (110/41) |
| **RT-CLK-7** | D state entered from `0` at eGFR < 30 | `CLICK-INITIATION-EXTRAPOLATION` assumption present |
| **RT-CLK-8** | horizon flag at k ≥ 2 retained | present at k = 2, 3; absent at k = 1 |
| **RT-ESC-1…4** | existing Stage-2 / combo counts with complete inputs | 71 / 13 / 17 unchanged |
| **RT-ESC-5** | target 115, SBP0 136, DBP0 80, risk 5 %, eGFR 20, K⁺ 5.5, loop 250 (no dual admissible) | k = 1 state must be `C` (exercises L211; would allow `0` without it) |
| **RT-ESC-6** | `COMBO-DBP-CRITERION-NOT-EVALUATED` warning present whenever combo is evaluated | present |
| **RT-ESC-7** | target missing and unbranched | INSUFFICIENT_INFORMATION |
| **RT-REG-1** | registry: no `clinical_contraindication` with status `source_exists_claim_unverified` or `model_assumption`; `C-HCTZ-CKD`, `C-RAS-HYPERK`, `R-STAT-ALT3X` not in that category | pass |
| **RT-REG-2** | `C-STAT-LIVER-K72` and `R-STAT-ALT3X` present; old `C-STAT-LIVER` retired (recorded as superseded) | pass |
| **RT-REG-3** | every hard rule ID has ≥ 1 test toggling it (coverage table) | pass |
| **RT-REG-4** | every bib key verified (includes `ada2026sec10`) | pass |
| **RT-REG-5** | every registry row has a `decision_id` or `spec` reference | pass |
| **RT-N6-1/2** (only if approved) | dialysis known, eGFR unknown → metformin blocked; dialysis absent → no effect | 1 / branch-dependent |
| **RT-CAND6-1** | pregnant on baseline A → UNSAT retained | UNSAT |

### 5.3 Existing tests whose expectations change because of adopted decisions (not weakening)
| Test | Current expectation | New expectation | Driving decision |
|---|---|---|---|
| `test_metformin_noinit_upper_boundary` | eGFR 45 → 6 sequences | eGFR 45 (naive) → 1 sequence | D-M1-MET-45 |
| `test_statin_prohibited_1_sequence_SPEC` (param `alt_x_uln=3.001`) | hard ban | moved to RT-ALT-3 (`hard`) and RT-ALT-4 (`warn`) | D-M1-ALT-SENS |
| `test_alt_boundary` | ratio input | value + ULN input (RT-ALT-1/2) | D-M1-D3 |
| `test_ckd_hyperk_thiazide_excluded_7_SPEC` (params `loop_dose_unknown`, with or without branch) | unknown → 7 by default | unknown requires branch: `excluded` → 7; no branch → insufficient | D-M1-MISSING, D-M1-D5 |
| `test_click_sensitivity_branch_eligible` | aggregate `click_branch` | per-variable branch `click_loop=eligible` → 24 | D-M1-D5 |
| `test_fenofibrate_caution_4_SPEC` (param `fibrate_unknown`) | unknown → 4 | unknown requires a branch (`fenofibrate` → 4; `gemfibrozil` → 1) | D-M1-D2 |
| `test_statin_no_deescalation` | T2 → T1 forbidden | still forbidden **without** fenofibrate; allowed only in the `stepdown` scenario | D-M1-STATFIB-L3 |
| `test_model_assumptions_are_labelled_as_such`, `test_every_contraindication_has_resolvable_sources` | current categories | new categories (RT-REG-1) | D-M1-HCTZ, D-M1-K |
| `test_profile_facts_rendering`, `test_profile_validation_rejects_bad_input`, and every test constructing an incomplete `PatientProfile` | partial profiles accepted | profiles must declare statuses (helper in `conftest.py`); counts unchanged | D-M1-MISSING |

All canonical-bound assertions (110 + breakdown, 24, 7, 41, 71, 13, 17; 64, 10, 4, 1, 6; joint figures) keep their values.

---

## 6. Documentation changes made in this pass (docs only)
| File | Change |
|---|---|
| `research/clinical/m1_original_D1-D5_N6_definitions.md` | **new**: verbatim archive of D1–D5, N1–N8 and the 8 N6 rows, with provenance |
| `research/clinical/m1_decision_register.md` | **new**: adopted policies |
| `research/phases/phase10_m1_correction_plan.md` | **new**: this plan |
| `research/clinical/m1_candidate_contraindications.md` | erratum prepended (N6 definition, CAND renaming, heading correction); original text kept |
| `research/phases/phase10_m1_report.md`, `phase10_m1_acceptance_audit.md`, `phase10_m1_post_audit_resolution_plan.md` | errata prepended where they misstate D1–D5/N6 or are superseded by decisions; originals kept |
| `research/clinical/clinical_guidelines_and_rules.md` | post-M1 amendment notice prepended (classification changes per register); original text kept |
| `research/HANDOFF.md` | current-phase line updated; post-M1 decision-freeze section added; §5.3 pointer note |
| `research-state.md` | status, decisions log (D-M1-*), readiness, next step |

---

## 7. Approval requested
1. Approve §4 (code changes) as scoped, in particular the exact semantics of the statin/fibrate scenarios (§4.2 item 4) and the physiological range table (§4.1 item 4).
2. Approve or decline the optional N6 item `C-MET-Z992` (dialysis ⇒ eGFR < 30).
3. Approve the N7 stale-figure annotations (phase 9.6.1 §1.4 item 2; phase 9.6 §1.4), which were proposed in the original pre-implementation report.
4. Confirm that the asthma-control spec default is superseded by D-M1-MISSING (conflict C11).
5. Optional: authorise retrieval of blocked guideline texts (user-supplied PDFs) to close EG-01…EG-04, EG-06, EG-07, EG-09, EG-10.

---

## 8. Review amendments (2026-12-05) — prevail over §1–§7 where they conflict
Source: `research/phases/phase10_m1_correction_plan_review.md`. Text above is kept unchanged for the record.
- **CR-1** Statin/fibrate scenarios disjoint: `maintain` = (2,2,2) + review; `stepdown` = mandatory single 2→1 at k=1 then (1,1,1) + review; no re-escalation; one cap constraint (no tier 2 at any k if baseline < 2 ∧ fenofibrate); scenario required only if baseline tier 2 ∧ fenofibrate; statin prohibition dominates. Replaces §4.2-4 formulation.
- **CR-2** ALT: `A > 3*U` on ×1000 integers; ULN unknown → `alt3x` unknown → branch/insufficient; ValueError only if ULN has no status (RT-ALT-5 redefined); `alt_scenario` required only if `alt3x` true.
- **CR-3** K⁺ unknown → single branch `k_band ∈ {lt3_5, 3_5to5_0, gt5_0}` (replaces `hyperk`/`hypok`).
- **CR-4** eGFR bands `gt45`, `30to45` (inclusive 45), `15to30`, `lt15` (replaces `ge45…`).
- **CR-5** Add branch keys `metformin_status`, `diabetic`, `compelling_indication`, `dialysis`; baseline BP state and statin tier must be known; **relevance gating** of unknowns (loop/AKI only if eGFR<30; target only if baseline `0` ∧ SBP0<160; asthma control only if asthma ∧ `bb_use`; fibrate scenario only if fibrate present; ULN only if ALT known).
- **CR-6** Risk unit field `risk10_unit="percent"` required; no fraction heuristic.
- **CR-7** Range table = engineering plausibility bounds on validated values; raw NHANES sentinel codes (e.g. DBP 0 = inaudible) mapped to *unknown* at ingestion (M6).
- **CR-8** Dialysis: separate tri-state input; **no eGFR inference** (§4.2-9 and RT-N6-1/2 withdrawn); independent `R-MET-DIALYSIS` (conditional restriction + MA, evidence U); when dialysis = yes, eGFR-based rules not evaluated from eGFR: CLICK not applicable, HCTZ not admissible (class D disabled → existing 7/41 subgraphs), RAS monitoring flag raised; dialysis + known eGFR ≥ 30 → validation warning. New tests RT-DIA-1…6: dialysis yes/no/unknown(+branch) × diabetic → metformin; dialysis yes + K⁺ ≤5 → 41 BP paths; + K⁺ >5 → 7; dialysis yes + eGFR 35 known → warning, eGFR unused.
- **CR-9** `C-BB-NONSEL-ASTHMA` → `partially_verified` (labels V for propranolol, nadolol, labetalol, carvedilol; timolol ophthalmic only; sotalol no label contraindication → MA note); EG-08 records labetalol label counter-evidence to the cardioselective allowance.
- **CR-10** `C-MET-CKD-NOINIT` → `partially_verified` (inclusive 45 is a model choice).
- **CR-11** Define `combo_evaluated(P) :- baseline_bp_state(P,"0"), sbp0(P,_).` (or branched equivalent).
- **CR-12** Escalation insufficiency relevance-gated; add **RT-ESC-8** (SBP0 165, target unknown → READY, 17 paths).
- Approval items §7 resolved as recommended in the review §1 (A1–A5), pending explicit user authorisation.

