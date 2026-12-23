# Phase 10 — M6.2 Decision Resolution: D-M6-19 (NHANES dialysis skip pattern)
**Project:** Sec-CARE · **Date:** 2026-12-06 · **Status:** **PARTIALLY RESOLVED. The core question remains UNRESOLVED (insufficient evidence). For review.**
- Documentation research and read-only code inspection only.
- No NHANES data downloaded (only HTML codebooks and questionnaire-instrument PDFs).
- No simulation; no change to M1–M5, CARE-LG or the frozen M6.1 plan.
- Decision register and HANDOFF **not** updated (the decision is not fully supported by evidence). The blocker is documented in §6.

## 1. Evidence (official NHANES documentation)
| Source | Content (verbatim / exact) |
|---|---|
| **P_KIQ_U codebook** (`https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/P_KIQ_U.htm`; first published Aug 2021) | "Eligible Sample: All participants aged 20 years and older in the NHANES 2017-March 2020 pre-pandemic sample were eligible." "Questions on kidney disease, dialysis … (KIQ022, KIQ025 …) were asked in the home, by trained interviewers, using the Computer-Assisted Personal Interview (CAPI) system." "Both proxy interviewers and interpreters were permitted." Appropriate weight for KIQ022–KIQ029: interview weight |
| **KIQ022** | "Ever told you had weak/failing kidneys?": "{Have you/Has SP} ever been told by a doctor or other health professional that {you/s/he} had weak or failing kidneys? Do not include kidney stones, bladder infections, or incontinence." Target 20+. Codes / counts (whole 20+ sample): **1 Yes 383; 2 No 8,834 → skip to KIQ026; 7 Refused 0 → KIQ026; 9 Don't know 15 → KIQ026; missing 0** (total 9,232) |
| **KIQ025** | "Received dialysis in past 12 months?": "In the past 12 months, {have you/has SP} received dialysis (either hemodialysis or peritoneal dialysis)?" Codes / counts: **1 Yes 39; 2 No 344; 7 Refused 0; 9 Don't know 0; missing 8,849** (= 9,232 − 383, i.e. everyone not answering KIQ022 = 1) |
| **Questionnaire instruments** (`…/public/2017/questionnaires/KIQ_J.pdf`, `…/public/2019/questionnaires/KIQ_K.pdf`; linked from the 2017 and 2019 questionnaire pages) | KIQ.022 response routing: "NO … 2 (KIQ.026)", "REFUSED … 7 (KIQ.026)", "DON'T KNOW … 9 (KIQ.026)". KIQ.025 is asked only after KIQ.022 = YES. The help screens define "doctor" and "health professional"; **no instruction or note states that participants routed past KIQ.025 are not receiving dialysis**. (The PDF page header reads "NHANES 2015" although both files are linked from the 2017-2018 and 2019-2020 pages; the KIQ.022 / KIQ.025 text is identical in both) |

**What the documentation does not contain:** any NCHS statement that KIQ022 = 2 implies no dialysis, and any validation of the skip logic against dialysis registries. None was found in the codebook, analytic notes or instruments.

## 2. M1 semantics of `dialysis`
| Element | Location | Meaning |
|---|---|---|
| Input | `sec_care/knowledge/guidelines.py` `PatientProfile.dialysis` (line 244); always required (line 342); status / branch `dialysis` (line 348); `BRANCH_VALUES["dialysis"] = ("yes","no")` (line 161) | tri-state: True / False (known absence) / UNKNOWN (→ branch) |
| eGFR gate (R-DIALYSIS-GATE) | `rules_temporal.lp` line 123 (`egfr_needed` only if not dialysis), lines 174–177 (`egfr_eval` false on dialysis) | on dialysis the eGFR value is not used by any eGFR-based rule |
| HCTZ / CLICK | `C-HCTZ-CKD`, `R-CHLOR-CLICK` evaluated only via `egfr_eval` (`ckd_lt30` / `egfr_lt15` lines 176–183; HCTZ / CLICK lines 251–260; class D lines 268–269) | not evaluated on dialysis; no thiazide prohibition from dialysis alone (2026-12-05 correction) |
| Metformin | line 285 (`R-MET-DIALYSIS`) | no metformin on dialysis |
| Flags | lines 333–336 | review / assumption labels for thiazide and RAS states |

