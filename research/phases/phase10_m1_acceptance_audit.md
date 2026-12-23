# Phase 10 — Milestone 1 Acceptance Audit
**Project:** Sec-CARE · **Audit date:** 2026-12-04 · **Type:** audit only. No implementation file was modified. Mutation testing ran on a scratch copy.
**Scope:** every file under `sec_care/` and `tests_seccare/`; registry and evidence; unresolved decisions; project integrity.
> **ERRATUM (2026-12-05).** §7 items 2–3 state that D1–D5 and "N6" are undefined in the repository and that their descriptions are unavailable. They were defined in the pre-implementation inspection report of 2026-12-04 and are archived in `research/clinical/m1_original_D1-D5_N6_definitions.md`. The audit's §9 ("not applied") recommendations have been superseded by the adopted policies in `research/clinical/m1_decision_register.md` and the proposed changes in `phase10_m1_correction_plan.md`. All findings and measurements in this audit remain valid as recorded.

**Auditor's caveat:** the same agent wrote the implementation. To reduce self-confirmation, the checks below re-derive results by methods independent of the implementation: parsing the spec markdown directly, brute-force enumeration, fresh source retrieval, and full mutation of the rule set.

---

## 1. Executive verdict

**Recommendation: ACCEPT Milestone 1 CONDITIONALLY. It is engineering-correct, but the clinical layer is not yet evidence-complete.**

- **Correct:** the graph, every published bound and the scaled-integer semantics.
  - 16 states and 55 edges, identical in the spec table, the `.lp` and `ontology.py`.
  - 110 paths; restricted counts 24/7/41/71/13/17 confirmed by brute force and by Clingo.
  - All joint spaces quoted in the spec reproduced by full Clingo enumeration: 70,400; 422,400; 15,360; 1,536; 28,160; 6,144; 448.
  - 115/115 tests pass from a clean process.
  - 70 of 74 rule statements are killed by the test suite when removed.
- **Not yet acceptable as a validated clinical layer:**
  - Of the 29 registry rules, only 4 are verified against primary text, and 6 have unverified central claims.
  - Three hard constraints are stronger than any accessible source: the ALT > 3× ULN trigger, HCTZ at eGFR < 30, and K⁺ > 5.0.
  - Two silent behaviours: (a) missing-data defaults are asymmetric (permissive when a value is omitted, restrictive when explicitly unknown); (b) an unrecorded fibrate with a high-intensity baseline statin eliminates all trajectories.
- **No critical issue was found.** Six major and ten minor issues are listed in §8.
- **Integrity:** CARE-LG/ is untouched. No M2 components exist. No `git init` was run at `C:\AI_Research`.

The conditions for full acceptance are listed in §10. None of them requires reopening completed research. They are decisions and relabelling, plus an evidence step for the 2025 AHA/ACC thresholds.

---

## 2. Implementation correctness (Audit 1)

### 2.1 Files inspected
| File | Lines | Role |
|---|---|---|
| `sec_care/__init__.py` | 5 | package docstring |
| `sec_care/knowledge/__init__.py` | 7 | re-exports |
| `sec_care/knowledge/ontology.py` | 154 | classes, 16 states, adjacency, BB lists, lipid/lifestyle/glycemic domains |
| `sec_care/knowledge/guidelines.py` | 225 | registry loader/validator, `to_scaled`, `PatientProfile → facts` |
| `sec_care/knowledge/guidelines_validated.csv` | 30 (29 rules) | rule registry |
| `sec_care/knowledge/ddi_matrix.csv` | 5 (4 rows) | DDI table |
| `sec_care/knowledge/references.csv` / `.bib` | 22 / 121 | 21 sources / 11 bib entries |
| `sec_care/rules/rules_temporal.lp` | 245 | temporal ASP program |
| `tests_seccare/conftest.py`, `test_knowledge.py`, `test_rules.py` | 66 / 178 / 347 | tests |

### 2.2 Ontology ↔ Clingo ↔ spec (independent three-way check)
I wrote an independent script (`audit_verify.py` in the session scratchpad) that parses the adjacency table **from the spec markdown** (`clinical_guidelines_and_rules.md` §2.3), the `valid_bp_transition/2` facts **from the `.lp` text**, and `ontology.BP_ADJACENCY`:
- States: 16 / 16 / 16. Edges: 55 / 55 / 55. Spec = LP = Python: **True / True**.
- Every edge preserves classes: **True**. Any state containing both A and B: **False**.
- Class membership (`contains_class/2`) and the 6-sequence glycemic menu are identical between LP and Python. The tests check this through the grounded program.

