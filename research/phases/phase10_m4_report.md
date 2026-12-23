# Phase 10 — Milestone 4 Report: Independent Temporal Verifier
**Project:** Sec-CARE · **Date:** 2026-12-05 · **Status:** **M4 implemented and verified by the implementer. Acceptance is left to independent review. M5 not started.**

> Research software, not for clinical use. `VERIFIED` means *consistent with the encoded M1 rules, M3 extensions and M2 model outputs under their declared assumptions*. It is not clinical validation, not a recommendation, and not a prediction of an individual patient's outcome (`VerificationReport.disclaimer`).

## 1. Scope and deviations from the original M4 plan
- **Implemented scope:** the user's M4 authorization, i.e. a temporal verifier for complete trajectories (week 0, the week-0 remediation, weeks 12, 24 and 52) integrated into the M3 planner.
- **Not implemented (out of this authorization, and not started):** the original HANDOFF M4 also lists scaled-integer PCE evaluation and formal UNSAT certificate generation (`sec_care/verifier/`).
  - The authorization specifies `sec_care/verification/` and does not request PCE.
  - Failures are explained by localised rule violations. These are not minimal UNSAT cores or proofs.
  - Both items remain open for a later decision.
- **Accepted milestones:**
  - M1 (`rules_temporal.lp`, registry) and M2 (`sec_care/scm/`) are **unchanged**.
  - M3 change: one integration change in `sec_care/planner/planner.py` (§4); the M3 rules extension is unchanged.

## 2. Files
| File | Status | Content |
|---|---|---|
| `sec_care/verification/__init__.py` | new | public API |
| `sec_care/verification/check_program.py` | new | AST rewrite of M1 + M3 integrity constraints into named violation atoms; constraint → rule-id map (fails loudly if unmapped or stale) |
| `sec_care/verification/rules_m4_verifier.lp` | new | obligations of the removed choice rules (week-0 remediation, glycemic menu), state-space check, attribution of generic prohibitions to the causing M1 rule. **No new clinical threshold** |
| `sec_care/verification/trajectory.py` | new | `Trajectory` input (incl. optional claimed predictions); off-graph regimen labels (e.g. `AB`) representable so they can be named |
| `sec_care/verification/report.py` | new | `VerificationReport`, `Violation`, `StageCheck`, `TransitionCheck`, `ConflictDiagnosis` |
| `sec_care/verification/verifier.py` | new | `verify()`, `diagnose_conflict()`, `VerifierConfig` |
| `sec_care/planner/planner.py` | modified (M3 integration) | candidates verified before ranking; report attached; `VERIFICATION_FAILED` status; verifier cross-check of infeasibility classifications |
| `tests_seccare/test_verifier.py` | new | 79 tests |

## 3. Verification architecture
**Step 1. Input form and readiness.** Malformed trajectories return `V-INPUT-MALFORMED` and are never run. An unready profile or an unknown baseline returns `INSUFFICIENT_INFORMATION`.

**Step 2. M2 recomputation (independent).**
- The verifier re-runs `simulate()` from the SCM baseline and the trajectory, including the week-0 remediated steady state.
- Producer predictions (`claimed_predictions`, or stage values smuggled into the profile) are **compared, never used**. A mismatch is `V-M2-PREDICTION-MISMATCH`.
- A profile/baseline disagreement is `V-BASELINE-MISMATCH`.
- If M2 cannot evaluate a trajectory that the rules accept, the result is `V-M2-NOT-EVALUABLE`, never `VERIFIED`.

**Step 3. Check-mode M1/M3 rules (`check_program.py`).**
- Each of the **35** integrity constraints (34 in `rules_temporal.lp`, 1 in `rules_m3_extensions.lp`) is rewritten mechanically from `:- body.` to `m4_v(CID, (vars)) :- body.`, where `vars` are the positive-body variables (stage `K`, states `S`/`T`, values `V`/`U`, ...).
- Rule bodies are untouched. The 5 choice rules are removed, because the trajectory is given as facts. Their obligations are restored in `rules_m4_verifier.lp`:
  - exactly the week-0 remediation the M3 rule requires;
  - membership of the glycemic menu.
