# Phase 10 — M6.3-5: 100-patient pilot — proposed execution plan and approval checklist
**Project:** Sec-CARE · **Date:** 2026-12-29 · **Status: PROPOSED. Not authorized. Not executed.**

Prepared under "G6 preparation only". **No pilot was run**, no scenario budget was set (G7), no B5 or comparative
evaluation was run (G2), no main evaluation was run (G8), and no E1 / E1-any / RQ1–RQ4 quantity was computed.

Governing documents: frozen `phase10_m6_plan.md` §4.4–§4.5, §9.5; `phase10_m6_3_architecture.md` §8, §10 (the pilot
is step **M6.3-5**, gate **G6**); `phase10_m6_deviation_log.md`; `phase10_m6_3_decision_register.md`;
`phase10_m6_3_4_ingestion_report.md`.

---

## 1. What the frozen protocol permits the pilot to be
Frozen §4.5, verbatim scope: "**A data and software feasibility exercise only:** mapping defects, applicability
counts, runtime, the scenario-budget estimate, harness tests." It is "**not representative** (patients may be chosen
to cover edge cases), **not** a clinical benchmark, **not** a statistical validation", with "no hypothesis test and
no effect estimate"; "pilot results are not used as evidence", and pilot observations may not alter the frozen
cohort rules except through the §4.3 logged-amendment rule.

Two consequences bind this plan:
1. **Purposive, edge-case-covering selection is explicitly allowed**, so the selection rule needs only to be
   prespecified and deterministic — not random and not representative.
2. **No success metric may be produced.** E1, E1-any, status proportions and their confidence intervals are
   main-evaluation outputs and are out of scope (see §6).

## 2. Preconditions already verified (2026-12-29)

| Precondition | Result |
|---|---|
| Ingestion reproducible | **Re-ran `sec_care.eval.ingest` from the same raw manifest into a clean directory: `raw_records.jsonl`, `mapping_records.jsonl`, `cohort_flow.csv` and `ingestion_report.json` are all byte-identical (SHA-256 equal). Exit code 0.** |
| Cohort reproducible | `mapping_records.jsonl` holds 15,560 records in ascending SEQN order, ids unique; N_elig 2,905; EVALUABLE 1,570; NON_REPRESENTABLE 1,276; INSUFFICIENT_INFORMATION 59 |
| Raw inputs unchanged | `ingest.verify_raw` re-checks every XPT against the manifest SHA-256 on each load; an altered file aborts (tested) |
| Deterministic selection possible | yes — selection is a pure function of `mapping_records.jsonl`, which is byte-reproducible; no RNG is required anywhere (§4) |
| Frozen artefacts intact | M6.1 plan md5 `e076fcc2610b29ae528f30a68e5c31a9`; CARE-LG working tree clean; `data/` excluded from Git |
| Tests | focused 180 passed; full suite 1,600 passed (not rerun for this plan) |

## 3. The exact project-lead approval still outstanding (not granted here)
**DL-01a**, `phase10_m6_deviation_log.md`, status *PROPOSED, awaiting project-lead sign-off (2026-12-29)*. It amends
**DL-01 criterion (a) only**. The decision the project lead must take is exactly this:

> Does membership of an RXQ_DRUG Multum therapeutic category establish "a drug in a BP-lowering category" **only**
> for categories 42 (ACE inhibitors), 56 (angiotensin II inhibitors), 48 (calcium channel blocking agents) and 156
> (thiazide and thiazide-like diuretics), plus the corresponding ingredients of 55 (antihypertensive combinations)?

Everything else in DL-01a follows from that single answer: other BP-affecting agents still block representability
(`BP_AGENT_INDICATION_NOT_ESTABLISHED`), and a participant whose relevance would rest solely on such an agent is
reported as `BP_RELEVANCE_UNDETERMINED_INDICATION`, outside N_elig. DL-01 criterion (b) (BPQ050A = 1), the cohort
definition, the primary endpoint, the estimand and the analysis are unchanged.

- **Approve as written** → N_elig stays 2,905; 141 participants undetermined; `D-M6.3-18` is closed and the
  fail-closed gate opens.
