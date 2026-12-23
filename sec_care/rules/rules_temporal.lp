% =============================================================================
% Sec-CARE  -  Temporal ASP Rules (Phase 10, Milestone 1)
% File: sec_care/rules/rules_temporal.lp       Solver: clingo 5.8.x
%
% Authority: research/HANDOFF.md, research/clinical/clinical_guidelines_and_rules.md,
%            research/RECONCILIATION_REPORT.md, research/mathematics/action_space_combinatorics.md
% Rule provenance, classification and verification status: sec_care/knowledge/guidelines_validated.csv
%
% SCALED INTEGER SEMANTICS: every continuous quantity is an integer = value x 1000
%   SBP/DBP mmHg, eGFR mL/min/1.73m2, K+ mEq/L, BMI kg/m2, loop dose mg furosemide-eq,
%   ALT and ALT-ULN in U/L, 10-year risk in percent, HbA1c in percent.
%   e.g. K+ 5.0 -> 5000, eGFR 30 -> 30000, risk 10% -> 10000, SBP 90 -> 90000.
%
% SCOPE: this program encodes the knowledge base and safety/stepped-care constraints only.
%   It performs NO treatment-effect simulation (Milestone 2). BP/BMI trajectories used by the
%   model-assumption bounds (R-BP-FLOOR-S, R-BP-FLOOR-D, R-VEL-SBP, R-VEL-DBP, R-BMI-FLOOR) must be supplied as facts.
%   Optimization preferences (weak constraints) are deliberately NOT encoded: the spec gives no
%   weights; they are deferred to the planner/verifier milestones.
%
% POST-AUDIT CORRECTION PASS (2026-12-05): tri-state inputs, ALT/fibrate scenarios, metformin <=45,
%   dialysis gate, provisional labels. See research/clinical/m1_decision_register.md (D-M1-*) and
%   research/phases/phase10_m1_correction_plan.md §8 (CR-1..CR-12).
%
% Rule classes (spec Sec. 5):
%   [CC] clinical contraindication  -> hard integrity constraint
%   [CR] conditional restriction    -> conditional integrity constraint (+ review/2 flag)
%   [MA] model assumption / bound   -> hard optimisation floor or engineering cap (+ warning)
%   [ST] structural (graph / domain definition)
% =============================================================================

% ---------------------------------------------------------------- horizon
stage(1..3).                 % k=1 (12 wk), k=2 (24 wk), k=3 (52 wk); k=0 is baseline
time(0..3).

% ---------------------------------------------------------------- BP domain [ST]
% 16 canonical states (1 + 4 + 4 + 5 + 2)
bp_state("0").
bp_state("A"). bp_state("B"). bp_state("C"). bp_state("D").
bp_state("A2"). bp_state("B2"). bp_state("C2"). bp_state("D2").
bp_state("AC"). bp_state("AD"). bp_state("BC"). bp_state("BD"). bp_state("CD").
bp_state("ACD"). bp_state("BCD").

std_mono("A"). std_mono("B"). std_mono("C"). std_mono("D").
dual_state("AC"). dual_state("AD"). dual_state("BC"). dual_state("BD"). dual_state("CD").

% class membership (class ids: ace_inhibitor, arb, ccb, thiazide)
cls("A",ace_inhibitor). cls("B",arb). cls("C",ccb). cls("D",thiazide).
contains_class(S,C) :- bp_state(S), std_mono(S), cls(S,C).
contains_class("A2",ace_inhibitor). contains_class("B2",arb).
contains_class("C2",ccb).           contains_class("D2",thiazide).
contains_class("AC",ace_inhibitor). contains_class("AC",ccb).
contains_class("AD",ace_inhibitor). contains_class("AD",thiazide).
contains_class("BC",arb).           contains_class("BC",ccb).
contains_class("BD",arb).           contains_class("BD",thiazide).
contains_class("CD",ccb).           contains_class("CD",thiazide).
contains_class("ACD",ace_inhibitor). contains_class("ACD",ccb). contains_class("ACD",thiazide).
contains_class("BCD",arb).           contains_class("BCD",ccb). contains_class("BCD",thiazide).

