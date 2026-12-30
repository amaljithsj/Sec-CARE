# Sec-CARE — completion checklist with evidence
*Updated 2026-12-30 (after G8 completion). Evidence paths are relative to the repository root.*

## Milestones
| Item | Status | Evidence |
|---|---|---|
| M1 knowledge + rules | accepted, frozen | `research/phases/phase10_m1_report.md` |
| M2 effects (SCM) | accepted, frozen | `phase10_m2_report.md` |
| M3 planner | accepted, frozen | `phase10_m3_report.md` |
| M4 verifier | accepted, frozen | `phase10_m4_report.md` |
| M5 robustness | accepted, frozen | `phase10_m5_report.md`, `phase10_m5_acceptance_review.md` |
| M6.1 protocol rev 3.1 | **FROZEN 2026-12-06** | `phase10_m6_plan.md`, md5 `e076fcc2610b29ae528f30a68e5c31a9` |
| M6.2 feasibility | closed 2026-12-08 | `phase10_m6_2_*.md` |
| M6.3-1 harness | accepted, closed | `phase10_m6_3_1_closure_report.md` |
| M6.3-2 mapping + cohort | complete | `phase10_m6_3_2_implementation_report.md` |
| M6.3-4 NHANES ingestion | complete, validated | `phase10_m6_3_4_ingestion_report.md` |
| M6.3-5 pilot (G6) | **executed, closed** | `phase10_m6_3_5_pilot_report.md` + Addenda A/B |
| M6.3-6 budget (G7) | **approved: 256** | `phase10_m6_3_6_scenario_budget_recommendation.md`, DL-04 |
| M6.3-7 G8 readiness | complete | `phase10_m6_3_7_g8_readiness.md` |
| **G8 main evaluation** | **EXECUTED, COMPLETE** (2026-12-30, 11 h 18 m, exit 0) | `data/processed/nhanes_2017_2020/main/run/`, `phase10_m6_3_7_g8_results.md` |
| Phase 3 results analysis | **complete** | `phase10_m6_3_7_g8_results.md` |
| Phase 4 final report | **complete** (abstract, §11, §13 written from the run) | `research/reports/SECCARE_FINAL_REPORT.md` |
| Phase 5 packaging | **complete** | `README.md`, `SECCARE_SLIDES.md`, `SECCARE_DEMO.md`, `SECCARE_VIVA_QA.md` |

## Approved decisions
| ID | Decision | Approval |
|---|---|---|
| DL-01 | BP-relevance operationalisation | project lead, 2026-12-29 |
| DL-01a | Multum categories establishing a BP-lowering drug | project lead, 2026-12-29 |
| DL-02 | NON_REPRESENTABLE / INSUFFICIENT reason codes | project lead, 2026-12-29 |
| DL-03 | treated/untreated exploratory breakdown | project lead, 2026-12-29 |
| DL-04 | scenario budget = 256 | project lead, 2026-12-29 |
| D-M6.3-05…08 | fenofibric acid, ARNI, glycaemic baseline, borderline diabetes | accepted 2026-12-29 |
| D-M6-18 | Option A — confirmatory comparison not executable | accepted 2026-12-08 |

All deviation-log entries were approved **before any outcome was computed** (frozen §4.3 freezing rule).

## Open items (none blocking G8)
| DL-05 | G8 manifest labelled `M6.3-2` with the synthetic disclaimer | metadata only; all hashes, counts and `input_kind` correct; code fixed and test-pinned; executed artefact preserved |

| ID | Nature | Why it does not block |
|---|---|---|
| D-M6.3-19 | Multum renin-inhibitor category unmapped | 0 participants affected in this release; must be fixed before pooled-cycle work |
| D-M6-19 | dialysis skip pattern unresolved | branched, never assumed absent; conservative |
| D-M1-ESCAL-PROVISIONAL | escalation-rule threshold unverified | M1 rule applied unchanged; no validity claim made for it |
| D-M6.3-15 | past-30-day use as current use | labelled assumption `MEDS_PAST_30_DAYS` |
| L-M6.3-01 | M3 requires ASP constant `p` | harness workaround, test-pinned |
| D-M6.3-02 / comparator gate | B5 design choices undecided | no comparator is run; no comparative claim made |
| D-M6-12 / D-M6-14 | CARE-LG patient-level use | no CARE-LG comparison produced |

