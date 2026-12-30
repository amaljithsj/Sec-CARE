# Phase 10 — M6.3 Decision and Limitation Register
**Project:** Sec-CARE · Created 2026-12-08 (M6.3-1 acceptance review).

Records decisions and limitations arising during M6.3 implementation. M1–M5 documents and code are not modified; limitations found in closed milestones are recorded here, with the harness-side handling.

## Decisions (from the architecture review, 2026-12-08)
| ID | Decision | Status |
|---|---|---|
| D-M6.3-01 | B0 uses the planner's native target-met semantics (PLANNED ⇔ the selected verified plan's SBP₃ point ≤ target) | adopted; verified in code and tests |
| D-M6.3-02 | B5 not authorized; four design choices open (class order, week-0 replacement, point vs conservative, dose escalation); no defaults | open (gate G2) |
| D-M6.3-03 | Scenario budget is a deterministic scenario count; the value comes from the pilot (D-M6-16) | **RESOLVED: value APPROVED at 256 (project lead, 2026-12-29; DL-04); `scenarios.APPROVED_SCENARIO_BUDGET`** *(was: type adopted; value open (G7))* |
| D-M6.3-04 | Shared statin / glycemic / lifestyle policy reused through a thin tested adapter; no duplicated clinical logic | adopted (used once B5 is authorized) |

## M6.3-2 mapping and cohort decisions (added 2026-12-29; specification `phase10_m6_3_2_specification.md` §8)
*(As first recorded: "All **OPEN**. None is resolved by this entry." Current status per row; D-M6.3-05…08 accepted by the project lead, D-M6.3-09…17 resolved or dispositioned 2026-12-29, see §R below.)* The interim rule is fail-closed: status NON_REPRESENTABLE, reason `PENDING_<id>`, and a non-synthetic run with any pending reason is refused.

| ID | Decision | Options (spec section) | Status |
|---|---|---|---|
| D-M6.3-05 | Fenofibric acid | fenofibrate as a cited, labelled assumption / NON_REPRESENTABLE (UNKNOWN not recommended) (§3.1) | **ACCEPTED 2026-12-29 (project lead): NON_REPRESENTABLE** |
| D-M6.3-06 | Sacubitril/valsartan (ARNI) | NON_REPRESENTABLE per frozen §4.3; never mapped to ARB `B` (§3.2) | **ACCEPTED 2026-12-29: NON_REPRESENTABLE; never ARB** |
| D-M6.3-07 | Glycemic baseline representation | NON_REPRESENTABLE for non-metformin antidiabetics / evaluate with label after a BP-invariance test (§3.3) | **ACCEPTED 2026-12-29: unsupported glycemic regimens NON_REPRESENTABLE** |
| D-M6.3-08 | Diabetes "borderline" (DIQ010 = 3) | UNKNOWN (least assumption) / KNOWN_ABSENCE as a labelled assumption (§3.4) | **ACCEPTED 2026-12-29: UNKNOWN** |
| D-M6.3-09 | M1 `fibrate = UNKNOWN` means "type unknown", not "use unknown"; fibrate use unknown is unrepresentable (contained: such patients are INSUFFICIENT_INFORMATION) | record (§8) | **RESOLVED: recorded limitation**, no code change (§R-09) *(was: open: record)* |
| D-M6.3-10 | BP-relevance operationalisation (RXQ / BPQ050A; SBP < 130 with medication unknown) | §5.1 | **RESOLVED (operationalisation)**: RXQ BP-lowering drug OR BPQ050A = 1; deviation-log entry DL-01 APPROVED 2026-12-29 (§R-10) *(was: open. Interim in code: prescription list only; undetermined → `ELIGIBILITY_UNDETERMINED`)* |
| D-M6.3-11 | Valid BP-reading definition | §4, §5.1 | **RESOLVED**: a released reading is valid; NCHS edits enforced as contract checks (§R-11) *(was: open. Interim in code: a reading is valid if present and inside M1 `RANGES` (DBP 0 invalid); SBP and DBP averaged separately; ≥ 1 valid of each required)* |
| D-M6.3-12 | Creatinine IDMS traceability (eGFR) | §4 | **RESOLVED**: creatinine method standardized against ID/MS (§R-12) *(was: open)* |
| D-M6.3-13 | Deviation-log wording for non-BP NON_REPRESENTABLE reasons | §8 | **RESOLVED**: deviation-log entry DL-02 APPROVED 2026-12-29 (§R-13) *(was: open)* |
| D-M6.3-14 | "Unspecified statin" products | §4 | **RESOLVED**: tier 1 under frozen §4.3 / D-M6-08, label `STATIN_AGENT_UNSPECIFIED` (§R-14) *(was: open. Fail closed in code: `PENDING_D-M6.3-14` (non-synthetic runs refused))* |
| D-M6.3-15 | RXQ "past 30 days" as current use (`MEDS_PAST_30_DAYS`) | §4 | **EVIDENCE GAP, retained as labelled assumption** (`MEDS_PAST_30_DAYS`); covered by DL-01 (§R-15) *(was: open (label applied in code))* |
| D-M6.3-16 | Lipid-lowering drugs other than statins / fibrates (e.g. ezetimibe) at baseline: currently recorded but not represented (measured TC already reflects them) | M6.3-2 implementation | **RESOLVED (conservative)**: NON_REPRESENTABLE `LIPID_AGENT_OUTSIDE_MODEL`; unspecified antihyperlipidemic → INSUFFICIENT_INFORMATION (§R-16) *(was: open (new))* |
| D-M6.3-17 | Thiazide-class agents other than HCTZ / chlorthalidone (e.g. indapamide, metolazone): currently NON_REPRESENTABLE, because M1's class-D rules are agent-specific (HCTZ vs chlorthalidone) | M6.3-2 implementation | **RESOLVED (conservative)**: kept NON_REPRESENTABLE; unspecified thiazide also NON_REPRESENTABLE (§R-17) *(was: open (new; conservative interim))* |