% Stepped-care adjacency (spec Sec. 2.3; 55 directed edges = 10+18+14+11+2). Must equal
% sec_care.knowledge.ontology.BP_ADJACENCY (checked by tests_seccare/test_rules.py).
valid_bp_transition("0","0"). valid_bp_transition("0","A"). valid_bp_transition("0","B").
valid_bp_transition("0","C"). valid_bp_transition("0","D"). valid_bp_transition("0","AC").
valid_bp_transition("0","AD"). valid_bp_transition("0","BC"). valid_bp_transition("0","BD").
valid_bp_transition("0","CD").
valid_bp_transition("A","A"). valid_bp_transition("A","A2"). valid_bp_transition("A","AC"). valid_bp_transition("A","AD").
valid_bp_transition("B","B"). valid_bp_transition("B","B2"). valid_bp_transition("B","BC"). valid_bp_transition("B","BD").
valid_bp_transition("C","C"). valid_bp_transition("C","C2"). valid_bp_transition("C","AC"). valid_bp_transition("C","BC"). valid_bp_transition("C","CD").
valid_bp_transition("D","D"). valid_bp_transition("D","D2"). valid_bp_transition("D","AD"). valid_bp_transition("D","BD"). valid_bp_transition("D","CD").
valid_bp_transition("A2","A2"). valid_bp_transition("A2","AC"). valid_bp_transition("A2","AD").
valid_bp_transition("B2","B2"). valid_bp_transition("B2","BC"). valid_bp_transition("B2","BD").
valid_bp_transition("C2","C2"). valid_bp_transition("C2","AC"). valid_bp_transition("C2","BC"). valid_bp_transition("C2","CD").
valid_bp_transition("D2","D2"). valid_bp_transition("D2","AD"). valid_bp_transition("D2","BD"). valid_bp_transition("D2","CD").
valid_bp_transition("AC","AC"). valid_bp_transition("AC","ACD").
valid_bp_transition("AD","AD"). valid_bp_transition("AD","ACD").
valid_bp_transition("BC","BC"). valid_bp_transition("BC","BCD").
valid_bp_transition("BD","BD"). valid_bp_transition("BD","BCD").
valid_bp_transition("CD","CD"). valid_bp_transition("CD","ACD"). valid_bp_transition("CD","BCD").
valid_bp_transition("ACD","ACD").
valid_bp_transition("BCD","BCD").

% Class-D agents. At eGFR < 30 the agent identity matters (C-HCTZ-CKD vs R-CHLOR-CLICK).
d_agent(hctz). d_agent(chlorthalidone).

% Beta-blocker agents (NOT part of the 16-state BP action space; used only if an upstream
% module proposes a beta-blocker for a compelling cardiac indication via bb_use/3 facts).
bb_agent(propranolol,nonselective). bb_agent(nadolol,nonselective). bb_agent(timolol,nonselective).
bb_agent(sotalol,nonselective). bb_agent(labetalol,nonselective). bb_agent(carvedilol,nonselective).
bb_agent(bisoprolol,cardioselective). bb_agent(metoprolol_succinate,cardioselective).
bb_agent(nebivolol,cardioselective).

% ---------------------------------------------------------------- lipid / lifestyle / glycemic domains [ST]
statin_tier(0..2).               % 0 none, 1 moderate, 2 high intensity
life_component(diet). life_component(exercise). life_component(sodium_smoking).

glyc_tier(none). glyc_tier(met). glyc_tier(met_sglt2i). glyc_tier(met_glp1ra).
contains_metformin(met). contains_metformin(met_sglt2i). contains_metformin(met_glp1ra).
% The 6 canonical diabetic glycemic sequences (action_space_combinatorics.md Sec. 3.2),
% encoded as an explicit menu exactly as specified (the menu is not a Markov transition graph).
glyc_seq(1,1,none). glyc_seq(1,2,none). glyc_seq(1,3,none).
glyc_seq(2,1,none). glyc_seq(2,2,none). glyc_seq(2,3,met).
glyc_seq(3,1,none). glyc_seq(3,2,met).  glyc_seq(3,3,met).
glyc_seq(4,1,none). glyc_seq(4,2,met).  glyc_seq(4,3,met_sglt2i).
glyc_seq(5,1,none). glyc_seq(5,2,met).  glyc_seq(5,3,met_glp1ra).
glyc_seq(6,1,met).  glyc_seq(6,2,met).  glyc_seq(6,3,met).
glyc_seq_id(I) :- glyc_seq(I,_,_).