### 2.3 Constraint inspection (`rules_temporal.lp`)
| Check | Finding |
|---|---|
| Missing conditions | (i) `R-STAT-FENO` does not enforce the spec's TG ≥ 500 mg/dL condition. The fibrate is not an action, so this is recorded only; documented. (ii) `C-RAS-HYPERK` omits the spec's "eGFR ≥ 30" qualifier on purpose (interpretation I-1). (iii) **Unknown beta-blocker agents** are not rejected at ASP level (L173–179 match only listed agents). An unlisted agent proposed via `bb_use/3` in asthma passes. `PatientProfile.validate` rejects it, but raw facts do not. |
| Temporal scope | Class prohibitions (L170), statin (L195/198) and metformin (L182/184/188) constraints apply at k = 1..3. Baseline k = 0 is constrained indirectly because the adjacency preserves classes, so a contraindicated baseline medication → UNSAT. `R-ESCAL-STAGE2/COMBO` correctly apply only at k = 1. Labs (K⁺, eGFR, ALT) are **static patient-level facts**: "temporal" applies to actions only, not to lab trajectories (minor m5). |
| Contradictory rules | No direct contradictions. Two **structural infeasibilities** exist: (a) baseline BP medication that is contraindicated (documented N-6); (b) **baseline high-intensity statin + fenofibrate or unknown fibrate → UNSAT**, because the tier ≤ 1 cap (L198) conflicts with non-de-escalation (L218), whose exemption covers only `statin_prohibited`. Verified by probe: both UNSAT. **(b) was not documented** (major M6). |
| Vacuous / redundant constraints | `C-DUAL-RAS` (L140) is vacuous over the canonical graph by design; the test injects an A+B node, which it blocks. **L211 (combo relaxation to monotherapy) survives mutation.** When combo is triggered by SBP ≥ 160, `R-ESCAL-STAGE2` (L203) plus the graph already force `C`. L211 is non-redundant only when combo fires via `SBP0 > target+20` with target < 120 and no Stage-2 trigger. Not covered by any test (minor m1). Velocity caps (L232–233) are vacuous for a stage whose predecessor value is missing (minor m4). |
| Defaults | L105/L107 defaults (baseline `"0"`, statin tier 0) are unreachable from Python, because `to_facts()` always emits them; mutants survive (minor m2). |

### 2.4 Scaled-integer arithmetic
- Every continuous threshold in the `.lp` is an integer ×1000 (L125–134, 154–157, 191, 229–234). No float appears in the program.
- `to_scaled` uses `Decimal(str(x))` and **refuses** values with more than 3 decimal places, NaN and Inf (tested). 0.1 + 0.2 is correctly rejected.
- Strictness matches the spec: K⁺ `> 5000`; eGFR `< 30000`; eGFR `< 15000`; loop `> 200000`; ALT `> 3000`; SBP `>= 140000`; risk `>= 10000`; SBP0 `>= 160000`; `> T+20000`; floors `<` (so equality is allowed); velocity `> 25000/15000` on `|Δ|`.
- Not validated: physiological ranges (negative eGFR is accepted) and units (a risk given as the fraction 0.10 silently becomes 0.1 %, so no Stage-2 trigger fires). Minor m3.

### 2.5 Test coverage of valid and invalid cases
- Every spec bound is tested, together with exact boundary pairs: K⁺ 5.0/5.001; eGFR 30/29.999 and 15/14.999; loop 200/200.001; ALT 3.0/3.001; SBP 90/89.999; drop 25/25.001; DBP 60/59.999 and 15/15.001; BMI 18.5/18.499; HbA1c 6.5/6.499; eGFR 45; SBP0 139.999/150 vs 150.001; risk 9.999/10.
- Invalid-input tests: bad state, tier, branch, BB agent, stage key, pid; float rounding refusal.
- **Mutation sweep (74 statements removed one at a time, on a copy): 70 killed, 4 survived** (L105, L106, L107, L211; explained above).
- Gaps:
  - No test for missing-data behaviour (omitted eGFR, K⁺ or loop dose).
  - No test for baseline tier 2 + fibrate.
  - No test that the metformin review flag is absent at eGFR ≥ 45.
  - No test for contradictory inputs.

### 2.6 Clean-process test run
Command: `env -u PYTHONPATH .venv-seccare/Scripts/python.exe -B -m pytest tests_seccare -p no:cacheprovider -q`. No bytecode writing, no cache provider, fresh interpreter.
Result: **115 passed, 0 failed, 0 skipped, 0 errors (8.83 s)**: 39 in `test_knowledge.py`, 76 in `test_rules.py`. Also re-run inside the mutation harness on the copy: 115 passed.

---

## 3. Mathematical verification (independent)

