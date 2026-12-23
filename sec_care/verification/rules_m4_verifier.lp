% =============================================================================
% Sec-CARE  -  M4 temporal verifier: auxiliary checks (Phase 10, Milestone 4)
% Loaded by sec_care/verification/check_program.py TOGETHER with the M1 rules (rules_temporal.lp) and the M3
% extensions, in which (i) every integrity constraint has been rewritten into a named violation atom m4_v/2 and
% (ii) the choice rules have been removed because the trajectory under verification is supplied as FACTS.
% This file restores the obligations the removed choice rules carried and attributes generic prohibitions to
% the M1 rule that caused them. It introduces NO new clinical threshold: every body below uses M1 / M3
% predicates only. Research software - NOT for clinical use.
% m4_extra(RuleId, Kind, Stage, Detail): Stage is an integer stage or the constant none (patient level).
% =============================================================================

% ---------------------------------------------------------------- week-0 remediation obligations (M3 choice rule)
% M3: "1 { bp_remediation(P,T) : remediation_target(P,S,T) } 1 :- baseline_bp_state(P,S), remediation_target(P,S,_)."
m4_has_remediation(P) :- bp_remediation(P,_).
m4_remediation_required(P) :- baseline_bp_state(P,S), remediation_target(P,S,_).
m4_extra("R-M3-BASELINE-REMEDIATION","contraindicated_baseline_not_remediated_at_week0",0,S) :-
    m4_remediation_required(P), baseline_bp_state(P,S), not m4_has_remediation(P).
m4_extra("R-M3-BASELINE-REMEDIATION","remediation_target_not_admissible",0,R) :-
    bp_remediation(P,R), baseline_bp_state(P,S), not remediation_target(P,S,R).
m4_extra("R-M3-BASELINE-REMEDIATION","remediation_without_contraindicated_baseline",0,R) :-
    bp_remediation(P,R), not m4_remediation_required(P), baseline_bp_state(P,S), not state_forbidden(P,S).

% ---------------------------------------------------------------- glycemic menu membership (M1 choice rule)
% M1: "1 { glyc_choice(P,I) : glyc_seq_id(I) } 1." with glyc_at derived from the chosen menu entry.
m4_glyc_match(P,I) :- patient(P), glyc_seq_id(I),
    glyc_at(P,1,G1), glyc_seq(I,1,G1), glyc_at(P,2,G2), glyc_seq(I,2,G2), glyc_at(P,3,G3), glyc_seq(I,3,G3).
m4_glyc_in_menu(P) :- m4_glyc_match(P,_).
m4_extra("ST-GLYC-MENU","glycemic_sequence_not_in_menu",none,"glycemic") :- patient(P), not m4_glyc_in_menu(P).

% ---------------------------------------------------------------- BP state space (16 canonical states)
m4_extra("ST-BP-STATE-SPACE","regimen_outside_canonical_state_space",K,S) :- bp_action(P,K,S), m4_offgraph(S).
m4_extra("ST-BP-STATE-SPACE","regimen_outside_canonical_state_space",0,S) :- bp_remediation(P,S), m4_offgraph(S).

% ---------------------------------------------------------------- attribution of generic prohibitions
% forbidden_class/2 (M1) -> the M1 rule that produced it
m4_forbid_cause(P,ace_inhibitor,"C-ACE-PREG") :- pregnant(P).
m4_forbid_cause(P,arb,"C-ACE-PREG")           :- pregnant(P).
m4_forbid_cause(P,ace_inhibitor,"C-RAS-HYPERK") :- hyperkalemia(P).
m4_forbid_cause(P,arb,"C-RAS-HYPERK")           :- hyperkalemia(P).
m4_forbid_cause(P,thiazide,"C-HCTZ-CKD")    :- forbidden_class(P,thiazide), agent_blocked(P,hctz).
m4_forbid_cause(P,thiazide,"R-CHLOR-CLICK") :- forbidden_class(P,thiazide), agent_blocked(P,chlorthalidone).
m4_forbid_attributed(P,C) :- m4_forbid_cause(P,C,_).
m4_extra("M4-UNATTRIBUTED-PROHIBITION","forbidden_class_without_named_cause",none,C) :-
    forbidden_class(P,C), not m4_forbid_attributed(P,C).
% statin_prohibited/1 (M1) -> cause
m4_statin_cause(P,"C-STAT-LIVER-K72") :- acute_hepatic_failure(P).
m4_statin_cause(P,"DDI-STAT-GEM")     :- fibrate(P,gemfibrozil).
m4_statin_cause(P,"R-STAT-ALT3X")     :- alt3x(P), scenario(P,alt,hard).
m4_statin_attributed(P) :- m4_statin_cause(P,_).
m4_extra("M4-UNATTRIBUTED-PROHIBITION","statin_prohibition_without_named_cause",none,"statin") :-
    statin_prohibited(P), not m4_statin_attributed(P).
% remediated regimen that is itself forbidden (cause attributed above)
m4_extra("R-M3-BASELINE-REMEDIATION","remediation_target_forbidden",0,R) :- bp_remediation(P,R), state_forbidden(P,R).

#show m4_v/2.
#show m4_extra/4.
#show m4_forbid_cause/3.
#show m4_statin_cause/2.
#show remediation_target/3.
#show forbidden_class/2.
