% =============================================================================
% Sec-CARE  -  M3 action-space extensions (Phase 10, Milestone 3)
% Loaded TOGETHER with rules_temporal.lp by the planner. rules_temporal.lp (M1) is NOT modified; without
% this file M1 behaves exactly as accepted. Every extension is switched on by an explicit mode fact:
%   planner_mode(remediate_baseline).  week-0 remediation of a contraindicated baseline regimen (resolves CAND-6)
%   planner_mode(glyc_extended).    full monotone glycemic graph: 10 sequences (D1 sensitivity mode)
% Both are MODEL ASSUMPTIONS (no guideline source specifies a switching protocol or the omitted sequences).
% =============================================================================

% ---------------------------------------------------------------- dose facts (mirror ontology.BP_STATES dose)
double_state("A2"). double_state("B2"). double_state("C2"). double_state("D2").
n_classes(S,N) :- bp_state(S), N = #count { C : contains_class(S,C) }.

% ---------------------------------------------------------------- R-M3-BASELINE-REMEDIATION (CAND-6 resolution)
% Only when the BASELINE BP state is forbidden for this patient (otherwise the canonical graph is unchanged).
% Timing (model assumption): the contraindicated regimen is replaced AT WEEK 0 (plan start), i.e. it does NOT
% remain active until the 12-week checkpoint. The remediated regimen R (one bp_remediation/2 atom) is the
% corrected baseline; the stage structure k = 1, 2, 3 (12/24/52 weeks) is unchanged and stage 1 follows the
% canonical stepped-care graph FROM R (including maintaining R).
% R must (i) not be forbidden, (ii) keep every still-admissible baseline class, (iii) have no more classes
% than the baseline state, (iv) be at standard dose (or untreated).
retained_missing(P,T) :- baseline_bp_state(P,S), contains_class(S,C), not forbidden_class(P,C),
                         bp_state(T), not contains_class(T,C).
remediation_target(P,S,T) :- planner_mode(remediate_baseline), baseline_bp_state(P,S), state_forbidden(P,S),
                      bp_state(T), not state_forbidden(P,T), not retained_missing(P,T), not double_state(T),
                      n_classes(S,NS), n_classes(T,NT), NT <= NS.
1 { bp_remediation(P,T) : remediation_target(P,S,T) } 1 :- baseline_bp_state(P,S), remediation_target(P,S,_).
% M1's own [ST] constraint checks stage 1 against the (forbidden) baseline state: admit exactly the canonical
% successors of the remediation targets, and pin stage 1 to the successors of the CHOSEN target.
valid_bp_transition(S,T) :- remediation_target(_,S,R), valid_bp_transition(R,T).
:- bp_remediation(P,R), bp_action(P,1,T), not valid_bp_transition(R,T).
review(P,0,"R-M3-BASELINE-REMEDIATION") :- bp_remediation(P,_).
assumption(P,0,"BASELINE-REMEDIATION-PROTOCOL-MODEL-ASSUMPTION") :- bp_remediation(P,_).
assumption(P,0,"BASELINE-REMEDIATION-WEEK0-TIMING-ASSUMPTION") :- bp_remediation(P,_).

% ---------------------------------------------------------------- R-M3-GLYC-EXTENDED (D1 sensitivity mode)
% Monotone graph none -> met -> {met_sglt2i, met_glp1ra}; the 4 sequences omitted from the canonical whitelist.
ext_glyc(7,met,met,met_sglt2i).    ext_glyc(8,met,met,met_glp1ra).
ext_glyc(9,met,met_sglt2i,met_sglt2i). ext_glyc(10,met,met_glp1ra,met_glp1ra).
glyc_seq(I,1,G1) :- planner_mode(glyc_extended), ext_glyc(I,G1,_,_).
glyc_seq(I,2,G2) :- planner_mode(glyc_extended), ext_glyc(I,_,G2,_).
glyc_seq(I,3,G3) :- planner_mode(glyc_extended), ext_glyc(I,_,_,G3).
assumption(P,0,"GLYC-EXTENDED-MENU-MODEL-ASSUMPTION") :- patient(P), planner_mode(glyc_extended).

#show bp_remediation/2.
#show remediation_target/3.