| Quantity | Spec | Brute force (spec-parsed graph, class-rule-derived admissible sets) | Clingo (fresh Control) |
|---|---|---|---|
| BP paths, untreated | 110 | 110 (39/11/11/16/16/3/3/3/3/5) | 110 |
| Baseline `A` | 24 | 24 | 24 |
| Hyperkalemia (no A/B) | 24 | 24 | 24 |
| eGFR < 30 + hyperK + thiazide excluded | 7 | 7 | 7 |
| eGFR < 30 + K⁺ ≤ 5 + thiazide excluded | 41 | 41 | 41 |
| `R-ESCAL-STAGE2` | 71 | 71 | 71 |
| `R-ESCAL-STAGE2` + hyperK | 13 | 13 | 13 |
| `R-ESCAL-COMBO` | 17 | 17 | 17 |
| Joint non-diabetic (64×10×110×1) | 70,400 | — | **70,400** |
| Joint diabetic (×6) | 422,400 | — | **422,400** |
| Joint hyperK | 15,360 | — | 15,360 |
| Joint hyperK + gemfibrozil | 1,536 | — | 1,536 |
| Joint fenofibrate | 28,160 | — | 28,160 |
| Joint baseline A + statin Tier 1 | 6,144 | — | 6,144 |
| Joint eGFR<30 + hyperK + thiazide-excl + gemfibrozil | 448 | — | 448 |

The brute-force restricted sets were derived from the **class rules**, not from the spec's lists. For example, hyperK = all states without A or B. They reproduce the spec's admissible-state lists exactly. The joint-space checks are verification only; no planner was written (the products are Milestone 3 deliverables).

---

## 4. Rule-by-rule evidence audit (Audit 2): all 29 registry entries

Legend for the recommendation column: **H** = retain as a hard constraint; **C** = should be conditional (flag, or sensitivity branch with explicit justification); **MA** = model assumption. "Supports?" means: does the source text I actually read support the **encoded condition** (not merely the topic)?