% ---------------------------------------------------------------- TRI-STATE INPUT CONTRACT (D-M1-MISSING-TRISTATE)
% The Python layer (guidelines.PatientProfile) emits, for every safety-relevant variable V:
%   status(P,V,known)      value or known presence/absence supplied (absence = no positive fact)
%   status(P,V,unknown)    unknown AND outcome-relevant -> must be resolved by an explicit branch assume/3
%   status(P,V,not_needed) unknown but provably irrelevant given the other known inputs (relevance gate)
% Branch values are strings; every branch used is shown as assumed/3. Unknown values never default
% to "normal" or to "contraindicated": an unresolved unknown makes the program UNSAT (fail-closed);
% the Python layer reports INSUFFICIENT_INFORMATION before solving.
declared(P,V)  :- status(P,V,_).
unknown(P,V)   :- status(P,V,unknown).
assumed(P,K,B) :- assume(P,K,B).

always_required(potassium). always_required(pregnancy). always_required(diabetes).
always_required(fibrate).   always_required(alt).       always_required(hepatic_failure).
always_required(dialysis).
:- patient(P), always_required(V), not declared(P,V).
egfr_needed(P) :- patient(P), not dialysis(P).
:- egfr_needed(P), not declared(P,egfr).

resolved(P,potassium)       :- assume(P,k_band,_).
resolved(P,egfr)            :- assume(P,egfr_band,_).
resolved(P,loop_dose)       :- assume(P,click_loop,_).
resolved(P,aki)             :- assume(P,aki,_).
resolved(P,dialysis)        :- assume(P,dialysis,_).
resolved(P,fibrate)         :- assume(P,fibrate,_).
resolved(P,alt)             :- assume(P,alt3x,_).
resolved(P,alt_uln)         :- assume(P,alt3x,_).
resolved(P,hepatic_failure) :- assume(P,hepatic_failure,_).
resolved(P,pregnancy)       :- assume(P,pregnant,_).
resolved(P,diabetes)        :- assume(P,diabetic,_).
resolved(P,metformin)       :- assume(P,metformin_status,_).
resolved(P,dbp0)            :- assume(P,stage2,_).
resolved(P,risk10)          :- assume(P,stage2,_).
resolved(P,sbp0)            :- assume(P,combo,_), stage2_resolved(P).
resolved(P,target_sbp)      :- assume(P,combo,_).
resolved(P,asthma)          :- assume(P,asthma,_).
resolved(P,asthma_control)  :- assume(P,asthma_control,_).
resolved(P,compelling_indication) :- assume(P,compelling_indication,_).
:- unknown(P,V), not resolved(P,V).

% Baseline medication states are required known facts (silent defaults removed; audit m2).
has_baseline_bp(P)     :- baseline_bp_state(P,_).
has_baseline_statin(P) :- baseline_statin_tier(P,_).
:- patient(P), not has_baseline_bp(P).
:- patient(P), not has_baseline_statin(P).

% ---------------------------------------------------------------- choice rules (one action per domain per stage)
bp_action(P,0,S) :- baseline_bp_state(P,S).
1 { bp_action(P,K,S) : bp_state(S) } 1 :- patient(P), stage(K).
:- bp_action(P,K,T), bp_action(P,K-1,S), stage(K), not valid_bp_transition(S,T).   % [ST] stepped care + class persistence

statin_at(P,0,T) :- baseline_statin_tier(P,T).
1 { statin_at(P,K,T) : statin_tier(T) } 1 :- patient(P), stage(K).

life_on(P,0,M) :- baseline_life_on(P,M).
{ life_on(P,K,M) } :- patient(P), stage(K), life_component(M).