**Implementation rules within the approved specification (M6.3-2, 2026-12-29; not clinical decisions):**
- non-dihydropyridine CCBs (diltiazem, verapamil) are NON_REPRESENTABLE, because M1 class C is dihydropyridine (`ontology.py`);
- derived values (mean BP, eGFR) are rounded to 3 decimals, because M1 refuses more and never rounds itself;
- an input-contract violation (unknown code, out-of-range lab value, unknown category) refuses the whole run (exit 1) rather than producing a per-record error status. This is stricter than spec §6.

## Resolution of D-M6.3-09…17 (2026-12-29)
Sources read on 2026-12-29 (documentation pages only; no data file downloaded):

| Tag | Source |
|---|---|
| [BPQ] | P_BPQ codebook, `wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_BPQ.htm` |
| [BPXO] | P_BPXO codebook, `…/2017/DataFiles/P_BPXO.htm` |
| [RX] | P_RXQ_RX codebook, `…/2017/DataFiles/P_RXQ_RX.htm` |
| [DRUG] | RXQ_DRUG documentation (Appendices 2–3), `…/1988/DataFiles/RXQ_DRUG.htm` (December 2019 Multum Lexicon) |
| [BIO] | P_BIOPRO codebook, `…/2017/DataFiles/P_BIOPRO.htm` |
| [CRE] | creatinine laboratory method files `…/2017/labmethods/BIOPRO-J-MET-Creatinine-508.pdf` and `…/2019/labmethods/BIOPRO-K-MET-Creatinine-508.pdf` |

- **§R-09 — fibrate use unknown.**
  - Question: how to represent "fibrate use unknown". M1 `fibrate = UNKNOWN` means "type unknown".
  - Finding: unknown use arises only with RXDUSE 7/9/missing. Those records are INSUFFICIENT_INFORMATION in any case [RX; code], because M1 needs a concrete baseline BP/statin state.
  - Disposition: a recorded limitation; no representation is needed.
