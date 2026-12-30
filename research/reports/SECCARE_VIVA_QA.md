# Sec-CARE — viva questions and answers
*Prepared 2026-12-30. Every factual claim below is traceable to a file in this repository.*

## A. Core contribution

**Q1. In one sentence, what is Sec-CARE?**
A neuro-symbolic sequential recourse engine that, instead of pointing at the nearest lower-risk real patient,
produces a three-stage guideline-admissible treatment trajectory, predicts its effect with a trial-anchored
structural causal model, re-verifies it independently, and labels its robustness to uncertainty.

**Q2. What exactly is new, compared with CARE-LG?**
Four things, each addressing an audited limitation: (i) staged trajectories over weeks 12/24/52 instead of one
instantaneous jump; (ii) a finite stepped-care action space instead of navigation between observed patient records;
(iii) trial-anchored structural effects instead of post-hoc mapping of feature deltas; (iv) explicit uncertainty
propagation and robustness classification instead of deterministic risk drops. Two engineering changes follow:
scaled integer arithmetic in ASP instead of floating-point intervals, and `UNSAT` refutation as a formal
infeasibility proof instead of "no path found".

**Q3. Why is "no path found" not a proof of infeasibility?**
Because it is a property of the search graph, not of the clinical problem. In CARE-LG, admissibility is
source-relative, so every path node must be admissible directly from the patient; the audit showed Tier 1 therefore
succeeds exactly when a valid target is reachable in one hop, with mean path length 1.05. Sec-CARE instead
enumerates a finite action space and lets the solver return `UNSAT`, which is a refutation over the whole space.

**Q4. Why Answer Set Programming rather than a rule engine or constraint solver?**
The task needs non-monotonic defaults, hard constraints and proof of unsatisfiability over a finite space, which is
exactly ASP's shape. Clingo gives the refutation for free, and encoding stages as explicit time indices makes
temporal rules (adjacency, persistence, monotone escalation) first-class rather than procedural.

## B. Method and correctness

**Q5. Why scaled integers instead of floats?**
Clinical thresholds are compared, not approximated. Floating-point intervals in ASP produced rounding-sensitive
semantics in the baseline. Sec-CARE scales by 1000 and compares integers; `to_scaled` **refuses** to convert a value
with more than three decimals rather than silently rounding — which is why derived values such as mean BP and eGFR
are explicitly rounded to three decimals in the mapper, with the unrounded inputs kept in provenance.

**Q6. How do you handle missing data? Did you impute?**
No imputation anywhere. Each input is tri-state: a value, a known absence, or UNKNOWN. `readiness()` performs
relevance gating — it reports only the unknowns that matter for *this* patient's outcome. Each relevant unknown
becomes a branch, and the patient is evaluated over **every** admissible combination. A patient counts as a success
only if the target is met under **all** of them; "met under at least one" is reported separately as E1-any and never
used as a primary result.

**Q7. That sounds expensive. How many scenarios were there?**
35,106 across 1,570 evaluable patients — a median of 24 per patient and a maximum of 216. Enumeration itself is
cheap (12.5 s for the whole cohort) because it only calls M1's readiness function; the cost is in planning and
verifying each scenario, measured at about 1.14 s per scenario in the pilot.

**Q8. What is the scenario budget and why 256?**
The protocol requires a prespecified per-patient ceiling so that computation can never silently truncate an
analysis. We measured the cohort-wide maximum (216) before choosing, then set the budget at 256 — above the
maximum, so **no patient is excluded**, with a little headroom in case the input set legitimately changes. Any
value at or above 216 produces an identical evaluation, so the choice is low-risk.

**Q9. What happens if a patient exceeds the budget?**
They are classified `SCENARIO_EVALUATION_INCOMPLETE`: counted in the denominator, non-success for both E1 and
E1-any, reported as their own category, excluded from invariance summaries — and **zero** scenarios are evaluated
for them. The code guards the evaluation loop so no partial scenario set exists, and aggregating an incomplete
patient that carries any scenario raises an error. There is nothing to truncate because nothing is computed.

**Q10. How do you know the planner's answer is right?**
Every selected trajectory is re-checked by an independent verifier (M4). The B0 adapter refuses, as a harness
error, any plan whose re-check is not VERIFIED, so no result can be labelled planned-and-verified without it. In
the pilot, 2,166 scenarios were independently re-verified; the only scenarios without a re-check were those with no
plan to check — infeasible or model-conflict cases.

