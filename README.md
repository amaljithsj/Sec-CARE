# Sec-CARE — Sequential Causal Algorithmic Recourse

Research software for **sequential, guideline-constrained treatment-trajectory recourse** in cardiovascular
prevention, built as a research extension of the frozen **CARE-LG** baseline.

> **Research software. NOT for clinical use.**
> All Sec-CARE outputs are **model-based predictions** (population-average, trial-anchored effects under declared
> assumptions). **No result in this repository is evidence of clinical effectiveness or of a causal treatment
> benefit for any individual.** Predictive, associational and causal evidence are kept apart throughout.

## 1. What it does

Given a patient profile, Sec-CARE produces a **three-stage treatment trajectory** (weeks 12 / 24 / 52) instead of a
single counterfactual point:

1. **M1 — knowledge layer:** 16 canonical BP states and guideline rules encoded as temporal Answer Set Programming
   (`rules_temporal.lp`), with scaled integer arithmetic (×1000) rather than floating-point intervals.
2. **M2 — effects:** a structural causal model with trial-anchored effect estimates.
3. **M3 — planner:** a staged planner that searches the finite action space under all M1 rules.
4. **M4 — verifier:** an independent re-check of every selected trajectory; nothing is reported as planned and
   verified without it.
5. **M5 — robustness:** uncertainty propagation and robustness classification of verified plans.
6. **M6 — evaluation harness** (`sec_care/eval/`): NHANES ingestion, cohort construction, exhaustive scenario
   enumeration over missing inputs, and the evaluation runner.

Missing inputs are never guessed. An outcome-relevant unknown becomes a **branch**, and the patient is evaluated
**exhaustively over every admissible combination** of those branches; a patient counts as a success only if the
target is met under **all** of them.

## 2. Requirements

- Python **3.13** (developed on 3.13.2)
- Dependencies: `clingo==5.8.3`, `pandas==2.3.3`, `pytest==9.2.0` (full transitive set in
  `requirements-seccare.lock.txt`, including `numpy==2.6.0`)
- No GPU, no cloud service and no paid infrastructure is used anywhere.

## 3. Installation

```bash
git clone <this repository>
cd AI_Research

python -m venv .venv-seccare
# Windows
.venv-seccare\Scripts\activate
# Linux / macOS
source .venv-seccare/bin/activate

pip install -r requirements-seccare.lock.txt    # exact pinned set (preferred)
# or: pip install -r requirements-seccare.txt   # direct dependencies only
```

Verify the installation:

```bash
python -m pytest -q tests_seccare
# expected: 1645 passed
```

## 4. Repository layout

```
sec_care/
  knowledge/      M1: PatientProfile, tri-state inputs, BP-state ontology, readiness/relevance gating
  rules/          M1: rules_temporal.lp, rules_m3_extensions.lp  (temporal ASP, scaled integers)
  scm/            M2: structural causal model, trial-anchored parameters
  planner/        M3: staged planner, action space, M1 bridge
  verifier/       M4: independent trajectory verification
  uncertainty/    M5: propagation, Monte Carlo, robustness classification
  eval/           M6: ingest.py, cohort.py, mapping.py, scenarios.py, methods/b0.py,
                      estimands.py, status.py, pilot.py, run.py
tests_seccare/    1,645 tests (unit, property, golden-master, acceptance, determinism)
research/
  phases/         milestone plans, reports, decision register, deviation log, frozen protocol
  architecture/   system architecture specification (with diagrams)
  clinical/       guideline encoding, contraindications, evidence-gap register
  mathematics/    action-space combinatorics, uncertainty model
  reports/        research reports, slides, viva Q&A, diagrams
CARE-LG/          frozen baseline (read-only; never modified by this project)
data/             raw + processed NHANES and run outputs (NOT in Git)
```

## 5. Reproducing the evaluation

`data/` is excluded from version control, so the NHANES data must be downloaded once. The raw files are verified
against a recorded manifest (URL, size, SHA-256) on **every** load; an altered file aborts ingestion.

