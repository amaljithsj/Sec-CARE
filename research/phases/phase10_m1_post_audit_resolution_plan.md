# Phase 10 — Milestone 1 Post-Audit Resolution Plan
**Project:** Sec-CARE · **Date:** 2026-12-04 · **Type:** audit and planning only.
**Input:** `research/phases/phase10_m1_acceptance_audit.md`
**State while preparing this plan:**
- No implementation, test, graph-edge or clinical-rule file was modified (verified: 0 files under `sec_care/` or `tests_seccare/` newer than the M1 report).
- 115/115 tests still pass.
- M2 not started. CARE-LG untouched (§11).

> **STATUS NOTE (2026-12-05).** The options and recommendations in this plan were decided by the project lead on 2026-12-05. See `research/clinical/m1_decision_register.md`. Where this plan recommended something different, the register prevails. Examples: §3 asthma-control default (now must branch); §12 D2 default (no default: branch or insufficient information); the N3 boundary (inclusive ≤ 45 adopted). Approved changes are specified in `phase10_m1_correction_plan.md`.

> **Correction to earlier reports (important).** The M1 report, the acceptance audit and `m1_candidate_contraindications.md` all stated that "D1–D5" and "N6" exist nowhere. That was wrong. They were defined in an **earlier Claude Code session for this project** (transcript `~/.claude/projects/C--AI-Research/fed9d76d-11e0-4861-8cd5-f75b23daae27.jsonl`, assistant message at 2026-12-04T15:58:40Z, "Sec-CARE: pre-implementation inspection report"). They were never written into `research/`. They are recovered verbatim in §8. Consequences:
> 1. My "N-1…N-6" list is **not** the N6 list.
> 2. Several M1 choices deviate from defaults that report announced (§9).

---

## 0. Summary of proposed resolutions
| Finding | Class of fix | Changes canonical bounds? | Approval needed |
|---|---|---|---|
| M1 ALT > 3× ULN hard ban | Evidence-supported correction (split rule; demote ALT trigger) + model-assumption choice | No (affects only patients with ALT > 3× ULN) | Yes: clinical choice |
| M2 HCTZ classification | Evidence-supported **relabelling** (logic unchanged) | No | Yes: registry change |
| M3 K⁺ > 5.0 hard ban, eGFR scope | Evidence gap: retain as spec, relabel as unverified spec bound; obtain sources | No (unless demoted) | Yes |
| M4 Stage-2 / combo thresholds | Evidence gap: obtain the 2025 guideline + corrections | No (unless thresholds change) | Yes |
| M5 Missing-data asymmetry | Model-assumption policy + input-contract change | Per-branch counts unchanged; adds explicit branches | Yes |
| M6 Statin tier-2 + fenofibrate dead end | Model assumption (cap semantics) or action-space change | No for the canonical untreated spaces; changes baseline-tier-2 + fibrate cases (0 → ≥1) | Yes |

---

## 1. Finding-to-artefact map (Task 1)

| Finding | Implementation (file:line) | Registry rows | Tests directly affected | Research specification |
|---|---|---|---|---|
| **M1** ALT trigger | `rules_temporal.lp:191` (`statin_prohibited` from `alt_x_uln > 3000`), `:195`; `guidelines.py:136` (`alt_x_uln`), `:187` | `C-STAT-LIVER` (row 15) | `test_rules.py:254` `test_statin_prohibited_1_sequence_SPEC` (param `alt_x_uln=3.001`), `:260` `test_alt_boundary` | `clinical_guidelines_and_rules.md:135`; §5 table `:162` |
| **M2** HCTZ | `rules_temporal.lp:150–151` (`agent_blocked(P,hctz)`), `:164–165`; `ontology.py` `D_AGENTS`, `EXAMPLE_AGENTS[THIAZIDE]` | `C-HCTZ-CKD` (row 5) | none on the category; logic covered by `test_rules.py:139` (7), `:155` (41), `:168` | `clinical_guidelines_and_rules.md:129`; `RECONCILIATION_REPORT.md:35`; §5 `:162` |
| **M3** K⁺ / RAS | `rules_temporal.lp:125`, `:142–144`, `:169–170`, `:224–225` (RAS CKD flag); `guidelines.py:130` | `C-RAS-HYPERK` (row 3), `FLAG-RAS-CKD-MONITOR` | `test_rules.py:101`, `:107`, `:126`, `:139`, `:192`, `:209`; `test_knowledge.py:72` (graph bounds 24/7/13) | `clinical_guidelines_and_rules.md:126`; `RECONCILIATION_REPORT.md:34, 44–49`; `action_space_combinatorics.md:128–137` |
| **M4** escalation | `rules_temporal.lp:130–134`, `:203–212`; `guidelines.py:131–134` | `R-ESCAL-STAGE2` (18), `R-ESCAL-COMBO` (19) | `test_rules.py:184`, `:188`, `:192`, `:198`, `:204`, `:209`, `:213`, `:218`; `test_knowledge.py:116` | `clinical_guidelines_and_rules.md:144–145`; `RECONCILIATION_REPORT.md:48–50, 70–71`; `action_space_combinatorics.md:137–138` |
| **M5** missing data | `rules_temporal.lp:104–107` (defaults), `:125–129` (labs → predicates, absent ⇒ not derived), `:154–162` (CLICK), `:135–136` (fibrate); `guidelines.py:129–151` (all `Optional` / `False` defaults), `:159–176` (no completeness checks) | `R-CHLOR-CLICK`, `R-STAT-FENO`, `C-MET-*`, `C-RAS-HYPERK`, `R-ESCAL-*`, `R-BB-CARDIOSEL-ASTHMA` | `test_rules.py:139` (param `loop_dose_unknown=True`), `:151`, `:265` (param `fibrate_unknown`); no test covers omitted values | `RECONCILIATION_REPORT.md:36` ("both sensitivity branches"); `R-STAT-FENO` row `:69`; `clinical_guidelines_and_rules.md:164` (model assumptions) |
| **M6** statin dead end | `rules_temporal.lp:114–115`, `:198` (cap), `:218` (monotonicity exemption only `statin_prohibited`) | `R-STAT-FENO` (17), `R-STAT-MONO` (23) | `test_rules.py:265`, `:271`; no test for baseline tier 2 + fibrate | `action_space_combinatorics.md:43` (monotonicity), `:141` (fenofibrate cap); `RECONCILIATION_REPORT.md:69` |