- Every constraint must map to a rule id (registry ids where they exist). An unmapped or stale mapping raises `RuntimeError`.
- **Generic constraints are refined to the specific rule:**
  - `state_forbidden` → `C-ACE-PREG`, `C-RAS-HYPERK`, `C-HCTZ-CKD` or `R-CHLOR-CLICK`, attributed via the M1 predicates;
  - `statin_prohibited` → `C-STAT-LIVER-K72`, `DDI-STAT-GEM` or `R-STAT-ALT3X`;
  - the stepped-care constraint → `R-CLASS-PERSIST`, `R-STAGE1-ENTRY`, `ST-BP-ADJACENCY` or `ST-BP-STATE-SPACE`.
- **Attribution:** a stage `k0`, `k0r`, `k1`, `k2` or `k3`, or a transition `k0→k1` (`k0→k0r` and `k0r→k1` with remediation), `k1→k2`, `k2→k3`. Each violation carries its constraint source line and the registry evidence ids, verification status and decision id.

**Step 4. Status.**
- `INSUFFICIENT_INFORMATION` takes precedence over `VERIFICATION_FAILED`, which takes precedence over `VERIFIED`.
- **Exception:** if a trajectory's only violations are escalation-requirement rules (`R-ESCAL-STAGE2`, `R-ESCAL-COMBO`) and model-assumption bounds (`R-BP-FLOOR-S/D`, `R-VEL-SBP/DBP`, `R-BMI-FLOOR`), the verifier scans every structural BP plan with the same other domains (110, or the plans from each remediation target). The status is `MODEL_SPECIFICATION_CONFLICT` iff all of the following hold:
  - no plan is clean;
  - some plan fails only the bounds;
  - some plan fails only the requirements.

  This is reported as *not* clinical infeasibility, and nothing is relaxed. It uses the verifier's own evaluation only.

**Report contents:**
- overall status;
- stage-by-stage and transition-by-transition checks: states, action types, M2 intervals, M2 parameter ids, model flags, review flags, assumptions;
- violated rule ids with provenance;
- M2 parameter provenance;
- unresolved assumptions: M1/M3 assumption atoms, M2 flags, mode assumptions, registry model-assumption rules, and the verifier's own scope assumptions;
- missing information;
- a human-readable explanation.

**Independence:**
- The verifier imports nothing from the planner (tested).
- It ignores the `producer` label and the planner's feasibility flags, and it recomputes all predictions.

**Runtime:** about 0.07 s per verification; a conflict scan takes about 2 s.

## 4. Planner integration
1. The planner generates and orders candidates as in M3. Lipid, glycemic and lifestyle policies are now computed before BP ranking; they were already BP-independent.
2. Each complete candidate trajectory, with claimed predictions, is submitted to `verify()` in objective order.
3. Failing candidates are recorded as `Rejected(stage="VERIFICATION_FAILED", reasons=<location:rule>)`.
4. Only `VERIFIED` candidates receive ranks.
   - By default, verification stops once 1 + `top_n` candidates have passed. Filtering preserves order, so this selects exactly the same plan as `verify_all=True` (tested).
   - Lower-ranked candidates that were not submitted are counted in a policy note and are not ranked.
5. `Plan.verification` holds the report; `Plan.verified` is True only for a `VERIFIED` report.
6. If no candidate passes, the status is `VERIFICATION_FAILED`, `bp_path` is None, and nothing is relaxed.
7. **Infeasible cases:** the planner's `MODEL_SPECIFICATION_CONFLICT` / `NO_ADMISSIBLE_TRAJECTORY` classification is kept. It is then cross-checked by the verifier's independent plan scan (`Plan.verifier_conflict`), and **any disagreement raises `RuntimeError`**.
   - The previous planner-internal "joint M1 verification" was replaced by the verifier.
   - M1 review, warning and assumption atoms are now taken from the verification report.

