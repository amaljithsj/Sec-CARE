# Original D1–D5 and N6 Definitions (Archival Record)
**Project:** Sec-CARE · **Archived:** 2026-12-05 · **Status:** Historical record. Text reproduced verbatim; **do not edit**.
**Decisions taken on these items:** see `research/clinical/m1_decision_register.md`.

## Provenance
- **Source:** Claude Code session transcript for this project, `~/.claude/projects/C--AI-Research/fed9d76d-11e0-4861-8cd5-f75b23daae27.jsonl`. Assistant message timestamped **2026-12-04T15:58:40Z**, titled *"Sec-CARE: pre-implementation inspection report"*.
- That report was presented to the user before the Milestone 1 approval. The M1 approval stated: *"Do not automatically import all N6 contraindications…"* and *"I will provide the individual D1–D5 decisions after reviewing their exact descriptions."*
- The definitions were **never written into `research/`** before this archive. The M1 report, the M1 acceptance audit and the first version of `m1_candidate_contraindications.md` therefore stated incorrectly that D1–D5 and N6 did not exist. Errata have been added to those documents. The original statements are kept.
- Recovered on 2026-12-04 during the post-audit resolution planning (`research/phases/phase10_m1_post_audit_resolution_plan.md` §8).

---

## 1. D1–D5 (verbatim)

> **D1. The 6 glycemic sequences don't follow from any stated rule.**
> - With the documented tiers (None → Met → Met+SGLT2i or Met+GLP-1 RA, no de-escalation), the monotone transition graph gives **10** sequences, not 6.
> - The 6-item list leaves out `(Met, Met, Met+SGLT2i)`, `(Met, Met+SGLT2i, Met+SGLT2i)` and two others, without giving a reason.
> - The Phase 9.2 ADA-2026 text also says SGLT2i and GLP-1 RA are "independent of metformin, must not be delayed", which conflicts with a menu that only allows metformin first.
> - **Recommendation:** encode the 6 sequences as an explicit whitelist at the sequence level. That preserves the mandated 422,400. I would record the gap as an open item for M3 rather than resolve it myself.
>
> **D2. Unknown fibrate type.** When the fibrate is unrecorded, the rule says "conservative caution assumption". That could mean the fenofibrate rule (statins capped at Tier 1) or the gemfibrozil rule (statins banned). **Recommendation:** make it an explicit sensitivity parameter covering both branches. I need you to choose the default.
>
> **D3. The ALT upper limit of normal (ULN) has no value anywhere.** `C-STAT-LIVER` uses ALT > 3×ULN. **Recommendation:** require ULN as an input for each patient, with no built-in default, so no value is invented.
>
> **D4. `R-ESCAL-COMBO` uses a "Target" that is never defined.** If Target is 130 (`R-BP-TARGET`), the trigger becomes SBP > 150, which makes the ≥160 condition redundant. The guideline's diastolic part (>10 above target) has also been dropped. **Recommendation:** encode the rule exactly as written, take Target as an input, and flag the issue.
>
> **D5. The CLICK eligibility test combines two differently worded descriptions.** HANDOFF uses eGFR 15 to <30 and loop diuretic ≤200 mg furosemide-equivalent. The clinical spec uses no K⁺ < 3.5, no unmonitored loop diuretic and no acute kidney injury. **Recommendation:** require all of these conditions together. Because NHANES can't observe some of them, add a `click_branch(eligible|excluded)` parameter, as the reconciliation report already prescribes.

## 2. Interpretations N1–N5 and flags N6–N8 from the same report (verbatim)

