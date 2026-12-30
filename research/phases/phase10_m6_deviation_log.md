# Phase 10 — M6 Deviation Log
**Project:** Sec-CARE · Created 2026-12-29.

This log records deviations from, and exact operationalisations of, the frozen M6.1 protocol (`phase10_m6_plan.md`; §4.3 freezing rule). Entries must be signed off **before any outcome is computed**. As of creation **no outcome has been computed**: the only runs so far are synthetic software tests.

| ID | Status | Date proposed | Approval |
|---|---|---|---|
| DL-01 | **APPROVED** *(was: PROPOSED, awaiting project-lead sign-off)* | 2026-12-29 | project lead, 2026-12-29 |
| DL-02 | **APPROVED** *(was: PROPOSED, awaiting project-lead sign-off)* | 2026-12-29 | project lead, 2026-12-29 |
| DL-03 | **APPROVED** *(was: PROPOSED, awaiting project-lead sign-off; text drafted in M6.2, `phase10_m6_2_d_m6_08_resolution.md`)* | 2026-12-08 | project lead, 2026-12-29 |
| DL-01a | **APPROVED** *(was: PROPOSED, awaiting project-lead sign-off)* (amends DL-01; D-M6.3-18) | 2026-12-29 | project lead, 2026-12-29 |
| DL-04 | **APPROVED** — scenario-count budget value 256 (D-M6-16 / D-M6.3-03) | 2026-12-29 | project lead, 2026-12-29 |

DL-01, DL-02 and DL-03 were approved on 2026-12-29, **before any outcome was computed**; their wording is unchanged from the proposed text, so the "Proposed text" headers below are relabelled "Approved text". **DL-01a was approved by the project lead on 2026-12-29**, wording unchanged from the proposed text, and **DL-04 (the scenario budget value) was approved the same day** — both before any outcome was computed. No outcome has been computed to date.
*(Previous wording of this paragraph: "All three entries were approved on 2026-12-29 …", written when the log held three entries.)*

## DL-01 — Operationalisation of "currently taking a BP-lowering drug" (frozen §4.3)
> **Approved text** (project lead, 2026-12-29): "BP relevance (§4.3) is operationalised as follows. A participant is currently taking a BP-lowering drug if
> - (a) the RXQ_RX prescription list (use in the past 30 days) contains a drug in a BP-lowering category, or
> - (b) BPQ050A = 1 ('now taking prescribed medicine' for high blood pressure).
>
> RXQ past-30-day use is taken as current use (labelled assumption `MEDS_PAST_30_DAYS`). BPQ050A = 2 or missing is not taken as evidence of absence.
>
> Participants with mean SBP < 130 mmHg (or no valid SBP), no positive source, and unknown medication use (RXDUSE 7/9/missing) are reported as ELIGIBILITY_UNDETERMINED, outside N_elig. Participants with BPQ050A = 1 whose known prescription list has no BP-lowering drug are eligible and classified INSUFFICIENT_INFORMATION.
>
> Eligibility criteria, primary endpoint, estimand and analysis are unchanged. Recorded before any outcome was computed."

**Basis:**
- P_BPQ and P_RXQ_RX codebooks;
- decision register §R-10 and §R-15.

## DL-02 — NON_REPRESENTABLE and INSUFFICIENT_INFORMATION reasons outside the baseline BP regimen
> **Approved text** (project lead, 2026-12-29): "Frozen §4.3 classifies regimens outside the 16 canonical BP states as NON_REPRESENTABLE and keeps them in overall denominators. The same status, with an explicit reason code, is applied to baseline therapies that Sec-CARE's model cannot represent:
> - fenofibric acid (`FIBRATE_AGENT_NOT_IN_M1`);
> - unrecognised or multiple fibrates;
> - antidiabetic regimens other than metformin alone (`GLYCEMIC_REGIMEN_OUTSIDE_MODEL`);
> - lipid-lowering agents other than statins and gemfibrozil/fenofibrate (`LIPID_AGENT_OUTSIDE_MODEL`);
> - thiazide-type agents other than hydrochlorothiazide/chlorthalidone, and unspecified thiazides.
>
> Unspecified antihyperlipidemic or antidiabetic products, unidentified drugs and discordant BP-medication sources are INSUFFICIENT_INFORMATION.
>
> All such participants stay in N_elig, are counted by reason in RQ1, and are never counted as successes. Cohort, endpoint, estimand and analysis unchanged. Recorded before any outcome was computed."