## 5. Temporal constraints covered
- **Transitions:**
  - stepped-care adjacency, class persistence and stage-1 entry at all three transitions;
  - the week-0 remediation:
    - required when the baseline is contraindicated;
    - must be an admissible target;
    - not allowed for non-contraindicated baselines;
    - stage 1 must be a successor of the remediated regimen.
- **Persistence:**
  - contraindications at every stage, including re-introduction after remediation;
  - lifestyle persistence (`R-LIFE-PERSIST`);
  - statin monotonicity (`R-STAT-MONO`) with the M1 exemptions.
- **Stage-specific eligibility:**
  - escalation requirements at k1;
  - metformin rules (eGFR, dialysis, initiation band, non-diabetic);
  - the fenofibrate cap and scenarios;
  - the ALT scenario requirement.
- **Combinations:** `C-DUAL-RAS` (including hand-built `AB` regimens), `DDI-STAT-GEM`, `R-STAT-FENO`, beta-blocker rules (`C-BB-NONSEL-ASTHMA`, `R-BB-FIRSTLINE`, `R-BB-CARDIOSEL-ASTHMA`).
- **Monitoring and review:** `R-CHLOR-CLICK`, `R-DIALYSIS-GATE`, `FLAG-RAS-CKD-MONITOR`, `R-MET-CKD-CONT`, `R-M3-BASELINE-REMEDIATION`, `R-STAT-FENO` and other review atoms are reported per stage.
- **Missing and unknown information:**
  - the tri-state readiness contract;
  - the M1 fail-closed constraints (also when readiness is bypassed with raw facts);
  - missing scenarios;
  - an unknown SCM baseline.
- **Value bounds:** floors and velocity caps on recomputed M2 point predictions.

## 6. Examples
**Verified (planner output, pregnant on ACEi, SBP 150, target 140):**

| Step | Regimen / action | Predicted SBP |
|---|---|---|
| k0 | A | 150 (measured) |
| k0→k0r | switch to C at week 0 | 149.7 |
| k0r→k1 | add_class → CD | 141.2 |
| k1→k3 | maintain CD | 141.2 |

- All stages and transitions PASS.
- Review flag `R-M3-BASELINE-REMEDIATION`.
- Assumptions `BASELINE-REMEDIATION-PROTOCOL/WEEK0-TIMING`, plus the M2 flags `ITE_EQUALS_CONDITIONAL_AVERAGE` and `CONTRA_SWITCH_EFFECT_FROM_CLASS_TABLE`.
- 11 M2 parameter ids (Law 2003 rows) listed.

**Rejected (hand-built, treatment-naive, SBP 150): `AC → ACD → AC`**
- Result: `VERIFICATION_FAILED`, `[k2->k3] R-CLASS-PERSIST: BP ACD->AC drops ['thiazide'] (rules_temporal.lp:156)`.
- Category: structural, model_assumption, decision `spec`.
- M2 is not evaluated (outside the M2 structural domain), and this is stated in the report.

**Rejected:** pregnant on ACEi, switched only at week 12 (`C → CD → CD`, no remediation): `[k0] R-M3-BASELINE-REMEDIATION: contraindicated_baseline_not_remediated_at_week0: A`.

**Conflict:** SBP₀ 200, `AC` maintained.
- `MODEL_SPECIFICATION_CONFLICT`, `[k0->k1] R-VEL-SBP: |173.368 - 200.000|`.
- The scan of 110 plans finds 17 requirement-compliant plans that violate the bounds and 77 within-bounds plans that violate the requirements. The rules are `R-ESCAL-COMBO`, `R-ESCAL-STAGE2` vs `R-VEL-SBP`.