1 { glyc_choice(P,I) : glyc_seq_id(I) } 1 :- patient(P).
glyc_at(P,K,G) :- glyc_choice(P,I), glyc_seq(I,K,G).
metformin_at(P,K) :- glyc_at(P,K,G), contains_metformin(G).

% ---------------------------------------------------------------- derived clinical predicates (scaled x1000; value OR branch)
hyperkalemia(P) :- potassium(P,V), V > 5000.                  % K+ > 5.0 (strict)
hyperkalemia(P) :- assume(P,k_band,"gt5_0").
hypokalemia(P)  :- potassium(P,V), V < 3500.                  % K+ < 3.5
hypokalemia(P)  :- assume(P,k_band,"lt3_5").

dialysis(P) :- assume(P,dialysis,"yes").                      % known dialysis arrives as fact dialysis(p)
% R-DIALYSIS-GATE: on dialysis the eGFR value is not used by any eGFR-based rule (CR-8; no eGFR inference)
egfr_eval(P) :- patient(P), not dialysis(P).
warning(P,0,"DIALYSIS-EGFR-NOT-USED") :- dialysis(P), egfr(P,E), E >= 30000.

ckd_lt30(P)  :- egfr_eval(P), egfr(P,E), E < 30000.
ckd_lt30(P)  :- egfr_eval(P), assume(P,egfr_band,"from15to30").
ckd_lt30(P)  :- egfr_eval(P), assume(P,egfr_band,"lt15").
egfr_lt15(P) :- egfr_eval(P), egfr(P,E), E < 15000.
egfr_lt15(P) :- egfr_eval(P), assume(P,egfr_band,"lt15").
ckd_15to30(P) :- ckd_lt30(P), not egfr_lt15(P).
% D-M1-MET-45: initiation band inclusive of 45; continuation-review band strict (< 45)
met_noinit_band(P) :- egfr_eval(P), egfr(P,E), E >= 30000, E <= 45000.
met_noinit_band(P) :- egfr_eval(P), assume(P,egfr_band,"from30to45").
met_cont_band(P)   :- egfr_eval(P), egfr(P,E), E >= 30000, E < 45000.
met_cont_band(P)   :- egfr_eval(P), assume(P,egfr_band,"from30to45").   % conservative within the branch

% CLICK inputs are required when the patient is in the CLICK eGFR band (D-M1-D5)
:- ckd_15to30(P), not declared(P,loop_dose).
:- ckd_15to30(P), not declared(P,aki).
click_loop_excluded(P) :- loop_dose_feq(P,L), L > 200000.      % > 200 mg furosemide-eq/day
click_loop_excluded(P) :- assume(P,click_loop,"excluded").
aki(P) :- aki_flag(P).
aki(P) :- assume(P,aki,"yes").

diabetic(P) :- diabetes_dx(P).
diabetic(P) :- hba1c(P,V), V >= 6500.                         % HbA1c >= 6.5 %
diabetic(P) :- assume(P,diabetic,"yes").
on_metformin(P) :- assume(P,metformin_status,"on").
pregnant(P) :- assume(P,pregnant,"yes").
fibrate(P,gemfibrozil) :- assume(P,fibrate,"gemfibrozil").
fibrate(P,fenofibrate) :- assume(P,fibrate,"fenofibrate").
acute_hepatic_failure(P) :- assume(P,hepatic_failure,"yes").
alt3x(P) :- alt(P,A), alt_uln(P,U), A > 3*U.                  % both x1000 -> exact integer comparison (CR-2)
alt3x(P) :- assume(P,alt3x,"yes").
asthma(P) :- assume(P,asthma,"yes").
asthma_uncontrolled(P) :- assume(P,asthma_control,"uncontrolled").
compelling_cardiac_indication(P) :- assume(P,compelling_indication,"yes").