**Q11. Is the pipeline reproducible?**
Yes, and it was tested rather than asserted. Re-running ingestion reproduces all four outputs byte-identically.
Re-running the 100-patient pilot reproduced `patients.jsonl`, the cohort tables and the defect log **byte for
byte** — and because the two runs used different code states, that also proved the intervening changes altered no
result. Only the timings file differs, by design, because it records wall times. Every run writes a manifest with
the config hash, input hash, SHA-256 of all 45 source files, the dependency lockfile hash and solver versions.

## C. Data and cohort

**Q12. Which data, and why that cycle?**
NHANES 2017–March 2020 pre-pandemic combined release, because its documentation states the 2019–March 2020 data
were combined with 2017–2018 to form a nationally representative pre-pandemic sample. Eleven XPT files plus their
codebooks; each file's URL, size and SHA-256 are recorded and re-verified on every load, and an altered file aborts
ingestion.

**Q13. How was the cohort defined, and when?**
Before any download. MEC-examined adults 40–79 with mean SBP ≥ 130 mmHg or currently taking a BP-lowering drug,
excluding only those missing core inputs. 15,560 participants → 2,905 eligible, of which 1,570 are evaluable. All
counts reconcile, and every exclusion step is reported.

**Q14. You found a classification defect. What was it?**
The first medication classifier treated every category under Multum's "cardiovascular agents" parent as
antihypertensive, which wrongly counted **tamsulosin** (a peripherally acting antiadrenergic used for prostatic
symptoms) and **acetazolamide** (a carbonic anhydrase inhibitor) as BP-lowering drugs. The codebook shows that
indication-defined categories exist separately — "agents for hypertensive emergencies" and "antihypertensive
combinations" — so membership in a mechanism class proves nothing about indication. We narrowed eligibility to the
four categories that *are* the antihypertensive classes Sec-CARE models, kept every other BP-affecting agent as a
blocker of representability, and reported participants whose relevance rested solely on such an agent as
**undetermined** rather than guessing. That is 141 participants, and the decision was approved and logged before
any outcome was computed.

**Q15. Why are some eligible patients "non-representable" rather than excluded?**
Because excluding them would bias the result toward patients the model happens to handle. A baseline regimen
outside the 16 canonical states — an ARNI, a non-metformin antidiabetic regimen, indapamide — stays in the
denominator with an explicit reason code and can never be counted as a success.

**Q16. Why is S0 empty?**
Because several inputs are UNKNOWN for every participant — most importantly the ALT upper limit of normal, which
has no NHANES source, and the hepatic-failure flag. Add dialysis, which the NHANES skip pattern does not establish
for most participants, and pregnancy, which the codebook releases only for ages 20–44. Every evaluable patient
therefore needs at least one branch. This was predicted in the frozen protocol as a risk and is now measured.

## D. Honesty about results

**Q17. Is Sec-CARE better than CARE-LG?**
That question cannot be answered from this work, and the report does not answer it. No comparator was authorised,
so no comparative statistic exists. The two systems also answer different questions on different cohorts with
different outputs — CARE-LG returns recourse tiers, Sec-CARE returns treatment-trajectory statuses — so pairing
their headline numbers would be a category error. CARE-LG's published figures appear only as labelled contextual
background.

**Q18. Why is there no confirmatory test or p-value?**
The protocol prespecified exactly one confirmatory comparison: B0 versus B5 on a common set C defined inside S0.
S0 is empty, so C is empty. The decision to retain the "no replacement confirmatory test" position was taken and
recorded in advance, and no substitute analysis was invented afterwards. Every reported quantity is descriptive,
with Wilson intervals and no hypothesis test.

**Q19. So what *can* you claim?**
That the system runs end-to-end on a real population cohort under a pre-frozen protocol; that it produces
verified, rule-admissible staged trajectories for a measurable fraction of eligible patients; that its failures are
categorised and reported rather than hidden; and that the computation is exhaustive over missing data,
deterministic and reproducible. That is a software-and-methodology result, not a clinical one.