## 7. Tests
**`test_verifier.py`: 79 tests.**
- **AST rewrite completeness:**
  - 35 source constraints ↔ 35 rewritten; 5 choice rules dropped; no hard constraint left;
  - unmapped or stale mappings fail loudly;
  - every stage/transition constraint carries `K`; transition constraints relate K−1 to K.
- **Check-mode ≡ M1 solver (isomorphism):**
  - all 110 BP paths × 6 profiles (4 marked `slow`, included in the default run);
  - all 27 statin paths × 3 profiles;
  - all 64 glycemic sequences × 3 configurations.
- Missing-input atoms surface when readiness is bypassed.
- **Valid trajectories:** hand-built, plus six planner trajectories re-verified independently with identical predictions.
- **Transitions:** invalid BP transitions at k0→k1, k1→k2 and k2→k3 are localised; the other transitions PASS. Statin and lifestyle transitions; baseline lifestyle abandoned at k0→k1; glycemic menu; velocity localisation.
- **Contraindications:**
  - pregnancy at every stage, with provenance and verification status;
  - hyperkalemia, including the unknown-K⁺ branch;
  - severe CKD (HCTZ/CLICK, metformin), with the CLICK-eligible review-only case;
  - dialysis: metformin blocked; thiazide review-flagged, not prohibited.
- **Combinations:** `AB`, gemfibrozil, fenofibrate escalation, non-selective beta-blocker in asthma, acute hepatic failure.
- **Missing information:** unknown K⁺, unknown baseline TC, missing ALT scenario.
- **Remediation:**
  - valid case;
  - 8 violation cases: kept, delayed to week 12, wrong successor, ARB target, ACEi re-introduced, unnecessary remediation, retained class dropped, stage-1 drop measured from the remediated regimen;
  - mode off.
- **Conflicts:**
  - SBP 200 (dual and mono);
  - requirement-only violation without a conflict → FAILED;
  - conflict plus a contraindication → FAILED;
  - bounds-only elimination → FAILED;
  - planner conflict cross-checked (SBP and DBP variants);
  - planner/verifier disagreement raises (2 cases).
- **Tampering / independence:**
  - altered claimed predictions;
  - altered path despite the `planner` label;
  - altered statin path;
  - faked profile stage values;
  - malformed labels or lengths;
  - baseline mismatch;
  - forced M2 failure never yields VERIFIED;
  - the verifier does not import the planner.
- **Integration:**
  - report attached, and ranks only for verified candidates;
  - the failing top candidate is replaced and recorded;
  - all candidates failing → `VERIFICATION_FAILED` and never labelled verified;
  - lazy and exhaustive verification give the same plan;
  - determinism.

**Focused runs:**
- `test_verifier.py`: 79/79 passed.
- Existing M3 `test_planner.py` with the integrated verifier: 82/82 passed.

**Full suite (clean process, `-p no:cacheprovider`, no `-m` filter):**

| Milestone | Tests |
|---|---|
| M1 (rules 75, knowledge 39, missing data 101, corrections 53, joint isomorphism 20) | 288 |
| M2 | 50 |
| M3 | 82 |
| M4 | 79 |
| **Total** | **499 passed, 0 failed, 0 skipped, 0 deselected** (198 s) |

`pytest.ini` has no `addopts` filter; the `slow` marker is included by default.

## 8. Mutation testing
- Mutations were applied one at a time to the verifier, its ASP file and the planner integration, with the files restored after each run; restoration was confirmed by md5.
- **First round, 31 mutants:** 21 killed and 10 survived.
  - **Missing assertions (8):** the stage-1 location label; the stage-level state-space violation; the remediated-source label for k0r→k1; conflict classification with no requirement-only plans; requirement-only plan attribution with a co-existing contraindication; the two planner/verifier disagreement guards; the redundant "remediation without contraindicated baseline" rule (detail now asserted). New tests were added for each, and **all 8 are now killed**.
  - **Defensive guard (1):** "no VERIFIED without M2 predictions" is unreachable with the current rules and SCM, because every M2 structural failure also raises an ASP violation. A test that forces an M2 failure now **kills** it.
  - The remaining survivor was the second mutation of the conflict condition (the b_set requirement), covered by the same new bounds-only test; it is now killed.