- **Reject** → the project lead names the further categories or agents that do establish the indication, with a
  citable source; `mapping.BP_ELIGIBILITY_CLASSES` is widened, ingestion is re-run, and the counts change.

**This plan does not approve DL-01a and does not assume either outcome.**

## 4. Proposed pilot selection rule (prespecified, deterministic, no RNG) — **PILOT-SEL-1**
Input: `data/processed/nhanes_2017_2020/mapping_records.jsonl` (byte-reproducible). Pool: the **1,570** records with
`cohort_status = ELIGIBLE` and `mapping_status = EVALUABLE`, read in ascending SEQN.

- **Stage A — edge-case coverage.** Visit the coverage cells below in the fixed order given and select the
  lowest-SEQN pool record not yet selected that falls in the cell. A cell with no record is skipped and recorded.
  1. each observed baseline BP state, in `ontology.BP_STATES` order (12 of the 16 states occur: 0, A, B, C, D, AC,
     AD, BC, BD, CD, ACD, BCD; the four double-dose states A2/B2/C2/D2 do not occur, because the observed dose is
     UNKNOWN for every participant);
  2. each observed count of UNKNOWN mapped inputs (7, 8, 9, 10, 11, 12) — the runtime driver;
  3. `STANDARD_DOSE_ASSUMED` present / absent; `STATIN_TIER1_ASSUMED` present / absent;
  4. `pregnant` UNKNOWN present / absent; `dialysis` UNKNOWN present / absent; `diabetes_dx` UNKNOWN present / absent.
- **Stage B — fill.** Add the remaining pool records in ascending SEQN until exactly **100** are selected.
- **Freeze.** Write `pilot_selection.json` (the 100 `record_id`s, the rule id `PILOT-SEL-1`, the source file's
  SHA-256) and record its own SHA-256 **before** the run. Re-running the rule on the same input must reproduce the
  file byte-for-byte; this is checked.

Rationale: deterministic, auditable, independent of execution order, and aimed at the §4.5 purposes (runtime spread,
branch-count spread, mapping-assumption coverage). It is **not** a sample and supports no population statement.

## 5. Blocking prerequisites that are *not* satisfied today
The pilot **cannot be executed with the harness as it stands**. Three are hard blocks; all need project-lead
decisions because they change harness behaviour.

| # | Prerequisite | Why it blocks | Proposed resolution (needs approval) |
|---|---|---|---|
| **P1** | **DL-01a approval** | `run.evaluate_raw` refuses any non-synthetic run while **any** processed record carries a pending decision; 141 records carry `D-M6.3-18`. This is the intended fail-closed gate | approve or reject DL-01a (§3); then clear the `pending` flag in `cohort.process` |
| **P2** | **No pilot mode exists** | `config.MODES = ("synthetic", "main")`. Real records are `synthetic: false`, so synthetic mode rejects them; `main` mode **requires an explicit `scenario_budget`**, whose value by D-M6-16 is supposed to come *from the pilot* — a circular dependency, and `main` is the main-evaluation mode | add `mode = "pilot"`: accepts non-synthetic records, allows `scenario_budget = None` (unbounded, with the wall-clock stop rule of §7), stamps milestone `M6.3-5` and a feasibility-only disclaimer |
| **P3** | **The runner would compute outcome statistics** | `run.write_tables` unconditionally writes `e1.csv`, `status_distribution.csv` and `e1_by_bp_treatment_stratum_exploratory.csv` — E1, E1-any and Wilson CIs. Running it on real records would produce main-evaluation results, contrary to §4.5 | in pilot mode, **do not call the estimand layer at all**: emit only `scenario_counts.csv`, `timings.csv` and a defect log; add a test asserting no `e1*` / `status_distribution*` file is produced |
| P4 | Input-format gap | `run.load_raw_records` expects `{"records": [...]}` JSON; ingestion writes JSONL | new `sec_care/eval/pilot.py`: applies PILOT-SEL-1 and writes the pilot input file |
| P5 | Tests for the above | architecture §9 requires tests per stage | selection determinism, pilot-mode gating, no-outcome-tables, byte-identical re-run |