### 4.1 Blood-pressure domain
| # | Rule (registry class) | Encoded condition (`.lp` line) | Source(s) read | Supports the encoded condition? | Registry status | Applicability / limitations | Rec. |
|---|---|---|---|---|---|---|---|
| 1 | **C-DUAL-RAS** (clinical contraindication) | No state with ACEi ∧ ARB, any k (L140) | ONTARGET abstract (PMID 18378520); ALTITUDE abstract (PMID 23121378) | **Yes, for harm without benefit**: combination RR 0.99 vs ramipril, with more hypotensive symptoms, syncope and renal dysfunction. ALTITUDE is aliskiren + ACEi/ARB (indirect). The spec's "severe hyperkalemia … dialysis" is not stated in the ONTARGET abstract. | partially_verified (correct) | Population: vascular disease / high-risk diabetes. Vacuous over the canonical graph (no A+B node). | **H** |
| 2 | **C-RAS-HYPERK** (clinical contraindication) | K⁺ > 5000 → forbid A, B at **any eGFR** (L125, L143–144) | 2025 AHA/ACC guideline: full text **not accessible** (403); abstract has no thresholds. ACEi/ARB labels re-checked (lisinopril set_id 021831ab-…; losartan set_id 021cd76a-…). | **Not supported by accessible text.** Labels say "Serum potassium should be monitored periodically"; hyperkalemia is a warning, **not a contraindication**, and there is no 5.0 threshold. The eGFR-independence is an implementation interpretation (I-1) needed to reproduce the spec counts. | source_exists_claim_unverified (correct) | Strongly prunes paths (110 → 24). A single static K⁺ value is assumed. | **C**: keep only with explicit labelling as a spec safety bound, or obtain the guideline text (Major M3) |
| 3 | **C-ACE-PREG** (clinical contraindication) | pregnant → forbid A, B (L147–148) | Lisinopril and losartan boxed warnings (openFDA) | **Yes**: "WARNING: FETAL TOXICITY When pregnancy is detected, discontinue … as soon as possible." | verified_primary_text (correct) | Pregnant on baseline ACEi/ARB → UNSAT (no switch edges; N-6). | **H** |
| 4 | **C-HCTZ-CKD** (clinical contraindication) | eGFR < 30 → `hctz` agent blocked (L151) | Thiazide label text (combination product; single-agent label not retrieved) | **No as a contraindication.** The label says "Thiazides should be used with caution in severe renal disease." The spec's efficacy-loss rationale has no cited source. | partially_verified, **but the category overstates the evidence** | Combined with R-CHLOR-CLICK, it determines class-D availability at eGFR < 30. | **C / MA**: reclassify as conditional restriction + model assumption (Major M2) |
| 5 | **R-CHLOR-CLICK** (conditional restriction) | eGFR < 30: chlorthalidone allowed iff not (eGFR < 15 ∨ loop > 200 mg ∨ AKI flag ∨ K⁺ < 3.5 ∨ (loop unknown ∧ ¬branch eligible)) (L154–166) | CLICK full text (PMC9119310), re-read this audit | **Partly.** Supported: eligibility "estimated GFR 15 to <30"; exclusion ">200 mg furosemide daily or >100 mg torsemide"; 12-week horizon; dose 12.5→50 mg. **Not CLICK criteria:** K⁺ < 3.5 (CLICK held titration at K⁺ < 3.0 only); the AKI flag (CLICK reported reversible creatinine rises and AKI events 41 % vs 13 %; not an exclusion). **Population:** all but 2 patients were on ACEi/ARB/β-blocker (mean 3.4 drugs); ambulatory BP ≥ 160/100 excluded; prior thiazide within 12 weeks excluded. | partially_verified (correct) | Initiation from untreated `0`, combination with R-ESCAL-COMBO (≥ 160), and use at k ≥ 2 are extrapolations (k ≥ 2 is flagged; initiation from `0` is not). Missing-dose handling: see §6. | **C** (as encoded), but fix the missing-data asymmetry (Major M5) |
| 6 | **R-BB-FIRSTLINE** (structural) | `bb_use` requires compelling indication (L175); no BB in graph | Cochrane review abstract (PMID 28107561) | **Yes, for "inferior as initial therapy"**: "These beta-blocker effects are inferior to those of other antihypertensive drugs" (mostly atenolol, high risk of bias). The insulin and lipid claims are not supported by the abstract. | partially_verified (correct) | Inactive in M1 (no `bb_use` producer). | **H** (structural) |
| 7 | **C-BB-NONSEL-ASTHMA** (clinical contraindication) | `bb_use` of a listed non-selective agent ∧ asthma (L173) | GINA 2024 and 2025 guideline: **not accessed** | **Not verified.** | source_exists_claim_unverified (correct; GINA existence itself not verified) | Inactive in M1. Unlisted agents not rejected in ASP (minor m3). | **H** (conservative, no pathway impact), pending source |
| 8 | **R-BB-CARDIOSEL-ASTHMA** (conditional + MA) | cardioselective ∧ asthma ∧ uncontrolled → forbidden; else review flag (L178–179) | Not accessed | **Not verified.** | source_exists_claim_unverified (correct) | "Uncontrolled assumed absent unless flagged" is a permissive default. | **C** |
| 9 | **R-ESCAL-STAGE2** (conditional) | SBP0 ≥ 140 ∨ DBP0 ≥ 90 ∨ risk ≥ 10 % → no `0` at k = 1 (L130–132, L203–204) | 2025 guideline: not accessible; abstract has no thresholds | **Not verified.** Whether the 2025 guideline's risk gate is PCE ≥ 10 % or PREVENT-based (and its value) is **unknown**. Note D-P9.2-PREVENT retained PCE as oracle; the risk value fed here must be on the scale the threshold assumes. | source_exists_claim_unverified (correct) | 110 → 71. Omitted SBP0/DBP0/risk → rule silently inactive (permissive). | **C**, retain as spec pending guideline verification (Major M4) |
| 10 | **R-ESCAL-COMBO** (conditional) | naive ∧ (SBP0 ≥ 160 ∨ SBP0 > target+20) → dual at k = 1, else standard mono (L133–134, L208–212) | 2025 guideline: not accessible | **Not verified.** No DBP criterion is encoded (the spec gives none). CLICK excluded ≥ 160/100. | source_exists_claim_unverified (correct) | 110 → 17. L211 untested/redundant (minor m1). `target_sbp` has no default. | **C**, pending verification (Major M4) |
| 11 | **R-STAGE1-ENTRY** (structural) | adjacency from `0` excludes double/triple | none cited | n/a: spec design rule | model_assumption (correct) | — | **MA/H** (structural) |
| 12 | **R-CLASS-PERSIST** (structural) | no edge drops a class | none | n/a | model_assumption (correct) | Causes the N-6 UNSAT behaviour. | **MA/H** (structural) |
| 13 | **FLAG-RAS-CKD-MONITOR** (review flag) | eGFR < 30 ∧ state has A or B → review (L224–225) | Spec Case 4c; labels re-checked | Consistent with the labels: lisinopril "CrCl > 10 and < 30: halve usual initial dose"; "Monitor renal function". That is dose adjustment, not prohibition. CLICK patients were mostly on RAS at eGFR 15–< 30. | model_assumption | Informational. | **C** (flag) |
| 14 | **R-BP-FLOOR-S** (MA) | supplied SBP_k ≥ 90, k = 1..3 (L229) | none | n/a | model_assumption (correct) | Acts only on supplied values; no values are produced in M1. | **MA** |
| 15 | **SBP-WARN-100** (MA) | warning if SBP_k < 100 (L230) | none | n/a | model_assumption | — | **MA** |
| 16 | **R-BP-FLOOR-D** (MA) | DBP_k ≥ 60 (L231) | CLARIFY abstract (PMID 27590221) | **Association only**: DBP 60–69 HR 1.41; < 60 HR 2.01, in hypertensive patients with **stable CAD** (observational). | partially_verified (correct) | Generalisation to primary prevention is an assumption. | **MA** |
| 17 | **R-VEL-SBP** (MA) | \|ΔSBP\| ≤ 25 per stage (L232) | SPRINT record only | **No**: SPRINT does not state a velocity cap. | model_assumption (correct) | Caps rises as well as falls (matches spec "\|Δ\|"); vacuous if a stage value is missing (m4). | **MA** |
| 18 | **R-VEL-DBP** (MA) | \|ΔDBP\| ≤ 15 (L233) | SPRINT record only | **No** | model_assumption (correct) | As #17. | **MA** |