> - **N1.** `C-RAS-HYPERK` says "eGFR ≥ 30", but the eGFR < 30 rows also exclude A and B. I'll encode K⁺ > 5.0 as banning RAS at any eGFR, which reproduces every published count.
> - **N2.** Beta-blockers and fibrates are not actions in the model. The asthma/β-blocker and fibrate rules will act only on the patient's baseline medications and won't change the BP graph. This matches combinatorics §4.6.
> - **N3.** Boundaries: eGFR < 30 is the metformin contraindication, 30–45 inclusive blocks initiation, and "K⁺ > 5.0" is strict. Whether 45 itself is included is ambiguous; inclusive is the stricter reading.
> - **N4.** `R-VEL-*` is written as |Δ| in both directions. I'll encode it as written.
> - **N5.** The optimisation weights (`:~`, pill burden) are not specified anywhere. I'll leave them to M3.
>
> - **N6.** The Sec-CARE spec lacks contraindications that the frozen CARE-LG repository has, with citations: ACEi angioedema (T78.3), the GLP-1 RA boxed warning for medullary thyroid carcinoma and MEN 2, SGLT2i in dialysis and type 1 diabetes, and thiazides with gout. SGLT2i and GLP-1 RA are in the Sec-CARE action space, so this is a real gap. I have not added any of them.
> - **N7.** Two stale figures are not annotated as superseded:
>   - Phase 9.6.1 §1.4 item 2 still says RAS is contraindicated at "eGFR < 30 **or** K⁺ > 5", which REC-2 superseded.
>   - Phase 9.6 §1.4 gives 3 lipid sequences (4,608 joint) for a patient already on a moderate statin; the canonical figures are 4 (6,144).
>   I'd add non-destructive annotations to both.
> - **N8.** Issues to raise now that affect later milestones:
>   - No source in the documents gives effect sizes for lifestyle changes or glycemic drugs.
>   - Lifestyle bit 3 combines sodium restriction with smoking cessation.
>   - PCE has no HbA1c input, so glycemic actions can't change the risk the oracle computes.
>   - Evaluating PCE in integer arithmetic (it needs ln and exp) is a real M4 risk.

## 3. N6 source rows (verbatim, read-only copy)
From `CARE-LG/experiment_final/knowledge/contraindications.csv` (CARE-LG frozen at `4de18189c7c173d5439c92069d18ef4dc67da968`). In CARE-LG, `verify=1` marks rows whose citations were written from memory (CARE-LG `DECISIONS.md`, D-REVIEW).

```csv
rule_id,intervention_class,contraindicated_icd10_node,node_label,reason,citation,verify
C-MET-Z992,metformin,Z99.2,Dependence on renal dialysis,Metformin contraindicated on dialysis,FDA_METFORMIN2016;KDIGO2022DM,1
C-SGLT2-Z992,sglt2i,Z99.2,Dependence on renal dialysis,SGLT2i not initiated in patients on dialysis,KDIGO2024;KDIGO2022DM,1
C-SGLT2-N186,sglt2i,N18.6,End stage renal disease,SGLT2i initiation not recommended at eGFR <20 / kidney failure,KDIGO2024,1
C-SGLT2-E10,sglt2i,E10,Type 1 diabetes mellitus,SGLT2i not approved in type 1 diabetes (diabetic ketoacidosis risk),ADA2024,1
C-GLP1-C73,glp1ra,C73,Malignant neoplasm of thyroid gland,"Boxed warning: contraindicated with personal history of medullary thyroid carcinoma (C73 covers all thyroid cancers; conservative, verify)",FDA_GLP1;ADA2024,1
C-GLP1-E3122,glp1ra,E31.2,Multiple endocrine neoplasia,Contraindicated with MEN 2 (attached at E31.2 so MEN 2A/2B inherit),FDA_GLP1,1
C-ACEARB-T783,acei_arb,T78.3,Angioneurotic edema,History of angioedema contraindicates ACE inhibitors (class-level here; ARB cross-reactivity is low but conservative),HTN2017,1
C-THZ-M10,thiazide,M10,Gout,History of gout: thiazides raise uric acid; avoid unless on uric-acid-lowering therapy (relative; treated as blocking),HTN2017,1
```

> **Note on scope:** the N6 prose names five items (angioedema, GLP-1 RA MTC/MEN 2, SGLT2i dialysis and T1D, thiazides with gout). The CARE-LG table holds **eight** rows on those topics, including SGLT2i in ESRD/eGFR < 20 and metformin on dialysis. All eight are treated as the N6 set.

## 4. Naming note
The M1 candidate document later used labels "N-1…N-6" for a **different** set of items. Those are renamed **CAND-1…CAND-6** (see `m1_candidate_contraindications.md` erratum). In this project, "N6" always means §3 above.