**Known feasibility risk, now quantified from the ingestion outputs:** every one of the 1,570 EVALUABLE participants
has **7–12 UNKNOWN mapped inputs** (795 have 8, 705 have 9). `alt_uln`, `acute_hepatic_failure`, `aki_flag`,
`risk10_percent`, `asthma`, `asthma_uncontrolled` and `compelling_cardiac_indication` are UNKNOWN for **all** of
them; `dialysis` for 1,530; `pregnant` for 721. M1 relevance gating decides how many of these actually require a
branch, but the frozen §4.4 warning that "S0 may therefore be small" is clearly live, and per-patient scenario
counts (hence runtime) may be large. **This is precisely what the pilot is for, and it is why P2's unbounded-budget
provision matters.** No scenario count has been enumerated.

## 6. Confirmation that the pilot computes no main-evaluation result
Under the plan above the pilot **does not** compute or publish: E1, E1-any, status proportions, confidence
intervals, stratum summaries, RQ1–RQ4 quantities, any comparator (B2/B3/B4/B5/B6/B1/B7), any hypothesis test or
effect estimate, or any CARE-LG comparison. Enforcement is structural, not editorial:
1. `cfg.methods` stays `("B0",)`; `AUTHORIZED_METHODS` is unchanged, so no comparator can be requested.
2. Pilot mode never calls `estimands.method_summary` / `stratum_summary` (P3), so no E1 value exists to publish.
3. Per-patient statuses are written **only** to a defect-diagnosis file, marked non-reportable, and are not
   aggregated into proportions.
4. A test asserts the pilot output directory contains no `e1*.csv` and no `status_distribution*.csv`.
5. The pilot manifest carries milestone `M6.3-5` and the feasibility-only disclaimer, so its outputs cannot be
   mistaken for a main run.

## 7. Pilot inputs, outputs, checks and failure criteria

**Inputs:** `mapping_records.jsonl` + `raw_records.jsonl` (hashes recorded); `pilot_selection.json` (PILOT-SEL-1,
frozen before the run); `EvalConfig(mode="pilot", target_sbp=130.0, methods=("B0",), scenario_budget=None,
lipid_mode="maintain", run_m5=True, m5_c_values=(1.0, 2.0))` with its canonical JSON and SHA-256.

**Outputs** (all under `data/processed/nhanes_2017_2020/pilot/`, outside Git):
`pilot_selection.json`; `patients.jsonl` (per-patient record id, analysis set, raw/unique leaf counts, per-scenario
statuses — diagnostic only); `tables/scenario_counts.csv`; `tables/timings.csv` (per-patient and per-scenario wall
time); `defects.json` (contract errors, evaluation errors, enumeration errors, unexpected statuses);
`manifest.json` (config hash, input hashes, `sec_care/` file hashes, lockfile hash, Python/clingo/pandas versions,
output hashes); `run_info.json` (timestamps, excluded from determinism checks).

**Checks to run and record:**
1. selection reproducibility — re-apply PILOT-SEL-1, file byte-identical;
2. determinism (frozen §9.5) — re-run the 100 patients, `patients.jsonl` and `tables/*.csv` byte-identical;
3. record-id integrity — all 100 ids preserved in outputs; no output carries the ASP constant `p` as an id
   (L-M6.3-01);
4. M1–M5 integrity — file hashes in the manifest equal those of the accepted milestones; CARE-LG untouched;
5. mapping defects — every unexpected status, contract error or enumeration error logged with its record id;
6. applicability counts — S0 / S1 membership and leaf counts per patient (counts only, never proportions of success);
7. runtime — per-scenario and per-patient wall time, and the resulting **scenario-budget evidence** to be handed to
   G7 (the pilot reports timings; **it does not set the budget**);
8. empirical hepatic / ALT invariance check (architecture §10, M6.3-5 scope);
9. no-outcome check — output directory contains no E1 or status-proportion table.

**Failure criteria (stop and report; do not proceed to G7):**
- exit code 2 — any `EVALUATION_ERROR` (harness defect, never hidden);
- exit code 1 — any input-contract or configuration error;
- any `EnumerationError`, or any leaf failing re-verification;
- re-run not byte-identical;
- any record id lost, duplicated or replaced by `p`;
- any M1–M5 or CARE-LG hash changed;
- **wall-clock stop rule:** > 30 min for a single patient, or > 8 h in total → abort, record how far it got, and
  report the runtime finding (an abort on this rule is a *result* of the feasibility exercise, not a failure of it);