M1 treats `dialysis` as the patient's **current** state at the plan baseline. It has no "past 12 months" semantics.

## 3. Classification of NHANES records (eligible ages 40–79 are all within the KIQ target 20+)
| NHANES record | Proposed category | Basis | Assumption needed? |
|---|---|---|---|
| Age < 20 | NOT_APPLICABLE (outside the KIQ target; also outside eligibility) | codebook target | no |
| KIQ022 = 1 and **KIQ025 = 2** | **Known non-dialysis → KNOWN_ABSENCE (`dialysis = False`)** | "no dialysis in the past 12 months" includes the interview date | minimal (interview-to-MEC interval of days to weeks; label `DIALYSIS_STATUS_AT_INTERVIEW`) |
| KIQ022 = 1 and **KIQ025 = 1** | **Not resolved:** dialysis in the past 12 months is not equal to current dialysis (could be acute / temporary dialysis, or a transplant since) | codebook wording | **yes**: mapping to `dialysis = True` would be an assumption (temporal proxy) |
| KIQ022 = 1 and KIQ025 = 7/9 | UNKNOWN (branch `dialysis`) | not ascertained | no |
| **KIQ022 = 2** (KIQ025 skipped) | **Not resolved:** the evidence-supported representation is **UNKNOWN**. Treating it as KNOWN_ABSENCE requires the assumption that anyone receiving dialysis would report having been told of weak / failing kidneys | instruments document the routing only | **yes** (awareness / recall assumption; no documentary support found) |
| KIQ022 = 7/9 | UNKNOWN (branch `dialysis`) | not ascertained | no |
| SEQN absent from P_KIQ_U (eligible adult) | UNKNOWN | no record | no |

**Proposed decision (partial):**
- Adopt the assumption-free mappings: KIQ025 = 2 → KNOWN_ABSENCE (with the interview-timing label); KIQ022 / KIQ025 = 7/9, or no record → UNKNOWN; age < 20 → NOT_APPLICABLE.
- **Keep UNRESOLVED:** KIQ022 = 2 (the dominant group: 8,834 of 9,232 in the whole 20+ sample) and KIQ025 = 1.
- Until resolved, the only evidence-supported representation for both is **UNKNOWN** (branch `dialysis`). No assumption is adopted here.

## 4. Implications
### 4.1 eGFR, HCTZ and CLICK (per scenario; `rules_temporal.lp`)
| eGFR (measured, CKD-EPI 2021) | dialysis = no branch | dialysis = yes branch | BP-domain effect of the branch |
|---|---|---|---|
| ≥ 45 | no eGFR-based BP restriction | eGFR not evaluated; review / assumption flags on D-containing states | **none** on admissibility (flags only) |
| 30–45 | metformin non-initiation (C-MET-CKD-NOINIT; glycemic only); no BP restriction | metformin forbidden (R-MET-DIALYSIS); no BP restriction | **none** on BP admissibility; the glycemic path can differ |
| 15–< 30 | C-HCTZ-CKD; CLICK eligibility (chlorthalidone); class D possibly forbidden | not evaluated → class D allowed with review | **yes**: the BP admissible set can differ |
| < 15 | CLICK exclusion → class D forbidden (if both agents blocked) | not evaluated → class D allowed | **yes** |
| creatinine missing | `egfr_band` branch | eGFR not needed | **yes** (interacts with `egfr_band`) |

**Structural note** (same method as the hepatic / ALT audit; code reading only):
- For patients with a **measured eGFR ≥ 30**, the dialysis branch changes no BP-domain admissibility rule, only review / assumption atoms and the glycemic domain.
- The glycemic domain is always satisfiable: menu sequence 1 = (none, none, none) is always present (`rules_temporal.lp` lines 99, 164–166) and no rule forces metformin (constraints at lines 285, 287 only forbid it). With metformin forbidden, sequence 1 remains admissible.
- M2 BP predictions do not use `dialysis` (or `ckd_lt30`) numerically: in `sec_care/scm/model.py` (parameters at line 106; lines 145–149) they only add the flags `CKD4_THIAZIDE_EFFECT_EXTRAPOLATED` / `DIALYSIS_THIAZIDE_EFFECT_UNSUPPORTED`.
- So for eGFR ≥ 30 the dialysis UNKNOWN is a **candidate** structurally BP-invariant input (BP-outcome / primary-endpoint level; not complete-trajectory level for diabetic patients).
- This is **not adopted**. Adopting it would change the B-struct definition (an amendment) and needs its own audit section plus empirical confirmation.