---

## 2. Classification of each correction (Task 2)
Categories: **(E)** evidence-supported correction; **(A)** clinical/model assumption requiring explicit approval; **(S)** action-space or architecture change requiring approval.

### M1: ALT > 3× ULN
- **(E)** Split `C-STAT-LIVER` into:
  - `C-STAT-LIVER-K72`: hard. Label-verified: "Acute liver failure or decompensated cirrhosis".
  - `R-STAT-ALT3X`: the ALT trigger, no longer labelled a clinical contraindication.
  - Evidence: the atorvastatin label reports persistent ALT > 3× ULN only as an adverse finding. The 2018 Executive Summary lists it as an "infrequent" adverse effect.
- **(A)** Choose the ALT semantics:
  - (a) review flag only; or
  - (b) sensitivity branch (hard / flag); or
  - (c) keep hard as a model safety bound with a `model_assumption` label.
  - **Recommended: (b).**
- **(E, optional)** Add "decompensated cirrhosis" to the K72 trigger. It is label-verified. This is candidate CAND-2 and needs approval because it is an addition.

### M2: HCTZ (see §5 for the agent-level classification)
- **(E)** Reclassify `C-HCTZ-CKD` from `clinical_contraindication` to `conditional_restriction+model_assumption`. Logic and counts are unchanged.
- **(A)** Confirm that excluding HCTZ (while permitting CLICK-eligible chlorthalidone) remains the intended model rule, given that the labels treat both agents identically.

### M3: K⁺ > 5.0 and RAS across eGFR
- **(E)** Relabel `C-RAS-HYPERK` as "spec safety bound, threshold unverified". Labels state "Serum potassium should be monitored periodically", not a contraindication.
- **(A)**
  - (i) Confirm I-1: the ban applies at every eGFR. This is needed for the spec's own counts 24/7/13; the spec's rule text says eGFR ≥ 30.
  - (ii) Keep the threshold hard pending sources, or add a sensitivity branch (for example K⁺ > 5.0 vs > 5.5). The second value is **not** sourced and is listed only as an example of a branch to be justified.
- Evidence step (§6): KDIGO 2021 BP-in-CKD guideline and the 2025 AHA/ACC full text.

### M4: Stage-2 and initial-combination thresholds
- **Evidence step first.** Obtain the 2025 AHA/ACC full text and its 3 Circulation corrections (§6).
- **(A)** Until verified, keep as spec-labelled `source_exists_claim_unverified`. Decide whether the risk gate stays PCE ≥ 10 % (D-P9.2-PREVENT) or must follow the guideline's method (PREVENT; PMID 37947085). Decide whether a DBP criterion is added to `R-ESCAL-COMBO`; earlier-session item D4 already flagged its omission.
- **(S) only if** the thresholds change the Stage-1 admissible set: the counts 71/13/17 would then need re-derivation.

### M5: Missing data
- **(A)** Adopt an explicit tri-state policy (§3).
- **(S, minor)** Change the input contract: new `*_status` facts and validation. No graph change.

### M6: Statin dead end
- **(A)** Choose the semantics of the fenofibrate cap (§4, options L1–L3).
- **(S)** Only option L4 (model fibrate discontinuation or switching as an action) is an action-space change.

---

## 3. Missing-data policy (Task 3)