- any E1 / proportion / CI appearing in any output.

**Estimated effort before execution:** P2–P5 are roughly 150–250 lines of new code plus tests, confined to
`sec_care/eval/` (`config.py`, `run.py`, new `pilot.py`). No M1–M5 file and no frozen document is touched.

## 8. Does any unresolved decision actually block the pilot?

| Decision | Blocks the pilot? |
|---|---|
| **D-M6.3-18 / DL-01a** | **YES — hard block.** Fail-closed gate in `run.evaluate_raw` (P1) |
| D-M6.3-02 (B5 design choices) | No — B5 is out of scope and unauthorized (G2) |
| D-M6.3-03 / D-M6-16 (budget **value**) | No — and it must stay open: the pilot supplies the evidence; setting it is G7 |
| D-M6.3-15 (past-30-day use = current use) | No — evidence gap retained as the labelled assumption `MEDS_PAST_30_DAYS`, applied to all 1,570 evaluable records |
| D-M6-19 (dialysis) | No — carried; `dialysis` is UNKNOWN for 1,530 of 1,570 and is branched, never assumed absent |
| D-M1-ESCAL-PROVISIONAL | No — carried limitation; must be restated in any pilot report |
| L-M6.3-01 (planner hard-codes ASP constant `p`) | No — harness workaround in place and test-pinned; re-checked as pilot check 3 |
| D-M6-12 / D-M6-14 (CARE-LG) | No — CARE-LG comparison is out of scope and remains withheld |
| D-M6-07 / D-M6-15 (S2 assignments) | No — S2 is secondary and not part of the pilot |

So **exactly one** unresolved decision blocks the pilot: **D-M6.3-18, via DL-01a**.

## 9. G6 approval checklist
Items 1–4 are required before any pilot code runs; 5–7 are the project lead's choices about how it runs.

- [ ] **1. DL-01a** — approve as written, or reject and name the further categories/agents with a source (§3).
- [ ] **2. G6 — authorize the 100-patient pilot** as a feasibility exercise under frozen §4.5.
- [ ] **3. Authorize the harness changes P2–P5** — pilot mode, no-outcome-table enforcement, selection module, tests
      (confined to `sec_care/eval/`; no M1–M5 and no frozen-document change).
- [ ] **4. Approve the selection rule PILOT-SEL-1** (§4), or specify a different prespecified deterministic rule.
- [ ] **5. Approve the wall-clock stop rule** — 30 min per patient / 8 h total, or set other values.
- [ ] **6. Confirm the pilot configuration** — target SBP 130.0, methods `("B0",)`, `lipid_mode="maintain"`,
      `run_m5=True`, `m5_c_values=(1.0, 2.0)`, `scenario_budget=None`.
- [ ] **7. Confirm the reporting boundary** — the pilot reports defects, applicability counts and runtime only;
      the scenario-budget **value** stays for G7; G2 (B5), G7 and G8 remain closed.

**Not requested and not authorized by this plan:** executing the pilot, B5 or any comparator, setting a scenario
budget, and the main evaluation.

---

## 10. ARNI: checked against D-M6.3-06 — no conflict (2026-12-29)
Raised as a possible conflict between DL-01a (an ARNI confers BP relevance) and the approved **D-M6.3-06**
("sacubitril/valsartan NON_REPRESENTABLE; never mapped to ARB `B`"). *(The approval was recorded as D-M6.3-06;
D-M6.3-02 is the separate B5 decision.)* The two act on different tiers and both hold:

- `mapping.parse_medications` applies a **product-level** rule: if `sacubitril` is among the ingredients, the record
  gets `NR_ARNI` (`BP_AGENT_OUTSIDE_ACTION_SPACE:ARNI`), sets `any_bp_lowering = True`, and **`continue`s before the
  ingredient loop**, so the valsartan ingredient can never contribute the letter `B`. The code comment states this.
- Frozen §4.3 requires exactly this combination: such a participant is *in* the cohort and *not* representable.