### 4.2 B-struct membership
- Under the current evidence, every eligible participant with KIQ022 = 2 has dialysis UNKNOWN, which needs the `dialysis` branch. `branch:dialysis` is **not** in the B-struct allowed set {`branch:hepatic_failure`, `branch:alt3x`, `scenario:alt`}.
- B-struct is therefore restricted to participants with KIQ022 = 1 and KIQ025 = 2 (whole-sample n = 344 aged 20+, before any eligibility filter), i.e. **near-empty** and highly selected (people told of weak / failing kidneys).
- **The B-struct confirmatory option is not viable under the current evidence** unless either:
  - (a) evidence supporting KIQ022 = 2 → KNOWN_ABSENCE is found and adopted; or
  - (b) the B-struct allowed set is amended to include `branch:dialysis` for patients with measured eGFR ≥ 30, after a dedicated structural audit and empirical check (§4.1).
- Option A remains the protocol position.

### 4.3 Frozen E1 and Option C
- E1 (all-scenario, over N_elig) remains well defined. The dialysis branch adds × 2 scenarios for most participants.
- For eGFR < 30 patients, the dialysis-yes scenario changes thiazide admissibility, so all-scenario success can differ. This is a modelling consequence of unknown dialysis status, not patient evidence.

## 5. Affected components (later work; nothing changed now)
- `nhanes_to_seccare_map.csv` dialysis row: the mapping rules in §3.
- M6.1 §4.4 / B-struct definition: unchanged (frozen); options (a) / (b) need an amendment.
- Scenario budget (D-M6-16): typical scenario counts double.
- M1 / M3 / M5: no change.

## 6. Blocker (documented)
**D-M6-19 remains UNRESOLVED** for KIQ022 = 2 and KIQ025 = 1. Evidence that would resolve it:
1. An NCHS / NHANES analytic note, or peer-reviewed validation, establishing that the KIQ022 → KIQ025 routing identifies non-dialysis status, and/or that KIQ025 = 1 corresponds to current maintenance dialysis.
2. Alternatively, the reviewer explicitly authorizes a **labelled assumption** (e.g. `DIALYSIS_ABSENCE_INFERRED_FROM_SKIP`) as a declared S2-type analysis, never as primary evidence.
3. Or the reviewer authorizes the §4.1(b) structural route (audit + amendment).

## 7. Tests needed later (when mapping code is authorized)
1. **Mapping unit tests:**
   - KIQ022 = 1 / KIQ025 = 2 → `False` + `DIALYSIS_STATUS_AT_INTERVIEW`;
   - KIQ025 = 7/9, KIQ022 = 7/9 or no record → UNKNOWN;
   - KIQ022 = 2 → UNKNOWN (unless a decision says otherwise);
   - KIQ025 = 1 → per decision; age < 20 → NOT_APPLICABLE.
2. **Readiness tests:** UNKNOWN dialysis produces `branch:dialysis`; the B-struct membership function excludes it (current definition).
3. **Rule tests per scenario:** eGFR < 30 with dialysis yes vs no changes C-HCTZ-CKD / CLICK applicability (`egfr_eval`). eGFR ≥ 30 yields identical BP admissible sets (as a test of the §4.1 structural claim, if pursued).
4. **Invariance test (if option b is pursued):** identical B0 / B5 primary-endpoint status across dialysis branches for eGFR ≥ 30; non-invariance demonstrated for eGFR < 30.
5. **Glycemic satisfiability test:** with dialysis = yes and baseline metformin, the glycemic domain remains admissible.

## 8. Limitations
- Whole-sample codebook counts (ages 20+) are not eligible-cohort counts.
- The proxy and interpreter interviews permitted by NHANES may affect self-report accuracy.
- KIQ025's 12-month window is not equivalent to M1's current-state semantics.
- The §4.1 structural note is code reading only.
- All M1–M5 and M6 evidence gaps are carried forward unchanged.