### 3.1 Current behaviour (verified by probes in the audit)
| Variable | Value omitted | Explicit "unknown" | Effect |
|---|---|---|---|
| K⁺ | treated as normal: no RAS ban, no hypokalemia exclusion | no unknown state exists | **silently permissive** |
| eGFR | treated as ≥ 45: metformin, HCTZ, chlorthalidone all allowed | none | **silently permissive** |
| Loop dose (eGFR < 30) | treated as 0 mg → CLICK-eligible | `loop_dose_unknown` → CLICK-excluded unless `click_branch=eligible` | **asymmetric**: permissive vs pathway-eliminating |
| Fibrate type | n/a (flags) | `fibrate_unknown` → tier ≤ 1 (no gemfibrozil branch) | eliminates tier-2 paths; **total UNSAT** with a baseline tier-2 statin |
| SBP0/DBP0/risk | escalation rules silent → `0` allowed at k = 1 | none | permissive |
| `target_sbp` | +20 criterion silent | none | permissive (≥ 160 still applies) |
| Pregnancy | not pregnant | none | permissive |
| Asthma control | controlled (spec-mandated) | `asthma_uncontrolled` flag | permissive by spec |
| AKI / creatinine intolerance | absent | none | permissive |
| ALT | normal | none | permissive |
| Contradictory input (loop dose **and** unknown) | — | unknown wins | silent override |

### 3.2 Proposed policy: tri-state with explicit branches, never a silent default
For every **safety-relevant variable** V, the input must be one of:
1. **known value**: rules evaluate it. Known-eligible or known-ineligible follows from the thresholds.
2. **known-absent / not applicable**: an explicit fact, e.g. `no_loop_diuretic(P)`, `not_pregnant(P)`, `no_fibrate(P)`.
3. **unknown**: `unknown(P,V)`. The caller must also supply a **sensitivity branch** `assume(P,V,B)`. Every model emits `assumption(P,V,B)`, so results are labelled by branch and nothing is eliminated silently. A helper (later milestone) runs all branches and reports per-branch counts.

**Fail-closed validation.** `PatientProfile.validate()` raises if a safety-relevant variable is neither known, known-absent, nor unknown-with-branch. It also rejects contradictory combinations (value + unknown; branch without unknown).

| Variable | Known-eligible | Known-ineligible | Unknown → required branch values | Rules consuming it |
|---|---|---|---|---|
| K⁺ | ≤ 5.0 (and ≥ 3.5 at eGFR < 30) | > 5.0 → no A/B; < 3.5 at eGFR < 30 → no chlorthalidone | `hyperk ∈ {yes,no}`; at eGFR < 30 also `hypok ∈ {yes,no}` | C-RAS-HYPERK, R-CHLOR-CLICK |
| eGFR | ≥ 45 | < 30 / 30–< 45 / < 15 bands | `egfr_band ∈ {≥45, 30–<45, 15–<30, <15}` | C-MET-*, C-HCTZ-CKD, R-CHLOR-CLICK, FLAG-RAS-CKD-MONITOR |
| Loop dose (only if eGFR < 30) | ≤ 200 mg feq or known no loop | > 200 mg feq | `click_loop ∈ {eligible, excluded}` (spec: "both sensitivity branches") | R-CHLOR-CLICK |
| AKI / creatinine intolerance (eGFR < 30) | known absent | known present | `aki ∈ {yes,no}` | R-CHLOR-CLICK |
| Fibrate type | `no_fibrate` | gemfibrozil / fenofibrate | `fibrate ∈ {gemfibrozil, fenofibrate}` (earlier-session **D2**: user chooses default) | DDI-STAT-GEM, R-STAT-FENO |
| ALT (multiple of ULN; ULN required per **D3**) | ≤ 3.0 | > 3.0 | `alt3x ∈ {yes,no}` | C-STAT-LIVER / R-STAT-ALT3X |
| Pregnancy | not pregnant / not applicable | pregnant | `pregnant ∈ {yes,no}` | C-ACE-PREG |
| SBP0, DBP0, risk | values | — | required for escalation rules; if unknown, `stage2 ∈ {yes,no}` and `combo ∈ {yes,no}` | R-ESCAL-* |
| `target_sbp` | value | — | if absent, the combo +20 criterion is **reported as not evaluated** (warning atom) | R-ESCAL-COMBO |
| Asthma control | controlled / uncontrolled | — | spec default "controlled" retained but emitted as an `assumption/3` atom | R-BB-CARDIOSEL-ASTHMA |

**Effect on counts.** Every branch reproduces an existing canonical count. For example, `click_loop=eligible` → 24 or 110 and `excluded` → 7 or 41. No published bound changes. What changes is that an unknown no longer collapses to one branch without trace.

---

## 4. High-intensity statin + fenofibrate dead end (Task 4)

### 4.1 Exact limitation
- The lipid "graph" is the weakly monotone tier chain `0 → 1 → 2` with self-loops and no downward edge: `rules_temporal.lp:218`.
- The only exemption is `statin_prohibited/1` (gemfibrozil, liver triggers).
- `R-STAT-FENO` caps every recourse stage at tier ≤ 1 (`:198`).
- For a patient whose baseline is tier 2 (`statin_at(P,0,2)`) and who takes fenofibrate (or `fibrate_unknown`):
  - stage 1 must be ≤ 1 (cap), and
  - stage 1 must be ≥ 2 (monotonicity).