- **§R-10 — BP relevance.**
  - Question: which sources show "currently taking a BP-lowering drug of any class (RXQ_RX / BPQ)" (frozen §4.3).
  - Evidence:
    - [RX]: past-30-day prescription use with drug names; "asked to show the interviewer the medication containers".
    - [BPQ]: BPQ050A "{Are you/Is SP} now taking prescribed medicine?", label "Now taking prescribed medicine for HBP". BPQ040A = 2/7/9 skips to BPQ080, and the 3,279 non-missing BPQ050A values equal BPQ040A = 1. The routing is inferred from the counts; the page does not state it.
  - Rule implemented:
    - relevant if mean SBP ≥ 130, or a BP-lowering drug is in the list, or BPQ050A = 1;
    - BPQ050A = 2/missing is not evidence of absence, because "any class" includes other indications;
    - SBP < 130 (or none valid) with medication use unknown and no positive source → `ELIGIBILITY_UNDETERMINED`;
    - BPQ050A = 1 with a known list lacking any BP-lowering drug → eligible, INSUFFICIENT_INFORMATION `BP_MEDICATION_SOURCES_DISCORDANT`.
  - Limitation: frozen §4.3 requires the exact operationalisation to be logged before outcomes, hence **DL-01 (PROPOSED)**.
- **§R-11 — valid BP reading.**
  - Evidence [BPXO]:
    - "three consecutive BP measurements were taken 60 seconds apart";
    - NCHS edits: "Systolic BP cannot be greater than 300 mmHg"; "Systolic blood pressure must be greater than diastolic BP"; "If there is no systolic BP, there can be no diastolic BP. However, there can be a systolic measurement without a diastolic measurement.";
    - ranges SBP 52–225 and DBP 28–151, with no zero or special codes. (DBP 0 = inaudible belongs to the auscultatory BPX file, not BPXO.)
  - Rule: every released reading is valid; SBP and DBP are averaged separately over the available readings (frozen §4.3, "mean of available examination readings"). A reading that violates the NCHS edits or M1's plausibility range is an input-contract error, no longer silently dropped.
  - Not stated in the source: what happens to failed readings, or a minimum reading count. None is imposed beyond the frozen "no valid SBP / DBP" exclusion.
- **§R-12 — creatinine standardization.**
  - Evidence:
    - [CRE], both cycles: "Traceability: This method has been standardized against ID/MS". Roche CREP2 enzymatic method on Cobas 6000 (c501); calibrator Roche C.F.A.S.
    - [BIO]: enzymatic method; Cobas 6000 used for 2017–March 2020. Deming equations to the 2015–2016 DxC 660i are given for trend analyses only. They are not needed within one cycle.
  - Disposition: CKD-EPI 2021 applies to the released LBXSCR without recalibration. Label `EGFR_CKD_EPI_2021_IDMS_TRACEABLE`.
  - Limitation: [BIO] names two laboratories (ARDL and Collaborative Laboratory Services) without reconciling them. The method files name ARDL.
- **§R-13 — deviation wording.**
  - Drafted as **DL-02 (PROPOSED)** in `phase10_m6_deviation_log.md`.
  - A protocol-level record requires the project lead's sign-off before any outcome.
- **§R-14 — unspecified statin.**
  - Evidence [DRUG]: "c00173 HMG-COA REDUCTASE INHIBITORS - UNSPECIFIED"; "Unspecified products with known therapeutic action have drug codes beginning with a 'c'"; such products "were assigned to their respective therapeutic category".
  - Rule: the statin class is known. Frozen §4.3 / D-M6-08 assigns tier 1 to statins as a labelled assumption whatever the agent, since no dose exists for any statin. So tier 1, plus `STATIN_AGENT_UNSPECIFIED`.
  - No new equivalence is introduced: M1/M2 use the tier only.
- **§R-15 — past 30 days vs current use.**
  - Evidence [RX]: "use of prescription medications during a one-month period prior to the participant's interview date". RXDDAYS is the duration of use. No variable states use at the examination date.
  - Disposition: **cannot be resolved from evidence.** The labelled assumption `MEDS_PAST_30_DAYS` is retained and declared in DL-01.
  - BPQ050A ("now taking") corroborates current use for antihypertensives only.