**Q20. What would it take to make a clinical claim?**
Clinician review of the encoded rules; validation of the effect estimates in this population rather than assuming
transfer; resolution of the open evidence gaps, especially the escalation-rule threshold and the current-use
assumption; prospective or at least longitudinal outcome data; and a comparator. None of that is in scope here, and
the report says so.

**Q21. Does Sec-CARE close CARE-LG's sex recourse gap?**
Unknown, and not claimed. Closing it was an aspiration recorded in the architecture specification; it was never
tested. Also note the project corrected its own earlier description of that gap: it is a 41.28-**point** difference
in Tier 1 attainment *favouring women*, not "41.3 % of women have no recourse". The incorrect wording is retained
in the project history for traceability.

## E. Engineering and process

**Q22. What stops an unresolved scientific question from leaking into a result?**
A fail-closed default. An unresolved mapping decision marks affected records `PENDING_<id>`, and the harness
**refuses** any non-synthetic run while such a record is present. That gate actually fired during this project and
blocked the main evaluation until the decision was approved. The mechanism is still tested with an injected
decision, so it protects future questions too.

**Q23. How do you stop yourself from reporting a result the protocol does not allow?**
Structurally, not editorially. Only authorised methods can be configured. The pilot mode cannot reach the estimand
layer at all — the table writer raises if called — and the pilot's per-patient file has the E1 fields removed, with
tests asserting that no E1 or proportion appears anywhere in its output.

**Q24. How large is the test suite and what does it actually test?**
1,645 tests. Beyond unit coverage: property and brute-force equivalence tests for scenario enumeration, golden
masters for the effect model, mutation testing of the robustness layer (26 mutants), determinism tests, record-id
integrity tests, and contract tests that a partial scenario set can never be summarised.

**Q25. What is the single biggest weakness of this work?**
That every outcome is a model prediction whose transfer to this population is assumed rather than demonstrated.
The effect sizes come from trials, the uncertainty parameters come from a different study population, and the
assumption that they apply to these NHANES participants is declared, labelled and carried into every result — but
it is not established. Second to that: no clinician has reviewed the encoded rules.

**Q26. If you had another month, what would you do?**
Resolve the comparator gate and implement B5 so that RQ3-conditional becomes answerable; get a clinician to review
the rule encoding; and resolve the dialysis skip-pattern question, which alone roughly doubles the scenario space.

---

## F. The executed results (G8, 2026-12-30)

**Q27. What is your headline number, and what exactly does it mean?**
E1 = **36.1 %** (95 % CI 34.4–37.9): 1,050 of 2,905 eligible participants receive a three-stage plan that reaches
SBP < 130 mmHg and passes independent verification **under every admissible completion of their missing data**. The
denominator is every eligible participant, so the 1,276 non-representable and 59 information-insufficient patients
count as failures. E1 therefore measures model **coverage and** planning success jointly — among the 1,570 patients
the model can represent it is 66.9 %. I report the 36.1 % as primary because that is what the protocol pre-specified
and it is the conservative figure.

**Q28. Why is E1-any higher, and which should I believe?**
E1-any = 40.9 % counts a patient as a success if **at least one** scenario reaches target. The 137-patient
difference is exactly the scenario-dependent group. Believe E1: if a plan succeeds only under some completions of
the unknown inputs, you do not know whether it succeeds for *this* patient. E1-any exists to quantify how much of
the result depends on missing data, and it is never the headline.

**Q29. Your `NO_ADMISSIBLE_TRAJECTORY` cases — is that a solver failure?**
No, and the evidence is unusually clean. All 44 affected patients have baseline DBP < 60 mmHg and **none** of the
1,526 with DBP ≥ 60 are affected — 44/44 agreement in both directions. R-BP-FLOOR-D requires DBP ≥ 60 at every
stage including the first, so these patients are *already below the floor at baseline*; no action, including doing
nothing, satisfies the constraint. They have mean SBP 122 with mean DBP 55 — the wide-pulse-pressure pattern of
isolated systolic hypertension. The system declines rather than returning a plan its own safety rule rejects.

**Q30. And the 11 specification conflicts?**
All treatment-naive; the 9 that conflict in every scenario have mean SBP 189.8 / DBP 101.3 and all fall within the
25 treatment-naive participants with SBP ≥ 180. The escalation rules *require* dual initiation for stage-2 disease,
while the velocity bound (≤ 15 mmHg DBP per stage) and the diastolic floor forbid the destination. No plan satisfies
both. The planner distinguishes this from infeasibility precisely because requirement rules and model-assumption
bounds are kept as separate rule classes — so it can say "these rules contradict each other for this patient"
rather than silently preferring one. It is an honest statement that a three-stage horizon with these provisional
bounds does not represent severe untreated hypertension.