stage2_value(P) :- sbp0(P,V), V >= 140000.
stage2_value(P) :- dbp0(P,V), V >= 90000.
stage2_value(P) :- risk10(P,R), R >= 10000.                   % 10-yr risk >= 10 % (PCE oracle, provisional)
stage2_trigger(P) :- stage2_value(P).
stage2_trigger(P) :- assume(P,stage2,"yes").
stage2_resolved(P) :- stage2_value(P).
stage2_resolved(P) :- assume(P,stage2,_).
combo_indicated(P) :- sbp0(P,V), V >= 160000.
combo_indicated(P) :- sbp0(P,V), target_sbp(P,T), V > T + 20000.
combo_indicated(P) :- assume(P,combo,"yes").
combo_evaluated(P) :- baseline_bp_state(P,"0"), sbp0(P,_).
combo_evaluated(P) :- baseline_bp_state(P,"0"), assume(P,combo,_).

% ================================================================ [CC] CLINICAL CONTRAINDICATIONS (hard)
% C-DUAL-RAS : ACEi + ARB forbidden at every stage (ONTARGET 2008; ALTITUDE 2012 indirect)
:- bp_action(P,K,S), contains_class(S,ace_inhibitor), contains_class(S,arb).

% C-ACE-PREG : pregnancy -> no ACEi / ARB (FDA boxed warning: fetal toxicity)
forbidden_class(P,ace_inhibitor) :- pregnant(P).
forbidden_class(P,arb)           :- pregnant(P).

% C-BB-NONSEL-ASTHMA : listed non-selective beta-blockers forbidden in asthma
listed_bb(X) :- bb_agent(X,_).
:- bb_use(P,K,X), not listed_bb(X).                          % unlisted agents rejected (audit m3)
:- bb_use(P,K,X), bb_agent(X,nonselective), asthma(P).

% C-MET-CKD-CONTRA : eGFR < 30 -> no metformin (initiate or continue)
:- metformin_at(P,K), stage(K), ckd_lt30(P).

% C-STAT-LIVER-K72 : acute hepatic failure -> statins prohibited (label: acute liver failure)
statin_prohibited(P) :- acute_hepatic_failure(P).
% DDI-STAT-GEM : statin + gemfibrozil forbidden (labels: avoid / not recommended)
statin_prohibited(P) :- fibrate(P,gemfibrozil).
:- statin_at(P,K,T), stage(K), T > 0, statin_prohibited(P).

% ================================================================ [MA/CR] PROVISIONAL MODEL ASSUMPTIONS & CONDITIONAL RESTRICTIONS
% C-RAS-HYPERK [MA, unverified threshold; D-M1-K-PROVISIONAL] : K+ > 5.0 -> no ACEi / ARB, any eGFR
forbidden_class(P,ace_inhibitor) :- hyperkalemia(P).
forbidden_class(P,arb)           :- hyperkalemia(P).

% C-HCTZ-CKD [CR+MA; D-M1-HCTZ-RECLASS] : eGFR < 30 -> hydrochlorothiazide excluded (model rule)
agent_blocked(P,hctz) :- ckd_lt30(P).
% R-CHLOR-CLICK [CR; trial-supported, K+<3.5 and AKI are MA] : chlorthalidone iff CLICK-eligible
click_exclusion(P) :- ckd_lt30(P), egfr_lt15(P).               % outside CLICK (eGFR 15 to <30)
click_exclusion(P) :- ckd_lt30(P), click_loop_excluded(P).     % CLICK excluded >200 mg furosemide/day
click_exclusion(P) :- ckd_lt30(P), aki(P).                     % [MA]
click_exclusion(P) :- ckd_lt30(P), hypokalemia(P).             % [MA, not a CLICK criterion]
click_eligible(P)  :- ckd_lt30(P), not click_exclusion(P).
agent_blocked(P,chlorthalidone) :- ckd_lt30(P), not click_eligible(P).
% R-DIALYSIS-GATE [MA] : on dialysis no eGFR-based agent rule is evaluated (egfr_eval/1 is false), so neither
%   C-HCTZ-CKD nor the CLICK eligibility test fires. CLICK eligibility is NOT applicable to dialysis patients
%   (outside the CLICK population): it neither permits nor forbids any agent. Dialysis alone does NOT prohibit
%   any thiazide agent (2026-12-05 targeted correction); D-containing states are review-flagged and labelled
%   as lacking trial evidence. (Anuria - label contraindication for HCTZ/chlorthalidone/indapamide - is
%   candidate CAND-10, not encoded: no anuria input exists.)