- Result: no model, so the patient is **UNSAT** for every trajectory, including all BP and lifestyle choices.
- This is the lipid analogue of CAND-6 (contraindicated baseline BP medication with no switch edges).

### 4.2 Evidence on the cap itself (re-checked this session)
| Label (openFDA) | Statement |
|---|---|
| Fenofibrate (set_id 00c2f942-e839-46fc-948a-f8e2fa79ccd1) | "Risks are increased during co-administration with a statin (with a significantly higher rate observed for gemfibrozil)…" |
| Atorvastatin (set_id 6d552a6f-d7a2-4dba-8e71-2b97b4ee2faf) | "Fibrates (other than Gemfibrozil) … Consider if the benefit of using fibrates concomitantly with atorvastatin … outweighs the increased risk" |
| Rosuvastatin (set_id 02797697-…) | same benefit–risk wording for fibrates |

**No label sets a statin-intensity cap for fenofibrate.** The tier ≤ 1 cap is therefore a model assumption, not an evidence-derived limit.

### 4.3 Options (no graph change made)
| Option | Semantics | Clinical justification | Lipid paths: baseline T2 + fenofibrate | Other counts | Class |
|---|---|---|---|---|---|
| **L1: cap applies to initiation/escalation only** | Tier ≤ 1 for new statin use or escalation; an existing tier-2 regimen may be **maintained**, with a review flag | Labels require a benefit–risk judgement, not a dose limit; maintaining a tolerated regimen is consistent with "consider" | 1 (`2,2,2`) | unchanged (28,160 for untreated + fenofibrate) | A |
| **L2: monitored de-escalation** | Exempt `R-STAT-MONO` when the cap binds; allow 2 → 1 once, with a review flag | Mirrors the spec's "de-escalation only with documented adverse events / safety reason" | 1 (`1,1,1`) | unchanged | A |
| **L3: L1 + L2 as sensitivity branches** | both trajectories admissible, labelled | Leaves the clinical choice visible | 2 | unchanged | A |
| **L4: model fibrate discontinuation/switch as an action** | new action domain (fibrate stop/continue) | Most realistic, but outside the approved action space | changes joint spaces | **changes** 70,400 / 422,400 definitions for fibrate users | **S** |
| L5: accept UNSAT, route to clinical review | document and test | Sound certificate, but excludes a real subgroup from recourse | 0 | unchanged | A (status quo) |

**Recommendation: L3** (or L1 if one default is required). It is evidence-consistent and creates no action-space change. The same decision framework should be applied to **CAND-6** (BP baseline contraindicated). The BP equivalent needs switch edges, which *is* a graph change (S) and changes 110-derived counts for treated baselines.

### 4.4 Related agent-level observation (not encoded; for decision)
The rosuvastatin label states: "Patients with Severe Renal Impairment (not on hemodialysis): Initiate at 5 mg once daily; do not exceed 10 mg once daily." Tier 2 is defined as atorvastatin 40–80 mg **or rosuvastatin 20–40 mg**, so at CrCl < 30 tier 2 is achievable only with atorvastatin. Proposed as candidate **CAND-9** (agent-level restriction, no tier-count change).

---

## 5. HCTZ vs thiazide-like agents (Task 5)

### 5.1 What the sources say (re-checked)
| Agent | In ontology? | Label renal text (openFDA, single-agent) | Trial evidence at eGFR < 30 checked |
|---|---|---|---|
| Hydrochlorothiazide (thiazide) | yes (`hctz`) | set_id 01ad3531-…: "Use with caution in severe renal disease"; contraindicated in **anuria** | none located/checked |
| Chlorthalidone (thiazide-like) | yes (`chlorthalidone`) | set_id 01065eda-…: "should be used with caution in severe renal disease"; contraindicated in **anuria** | **CLICK** (eGFR 15–< 30, ≤ 200 mg furosemide-eq, 12 wk) |
| Indapamide (thiazide-like) | **no** | set_id 0687ed93-…: "should be used with caution in patients with severe renal disease"; anuria | none checked |
| Metolazone | no | not checked | none checked |

**The labels do not distinguish HCTZ from chlorthalidone.** The model's distinction rests on (a) CLICK's positive trial evidence for chlorthalidone and (b) the absence of equivalent evidence for HCTZ. Point (b) is **not verified**: no search for HCTZ trials at eGFR < 30 was done.