**Verified on the real data:** 11 records carry an ARNI product. 5 are ELIGIBLE and all 5 are NON_REPRESENTABLE with
`BP_AGENT_OUTSIDE_ACTION_SPACE:ARNI`. **0 are EVALUABLE.** The other 6 are excluded for core-input reasons only
(4 AGE_OUT_OF_RANGE, 1 NO_VALID_BP, 1 MISSING_TC) — never for BP relevance.

## 11. Multum categories verified verbatim against the downloaded codebook
From `data/raw/nhanes_2017_2020/doc/RXQ_DRUG.htm` (Appendix 3 hierarchy), exact names:

| Id | Name in the codebook | Level | Use in Sec-CARE |
|---|---|---|---|
| 42 | ANGIOTENSIN CONVERTING ENZYME (ACE) INHIBITORS | 2 under 40 | eligibility + class A |
| 56 | ANGIOTENSIN II INHIBITORS | 2 under 40 | eligibility + class B |
| 48 | CALCIUM CHANNEL BLOCKING AGENTS | 2 under 40 | eligibility + class C (DHP only) |
| 156 | THIAZIDE AND THIAZIDE-LIKE DIURETICS | 3 under 49 DIURETICS | eligibility + class D (HCTZ / chlorthalidone only) |
| 55 | ANTIHYPERTENSIVE COMBINATIONS (467–479) | 2 under 40 | ingredient-level classes |
| 41 | AGENTS FOR HYPERTENSIVE EMERGENCIES | 2 under 40 | indication-defined; **0 products used** |
| 482 / 483 | ANGIOTENSIN RECEPTOR BLOCKERS AND NEPRILYSIN INHIBITORS / NEPRILYSIN INHIBITORS | 2 under 40 | ARNI (§10) |

The existence of 41 and 55 as separate indication-defined categories is the documentary basis for DL-01a: the
remaining children of 40 are mechanism classes (43, 44, 45, 46, 49/157, 50, 51, 52, 53, 54, 303, 340, 342, 430, 433).

**Latent gap found, zero current impact — proposed D-M6.3-19.** Category **342 RENIN INHIBITORS** (aliskiren) is in
none of `ingest.BP_CODES`, `LIPID_CODES` or `GLYC_CODES`, so it would classify as `OTHER` and be ignored by the
mapper — neither conferring relevance nor blocking representability. In the 2017–March 2020 release **no
participant uses any aliskiren product (0 rows)**, so no count in this report is affected. But `d07486
ALISKIREN; VALSARTAN` carries categories 55/470, whose valsartan ingredient maps to ARB: if such a product ever
appeared (for example in the pooled-cycle secondary cohort D2), the record would be mapped as a plain ARB baseline
with the renin inhibitor silently dropped. **Proposed fix (not implemented, needs approval): add
`(342, "BP_EFFECT_NOT_ESTABLISHED")` to `BP_CODES`, and make an unrecognised category under parent 40 a mapping
contract error rather than `OTHER`.** A sweep of every cardiovascular product actually used found no other case:
the unclassified ones are antiarrhythmics (46), inotropes (50), miscellaneous (51), vasopressors (54) — none an
antihypertensive class, and all correctly excluded from eligibility.

## 12. Minimal implementation plan for the pilot harness (not implemented)
Five steps, in execution order. Roughly 200 lines of new code plus one new test module, confined to
`sec_care/eval/`. **No M1–M5 file, no frozen document and no approved decision is touched.**

**Step 1 — `sec_care/eval/pilot.py` (new, ~90 lines).**
`SELECTION_RULE = "PILOT-SEL-1"`, `PILOT_N = 100`; `load_jsonl(path)` (the JSONL adapter, used for both
`mapping_records.jsonl` and `raw_records.jsonl`); `coverage_cells(record)` returning the §4 cell keys;
`select(records, n)` — pure, no RNG, Stage A then Stage B, returning ids plus the list of empty cells;
`write_selection(out, ids, source_sha256)` → `pilot_selection.json`; `build_input(raw_records, ids)` → writes
`pilot_input.json` as `{"records": [...]}`, which the existing loader already accepts. CLI:
`python -m sec_care.eval.pilot --processed DIR --out DIR`.