### 4.2 Glycemic domain
| # | Rule | Encoded condition | Source(s) read | Supports? | Status | Applicability / limitations | Rec. |
|---|---|---|---|---|---|---|---|
| 19 | **C-MET-CKD-CONTRA** (clinical contraindication) | eGFR < 30 → no metformin tier, k = 1..3 (L126, L182) | Metformin label (openFDA set_id 011de1a5-…; cross-check 014f2a32-…) | **Yes**: "contraindicated in patients with an eGFR below 30"; "Discontinue … if eGFR later falls below 30". | verified_primary_text (correct) | Omitted eGFR → rule inactive (permissive; §6). | **H** |
| 20 | **C-MET-CKD-NOINIT** (conditional) | 30 ≤ eGFR < 45 ∧ ¬on_metformin → no metformin (L127, L184) | Same label | **Yes**: "Initiation … in patients with an eGFR between 30 to 45 … is not recommended". The strict upper bound < 45 is an interpretation (I-2). | verified_primary_text (correct) | Removes all Met-containing sequences (SGLT2i/GLP-1 RA exist only in combination with metformin in the spec menu). | **C** (label: "not recommended") — encoded as a hard block on initiation, which matches the spec |
| 21 | **R-MET-CKD-CONT** (conditional + MA) | 30 ≤ eGFR < 45 ∧ on_metformin → review flag (L186) | Same label | **Yes**: "whose eGFR later falls below 45 …, assess the benefit risk of continuing therapy". | verified_primary_text (correct) | Sequences for a patient already on metformin are not defined by the spec (all 6 remain). | **C** (flag) |
| 22 | **R-GLYC-NONDIAB** (structural) | ¬diabetic → no metformin tier (L128–129, L188) | none (D-P9.6.1-GLYC) | n/a: scope decision | model_assumption (correct) | HbA1c ≥ 6.5 or diagnosis. | **MA/H** |
| 23 | **R-HBA1C-NOFLOOR** (structural) | no constraint | ADA 2026 Sec. 9: record only (text 403) | **Not verified** | source_exists_claim_unverified (correct) | — | n/a |

### 4.3 Lipid and lifestyle domains
| # | Rule | Encoded condition | Source(s) read | Supports? | Status | Applicability / limitations | Rec. |
|---|---|---|---|---|---|---|---|
| 24 | **C-STAT-LIVER** (clinical contraindication) | ALT > 3000 (×ULN×1000) ∨ acute hepatic failure → all statin tiers 0 (L191–192, L195) | Atorvastatin and rosuvastatin labels; 2018 guideline **Executive Summary** (PMC7403606) | **K72 trigger: yes** (labels: "Acute liver failure or decompensated cirrhosis"). **ALT > 3× ULN trigger: no.** Labels report "Persistent increases to more than three times the ULN in serum transaminases have occurred in approximately 0.…%" as an adverse finding. The Executive Summary lists "Transaminase elevation 3x ULN — Infrequent" among adverse effects. Neither makes it a contraindication. Full guideline not accessible. | partially_verified (correct), but the ALT trigger is **mis-classified as hard** | ALT ≥ 3.001× ULN collapses lipid paths 10 → 1. | K72: **H**. ALT: **C** (review flag / sensitivity), or provide a source (Major M1) |
| 25 | **DDI-STAT-GEM** (clinical contraindication) | on_gemfibrozil → statin tiers 0 (L194–195) | Rosuvastatin and atorvastatin labels; gemfibrozil label | **Yes, as an avoidance rule**: rosuvastatin "Avoid concomitant use of gemfibrozil"; atorvastatin "… not recommended"; gemfibrozil label contraindicates the simvastatin combination only. The spec's "Class III: Harm" is not verified. | partially_verified (correct) | Model direction: gemfibrozil is kept and statins are disabled; the alternative (switching the fibrate) is not modelled. | **H** (conservative, label-consistent) |
| 26 | **R-STAT-FENO** (conditional + MA) | fenofibrate ∨ fibrate_unknown → tier ≤ 1, plus review (L135–136, L198–199) | Rosuvastatin label | **Caution only**: "Consider if the benefit of using fibrates concomitantly with rosuvastatin outweighs the increased risk of myopathy and rhabdomyolysis". The tier-1 cap is a model assumption. The spec's Class IIb is not verified. TG ≥ 500 not enforced. | partially_verified (correct) | **Baseline tier-2 statin + fenofibrate/unknown fibrate → UNSAT** (Major M6). The unknown-fibrate branch is ambiguous in the spec (N-5). | **C** (as encoded), but fix the UNSAT interaction |
| 27 | **R-STAT-MONO** (conditional) | tier_k ≥ tier_{k−1} unless statin_prohibited (L218) | none | n/a | model_assumption (correct) | Exemption omits the fenofibrate cap → M6. | **MA/H** |
| 28 | **R-LIFE-PERSIST** (conditional) | life_on(k−1) → life_on(k) (L215) | none | n/a | model_assumption (correct) | — | **MA/H** |
| 29 | **R-BMI-FLOOR** (MA) | supplied BMI_k ≥ 18.5 (L234) | WHO TRS 854: not accessed | **Not verified** (existence not checked) | model_assumption (correct) | — | **MA** |