class_d_available(P) :- patient(P), d_agent(A), not agent_blocked(P,A).
forbidden_class(P,thiazide) :- patient(P), not class_d_available(P).
required_d_agent(P,chlorthalidone) :- click_eligible(P).
admissible_d_agent(P,A) :- patient(P), d_agent(A), not agent_blocked(P,A).     % agent-level transparency

% Generic class prohibition over every recourse stage
state_forbidden(P,S) :- patient(P), contains_class(S,C), forbidden_class(P,C).
:- bp_action(P,K,S), stage(K), state_forbidden(P,S).

% R-BB-FIRSTLINE [ST] : no beta-blocker without compelling cardiac indication
:- bb_use(P,K,X), not compelling_cardiac_indication(P).
% R-BB-CARDIOSEL-ASTHMA [CR+MA] : cardioselective forbidden if asthma uncontrolled; otherwise review
:- bb_use(P,K,X), bb_agent(X,cardioselective), asthma(P), asthma_uncontrolled(P).
review(P,K,"R-BB-CARDIOSEL-ASTHMA") :- bb_use(P,K,X), bb_agent(X,cardioselective), asthma(P).

% R-MET-DIALYSIS [CR+MA, evidence unverified; CR-8] : dialysis -> no metformin (independent of eGFR)
:- metformin_at(P,K), stage(K), dialysis(P).
% C-MET-CKD-NOINIT [CR] : 30 <= eGFR <= 45 and metformin-naive -> no initiation (D-M1-MET-45)
:- metformin_at(P,K), stage(K), met_noinit_band(P), not on_metformin(P).
% R-MET-CKD-CONT [CR+MA] : on metformin, 30 <= eGFR < 45 -> continuation needs benefit-risk review
review(P,K,"R-MET-CKD-CONT") :- metformin_at(P,K), stage(K), met_cont_band(P), on_metformin(P).
% R-GLYC-NONDIAB [ST] : antidiabetic pharmacotherapy only in diabetic patients
:- metformin_at(P,K), stage(K), not diabetic(P).

% R-STAT-ALT3X [MA, sensitivity; D-M1-ALT-SENS] : ALT > 3x ULN -> scenario hard (prohibit) or warn (review)
statin_prohibited(P) :- alt3x(P), scenario(P,alt,hard).
review(P,0,"R-STAT-ALT3X") :- alt3x(P), scenario(P,alt,warn).
:- alt3x(P), not scenario(P,alt,hard), not scenario(P,alt,warn).

% R-STAT-FENO [CR+MA; D-M1-STATFIB-L3] : fenofibrate caps NEW / ESCALATED statin use at Tier 1;
% baseline high-intensity statin is evaluated in two disjoint labelled scenarios.
:- statin_at(P,K,2), stage(K), fibrate(P,fenofibrate), baseline_statin_tier(P,T0), T0 < 2.
statfib_case(P) :- baseline_statin_tier(P,2), fibrate(P,fenofibrate), not statin_prohibited(P).
:- statfib_case(P), not scenario(P,statfib,maintain), not scenario(P,statfib,stepdown).
:- statfib_case(P), scenario(P,statfib,maintain), statin_at(P,K,T), stage(K), T != 2.   % maintain (2,2,2)
%   (equivalent mutant: also implied by R-STAT-MONO without the step-down exemption; kept to state the scenario explicitly)
:- statfib_case(P), scenario(P,statfib,stepdown), statin_at(P,K,T), stage(K), T != 1.   % one step 2->1 at k=1, then hold
statfib_stepdown(P) :- statfib_case(P), scenario(P,statfib,stepdown).
review(P,K,"R-STAT-FENO") :- statin_at(P,K,T), stage(K), T > 0, fibrate(P,fenofibrate).

% R-ESCAL-STAGE2 [CR, provisional; D-M1-ESCAL-PROVISIONAL] : Stage-2 trigger -> no deferral at k=1
:- bp_action(P,1,"0"), stage2_trigger(P).

