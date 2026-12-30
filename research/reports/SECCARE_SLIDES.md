# Sec-CARE — presentation deck
*18 slides, ~20 minutes. Speaker notes in italics. Every number is from the executed G8 run
(`research/phases/phase10_m6_3_7_g8_results.md`).*

---

## 1 · Title

# Sec-CARE
### Sequential Causal Algorithmic Recourse with Temporal Answer-Set Verification
Staged, independently verified, uncertainty-aware treatment planning on NHANES 2017–2020

> Research software. **NOT for clinical use.**

---

## 2 · The problem in one slide

Algorithmic recourse says *"change X to get outcome Y."* Clinical recourse cannot work that way.

| Recourse as usually built | What clinical care needs |
|---|---|
| One counterfactual point | A **staged** plan over visits |
| Feasibility assumed | Every **intermediate** state must be safe |
| Missing data imputed | Missing data **declared**, never guessed |
| Model asserts its own answer | An **independent** check |
| Point prediction | Stated **uncertainty** |

*The gap is not accuracy. It is that a single point is not a treatment.*

---

## 3 · Research questions

- **RQ1** Can a neuro-symbolic planner produce staged, clinically admissible trajectories on real data?
- **RQ2** Can every plan be verified by a component that did not produce it?
- **RQ3** Can missing data be handled exhaustively rather than by imputation — affordably?
- **RQ4** How much of the apparent success survives parameter uncertainty?
- **RQ5** What does it cost to run?

*Deliberately absent: "is it better than X?" — no comparator was authorised, so no such question is asked.*

---

## 4 · Architecture

```
NHANES ──▶ ingestion ──▶ cohort + medication mapping ──▶ M1 PatientProfile (tri-state inputs)
                                                              │
                                   relevance-gated branching ─┤
                                                              ▼
                                          exhaustive scenario enumeration
                                                              │
                              ┌───────────────────────────────┤
                              ▼                               ▼
                    M3 ASP planner (Clingo)          M5 uncertainty analysis
                              │                      (ellipsoidal, c = 1, 2)
                              ▼
                    M4 independent verifier  ──▶  M6 status + estimands
```

*Each module is separately testable. 1,646 tests. The verifier re-derives from the rule layer; it is not a replay.*

---

## 5 · The symbolic layer

Temporal answer-set rules in Clingo over **integer-scaled** quantities (×1000 — no floating-point interval
semantics anywhere in the rule layer).

Three kinds of rule, kept distinct:

1. **Hard safety constraints** — inviolable.
2. **Escalation requirements** — what guidelines *demand* be done.
3. **Model-assumption bounds** — engineering limits, flagged as such.

*Separating 2 from 3 is what lets the system say "these rules contradict each other" instead of silently choosing.*

---

## 6 · Missing data: enumerate, never impute

Three input states: **a value**, **`False`** (known absence), **`UNKNOWN`**. Omitting a required input is a
`ValueError` — "not supplied" and "known to be absent" are different facts.

