# Sec-CARE — practical demonstration guide
*A 10–15 minute walkthrough using real artefacts already produced by this project. Nothing here needs to be
re-run; every file referenced exists on disk, and the commands can be executed live if preferred.*

> **Research software. NOT for clinical use.** Every value shown is a model-based prediction, not a clinical
> expectation for any patient.

---

## Demo 0 — Setup check (30 s)

```bash
cd C:\AI_Research
.venv-seccare\Scripts\python.exe -c "import clingo, pandas; print('clingo', clingo.__version__, '| pandas', pandas.__version__)"
```
Expected: `clingo 5.8.3 | pandas 2.3.3`.

---

## Demo 1 — The symbolic layer refuses an unsafe plan (2 min)

Open `sec_care/rules/rules_temporal.lp` and show two things:

1. **Integer arithmetic.** Thresholds are compared as integers scaled by 1000, so there is no floating-point
   interval semantics anywhere in the rule layer.
2. **Agent-specific class D.** `d_agent(hctz). d_agent(chlorthalidone).` — the thiazide class is defined by exactly
   those two agents, which is *why* indapamide and metolazone are reported as non-representable instead of being
   silently treated as thiazides.

**Talking point:** the system is honest about the boundary of what it models.

---

## Demo 2 — Missing data is enumerated, never imputed (3 min)

```bash
.venv-seccare\Scripts\python.exe -c "
import json
from sec_care.eval import cohort as C
from sec_care.eval.config import EvalConfig
from sec_care.eval.run import build_inputs
from sec_care.eval.scenarios import enumerate_assignments
rec = json.loads(open('data/processed/nhanes_2017_2020/pilot/pilot_input.json', encoding='utf-8').read())['records'][0]
p = C.process(rec, 130.0)
prof, _ = build_inputs({'pid': rec['record_id'], 'profile': p.profile, 'baseline': p.baseline}, EvalConfig(mode='pilot'))
r = prof.readiness()
print('patient :', rec['record_id'])
print('ready   :', r.ready)
print('missing (outcome-relevant only):', r.missing)
e = enumerate_assignments(prof)
print('scenarios enumerated:', e.n_unique)
for a in e.assignments[:3]: print('   ', a)
"
```

Real output for participant `seqn-109282`:

```
ready   : False
missing (outcome-relevant only): ('branch:alt3x', 'branch:dialysis', 'branch:hepatic_failure', 'scenario:alt')
scenarios enumerated: 12
    (('branch:alt3x', 'no'), ('branch:dialysis', 'no'), ('branch:hepatic_failure', 'no'))
    (('branch:alt3x', 'no'), ('branch:dialysis', 'no'), ('branch:hepatic_failure', 'yes'))
    (('branch:alt3x', 'no'), ('branch:dialysis', 'yes'), ('branch:hepatic_failure', 'no'))
```

Three points to make:

1. **`ready: False` is not a failure** — it is the system declining to proceed on guesses. Nothing is imputed.
2. **Relevance gating.** Only four unknowns are listed, although this record has more missing fields; the rest are
   irrelevant to *this* patient's outcome. The ALT upper limit of normal is unknown for everyone (no NHANES
   source), and dialysis is unknown because the NHANES skip pattern does not establish it.
3. **12 scenarios** are then evaluated, and the patient counts as a success only if the target is met in **all**
   of them. The permissive variant exists but is reported separately as E1-any and is never the headline.

A side demonstration worth 20 seconds — try to build a partial profile by hand:

```bash
.venv-seccare\Scripts\python.exe -c "
from sec_care.knowledge.guidelines import PatientProfile
PatientProfile(pid='p', baseline_bp_state='A', baseline_statin_tier=0, target_sbp=130.0,
               sbp0=152.0, dbp0=88.0).readiness()
"
# ValueError: potassium not provided: must be a value, False (known absence) or UNKNOWN
```

M1 **refuses** a profile that silently omits a required input. "Not supplied" and "known to be absent" are
different states, and the type system enforces the difference.

## Demo 3 — One real patient, end to end (4 min)

From the executed pilot, `data/processed/nhanes_2017_2020/pilot/run/pilot_patients.jsonl`, first record:

```bash
.venv-seccare\Scripts\python.exe -c "
import json
p = json.loads(open('data/processed/nhanes_2017_2020/pilot/run/pilot_patients.jsonl', encoding='utf-8').readline())
s = p['outcomes']['B0']['scenarios'][0]
print('patient      :', p['pid'], '| set', p['analysis_set'], '| scenarios', p['n_scenarios'])
print('branches     :', s['assignment'])
print('BP path      :', s['bp_path'], ' statin tiers', s['statin_path'])
print('planner      :', s['planner_status'], '-> independent re-check:', s['recheck_status'])
print('status       :', s['m6_status'])
print('robustness   :', s['m5']['bp_class_overall'])
"
```

Real output for participant `seqn-109282`:

| Field | Value |
|---|---|
| Analysis set | S1 (12 admissible scenarios) |
| Branches in this scenario | `alt3x=no`, `dialysis=no`, `hepatic_failure=no` |
| **BP trajectory** | `AC → ACD → ACD` (ACE inhibitor + CCB, then thiazide added, then maintained) |
| Statin tiers | `0 → 0 → 0` |
| Predicted SBP at week 12 | 132.23 mmHg (interval 130.39 – 133.83) |
| Planner → verifier | `PLANNED` → **`VERIFIED`** (independent re-check) |
| Status | `PLANNED_VERIFIED_TARGET_MET` |
| **M5 robustness** | **`UNCERTAINTY_SENSITIVE`** |

**This single record is the whole argument.** It is a *staged therapy* for this patient, not another patient's
profile; each stage carries a predicted value *with an interval*; the plan was re-verified by a component that did
not produce it; and the robustness label says plainly that the conclusion is **sensitive to uncertainty** — the
system does not oversell itself.

---

## Demo 4 — It cannot produce a result the protocol forbids (2 min)

```bash
.venv-seccare\Scripts\python.exe -c "
from sec_care.eval.config import EvalConfig
try:
    EvalConfig(mode='main', scenario_budget=256, methods=('B0','B5')).validate()
except ValueError as e:
    print('comparator refused :', e)
try:
    EvalConfig(mode='main').validate()
except ValueError as e:
    print('no budget refused  :', e)
"
```

Then show that the feasibility pilot's output directory contains **no** `e1.csv`, no status-proportion table, and
that `grep e1_success` over its per-patient file returns nothing — the table writer *raises* in pilot mode, so the
estimand layer is unreachable rather than merely unused.

**Talking point:** the guarantees are structural. They do not depend on anyone remembering a rule.

---

## Demo 5 — Reproducibility you can check in 20 seconds (2 min)

```bash
.venv-seccare\Scripts\python.exe -m sec_care.eval.pilot --processed data/processed/nhanes_2017_2020 --out %TEMP%\sel_check
fc /b %TEMP%\sel_check\pilot_selection.json data\processed\nhanes_2017_2020\pilot\pilot_selection.json
```

The 100-patient selection regenerates **byte-identically** — no randomness anywhere. Then show the manifest:

```bash
.venv-seccare\Scripts\python.exe -c "
import json; m = json.load(open('data/processed/nhanes_2017_2020/pilot/run/manifest.json', encoding='utf-8'))
print('milestone        :', m['milestone'])
print('config sha256    :', m['config_sha256'])
print('source files     :', len(m['code_sha256']), 'hashed')
print('outcome tables   :', m['outcome_tables_written'])
"
```

And state the headline determinism evidence: re-running the whole 100-patient pilot produced **byte-identical**
`pilot_patients.jsonl`, cohort tables and defect log — across two different code states.

---

## Demo 6 — The defect we caught, and how (2 min)

Worth telling, because it shows the process working:

> Category membership in Multum's "cardiovascular agents" tree was initially treated as evidence of an
> antihypertensive indication. That wrongly counted **tamsulosin** (prostatic symptoms) and **acetazolamide** as
> BP-lowering drugs, and 107 participants had been made eligible on that basis alone.

The codebook shows indication-defined categories exist *separately* ("agents for hypertensive emergencies",
"antihypertensive combinations"), so mechanism-class membership proves nothing about indication. The fix narrowed
eligibility to the four modelled classes, kept every other BP-affecting agent as a blocker of representability, and
reported the 141 affected participants as **undetermined** rather than guessing — and the fail-closed gate then
**refused to run the main evaluation** until the decision was formally approved.

**Talking point:** the eligible cohort shrank from 3,012 to 2,905 as a result. We made the number worse on purpose,
because the larger number was not defensible.

---

## Suggested running order
1. Demo 3 (the one real patient) — the strongest single artefact.
2. Demo 6 (the defect) — shows scientific process.
3. Demo 4 (structural guarantees) and Demo 5 (reproducibility).
4. Demos 1–2 if time allows, for the symbolic and missing-data mechanics.