### 5.2 Proposed classifications
| Rule | Proposed category | Basis | Notes |
|---|---|---|---|
| `C-HCTZ-CKD` | **conditional_restriction + model_assumption** (not clinical contraindication) | label: caution (same as chlorthalidone); spec: efficacy-based exclusion (unsourced) | logic unchanged |
| `R-CHLOR-CLICK` | **conditional_restriction (trial-supported) + model assumptions** for K⁺ < 3.5 and AKI | CLICK full text | agent-specific; must **not** be generalised to "thiazide-like" as a class |
| Indapamide / metolazone | **out of scope** (not in ontology) | — | do not extend CLICK to them; if added later, each needs its own evidence row |
| Class-D "thiazide/thiazide-like" in `ontology.EXAMPLE_AGENTS` | wording fix (docs only) | — | make explicit that eGFR < 30 admissibility is agent-specific (chlorthalidone only, CLICK-conditional) |
| **Anuria → no class D** (all three labels) | candidate **CAND-10** (label-verified addition) | labels | not in spec; needs approval; NHANES observability doubtful |

---

## 6. Primary sources needed (Task 6)
"Status" here means what was established this session. **No source below has yet been used to verify a threshold.**

| Question | Primary source needed | Identifier | Access found |
|---|---|---|---|
| ALT > 3× ULN as a statin contraindication | 2018 AHA/ACC cholesterol guideline **full text**, statin-safety section (not the Executive Summary) | PMID 30586774, DOI 10.1161/CIR.0000000000000625 (PMC link 7403606 resolves to the Executive Summary) | publisher 403; needs user/institutional access |
| | Current statin USPI §4 Contraindications and §5 Hepatic dysfunction | openFDA set_ids recorded in `references.csv` | **accessed** (no ALT contraindication) |
| | NLA Statin Safety Assessment Task Force (2006) | PMID 16581336, DOI 10.1016/j.amjcard.2006.02.030 | record only; candidate, not yet read |
| K⁺ threshold for ACEi/ARB; RAS across eGFR | 2025 AHA/ACC HTN guideline full text, plus corrections | PMID 40811497 (also JACC PMID 40815242; Hypertension PMID 40811516); corrections PMIDs 41212942, 41973840, 42189957 (+ Hypertension corrections 41259465, 41984986, 42160500) | publisher 403 |
| | KDIGO 2021 BP in CKD guideline (and executive summary) | PMID 33637192 (DOI 10.1016/j.kint.2020.11.003); exec. summary PMID 33637203 | record only; no PMC |
| | KDIGO 2024 CKD guideline | PMID 38490803; exec. summary PMID 38519239 | record only |
| | ACEi/ARB USPI (hyperkalemia, renal impairment, angioedema) | lisinopril set_id 021831ab-dfeb-40fc-aede-4aa1fbb8d918; losartan 021cd76a-… | **accessed**: "monitor"; CrCl 10–30 halve initial dose; angioedema contraindication (ACEi only) |
| Stage-2 pharmacotherapy and risk gate | 2025 AHA/ACC full text (pharmacotherapy initiation section) + corrections | as above | 403 |
| | PREVENT equations (if the guideline uses PREVENT) | PMID 37947085, PMC10910659 | **open access available** (not yet read) |
| Initial combination therapy threshold | 2025 AHA/ACC full text (initial-therapy recommendations) + corrections | as above | 403 |
| HCTZ efficacy at eGFR < 30 (supports M2 basis) | a systematic search for trials/meta-analyses (not done) | — | not started; would be new literature work → needs approval |
| Metformin (already verified) | — | — | done |

**Practical route:** the three blocked guidelines (2025 AHA/ACC, 2018 cholesterol, KDIGO 2021) need a **user-supplied PDF or institutional access**. Once the files are placed locally, verification is mechanical: quote the recommendation, class/LOE and section number into the registry.

---

## 7. N6 candidate-document reconciliation (Task 7)

### 7.1 What N6 actually is
The earlier session's report (verbatim, §8.2) defines **N6** as:
> "The Sec-CARE spec lacks contraindications that the frozen CARE-LG repository has, with citations: ACEi angioedema (T78.3), the GLP-1 RA boxed warning for medullary thyroid carcinoma and MEN 2, SGLT2i in dialysis and type 1 diabetes, and thiazides with gout."

Source rows (read-only) in `CARE-LG/experiment_final/knowledge/contraindications.csv`. All carry `verify=1`; CARE-LG `DECISIONS.md` D-REVIEW: "citations were written from memory".