**Step 2 — `sec_care/eval/config.py` (3 lines).** `MODES = ("synthetic", "main", "pilot")`; in `validate()`, pilot
mode permits `scenario_budget = None` (the `main` requirement is untouched) and requires `methods == ("B0",)`; add
`pilot_stop_seconds_patient: Optional[int] = 1800` and `pilot_stop_seconds_total: Optional[int] = 28800`, used only
in pilot mode.

**Step 3 — `sec_care/eval/run.py` (surgical).** Split `write_tables` into `write_outcome_tables` (unchanged; E1,
status distribution, stratum) and `write_feasibility_tables` (`scenario_counts.csv` + new `timings.csv`). In
`run()`, a `pilot` run calls **only** the feasibility writer, so `estimands` is never reached on that path; the
manifest gets `milestone: "M6.3-5"`, a feasibility-only disclaimer, `selection_rule` and `selection_sha256`. Add the
wall-clock stop rule inside the `evaluate_raw` loop → new `PilotStopped` → exit code **3** with the partial count
recorded in `defects.json`. `load_raw_records` needs no change: it already accepts non-synthetic records outside
synthetic mode.

**Step 4 — `tests_seccare/test_eval_pilot.py` (new, ~13 tests).** Selection reproducible twice over; exactly 100 and
all EVALUABLE; Stage A covers every non-empty cell and records empty ones; selection invariant to input order;
pilot mode accepts non-synthetic records while synthetic mode still rejects them; pilot allows a `None` budget while
`main` still refuses one; **a pilot run produces no `e1*.csv`, no `status_distribution*.csv` and no stratum table**;
`estimands.method_summary` monkeypatched to raise is never called; byte-identical re-run on a small record set;
record ids preserved and no output carries `p` as an id; the stop rule fires and exits 3; a non-B0 method is
refused. Run this module plus `test_eval_ingest/mapping/cohort.py` only — no full-suite rerun.

**Step 5 — conditional on DL-01a.** When DL-01a is approved, drop the `pending = ("D-M6.3-18",)` line in
`cohort.process` and close D-M6.3-18 in the register. **No eligible record carries a pending decision** (verified:
all 141 are `ELIGIBILITY_UNDETERMINED`), so no evaluated record changes — but the fail-closed gate scans every
processed record and must be cleared by the approval, not by narrowing the gate.

## 13. Effect of the carried decisions on G6 and later milestones

| Decision | G6 (pilot) | G7 (budget) | G8 (main run) / write-up |
|---|---|---|---|
| **D-M6.3-18 / DL-01a** | **blocks** | blocks | blocks; changes N_elig if rejected |
| **D-M6-19** (dialysis skip, UNRESOLVED) | does not block, but **drives cost**: `dialysis` is UNKNOWN for 1,530 of 1,570 evaluable records, so almost every patient carries a `dialysis` branch and ×2 scenarios | the budget must be set with that branch present | a stated limitation; resolving it would materially shrink the scenario space |
| **D-M1-ESCAL-PROVISIONAL** (R-ESCAL-STAGE2 threshold unverified) | does not block | no effect | **must be restated in every report**; no clinical-validity claim for the escalation rule; interacts with `stage2`, which is needed for treatment-naive SBP 130–139 / DBP < 90 |
| **D-M6.3-15** (past-30-day use as current use) | does not block | no effect | labelled assumption `MEDS_PAST_30_DAYS` on all 1,570 evaluable records; a stated limitation, not a defect |
| **L-M6.3-01** (M3 hard-codes the ASP constant `p`) | does not block; workaround test-pinned | no effect | re-checked as pilot check 3; stays a recorded limitation |
| D-M6-12 / D-M6-14 (CARE-LG) | no | no | patient-level CARE-LG comparison stays withheld |
| D-M6-20 | resolved/supported | — | risk10 stays an explicit UNKNOWN for every participant |

None of these four requires resolution before G6. Only DL-01a does.

---

## 14. Implementation status (2026-12-29) — harness built, pilot NOT executed
Implemented under the project lead's approval of the G6 pilot harness. **The pilot itself was not run**, no B5, no
scenario budget, no main evaluation, and no outcome statistic exists.

**Files added**
- `sec_care/eval/pilot.py` — PILOT-SEL-1, the validated JSONL adapter, the freeze step and the pilot input builder.
- `tests_seccare/test_eval_pilot.py` — 33 focused tests.