```bash
# 1. Ingest (verifies hashes, merges components on SEQN, applies the frozen cohort rules and the input mapping)
python -m sec_care.eval.ingest \
    --raw data/raw/nhanes_2017_2020 \
    --out data/processed/nhanes_2017_2020

# 2. Build the full-cohort evaluation input
python -m sec_care.eval.pilot \
    --processed data/processed/nhanes_2017_2020 \
    --out data/processed/nhanes_2017_2020/main --all

# 3. Main evaluation (B0 only; scenario budget 256)
python -m sec_care.eval.run \
    --config   data/processed/nhanes_2017_2020/main/main_config.json \
    --patients data/processed/nhanes_2017_2020/main/main_input.json \
    --out      data/processed/nhanes_2017_2020/main/run
```

Optional 100-patient feasibility pilot (deterministic selection, no outcome statistics):

```bash
python -m sec_care.eval.pilot --processed data/processed/nhanes_2017_2020 \
                              --out data/processed/nhanes_2017_2020/pilot
python -m sec_care.eval.run --config   data/processed/nhanes_2017_2020/pilot/pilot_config.json \
                            --patients data/processed/nhanes_2017_2020/pilot/pilot_input.json \
                            --out      data/processed/nhanes_2017_2020/pilot/run
```

**Determinism.** Re-running with identical inputs, configuration and code produces **byte-identical**
`patients.jsonl`, `mapping_records.jsonl`, `defects.json` and every `tables/*.csv` except `tables/timings.csv`
(wall times, run-specific by design). Timestamps, paths and platform go only to `run_info.json`. This was verified
by re-running the 100-patient pilot and comparing SHA-256 hashes file by file.

**Provenance.** Every run writes a `manifest.json` recording the configuration and its SHA-256, the input hash,
SHA-256 of all 45 source/rule/parameter files under `sec_care/`, the dependency lockfile hash, and the Python and
clingo versions.

**Exit codes:** `0` success · `1` invalid input or configuration · `2` at least one `EVALUATION_ERROR` (a harness
defect, never hidden) · `3` the pilot wall-clock stop rule fired (partial results written).

## 6. Governance

The experimental protocol was **frozen before any data was downloaded** (`research/phases/phase10_m6_plan.md`,
revision 3.1). Every operationalisation of it is recorded as a dated, approved entry in
`research/phases/phase10_m6_deviation_log.md`, and every open question in
`research/phases/phase10_m6_3_decision_register.md`.

Design rules that are enforced in code, not merely documented:

- **Fail-closed decisions** — an unresolved mapping decision marks affected records `PENDING_<id>` and the harness
  **refuses** any non-synthetic run until it is resolved.
- **Authorised methods only** — `config.AUTHORIZED_METHODS = ("B0",)`; a configuration naming another comparator is
  rejected.
- **No partial evaluation** — a patient over the scenario budget has **zero** scenarios evaluated and is reported
  as `SCENARIO_EVALUATION_INCOMPLETE`; summarising a partial scenario set raises an error.
- **No silent rounding** — `to_scaled` refuses to round a value with more than three decimals.
- **CARE-LG is read-only** — the baseline repository is never modified.

## 7. Known limitations

See `research/reports/SECCARE_FINAL_REPORT.md` §"Limitations and threats to validity". In brief: effect estimates
are trial-anchored population averages whose transfer to this cohort is **not** established
(`TRANSFER_PROGRESS_POPULATION`); baseline doses are unobserved and labelled assumptions; the ALT upper limit of
normal has no NHANES source, so every patient requires a hepatic branch; the NHANES dialysis skip pattern is
unresolved and is branched rather than assumed absent; and no comparator is authorised, so no comparative or
confirmatory claim is made.

## 8. Licence and attribution

CARE-LG is included as a frozen, unmodified baseline and retains its own licence and authorship. Sec-CARE is a
research extension; see `research/` for the full provenance chain.