| CARE-LG rule | Content | Sec-CARE applicability | Conflict / interaction with encoded rules & bounds | Evidence status now |
|---|---|---|---|---|
| `C-ACEARB-T783` | angioedema history → ACEi/ARB (class-level) | BP domain | Removes A states (or A and B) → changes BP counts for affected patients | **ACEi part label-verified** (lisinopril: "Angioedema or a history of hereditary or idiopathic angioedema"). **ARB part not supported** by the losartan label (contraindications: hypersensitivity; aliskiren in diabetes). Recommend ACEi-only. NHANES observability unclear |
| `C-THZ-M10` | gout → thiazides ("relative; treated as blocking") | BP class D | Removes D states → changes counts | Not verified (CARE-LG cites the 2017 guideline, now superseded) |
| `C-GLP1-C73` | thyroid cancer (proxy for MTC) → GLP-1 RA | glycemic seq 5 | 6 → 5 sequences for affected diabetics | Not verified this session (boxed warning to be checked on a GLP-1 RA label); the C73 mapping is over-inclusive (all thyroid cancers) |
| `C-GLP1-E3122` | MEN 2 → GLP-1 RA | glycemic seq 5 | 6 → 5 | Not verified |
| `C-SGLT2-Z992` | dialysis → SGLT2i | glycemic seqs 4 | redundant today (all SGLT2i sequences contain metformin, blocked at eGFR < 30); non-redundant if eGFR unknown | Not verified |
| `C-SGLT2-N186` | ESRD / eGFR < 20 → SGLT2i initiation | glycemic | redundant today (as above) | Not verified |
| `C-SGLT2-E10` | type 1 diabetes → SGLT2i | glycemic | **vacuous on NHANES** (CARE-LG D-DIABETES-TYPE maps all diabetes to E11) | Not verified |
| `C-MET-Z992` | dialysis → metformin | glycemic | redundant with `C-MET-CKD-CONTRA` when eGFR is known; useful under unknown eGFR | label-consistent (eGFR < 30 contraindication) |

**Confirmed again: none of these eight is encoded in Sec-CARE** (grep for angioedema, gout, medullary, MEN, dialysis, T78.3, C73, E10, Z99.2 in `sec_care/` and `tests_seccare/`: no hits).

### 7.2 Fixing the candidate document (proposed edits; not applied)
1. **Rename** my items "N-1…N-6" to **CAND-1…CAND-6**. They collide with the earlier session's N1–N8 labels and with "N6".
2. Add a new §2.0 "**N6 (as originally defined)**" listing the eight CARE-LG rows above, with applicability and conflicts.
3. **Split** the current §2 into:
   - (a) *proposed additions, not encoded*: CAND-1 statin intolerance, CAND-2 decompensated cirrhosis, CAND-4 hypokalemia at eGFR ≥ 30, CAND-9 rosuvastatin renal dose cap, CAND-10 anuria;
   - (b) *encoded spec rules under review*: CAND-3 ALT trigger (→ M1), CAND-5 unknown fibrate (→ M5/D2);
   - (c) *structural behaviours*: CAND-6 BP baseline UNSAT, **CAND-7** statin tier-2 + fenofibrate UNSAT (M6).
   This fixes the misleading heading flagged as audit m9.
4. Replace the false statement "No list labelled 'N6' exists…" with a pointer to §8 of this plan.
5. Add CAND-8: label-level ACEi/ARB contraindications outside the spec (aliskiren co-administration in diabetes; neprilysin-inhibitor co-administration), recorded only.

---

## 8. D1–D5 recovery (Task 8)

### 8.1 Search performed
| Location | Method | Result |
|---|---|---|
| `research/` (all phase reports, specs, HANDOFF, reconciliation), `research-state.md` | regex for `D1…D5`, `**D1**`, `Decision D1`, `D1–D5` | only my own M1/audit references; project decision IDs use the form `D-P9.x-…` |
| `CARE-LG_paper_main_final.tex` | regex | none |
| `CARE-LG/` (read-only, incl. `experiment_final/MD files/DECISIONS.md`) | regex + headings | CARE-LG decisions are named (`D-GIT`, `D-RULES`, `D-REVIEW`, …); no D1–D5 |
| `.agents/`, memory directory | regex / listing | none / memory empty |
| **Earlier session transcript** `fed9d76d-….jsonl` (same project, 2026-12-04 15:58Z) | targeted extraction of the assistant message containing "D1–D5" | **Found**: full definitions below |

### 8.2 D1–D5, verbatim from that report
> **D1. The 6 glycemic sequences don't follow from any stated rule.** With the documented tiers (None → Met → Met+SGLT2i or Met+GLP-1 RA, no de-escalation), the monotone transition graph gives **10** sequences, not 6. The 6-item list leaves out `(Met, Met, Met+SGLT2i)`, `(Met, Met+SGLT2i, Met+SGLT2i)` and two others, without giving a reason. The Phase 9.2 ADA-2026 text also says SGLT2i and GLP-1 RA are "independent of metformin, must not be delayed", which conflicts with a menu that only allows metformin first. **Recommendation:** encode the 6 sequences as an explicit whitelist at the sequence level. That preserves the mandated 422,400. I would record the gap as an open item for M3 rather than resolve it myself.
>
> **D2. Unknown fibrate type.** When the fibrate is unrecorded, the rule says "conservative caution assumption". That could mean the fenofibrate rule (statins capped at Tier 1) or the gemfibrozil rule (statins banned). **Recommendation:** make it an explicit sensitivity parameter covering both branches. I need you to choose the default.
>
> **D3. The ALT upper limit of normal (ULN) has no value anywhere.** `C-STAT-LIVER` uses ALT > 3×ULN. **Recommendation:** require ULN as an input for each patient, with no built-in default, so no value is invented.
>
> **D4. `R-ESCAL-COMBO` uses a "Target" that is never defined.** If Target is 130 (`R-BP-TARGET`), the trigger becomes SBP > 150, which makes the ≥160 condition redundant. The guideline's diastolic part (>10 above target) has also been dropped. **Recommendation:** encode the rule exactly as written, take Target as an input, and flag the issue.
>
> **D5. The CLICK eligibility test combines two differently worded descriptions.** HANDOFF uses eGFR 15 to <30 and loop diuretic ≤200 mg furosemide-equivalent. The clinical spec uses no K⁺ < 3.5, no unmonitored loop diuretic and no acute kidney injury. **Recommendation:** require all of these conditions together. Because NHANES can't observe some of them, add a `click_branch(eligible|excluded)` parameter, as the reconciliation report already prescribes.

