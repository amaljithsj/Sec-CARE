# Phase 10 — M6.3 Decision and Limitation Register
**Project:** Sec-CARE · Created 2026-12-08 (M6.3-1 acceptance review).

Records decisions and limitations arising during M6.3 implementation. M1–M5 documents and code are not modified; limitations found in closed milestones are recorded here, with the harness-side handling.

## Decisions (from the architecture review, 2026-12-08)
| ID | Decision | Status |
|---|---|---|
| D-M6.3-01 | B0 uses the planner's native target-met semantics (PLANNED ⇔ the selected verified plan's SBP₃ point ≤ target) | adopted; verified in code and tests |
| D-M6.3-02 | B5 not authorized; four design choices open (class order, week-0 replacement, point vs conservative, dose escalation); no defaults | open (gate G2) |
| D-M6.3-03 | Scenario budget is a deterministic scenario count; the value comes from the pilot (D-M6-16) | type adopted; value open (G7) |
| D-M6.3-04 | Shared statin / glycemic / lifestyle policy reused through a thin tested adapter; no duplicated clinical logic | adopted (used once B5 is authorized) |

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