**Basis:**
- approved decisions D-M6.3-05…08;
- register §R-16 and §R-17.

## DL-03 — Treated / untreated exploratory breakdown (D-M6-08)
> **Approved text** (project lead, 2026-12-29; verbatim from `phase10_m6_2_d_m6_08_resolution.md`, where it was carried as a "proposed" entry): "Added exploratory descriptive breakdown, not prespecified in RQ7: RQ1 status proportions and RQ3-overall E1, reported separately for (i) BP-untreated participants (baseline BP state "0") and (ii) BP-treated participants (representable baseline BP state ≠ "0"), with NON_REPRESENTABLE participants shown as in RQ1. Proportions with 95 % CIs as for other descriptive proportions; no hypothesis tests; no confirmatory claims; not part of any Holm family. Rationale: BP-treated results depend on the §4.3 standard-dose labelled assumption. BP-untreated results need no assumed antihypertensive dose, although cholesterol-related outputs of statin users still depend on the tier-1 statin assumption. Cohort, primary endpoint, estimand and analysis unchanged. Recorded before any outcome was computed."

**Basis:** D-M6-08 (ACCEPTED 2026-12-08: "treated / untreated breakdown descriptive under §9.4").

*(Previous text of this section: "Text as proposed in `phase10_m6_2_d_m6_08_resolution.md` … **Not yet signed off.**")*

## DL-01a — Amendment to DL-01: which Multum categories establish a BP-lowering drug (D-M6.3-18)
**Status: APPROVED (project lead, 2026-12-29)**, wording unchanged from the proposed text; recorded before any outcome was computed. *(Previous status line: "PROPOSED, awaiting project-lead sign-off (2026-12-29).")* The approval instruction was explicit: implement the operationalisation exactly as documented, without broadening or reinterpreting it.

> **Approved text** (project lead, 2026-12-29): "DL-01 criterion (a) is operationalised as follows. Membership of an RXQ_DRUG Multum
> therapeutic category establishes 'a drug in a BP-lowering category' only for the categories that are themselves
> the antihypertensive drug class and are encoded in Sec-CARE: 42 ACE inhibitors, 56 angiotensin II inhibitors,
> 48 calcium channel blocking agents, 156 thiazide and thiazide-like diuretics (and the corresponding ingredients
> of 55 antihypertensive combinations). Every other category under parent 40 CARDIOVASCULAR AGENTS is a mechanism
> class whose members may have other primary indications (for example 43 antiadrenergic agents, peripherally
> acting, which contains tamsulosin, alfuzosin and silodosin; 157 carbonic anhydrase inhibitors, which contains
> acetazolamide; 45 antianginal agents; 303 agents for pulmonary hypertension), so membership alone does not
> establish the indication.
>
> Such an agent still prevents representability: the participant is NON_REPRESENTABLE with its reason code, or
> with BP_AGENT_INDICATION_NOT_ESTABLISHED, so no participant enters the evaluation with an unmodelled baseline
> regimen. A participant whose BP relevance would rest solely on such an agent (mean SBP < 130 mmHg and
> BPQ050A != 1) is reported as BP_RELEVANCE_UNDETERMINED_INDICATION under the DL-01 undetermined rule, outside
> N_elig, and is neither included nor excluded.
>
> DL-01 criterion (b) (BPQ050A = 1) is unchanged, as are the primary endpoint, estimand and analysis. Recorded
> before any outcome was computed."