**Provenance caveat:** this text comes from a session transcript, not from an approved project document. It is reproduced so that you can make the decisions. Recommendation: on approval, copy it into `research/` (e.g. `research/clinical/m1_open_decisions_D1-D5.md`).

### 8.3 How M1 currently stands against each D (decisions still pending from you)
| D | Earlier recommendation | What M1 implemented | Gap |
|---|---|---|---|
| D1 | sequence whitelist; gap → M3 | whitelist of the 6 sequences (`rules_temporal.lp:95–101`) | matches; gap still open |
| D2 | sensitivity parameter with both branches; **user chooses default** | **only the fenofibrate-caution branch** (`:136`); no gemfibrozil branch; no default chosen by user | **deviation**: needs the user default + branch (→ M5 policy) |
| D3 | ULN required input, no default | `alt_x_uln` ratio input (caller divides by ULN); absent ALT ⇒ rule silent | consistent in spirit; absent ALT is permissive (→ M5) |
| D4 | encode as written, Target input, **flag the issue** | Target input; no default; DBP part omitted; **no runtime flag** | partial: add a flag/warning atom |
| D5 | all conditions together + `click_branch` | all conditions encoded; `click_branch` consulted **only** when `loop_dose_unknown` (AKI, "unmonitored loop" have no branch) | partial (→ M5 policy) |

---

## 9. Implementation interpretations that differ from the approved specifications and from the approved pre-implementation plan
The earlier report also announced interpretations N1–N5 ("I will apply unless you object") and a deliverable plan, and the M1 approval followed it. Comparison:

| Item | Announced / approved | Implemented | Status |
|---|---|---|---|
| N1 (RAS ban at any eGFR) | yes | yes (I-1) | consistent |
| N2 (BB/fibrate act on baseline medications only) | yes | yes | consistent |
| **N3** metformin band "30–45 **inclusive** … inclusive is the stricter reading" | eGFR ≤ 45 blocks initiation | **eGFR < 45** (I-2) | **deviation**: contradicts the announced default; eGFR = 45.000 currently allows initiation (`test_metformin_noinit_upper_boundary` asserts this) |
| N4 (\|Δ\| velocity) | yes | yes | consistent |
| N5 (weights deferred) | yes | yes | consistent |
| N7 (annotate two stale figures in phase 9.6.1 / 9.6) | "with approval" | not done | pending approval |
| `scaling.py` with **round-half-up** and range checks [0, 500000] | planned | no `scaling.py`; `to_scaled` in `guidelines.py` **refuses** values with > 3 decimals; **no range checks** | deviation (stricter on rounding, weaker on ranges) |
| `transitions.lp` generated from `ontology.py` | planned | adjacency hand-written in `rules_temporal.lp`, equality tested | deviation (equivalent guarantee via test) |
| `pyproject.toml` with `slow` marker | planned | not created | deviation |
| Full joint enumeration tests (70,400; 422,400 `slow`) | planned | **not in the suite** (verified only in the audit script) | deviation |
| Clingo vs Python enumeration **as path sets** per profile | planned | counts compared to spec constants; Python path *sets* not compared | deviation (weaker) |
| Report path `research/implementation/milestone1_report.md` | planned | `research/phases/phase10_m1_report.md` | naming deviation |
| Spec-level interpretations I-3…I-9 | — | see audit §5 | pending confirmation |

---

## 10. Tests: affected and proposed (Task 9)

### 10.1 Existing tests that would change, per resolution
| Resolution | Tests to update | Nature of change |
|---|---|---|
| M1 split (ALT → flag/branch) | `test_statin_prohibited_1_sequence_SPEC` (`alt_x_uln=3.001` param), `test_alt_boundary` | ALT param moves to a new test; K72 and gemfibrozil params stay |
| M2 relabel | `test_model_assumptions_are_labelled_as_such`, `test_every_contraindication_has_resolvable_sources` | category assertions |
| M3/M4 relabel | `test_model_assumptions_are_labelled_as_such` | status assertions |
| M5 policy | `test_ckd_hyperk_thiazide_excluded_7_SPEC` (`loop_dose_unknown` params), `test_click_sensitivity_branch_eligible`, `test_fenofibrate_caution_4_SPEC` (`fibrate_unknown`), `test_profile_validation_rejects_bad_input`, `test_profile_facts_rendering`, **and every test building a `PatientProfile` without complete safety data** (most of `test_rules.py`), which would need explicit known-absent facts under fail-closed validation | input contract |
| M6 option | `test_statin_no_deescalation` (if L2/L3) | exemption semantics |
| N3 alignment (if ≤ 45 chosen) | `test_metformin_noinit_upper_boundary` | expected 6 → 1 at eGFR 45 |