- **§R-16 — other lipid-lowering drugs.**
  - Evidence [DRUG]: ezetimibe (316 cholesterol absorption inhibitors); "EZETIMIBE; SIMVASTATIN" (317 antihyperlipidemic combinations); bile acid sequestrants 252; PCSK9 inhibitors 484; niacin listed; c00019 antihyperlipidemic unspecified.
  - Model fact [code]: Sec-CARE's lipid state is the statin tier (+ fibrate) only.
  - No cited source supports applying the M2 statin effect model on top of these agents. Treating them as absent would let an unsupported regimen enter the evaluation silently.
  - Rule:
    - `LIPID_OTHER` → NON_REPRESENTABLE `LIPID_AGENT_OUTSIDE_MODEL`;
    - `LIPID_UNSPECIFIED` (could be a statin) → INSUFFICIENT_INFORMATION `UNSPECIFIED_ANTIHYPERLIPIDEMIC`.
  - A less conservative rule would need new evidence and your approval.
- **§R-17 — other thiazide-type agents.**
  - Evidence [DRUG]: category 156 "THIAZIDE AND THIAZIDE-LIKE DIURETICS". The drug list includes indapamide, metolazone, chlorothiazide, methyclothiazide, bendroflumethiazide and others, plus c00156 unspecified.
  - Model fact [code]: M1 class D is defined by `d_agent(hctz). d_agent(chlorthalidone).` with agent-specific rules (C-HCTZ-CKD; R-CHLOR-CLICK, `rules_temporal.lp` lines 81–82, 253–272).
  - Mapping another agent to D would apply HCTZ/chlorthalidone rules to it, an unsupported equivalence.
  - Rule: kept NON_REPRESENTABLE; unspecified thiazide → NON_REPRESENTABLE `THIAZIDE_AGENT_UNSPECIFIED`.

**Related evidence used in the implementation:**

| Item | Evidence | Effect |
|---|---|---|
| ARNI (D-M6.3-06) | [DRUG]: "d08369 SACUBITRIL; VALSARTAN"; category 482 "ANGIOTENSIN RECEPTOR BLOCKERS AND NEPRILYSIN INHIBITORS" | The [U] item is closed. The product-level name rule stays |
| Antidiabetics (D-M6.3-07) | [DRUG]: 99 antidiabetic agents (214, 213, 215, 371, 458, 373, 271, 282, 216, 372, 314; c00099 unspecified) | Vocabulary extended (meglitinide, alpha-glucosidase inhibitor, amylin analog). Unspecified antidiabetic → INSUFFICIENT_INFORMATION |
| Ingestion constraint (M6.3-4) | [DRUG]: "the file does not distinguish the therapeutic category of each ingredient"; multi-ingredient names are listed alphabetically | Per-ingredient classes must be assigned **by ingredient name**. The synthetic schema's per-ingredient category is a translation output, not a field NHANES provides |
| Unknown drugs | [RX]: RXDDRUG 55555 unknown, 77777 refused, 99999 don't know; "'Unknown' drugs … were not assigned a therapeutic drug category" | → `UNIDENTIFIED` → INSUFFICIENT_INFORMATION |
| Blank drug rows | [RX]: RXDDRUG blank 8,716 = RXDUSE 2 (8,701) + 7 (7) + 9 (8) | Consistent with the parser rule: drug rows only when RXDUSE = 1 |

## Limitations
### L-M6.3-01: M3 planner requires the ASP patient constant `p`
- **Finding (M6.3-1, 2026-12-08)** [code]:
  - `sec_care/planner/planner.py` matches derived ASP atoms as strings containing the constant `p` (e.g. `forbidden_class(p,…)`, `state_forbidden(p,…)`, `hyperkalemia(p)`, `pregnant(p)`, `ckd_lt30(p)`, `stage2_trigger(p)`, `combo_indicated(p)`, `dual_available(p)`; lines 167–200);
  - `sec_care/planner/m1_bridge.py` `force()` (lines 115–125) and `bound_violations()` (line 142) emit constraints and facts with `p`;
  - the M4 verifier, by contrast, uses `profile.pid` (`verifier.py` line 187).