**Status tally (registry, re-checked):** 4 verified_primary_text (C-ACE-PREG and the three metformin rules); 8 partially_verified; 6 source_exists_claim_unverified; 11 model_assumption. No rule is labelled "verified" on citation existence alone. **Two categories overstate the evidence and should be relabelled:** C-HCTZ-CKD, and the ALT trigger of C-STAT-LIVER.

### 4.4 Focus items
- **ALT > 3× ULN:** not supported as a contraindication by any accessible source. It is encoded as hard → Major M1.
- **HCTZ below eGFR 30:** label = "caution"; the spec rationale is unsourced → Major M2.
- **Chlorthalidone and CLICK:** eGFR band and loop cutoff are verified. K⁺ < 3.5 and AKI are model assumptions (correctly labelled). Initiation from untreated is not flagged as an extrapolation (only k ≥ 2 is) → minor m8.
- **Missing loop-diuretic dose:** inconsistent (see §6) → Major M5.
- **K⁺ > 5.0:** unsourced; labels say "monitor" → Major M3.
- **ACEi/ARB across eGFR categories:**
  - eGFR ≥ 30: allowed unless K⁺ > 5 or pregnancy.
  - eGFR < 30: allowed, with the FLAG-RAS-CKD-MONITOR review flag, unless K⁺ > 5 (I-1).
  - Labels (dose adjustment at CrCl 10–30) and CLICK (background RAS) are consistent with *permitting* RAS at eGFR < 30.
  - The I-1 extension (hyperkalemia ban at eGFR < 30) is required by the spec's own counts, but the spec's rule text says eGFR ≥ 30. This internal spec inconsistency should be confirmed.
- **Statin–fibrate:** gemfibrozil = hard avoidance (label-consistent); fenofibrate = caution, with the tier cap as a model assumption. The tier-2 baseline interaction → M6.
- **Stage 2 and initial combination thresholds:** unverifiable with the sources available → Major M4.

---

## 5. Deviations from the approved specification (Audit 3.4)
| ID | Deviation | Spec text | Implementation | Impact |
|---|---|---|---|---|
| I-1 | C-RAS-HYPERK eGFR scope | "K⁺ > 5.0 with eGFR ≥ 30" | K⁺ > 5.0 at any eGFR | Required to reproduce the spec's own 24/7/13 for eGFR < 30 → spec internally inconsistent; implementation follows the counts |
| I-2 | Metformin no-init band | "eGFR 30–45" | 30 ≤ eGFR < 45 | eGFR = 45.000 → initiation allowed |
| I-3 | Combo applicability | "Stage 1 therapy initiates…" | only if baseline `0` | Treated baselines unaffected |
| I-4 | Combo relaxation | "maximally permitted monotherapy" | any admissible standard monotherapy | Equivalent in all reachable cases (only `C` can remain) |
| I-5 | Missing CLICK data | "evaluates … under both sensitivity branches" | explicit `loop_dose_unknown` → excluded unless branch = eligible; **omitted dose → eligible** | Both-branch evaluation is left to the caller; asymmetric (M5) |
| I-6 | CLICK K⁺ < 3.5 / AKI | listed as CLICK conditions | classified as model assumptions | Classification only |
| I-7 | Floors scope | "SBP_k ≥ 90 across all stages" | k = 1..3 (baseline exempt) | Baseline SBP < 90 is not UNSAT |
| I-8 | Statin de-escalation | "impermissible without documented adverse events" | exemption only for statin_prohibited | Fenofibrate cap not exempt → M6 |
| I-9 | New rule IDs | — | 10 IDs created | Naming only |
| D-a | Weak constraints | spec §5 "Optimization Preferences" | not encoded (no weights given) | Deferred |
| D-b | BB rules | spec §3 | act only on `bb_use/3` input facts | Inactive in M1 |
| D-c | Extra files | HANDOFF §7 list | `references.csv/.bib`, `conftest.py`, requirements files, 2 docs | Additive |

---

## 6. Missing-data defaults (Audit 3.5)
Probed with fresh Clingo controls:

| Input situation | Behaviour | Pathways eliminated? |
|---|---|---|
| `loop_dose_unknown=True`, no branch (eGFR 20, K⁺ 4.5) | CLICK-excluded → 41 paths | **Yes: eliminates D pathways** (vs 110 if eligible). Spec asks for both branches. |
| Loop dose **omitted** (`None`, unknown flag not set) (eGFR 20, K⁺ 4.5) | treated as "no loop diuretic" → eligible → 110 | No, but **silently permissive**, and inconsistent with the row above |
| Loop dose 100 mg **and** `loop_dose_unknown` both set | unknown wins → 41 | Yes (contradictory input not rejected) |
| `click_branch=eligible` without `loop_dose_unknown`, loop 250 | branch ignored → 41 | Correct, but silent |
| Potassium **omitted** (eGFR 20) | no hyperK, no hypoK exclusion → 110 | No: **permissive** (A/B and chlorthalidone allowed without a potassium value) |
| eGFR **omitted**, diabetic | metformin rules inactive → 6 sequences | No: **permissive** |
| SBP0/DBP0/risk **omitted** | escalation rules inactive | No: permissive (allows deferral) |
| `fibrate_unknown` + baseline tier-2 statin | **UNSAT** | **Yes: all trajectories** |
| `fibrate_unknown` (baseline tier 0/1) | tier ≤ 1 | Yes: high-intensity paths (10 → 4) |
| Asthma control unknown | treated as controlled | No: permissive (spec-mandated) |
| Baseline BP state / statin tier omitted | `"0"` / tier 0 (ASP defaults; Python always supplies values) | No |

Conclusion: there are **two pathway-eliminating defaults** (explicit-unknown loop dose; unknown fibrate, including the total-UNSAT case) and **several silently permissive omissions** (K⁺, eGFR, loop dose, BP/risk). For a safety layer, omitted safety-critical labs should not silently mean "normal". This needs an explicit missing-data policy (M5).

---

## 7. Unresolved decisions (Audit 3)
1. **`m1_candidate_contraindications.md` reviewed.**
   - **No candidate item was silently encoded.** A grep for intolerance, rhabdomyolysis, cirrhosis, angioedema, renal-artery, gout and hyponatremia terms in `sec_care/` and `tests_seccare/` finds nothing (the only hit is the comment on the AKI flag). K⁺ < 3.5 is confined to eGFR < 30 (L157); N-4 (eGFR ≥ 30) is not encoded.
   - **Documentation defect (minor m9):** §2 is headed "None of the items … are encoded", but N-3 (ALT trigger) and N-5 (unknown fibrate → caution) describe spec rules that **are** encoded as specified, and N-6 describes resulting behaviour. These are not additions, but the heading is misleading.
2. **D1–D5:** no artefact in `research/`, `research-state.md`, `sec_care/` or `tests_seccare/` defines them. Their descriptions are **unavailable** and are not invented here. Nothing in M1 depends on them.
3. **"N6":** likewise undefined in the repository. The N-1…N-6 list is a substitute built from the spec text and the verification findings.
4. **Interpretations differing from spec:** §5 (I-1…I-9, D-a…D-c).
5. **Newly identified in this audit (not in the M1 report):** M6 (statin tier-2 + fibrate UNSAT); the missing-data asymmetry (M5); L211 redundancy; label-level ACEi/ARB contraindications outside the spec (angioedema history, aliskiren co-administration in diabetes, neprilysin-inhibitor co-administration). The last group is recorded **for decision only and is not encoded**.

---

## 8. Issues register

### Critical
None. All counts are correct, no clinical rule is weaker than specified, and integrity is intact.

### Major
| ID | Issue | Evidence | Effect |
|---|---|---|---|
| **M1** | ALT > 3× ULN encoded as a hard statin contraindication without supporting source | labels and the 2018 Executive Summary treat it as an adverse finding | Removes all statin paths (10 → 1) for affected patients on an unsupported basis |
| **M2** | C-HCTZ-CKD registered as `clinical_contraindication` | label says "use with caution in severe renal disease" | Evidence class overstated (logic matches the spec) |
| **M3** | C-RAS-HYPERK (K⁺ > 5.0) hard; threshold unsourced; any-eGFR interpretation | labels: "monitor serum potassium"; guideline inaccessible | Strong pruning (110 → 24) on an unverified threshold; spec text vs spec counts inconsistent |
| **M4** | R-ESCAL-STAGE2 / R-ESCAL-COMBO thresholds unverified; risk-score basis (PCE 10 % vs 2025 approach) unknown | guideline full text 403; abstract lacks thresholds | Core escalation logic rests on unverified thresholds |
| **M5** | Missing-data asymmetry | §6 probes | Omitted K⁺/eGFR/loop dose silently treated as normal; explicit-unknown loop dose silently excludes D; spec's "both branches" not enforced |
| **M6** | Baseline high-intensity statin + fenofibrate / unknown fibrate → UNSAT | probe: both UNSAT | All trajectories eliminated; undocumented |

### Minor
| ID | Issue |
|---|---|
| m1 | L211 (combo → monotherapy relaxation) survives mutation; redundant unless target_sbp < 120 |
| m2 | ASP default rules L105–107 untested (unreachable through `PatientProfile`) |
| m3 | Input validation: no physiological ranges (negative eGFR accepted), no unit guard (risk 0.10 = 0.1 %), contradictory loop inputs accepted, unlisted BB agents pass at ASP level |
| m4 | Velocity caps unchecked when an intermediate stage value is missing |
| m5 | Lab values are static across stages (K⁺/eGFR changes after RAS/diuretic start are not represented) |
| m6 | Registry ↔ program test checks rule-ID presence in text, not semantics |
| m7 | `ada2026sec10` not run through citation-verification; the 2025 guideline has ≥ 3 Circulation errata plus Hypertension corrections, none reviewed |
| m8 | CLICK extrapolation flag covers k ≥ 2 only; initiation from untreated `0` (outside the CLICK population) is not flagged |
| m9 | `m1_candidate_contraindications.md` §2 heading says nothing listed is encoded, but N-3/N-5 are spec rules that are encoded |
| m10 | Test gaps: missing-data behaviour, tier-2 + fibrate, absence of the metformin flag at eGFR ≥ 45 |