- **Final: 31/31 mutants killed; 0 equivalent mutants remain.**
- **Mutation groups:**
  - constraint conversion: drop rewritten constraint, flip sign filter, drop the M3 rule, wrong scope, wrong rule id;
  - stage/transition attribution;
  - remediation obligations;
  - missing information, malformed input and integrity checks;
  - conflict classification;
  - planner integration: accept unverified, drop report, disable both cross-check guards.

## 9. Defects found and fixed during M4
- **`m4_extra` kind read as a constant:** it is a string; this crashed.
- **Missing baseline values:** read from the wrong exception attribute.
- **Registry model-assumption rules surfaced too narrowly:** only those with `verification_status == model_assumption` were surfaced. Fixed to `Rule.is_model_assumption`, so `C-RAS-HYPERK` (category model_assumption) is now listed.
- **Remediation to a forbidden regimen:** the causing contraindication was not named; it now is.
- **Planner crash when the whole M1 program has no model** (contraindicated baseline, remediation off): the domain policies now fall back to the baseline regimens for the cross-check only.

## 10. Implementation inspection
| Check | Result |
|---|---|
| Constraints omitted during the AST rewrite? | No: count equality with the source, plus loud failure on unmapped or stale entries |
| Variables lost in violation atoms? | Head = all positive-body variables (clingo AST visitor); stage variable presence tested. Variables occurring only under negation cannot be bound and are not needed for attribution |
| Stage / transition attribution? | Verified by localisation tests at every transition, including remediation |
| Does the verifier trust planner results? | No: no planner import, the `producer` label is unused, predictions are recomputed and claims compared |
| False VERIFIED for malformed or incomplete input? | Malformed → FAILED; unready or unknown → INSUFFICIENT_INFORMATION; no M2 → FAILED; a choice-free model count other than 1 raises |

## 11. Limitations and assumptions
- **Bounds:**
  - bounds are checked on M2 **point** predictions, consistent with M3; envelopes are reported but not bound-checked (M5);
  - effects are population averages (`ITE_EQUALS_CONDITIONAL_AVERAGE`);
  - BMI stage values, if supplied in the profile, are passed through unverified (no BMI model).
- **Remediation:** targets, week-0 timing and steady state by stage 1 remain **model assumptions** (M3). The verifier enforces them; it does not validate them clinically.
- **Rule mapping:** `CONSTRAINT_MAP` keys are clingo's printed constraint text, so any change to M1 or M3 constraint text requires a mapping update. This fails loudly, by design.
- **Failure explanations:**
  - they are localised violations, not minimal UNSAT cores or formal certificates; PCE and certificates are not implemented (§1);
  - a structurally invalid trajectory is not evaluated by M2, so value bounds for it are reported as not evaluated.
- **Conflict detection** covers requirement × bound rules only. The scan costs about 2 s per affected trajectory.
- **Lazy planner verification:** candidates below the first 1 + `top_n` verified are not submitted. `verify_all=True` verifies all of them.
- **The SBP₀ ≥ ~192 conflict family remains unresolved.** It is a modelling decision (§M3 report §5.1), and the verifier does not weaken either rule.

## 12. Repository constraints
- CARE-LG is clean at `4de18189c7c173d5439c92069d18ef4dc67da968` (`## main...origin/main`).
- There is no `.git` at the workspace root.
- No dependencies were added (clingo AST is part of clingo 5.8.3).

**M4 acceptance is left to independent review. M5 not started.**