- **Effect if violated:**
  - with `PatientProfile.pid ≠ "p"`, M3's derived-fact lookups and pins miss;
  - the planner's internal consistency checks then raise (RuntimeErrors such as "the verifier found verified BP plans the planner missed", "M1 admitted a plan outside the structural action space") or it reports no admissible trajectory;
  - observed in the first M6.3-1 smoke run (7 of 13 synthetic patients). No affected scenario was counted as a success.
- **Scope:** M3 (and B0 through it). M1 rules, M2, M4 and M5 accept any valid pid. It was not detected earlier because the M1–M5 tests use the default pid `"p"`.
- **Handling (no M1–M5 change):**
  - the evaluation harness always passes `pid="p"` to M1–M5 (`sec_care/eval/methods/b0.py` `M3_PATIENT_CONSTANT`) and keeps the record id only in `PatientResult.pid`;
  - B0 refuses any other pid explicitly, recorded as `EVALUATION_ERROR`.
- **Integrity evidence** (`tests_seccare/test_eval_acceptance.py`, `test_eval_b0.py`):
  - record ids are preserved in `patients.jsonl` and `scenario_counts.csv`;
  - no output carries `p` as an id;
  - scenario results carry no pid;
  - results are independent of batch order (no state carried between patients);
  - M1 receives `p` while the record keeps its id;
  - duplicate record ids are rejected;
  - no M1–M5 cache is keyed by patient (the `lru_cache`s hold only the rule program and parameter registries; the planner's simulation cache is local to each call).
- **Status:** limitation recorded; workaround in the harness. A fix would require reopening M3 (explicit authorization needed).

## D-M6.3-18 — Multum category membership does not establish an antihypertensive indication (2026-12-29)
- **Question:** may membership of a broad RXQ_DRUG cardiovascular category be taken as evidence that a
  participant is "currently taking a BP-lowering drug" (frozen §4.3, DL-01)?
- **Finding (defect, raised by the project lead during M6.3-4 validation):** the first ingestion classification
  treated every category under parent 40 as antihypertensive, so **tamsulosin** (43) and **acetazolamide**
  (157, under 49) were counted as BP-lowering.
- **Evidence** (downloaded `RXQ_DRUG.htm` Appendix 3; `RXQ_DRUG.xpt`): the hierarchy lists *mechanism* classes
  under 40 CARDIOVASCULAR AGENTS; indication-defined categories exist separately (41 agents for hypertensive
  emergencies; 55 antihypertensive combinations). Category 43 contains tamsulosin, alfuzosin and silodosin as
  well as doxazosin, terazosin and prazosin; 157 contains acetazolamide; 45 contains nitroglycerin; 303 contains
  riociguat and sildenafil. No statement establishing an antihypertensive indication for these agents was found
  in the downloaded documentation, and none was assumed.
- **Resolution (implemented; two tiers):**
  - eligibility: only categories 42, 56, 48 and 156 (`mapping.BP_ELIGIBILITY_CLASSES`), plus BPQ050A = 1;
  - representability: every other BP-affecting agent still gives NON_REPRESENTABLE, with the new reason
    `BP_AGENT_INDICATION_NOT_ESTABLISHED` where no specific class reason applies;
  - relevance resting solely on such an agent: `BP_RELEVANCE_UNDETERMINED_INDICATION`, outside N_elig, flagged
    `PENDING_D-M6.3-18` so any non-synthetic run is refused.
- **Checked for the same problem elsewhere:** lipid (19) and antidiabetic (99) parents are fallbacks to
  NON_REPRESENTABLE / INSUFFICIENT_INFORMATION only; beta-blocker, loop, potassium-sparing and aldosterone
  categories were affected in the eligibility tier only and are now unestablished; ARNI keeps conferring
  eligibility because the product contains an ARB ingredient; `h00024` is named "antihypertensive agents" and so
  establishes the indication by name, while `c00049` "diuretics - unspecified" does not.
- **Status:** **resolved in code (conservative); the DL-01 amendment DL-01a is PROPOSED and needs project-lead
  approval.** Effect: N_elig 3,012 -> 2,905; EVALUABLE 1,578 -> 1,570; 141 participants undetermined.

## D-M6.3-19 — Multum category 342 RENIN INHIBITORS is unmapped (latent; 2026-12-29)
- **Finding:** category **342 RENIN INHIBITORS** (aliskiren) appears in none of `ingest.BP_CODES`, `LIPID_CODES` or
  `GLYC_CODES`, so it classifies as `OTHER` and the mapper ignores it: it neither confers BP relevance nor blocks
  representability.
- **Current impact: none.** No participant in the 2017-March 2020 release uses any aliskiren product (0 rows in
  P_RXQ_RX for d06665, d07077, d07486), so no count in `phase10_m6_3_4_ingestion_report.md` changes.
- **Why it still matters:** `d07486 ALISKIREN; VALSARTAN` carries categories 55/470, and its valsartan ingredient
  maps to ARB. Such a record would be mapped as a plain ARB baseline with the renin inhibitor silently dropped -
  the same failure mode as D-M6.3-18. Relevant to the pooled-cycle secondary cohort D2 (D-M6-03).
- **Proposed (NOT implemented, needs project-lead approval):** add `(342, "BP_EFFECT_NOT_ESTABLISHED")` to
  `BP_CODES`, and make an unrecognised category under parent 40 CARDIOVASCULAR AGENTS a mapping contract error
  instead of `OTHER`.
- **Sweep performed:** every cardiovascular product actually used was checked. The only unclassified ones are
  antiarrhythmics (46), inotropes (50), miscellaneous cardiovascular agents (51) and vasopressors (54) - none an
  antihypertensive class; all are correctly excluded from eligibility.
- **Status: OPEN (latent, no current effect).** Does not block G6.

## D-M6.3-18 — RESOLVED (project lead approved DL-01a, 2026-12-29)
- **Decision:** membership of an RXQ_DRUG Multum therapeutic category establishes "a drug in a BP-lowering
  category" **only** for 42 ACE inhibitors, 56 angiotensin II inhibitors, 48 calcium channel blocking agents and
  156 thiazide and thiazide-like diuretics, plus the corresponding ingredients of 55 antihypertensive combinations.
  Implemented exactly as documented; **not broadened or reinterpreted**.
- **Implementation:** `mapping.BP_ELIGIBILITY_CLASSES` (eligibility tier) and `mapping.NR_BP_INDICATION_NOT_
  ESTABLISHED` / `cohort.BP_INDICATION_UNDETERMINED` (representability and undetermined tiers) are unchanged from
  the approved text. The interim fail-closed hold was removed from `cohort.process`: records whose BP relevance
  rests solely on an unestablished agent are still reported as `BP_RELEVANCE_UNDETERMINED_INDICATION` outside
  N_elig (**141 participants**), but no longer carry `PENDING_D-M6.3-18`.
- **Re-ingestion under the approved decision (2026-12-29):** counts **unchanged** — N_elig 2,905; EVALUABLE 1,570;
  NON_REPRESENTABLE 1,276; INSUFFICIENT_INFORMATION 59; `pending_decisions` now `[]`; 0 contract errors; 0 invalid
  M1 profiles. `raw_records.jsonl` byte-identical; `mapping_records.jsonl` changed only by the emptied `pending`
  field (`0645cdd4ff582172…` -> `7e4fe96d058d645f…`).
- **Consistency check:** the frozen PILOT-SEL-1 selection regenerated to the **same 100 record ids and the same
  `selection_sha256 ac1945a4…`**, and `pilot_input.json` is byte-identical — confirming that the decision does not
  alter the EVALUABLE pool.
- **Status: RESOLVED and APPROVED.** No longer blocks G8.