**Q31. You claim refusals are explainable, but `violated_rules` is empty for every no-plan scenario. Isn't that a
contradiction?**
It is a fair hit, and I state it in the results document. The mechanisms I described are read from the rule text
(`rules_temporal.lp:344`, `:346`, `:310–316`) and from `classify_infeasibility`'s own definition, combined with an
exact empirical partition — they are **not** extracted from the run artefact. Exporting the minimal unsatisfiable
core per scenario is future-work item 2, and it is a prerequisite for any clinician-facing use.

**Q32. 43.9 % non-representable sounds like a failure. Defend it.**
It is the most important honest finding in the work. The largest single cause is that beta blockers (716 patients)
lie outside the modelled A/B/C/D action space, followed by glycaemic regimens outside the model (512). So the limit
is **action-space breadth, not reasoning capability** — and widening the action space is a well-defined engineering
task with a quantified payoff, plausibly lifting coverage past 80 %. The alternative, mapping a beta blocker onto a
thiazide because both lower BP, would be fabrication. Reporting the gap is what makes the 36.1 % interpretable.

**Q33. How much of your success survives uncertainty?**
Less than the headline, which is why I report both. All 34,038 planned scenarios are nominally verified, but at a
2 σ uncertainty set only 61.4 % remain robustly verified, and **goal** robustness is rarer still — of 25,386
target-met scenarios, attainment itself is certified robust in just 4.0 % at c = 2. At patient level, 658 of the
1,050 successes are robust in every scenario, so **22.7 % (95 % CI 21.2–24.2)** of eligible participants get a plan
that is both universally successful and robust throughout. Reporting only E1 would overstate the result by about a
third.

**Q34. Why no p-value anywhere?**
Because there is no hypothesis test to report. The pre-specified confirmatory estimand E2 was paired B0-vs-B5
differences on the common analysis set C, and two conditions fail independently: no comparator is authorised, and
C is empty because S0 was measured as 0 for all 1,570 evaluable records. Decision D-M6-18 Option A accepted this in
December and explicitly defines **no replacement confirmatory test**, so none was invented. Every number is
descriptive, and the Wilson intervals quantify the sampling variability of a proportion — they are not tests.

**Q35. Could you not have found *some* comparison to run?**
Yes, trivially — and that is exactly why I did not. Retrofitting a comparator after seeing the data, or comparing
against published CARE-LG figures computed on a different cohort with a different endpoint, would manufacture an
inferential result the design cannot support. The defensible position is to report that the prespecified test is
inexecutable, say why, and keep every remaining claim descriptive.

**Q36. Is 11 hours a problem?**
Not for the research question. 99.98 % of wall time was inside patient evaluation; the median scenario took 0.81 s
and the median patient 16.5 s, so interactive single-patient use is comfortable and a full-cohort rerun is an
overnight single-core job. The interesting finding is that cost is **not** proportional to scenario count — the
slowest patient (734 s) is not the one with 216 scenarios — because difficulty comes from individual ASP instance
hardness. That is why the approved budget is a scenario **count** ceiling and is explicitly documented as not
bounding wall time.

**Q37. Did anything go wrong in the run itself?**
Zero evaluation errors, zero verification failures, zero statuses outside the frozen vocabulary and zero incomplete
evaluations across 35,106 scenario evaluations. One metadata defect: the manifest inherited `milestone: "M6.3-2"`
and the synthetic-conformance disclaimer from the raw-mode defaults. All hashes, counts and `input_kind` are
correct, so the scientific content is unaffected. I recorded it as DL-05, fixed the code, pinned it with a test,
and left the executed artefact unaltered — correcting historical evidence by addendum rather than by rewriting it.
I did not re-run an 11-hour evaluation to change a label.

**Q38. What single result would you most want a clinician to see?**
Slide 10: baseline DBP < 60 predicts refusal with 44/44 agreement. It shows the system has a knowable, checkable
boundary that a clinician can reason about in advance — which for decision support matters more than the 36.1 %.