---

## 9. Recommended corrections (not applied: audit only; each needs authorisation)
1. **M1:** Split `C-STAT-LIVER` into `C-STAT-LIVER-K72` (hard, label-verified) and `R-STAT-ALT3X` (review flag or sensitivity branch), unless a primary source for a hard ALT contraindication is supplied.
2. **M2:** Reclassify `C-HCTZ-CKD` as `conditional_restriction+model_assumption` in the registry (logic unchanged).
3. **M3/M4:** Obtain the 2025 AHA/ACC guideline text through user or institutional access. Verify the K⁺ threshold, the Stage-2 / risk-gate definition and the initial-combination threshold, and review the published corrections. Until then, label these three rules "spec safety bound (unverified)" and run sensitivity branches. Confirm interpretation I-1 (spec text vs counts).
4. **M5:** Define an explicit missing-data policy. Suggested: omitted safety-critical labs (K⁺, eGFR) → explicit `*_unknown` facts with a required sensitivity branch, so absence never silently means normal. Treat an omitted loop dose at eGFR < 30 the same as an explicit unknown. Reject contradictory inputs in `PatientProfile.validate`.
5. **M6:** Decide the intended behaviour for a baseline high-intensity statin with fenofibrate. Options: exempt R-STAT-MONO for the fenofibrate cap, flag for review, or accept UNSAT and document it. Add a test for it.
6. **Minor:**
   - Add a test for L211 with target < 120, or remove L211 as redundant (spec-design decision).
   - Add range and unit validation.
   - Constrain `bb_use` to listed agents at ASP level.
   - Flag CLICK initiation from `0`.
   - Correct the §2 heading in the candidates document.
   - Run citation-verification on `ada2026sec10`.

---

## 10. Explicit M1 acceptance recommendation

**Conditionally accept Milestone 1.**
- **Accept now:** ontology, graph, ASP encoding of the specified rules, scaled-integer semantics and the test suite. Every published combinatorial bound is reproduced independently; tests are deterministic and pass from a clean process.
- **Conditions before relying on the rule layer for recourse generation (required before Milestone 4 and Milestone 6, and recommended before Milestone 2):**
  1. User decisions on M1, M3/M4 evidence handling, M5 and M6.
  2. Registry relabelling for M2 and the ALT trigger.
  3. D1–D5 and the N-1…N-6 decisions.
- None of the conditions changes the canonical bounds unless the user chooses to amend the graph (N-6) or demote hard rules.
- **Milestone 2 has not been started and should not start until the user reviews this audit.**

---

## 11. Project integrity (Audit 4)
| Check | Command | Result |
|---|---|---|
| CARE-LG status | `git -C C:/AI_Research/CARE-LG status --porcelain=v1 --branch` | `## main...origin/main` (no entries) |
| CARE-LG HEAD | `git -C C:/AI_Research/CARE-LG rev-parse HEAD` | `4de18189c7c173d5439c92069d18ef4dc67da968` |
| Last commit | `git -C C:/AI_Research/CARE-LG log -1 --format="%H %ci %s"` | `4de1818… 2026-10-31 20:25:50 +0530 update files` |
| Human-readable status | `git -C C:/AI_Research/CARE-LG status` | "Your branch is up to date with 'origin/main'. nothing to commit, working tree clean" |
| Ignored-file changes | `git -C CARE-LG status --ignored --porcelain` | 0 entries |
| Files modified today in CARE-LG (excl. `.git`) | `find CARE-LG -path CARE-LG/.git -prune -o -type f -newermt "2026-12-04 00:00" -print` | none |
| No repo at root | `test -e C:/AI_Research/.git`; `git -C C:/AI_Research/research rev-parse --show-toplevel` | no `.git`; "fatal: not a git repository" |
| No M2 components | directory listing + grep for simulation/SCM/efficacy/Law/STELLAR/Wald/AR(1)/planner/numpy | only `sec_care/knowledge`, `sec_care/rules`; matches are disclaimer comments only |

## 12. Audit artefacts
These are scratch files in the session scratchpad (not project deliverables):
- `audit_verify.py`: three-way graph check, brute-force paths, joint spaces, edge-case probes.
- `mutation_sweep.py` and `mutation_out.txt`: 74-statement mutation sweep on a copy.
- `pubmed_records.json`, `click_pmc.xml`, and the openFDA queries recorded with set_ids in `references.csv`.