**Basis:** RXQ_DRUG documentation (Appendix 3 category hierarchy) and the RXQ_DRUG ingredient lists, both from the
downloaded release; `phase10_m6_3_4_ingestion_report.md` §6. No pharmacological equivalence was assumed.

**Effect if approved as written:** N_elig 3,012 -> 2,905; 141 participants reported as undetermined.
**If rejected:** the project lead specifies which further categories or named agents establish the indication,
with a citable source; `mapping.BP_ELIGIBILITY_CLASSES` is then widened accordingly.

## DL-04 — Scenario-count budget value: 256 per patient (D-M6-16 / D-M6.3-03)
> **Approved text** (project lead, 2026-12-29): "The per-patient evaluation budget required by frozen §4.4 is a
> deterministic scenario count (type adopted in D-M6.3-03) and its value is **256 scenarios per patient**.
> Enumeration remains exhaustive over all admissible branch and scenario assignments: the budget is a resource
> ceiling, never a sampling device. A patient whose de-duplicated admissible scenario count exceeds 256 is
> classified SCENARIO_EVALUATION_INCOMPLETE and **zero** scenarios are evaluated for that patient; scenarios are
> never truncated, sampled or partially evaluated, and such a patient is counted in N_elig, is non-success for both
> E1 and E1-any, forms its own RQ1 category and is excluded from S1 invariance summaries. Cohort, primary endpoint,
> estimand and analysis are unchanged. Recorded before any outcome was computed."

**Basis:** `phase10_m6_3_6_scenario_budget_recommendation.md`, from the executed G6 pilot and a cohort-wide
enumeration (M1 `readiness()` only): max 216 scenarios over all 1,570 EVALUABLE records, 35,106 scenarios in total.

**Effect:** at 256 **no record is SCENARIO_EVALUATION_INCOMPLETE** and the complete exhaustive set of 35,106
scenarios is evaluated. Recorded in code as `scenarios.APPROVED_SCENARIO_BUDGET = 256` and pinned by tests.

**Known limitation carried:** runtime is not proportional to the scenario count (the pilot's slowest patient took
545 s with 48 scenarios while the 216-scenario patient took 90 s), so this count budget bounds per-patient work but
**not** wall time.

---

## DL-05 — G8 manifest milestone and disclaimer labelling (metadata only, no approval required)

**Observed (2026-12-30, after the G8 main run completed):** the executed
`data/processed/nhanes_2017_2020/main/run/manifest.json` carries `milestone: "M6.3-2"` and the M6.3-1
synthetic-conformance disclaimer text. The main branch inherited the raw-mode defaults in `run.py`, which were
written for the M6.3-2 synthetic raw-record path.

**Scientific effect: none.** `input_kind` is correctly `real_raw_records`; `config_sha256`,
`input_patients_sha256`, all seven `outputs_sha256` entries, `n_records` (15,560), `n_patients` (2,905),
`n_evaluation_errors` (0) and `pending_decisions` (`[]`) are all correct and were recomputed identically after the
run. The stale wording is additionally self-contradicting, since `input_kind: real_raw_records` appears in the same
file.

**Handling.** Per the standing instruction not to alter historical execution evidence, the executed manifest is
**preserved byte-for-byte** and corrected by this entry and by
`research/phases/phase10_m6_3_7_g8_results.md` §1. `sec_care/eval/run.py` now labels a `mode=main` run
`milestone: "M6.3-7"` with a main-run disclaimer (`MAIN_DISCLAIMER`), pinned by
`tests_seccare/test_eval_cohort.py::test_main_mode_manifest_is_labelled_m6_3_7_not_synthetic`.
**No re-run was performed**: the defect is metadata-only and re-running an 11-hour evaluation to change a label
would contradict the instruction not to repeat expensive experiments without a clear reason.