% R-ESCAL-COMBO [CR, provisional] : treatment-naive and combo trigger -> dual at k=1, else admissible std mono
dual_available(P) :- patient(P), dual_state(S), not state_forbidden(P,S).
:- combo_indicated(P), baseline_bp_state(P,"0"), dual_available(P),
   bp_action(P,1,S), not dual_state(S).
:- combo_indicated(P), baseline_bp_state(P,"0"), not dual_available(P),
   bp_action(P,1,S), not std_mono(S).
warning(P,1,"COMBO-DBP-CRITERION-NOT-EVALUATED") :- combo_evaluated(P).          % D-M1-D4

% R-LIFE-PERSIST : adopted lifestyle components are never abandoned
:- life_on(P,K-1,M), stage(K), not life_on(P,K,M).

% R-STAT-MONO : statin tier weakly monotonic, unless statins prohibited or the step-down scenario applies
:- statin_at(P,K,T), statin_at(P,K-1,T0), stage(K), T < T0, not statin_prohibited(P), not statfib_stepdown(P).

% Review flags / assumption labels (CKD, dialysis, CLICK extrapolations)
review(P,K,"R-CHLOR-CLICK") :- bp_action(P,K,S), stage(K), contains_class(S,thiazide), ckd_lt30(P).
assumption(P,K,"CLICK-HORIZON-EXTRAPOLATION") :- bp_action(P,K,S), stage(K), K >= 2,
   contains_class(S,thiazide), ckd_lt30(P).                     % CLICK evidence horizon = 12 weeks
assumption(P,K,"CLICK-INITIATION-EXTRAPOLATION") :- bp_action(P,K,S), bp_action(P,K-1,"0"), stage(K),
   contains_class(S,thiazide), ckd_lt30(P).                     % CLICK enrolled already-treated patients (audit m8)
ras_ckd_context(P) :- ckd_lt30(P).
ras_ckd_context(P) :- dialysis(P).
review(P,K,"R-DIALYSIS-GATE") :- bp_action(P,K,S), stage(K), contains_class(S,thiazide), dialysis(P).
assumption(P,K,"DIALYSIS-THIAZIDE-NO-TRIAL-EVIDENCE") :- bp_action(P,K,S), stage(K),
   contains_class(S,thiazide), dialysis(P).                     % CLICK excluded dialysis; no thiazide evidence encoded
review(P,K,"FLAG-RAS-CKD-MONITOR") :- bp_action(P,K,S), stage(K), ras_ckd_context(P),
   1 { contains_class(S,ace_inhibitor) ; contains_class(S,arb) }.

% ================================================================ [MA] MODEL ASSUMPTIONS & SAFETY BOUNDS
% Applied to externally supplied, contiguous stage values sbp/3, dbp/3, bmi/3 (k = 1..3; k = 0 baseline for velocity).
:- sbp(P,K,V), stage(K), V < 90000.                                  % R-BP-FLOOR-S  SBP >= 90
warning(P,K,"SBP-WARN-100") :- sbp(P,K,V), stage(K), V < 100000.      % soft warning / sensitivity bound
:- dbp(P,K,V), stage(K), V < 60000.                                  % R-BP-FLOOR-D  DBP >= 60
:- sbp(P,K,V), sbp(P,K-1,U), stage(K), |V-U| > 25000.                % R-VEL-SBP  |dSBP| <= 25 / stage
:- dbp(P,K,V), dbp(P,K-1,U), stage(K), |V-U| > 15000.                % R-VEL-DBP  |dDBP| <= 15 / stage
:- bmi(P,K,V), stage(K), V < 18500.                                  % R-BMI-FLOOR BMI >= 18.5

% R-HBA1C-NOFLOOR : intentionally no HbA1c lower-bound constraint (D-P9.2-HBA1C).

#show bp_action/3.
#show statin_at/3.
#show life_on/3.
#show glyc_at/3.
#show review/3.
#show warning/3.
#show assumption/3.
#show assumed/3.
#show required_d_agent/2.
#show admissible_d_agent/2.