No canonical-bound test (110/24/7/41/71/13/17, 64/10/6) is expected to change under the recommended options.

### 10.2 Proposed new tests
**Boundary**
- K⁺ 3.499/3.5 at eGFR 14.999, 15, 29.999.
- eGFR 44.999/45/45.001 for NOINIT, CONT and the review-flag absence at ≥ 45.
- ALT 3.0/3.001 under each ALT option.
- `target_sbp` = 119 (makes L211 non-redundant) and the L211 relaxation path itself (kills the surviving mutant).
- SBP0 = target+20 exactly with target < 120.
- DBP0 89.999/90 combined with combo.
- Loop dose 200/200.001 combined with the AKI and hypokalemia branches.

**Missing data (new suite `test_missing_data.py`)**
- Each safety-relevant variable omitted → validation error (fail-closed).
- Each `unknown` + branch → expected per-branch count. For example `click_loop` eligible/excluded → 24/7 (hyperK) and 110/41 (normal K⁺).
- Value + unknown → error; branch without unknown → error.
- `assumption/3` atoms present in every model of a branched run.

**Structural**
- Baseline T2 + fenofibrate under the chosen option: SAT, with the expected path count and review flag.
- Baseline T2 + `fibrate=gemfibrozil` branch → (0,0,0).
- Pregnant on baseline A → UNSAT, with a certificate test retained or replaced per the CAND-6 decision.

**Joint and isomorphism (deferred from the plan)**
- `slow`-marked joint enumeration 70,400 / 422,400 / 15,360 / 1,536 / 28,160 / 6,144 / 448.
- Python-vs-Clingo path-set equality per pruning profile.

**Defaults**
- Raw ASP facts without `baseline_bp_state` / `baseline_statin_tier` (kills the L105–107 mutants), or remove those defaults if the fail-closed contract makes them unreachable.

**Validation**
- Physiological ranges (negative eGFR rejected).
- Risk unit guard (values ≤ 1 rejected or flagged as a probable fraction).
- Unlisted beta-blocker rejected at ASP level.

---

## 11. Integrity confirmation (Task 10)
| Check | Command | Result |
|---|---|---|
| CARE-LG branch/status | `git -C CARE-LG status --porcelain=v1 --branch` | `## main...origin/main` (no entries) |
| CARE-LG HEAD | `git -C CARE-LG rev-parse HEAD` | `4de18189c7c173d5439c92069d18ef4dc67da968` |
| CARE-LG files modified today (excl. `.git`) | `find CARE-LG -path CARE-LG/.git -prune -o -type f -newermt "2026-12-04 00:00" -print` | 0 (CARE-LG files were only **read**: `contraindications.csv`, `citations.csv`, `DECISIONS.md`) |
| Root repository | `test -e C:/AI_Research/.git` | absent (no `git init`) |
| Implementation unchanged since the M1 report | `find sec_care tests_seccare -newer research/phases/phase10_m1_report.md` | 0 files |
| Test suite | `.venv-seccare/Scripts/python.exe -B -m pytest tests_seccare -p no:cacheprovider -q` | 115 passed |
| M2 | `ls sec_care` | only `knowledge/`, `rules/`; no SCM, simulation, planner or uncertainty code |

---

## 12. Decisions requested (consolidated)
1. **D1–D5** (verbatim in §8.2), including the **D2 default** for unknown fibrate.
2. **N3 / eGFR 45 boundary**: inclusive (announced default) or strict (as implemented).
3. **M1**: ALT trigger option (a/b/c); whether to add decompensated cirrhosis (CAND-2).
4. **M2**: approve the HCTZ relabelling; confirm the HCTZ-vs-chlorthalidone model rule.
5. **M3/M4**: supply or authorise access to the 2025 AHA/ACC guideline (+ corrections), the full 2018 cholesterol guideline and KDIGO 2021. Confirm I-1. Decide whether to add a K⁺ sensitivity branch and a DBP combo criterion.
6. **M5**: approve the tri-state, fail-closed missing-data policy (§3.2).
7. **M6**: choose L1/L2/L3/L4/L5; and the analogous CAND-6 BP decision (any switch edges = graph change).
8. **N6** (eight CARE-LG rows, §7.1): accept, reject or defer each; recommended ACEi-only scope for angioedema.
9. Approve the candidate-document restructuring (§7.2), N7 stale-figure annotations, and copying D1–D5 into `research/`.
10. Whether to implement the deferred plan items (joint-enumeration `slow` tests, path-set isomorphism, range checks).

Nothing in this plan has been implemented. Awaiting approval.