**Files changed**
- `sec_care/eval/config.py` — `MODES` gains `"pilot"`; pilot permits `scenario_budget = None` (the `main`
  requirement is untouched), requires `methods == ("B0",)`, and adds `pilot_stop_seconds_patient` (1800) and
  `pilot_stop_seconds_total` (28800).
- `sec_care/eval/run.py` — `PilotStopped` and exit code 3; per-patient wall times; `write_feasibility_tables`;
  `pilot_patient_view`; `write_tables` now **raises** if called in pilot mode; `defects.json`; pilot manifest
  (`milestone M6.3-5`, feasibility disclaimer, `outcome_tables_written: false`, selection rule and hash).
- `tests_seccare/test_eval_config.py` — one parameter case: the "unknown mode" case used `mode="pilot"`, which is
  now an authorized mode, so it uses `mode="dry-run"`. Intent unchanged; `test_eval_pilot.py` adds its own
  positive and negative mode tests.

**Frozen selection (generated 2026-12-29; no evaluation performed)**
`data/processed/nhanes_2017_2020/pilot/` (outside Git, so the hashes are recorded here):

| Item | Value |
|---|---|
| Rule | `PILOT-SEL-1` |
| Pool (ELIGIBLE + EVALUABLE) | 1,570 |
| Selected | **100 unique ids** — stage A 28 (every fillable coverage cell), stage B 72 |
| Coverage cells filled / unfilled | 28 / **0** |
| `selection_sha256` (over the id list) | `ac1945a405c7cdbc8c631811d6245737ecf3886c8f2b189ea30ece191d36888d` |
| `source_sha256` (`mapping_records.jsonl`) | `0645cdd4ff5821726714e3e4e4dee063c2e5ed0c184f6c342463939f7d5da32f` |
| `pilot_selection.json` | `1435dbe20d64171a98ed4df4f681b19a7907dd968e41ce71a74363c710d72b9f` |
| `pilot_input.json` | `cd086b4cb8af0b14d805658aecba206c8b6137ebc9f4c16f2ccf5621d4cbf825` |

Re-running the selector into a clean directory reproduced both files **byte-for-byte**. The selection is tied to
`source_sha256`: if DL-01a is rejected and the mapping changes, the selection must be regenerated, which the
recorded source hash makes detectable.

**How requirement 6 is enforced structurally** (not editorially): pilot mode writes `pilot_patients.jsonl`, whose
per-method records have `e1_success` and `e1_any_success` **removed**; `write_tables` raises if reached in pilot
mode, so `estimands` is never imported into the pilot path; the only tables are `scenario_counts.csv`,
`timings.csv`, `applicability_counts.csv` and the existing `cohort_flow.csv` (data availability). Tests assert that
no `e1*.csv`, `status_distribution*.csv` or stratum table is produced, that a monkeypatched `method_summary` /
`stratum_summary` that raises is never called, and that the output text contains none of `e1_success`,
`e1_any_success`, `e1_lo`, `proportion`, `wilson`.

**Execution prerequisites still outstanding:** DL-01a approval (the fail-closed gate still refuses a non-synthetic
run while 141 records carry `D-M6.3-18`), and the `cohort.process` pending-flag removal that follows it. D-M6.3-19
remains open and latent. Nothing else blocks execution.

**Test results (2026-12-29).** Focused: `test_eval_pilot.py` **33 passed** (52.3 s), plus 218 passed across
`test_eval_config / determinism / acceptance / estimands / cohort / mapping / ingest`. Full regression, one clean
run with no concurrent edit: **`1633 passed in 396.54s`, exit code 0** (1,600 + 33 new). An earlier full run
reported `1 failed, 1632 passed`: `test_eval_determinism.py::test_two_runs_are_byte_identical` saw two different
`manifest.json` files because a `run.py` docstring edit landed between its two runs and `code_sha256` covers every
file under `sec_care/`. The test behaved correctly; the clean rerun passes. The pilot tests were also slimmed
(one shared module-scoped run over a five-record cover of the four dispositions instead of six full runs over all
21 fixture records): 436 s -> 52 s for the same 33 tests and the same assertions.
