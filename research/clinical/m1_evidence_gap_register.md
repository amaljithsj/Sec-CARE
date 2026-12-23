# M1 Evidence-Gap Register (living record)
**Project:** Sec-CARE · **Status as of:** 2026-12-05 (M1 correction pass complete)
**Rule:** a rule listed here is encoded only as a **provisional / model assumption** and must not be presented as an established clinical fact. None of these gaps blocks M1 acceptance: they are non-critical because the affected rules are explicitly labelled and testable as scenarios or branches.

| ID | Claim used by the model | Rules | Status | What would close it | Access |
|---|---|---|---|---|---|
| EG-01 | ALT > 3× ULN warrants statin restriction | R-STAT-ALT3X (hard / warn scenarios) | U (labels: adverse finding only) | 2018 AHA/ACC cholesterol guideline full text (PMID 30586774); NLA Statin Safety Task Force (PMID 16581336) | 403 / record only |
| EG-02 | K⁺ > 5.0 → withhold ACEi/ARB, at any eGFR | C-RAS-HYPERK (model assumption) | U (labels: "monitor potassium") | 2025 AHA/ACC full text + corrections; KDIGO 2021 BP-in-CKD (PMID 33637192); KDIGO 2024 (PMID 38490803) | 403 / record only |
| EG-03 | Stage 2 (≥ 140/90) or PCE risk ≥ 10 % → no deferral; risk-gate definition | R-ESCAL-STAGE2 (provisional) | U | 2025 AHA/ACC full text + corrections (CIR PMIDs 41212942, 41973840, 42189957; HYP 41259465, 41984986, 42160500); PREVENT (PMID 37947085, open) | 403 / open |
| EG-04 | Initial combination at SBP ≥ 160 or > target + 20; **DBP criterion not evaluated** | R-ESCAL-COMBO (provisional; runtime warning) | U | as EG-03 | 403 |
| EG-05 | HCTZ ineffective at eGFR < 30 (basis for the HCTZ/chlorthalidone distinction) | C-HCTZ-CKD (conditional + model assumption) | U (labels identical for HCTZ, chlorthalidone, indapamide) | systematic search for HCTZ trials in CKD stage 4 (not performed) | — |
| EG-06 | No new/escalated high-intensity statin with fenofibrate; maintain/step-down scenarios | R-STAT-FENO | MA (labels: benefit–risk, no cap) | 2018 cholesterol guideline full text | 403 |
| EG-07 | Statin + gemfibrozil = "Class III: Harm" (spec wording) | DDI-STAT-GEM | P (labels: avoid / not recommended) | 2018 cholesterol guideline full text | 403 |
| EG-08 | Non-selective BB contraindicated in asthma; cardioselective conditionally allowed | C-BB-NONSEL-ASTHMA (P), R-BB-CARDIOSEL-ASTHMA (MA) | P: labels V for propranolol, nadolol, labetalol, carvedilol; timolol only ophthalmic label; sotalol no label contraindication; **labetalol label counter-evidence** to the cardioselective allowance | GINA 2024; oral timolol and sotalol labels | not accessed |
| EG-09 | No HbA1c floor (no hypoglycemia without insulin/SU) | R-HBA1C-NOFLOOR | U | ADA 2026 Sec. 6/9 full text | 403 |
| EG-10 | Metformin initiation boundary inclusive at 45 | C-MET-CKD-NOINIT | P (label wordings differ) | ADA 2026 Sec. 9/11 full text | 403 |
| EG-11 | Dual RAS harm includes severe hyperkalemia / dialysis (spec wording) | C-DUAL-RAS | P (ONTARGET abstract) | ONTARGET full text | not checked |
| EG-12 | SBP ≥ 90, DBP ≥ 60, velocity caps, BMI ≥ 18.5 | R-BP-FLOOR-*, R-VEL-*, R-BMI-FLOOR | MA (declared research bounds) | none required | — |
| EG-13 | CLICK K⁺ < 3.5 and AKI exclusions | R-CHLOR-CLICK | MA (not CLICK criteria) | none required (declared) | — |
| EG-14 | N6 deferred rows (SGLT2i dialysis/ESRD/T1D, GLP-1 RA MTC/MEN 2, ACEi angioedema, thiazide–gout) | not encoded | label evidence partly V; patient inputs unavailable | per-agent labels; dataset input availability | — |
| EG-15 | Rosuvastatin ≤ 10 mg at CrCl < 30 (CAND-9) | not encoded | V (label) | decision only | — |
| EG-16 | eGFR not interpretable on dialysis; dialysis → no metformin; **thiazide efficacy/appropriateness on dialysis** (thiazides admissible but flagged `DIALYSIS-THIAZIDE-NO-TRIAL-EVIDENCE`) | R-DIALYSIS-GATE (MA), R-MET-DIALYSIS (U) | U (metformin label names no dialysis contraindication; CLICK population boundary V: dialysis excluded; thiazide labels contraindicate anuria only, CAND-10 not encoded) | KDIGO 2024 (PMID 38490803); KDIGO 2022 Diabetes in CKD (PMID 36272764); decision on CAND-10 (anuria input) | record only |

**Structural model limitations (not evidence gaps):**
- labs are static across stages;
- a contraindicated baseline BP medication is UNSAT (CAND-6, M3 review);
- the glycemic six-sequence whitelist (D1, M3 review);
- NHANES observability (ULN, AKI, loop dose, asthma control, current dialysis) drives branching or INSUFFICIENT_INFORMATION at ingestion (M6).