- Nominal branching product: **786,432**
- After relevance gating (only unknowns affecting *this* patient's outcome branch): **median 24**, max **216**
- Approved budget 256 — **never reached**, so 0 incomplete evaluations

*Success requires the target met in **every** scenario. The permissive variant is reported separately, never as the
headline.*

---

## 7 · Dataset and cohort

| | n |
|---|---|
| NHANES 2017–2020 records | 15,560 |
| Age out of range (40–79) | −8,927 |
| Not BP-relevant / undetermined | −1,915 |
| Indication not established (DL-01a) | −141 |
| No valid BP / missing lipids | −412 |
| Not examined | −1,260 |
| **Eligible (N_elig)** | **2,905** |
| — representable (EVALUABLE) | 1,570 |
| — non-representable | 1,276 |
| — insufficient information | 59 |

---

## 8 · The run

**2026-12-30, 08:56:53 → 20:15:14 IST — 11 h 18 m, exit 0**

- 2,905 patients · 35,106 scenarios · **0 evaluation errors**
- 34,038 plans produced → **34,038 re-verified `VERIFIED`** · **0 verification failures**
- 0 scenarios over budget · 0 incomplete · 0 statuses outside the frozen protocol
- Input, config and all 7 output hashes recorded and recomputed identically afterwards

---

## 9 · Primary result

| Estimand | k / n | Estimate | 95 % CI |
|---|---|---|---|
| **E1** — verified target met under **all** scenarios | 1,050 / 2,905 | **36.1 %** | 34.4 – 37.9 |
| E1-any — under ≥ 1 scenario | 1,187 / 2,905 | 40.9 % | 39.1 – 42.7 |
| E1, representable patients only *(descriptive)* | 1,050 / 1,570 | 66.9 % | 64.5 – 69.2 |

*The denominator is **every** eligible participant, so non-representable patients count as failures. E1 measures
coverage **and** planning success together — the 36 → 67 % gap is exactly the cost of limited coverage.*

---

## 10 · Where the system refuses — and it is exact

**`NO_ADMISSIBLE_TRAJECTORY` — 44 patients**

| Baseline DBP | n | Outcome |
|---|---|---|
| **< 60 mmHg** | 44 | **all 44** affected |
| ≥ 60 mmHg | 1,526 | **none** affected |

R-BP-FLOOR-D requires DBP ≥ 60 at every stage. These patients are *already below the floor at baseline* (mean SBP
122 / DBP 55 — isolated systolic hypertension). No action, including inaction, satisfies the bound.

*Not a solver failure. A declared scope boundary, with 44/44 agreement.*

---

## 11 · The other refusal

**`MODEL_SPECIFICATION_CONFLICT` — 11 patients, all treatment-naive**

The 9 conflicting in every scenario: mean SBP **189.8** / DBP **101.3** — all within the 25 treatment-naive
participants with SBP ≥ 180.

- Escalation rules **require** dual initiation
- The velocity bound caps DBP movement at 15 mmHg per stage; the floor caps the destination
- **No plan satisfies both**

*The system reports the contradiction rather than silently preferring one rule. That is the fail-closed design
doing its job — and an honest statement that three stages do not represent severe untreated hypertension.*

---

## 12 · The real limitation is coverage, not reasoning

Non-representable: **1,276 / 2,905 = 43.9 %**

| Cause | n |
|---|---|
| **Beta blocker outside action space** | **716** |
| Glycaemic regimen outside model | 512 |
| Indication not established (DL-01a) | 337 |
| Loop diuretic | 176 |
| Potassium-sparing diuretic | 85 |
| Non-DHP CCB | 64 |

Modelled action space is A/B/C/D only: ACE inhibitor, ARB, dihydropyridine CCB, thiazide.

*Reach is limited by **action-space breadth**, not by reasoning capability. This is the #1 future-work item.*

---

## 13 · Robustness: the most important slide

Every one of the 34,038 planned scenarios is `NOMINALLY_VERIFIED`. Robustness is much stronger:

| | c = 1 σ | c = 2 σ |
|---|---|---|
| Robustly verified | 82.2 % | **61.4 %** |
| Uncertainty-sensitive | 14.9 % | 33.8 % |

**Goal robustness is rarer still:** of 25,386 target-met scenarios, attainment is certified robust in 13.0 % at
c = 1 and only **4.0 %** at c = 2.

### Both requirements together
**658 / 2,905 = 22.7 % (95 % CI 21.2 – 24.2)** — successful under every scenario *and* robust under every scaling.

*A system reporting only E1 = 36.1 % would overstate itself by a third.*

---

## 14 · Cost

| | |
|---|---|
| Per scenario | median **0.81 s**, mean 1.16 s, max 18.8 s |
| Per patient | median **16.5 s**, mean 25.9 s, p99 216 s, max 734 s |
| Full cohort | 11 h 18 m, single core, 99.98 % inside evaluation |

Pilot predicted 1.14 s/scenario; the run delivered 1.16 s — **within 2 %**.

*Cost is **not** proportional to scenario count — the slowest patient is not the one with 216 scenarios. ASP
instance hardness drives a heavy tail (p99 = 13× median). Interactive single-patient use is feasible.*

---

## 15 · What we deliberately did **not** do

- **No comparator.** B5 prohibited; the configuration gate *refuses* it structurally.
- **No substitute confirmatory test.** The prespecified B0-vs-B5 comparison is inexecutable (S0 = 0 ⇒ common set
  C = ∅). Decision D-M6-18 Option A defines **no replacement** — and none was invented.
- **No target-140 sensitivity run**, no S2 analysis set (its assumption was never approved).
- **No survey weights** — these are unweighted descriptive proportions, not US-population estimates.

> **Every result is descriptive. This study reports no confirmatory inferential result.**

---

## 16 · The defect that made the result worse — on purpose

Mechanism-class membership in Multum's cardiovascular tree was initially read as evidence of an antihypertensive
*indication*. That wrongly counted **tamsulosin** (prostatic symptoms) and **acetazolamide** as BP-lowering, making
107 participants eligible on that basis alone.

- The codebook shows indication-defined categories exist **separately** → mechanism class proves nothing about
  indication
- Fix: eligibility narrowed to the four modelled classes; other BP-affecting agents kept as representability
  blockers; 141 participants reported **undetermined**
- The fail-closed gate then **refused to run the main evaluation** until the decision was formally approved
- **Eligible cohort: 3,012 → 2,905**

*We made the number worse because the larger number was not defensible.*

---

## 17 · Reproducibility

- Protocol **frozen before execution** (md5 verified unchanged after the run)
- Deterministic: re-running the pilot produced **byte-identical** outputs — across two different code states
- Manifest records config hash, input hash, 45 source-file hashes, lockfile hash, clingo and Python versions
- 100-patient selection regenerates byte-identically; **no RNG anywhere**
- Full regression suite: **1,646 tests**
- Raw NHANES data kept out of version control and unmodified

---

## 18 · Conclusion

1. A neuro-symbolic planner **can** produce staged, independently verified, uncertainty-aware trajectories at
   full-cohort scale — 35,106 scenarios, zero errors, zero verification failures.
2. **36.1 %** of eligible participants get a universally-verified target-met plan; **22.7 %** get one that is also
   robust under 2 σ uncertainty.
3. The binding constraint is **coverage** (43.9 % non-representable, mostly beta blockers), not reasoning.
4. Every refusal is **exactly explainable** — 44/44 on the diastolic floor, 9/9 on severe treatment-naive
   hypertension.
5. The prespecified confirmatory test was found **inexecutable and reported as such**, with no substitute.

> **For clinical decision support, the refusals are the more valuable half of the result.**
>
> Research software. **NOT for clinical use.** No claim of causal clinical effectiveness or individual benefit.