## Verification evidence
| Check | Result |
|---|---|
| Full regression suite (final code, post-G8) | **1,646 passed**, exit 0, 426.0 s (2026-12-30 20:33) |
| Ingestion reproducibility | all four outputs byte-identical on re-run |
| Pilot determinism (frozen §9.5) | **byte-identical** across two different code states |
| Pilot execution | exit 0, 100/100 patients, 42 m 30 s, no stop-rule abort |
| Pilot defects | 0 evaluation errors, 0 statuses outside the frozen vocabulary, 0 verification failures |
| Selection reproducibility | same 100 ids and hash before and after the DL-01a change |
| Cohort reconciliation | 15,560 accounted for; 0 contract errors; 0 invalid M1 profiles |
| Frozen protocol integrity | md5 unchanged at every checkpoint |
| CARE-LG integrity | `git status --porcelain` → 0 entries at every checkpoint |
| Raw data integrity | SHA-256 re-verified on every load; altered file aborts (tested) |

## G8 main evaluation — evidence
| Check | Result |
|---|---|
| Execution | 2026-12-30 08:56:53 → 20:15:14 IST, **40,699.6 s**, **exit 0** |
| Records / eligible / evaluated | 15,560 / **2,905** / **1,570** — reproduces readiness figures exactly |
| Scenarios | **35,106** exhaustively evaluated (median 24, max 216) |
| Over budget / incomplete | **0 / 0** — the 256 budget was never reached |
| Evaluation errors / verification failures | **0 / 0** (34,038 of 34,038 plans re-checked VERIFIED) |
| Statuses outside frozen §6 | **0** |
| `pending_decisions` | `[]` |
| Hash integrity | config, input and all 7 output hashes recomputed identically after the run |
| Frozen protocol md5 | unchanged (`e076fcc2610b29ae528f30a68e5c31a9`) |
| CARE-LG integrity | `git status --porcelain` → 0 entries |
| **E1** | 1,050 / 2,905 = **0.3614** (95 % CI 0.3442 – 0.3791) |
| **E1-any** | 1,187 / 2,905 = **0.4086** (0.3909 – 0.4266) |
| **E2** | **not computed** — no comparator authorised **and** common set C = ∅ (S0 = 0 measured). D-M6-18 Option A defines no replacement; none invented. |
| S2 | unavailable — assumption never approved; `analysis_set` implements S0/S1 only |
| Robust **and** successful | 658 / 2,905 = **0.2265** (0.2117 – 0.2421) |

## Deliverables
| Deliverable | Location |
|---|---|
| Source code | `sec_care/` |
| Tests | `tests_seccare/` (1,646) |
| README + installation + reproduction | `README.md` |
| Final research report | `research/reports/SECCARE_FINAL_REPORT.md` |
| Architecture specification + diagrams | `research/architecture/sec_care_architecture.md`, `research/reports/architecture.svg` |
| Workflow diagram | `README.md` §"Reproducing", report §4 |
| Frozen protocol | `research/phases/phase10_m6_plan.md` |
| Decision register / deviation log | `research/phases/phase10_m6_3_decision_register.md`, `phase10_m6_deviation_log.md` |
| Demonstration | `research/reports/SECCARE_DEMO.md` |
| Slides | `research/reports/SECCARE_SLIDES.md` |
| Viva questions and answers | `research/reports/SECCARE_VIVA_QA.md` |
| Run artefacts (not in Git) | `data/processed/nhanes_2017_2020/{pilot,main}/` |

## Rules observed throughout
- CARE-LG never modified · M1–M5 behaviour and approved assumptions never changed · no test bypassed or error
  hidden · no result fabricated · no paid infrastructure · no comparator introduced · nothing committed or pushed.
