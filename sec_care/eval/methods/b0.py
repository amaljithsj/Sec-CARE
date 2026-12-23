"""B0: Sec-CARE (M3 planner + independent M4 re-check + M5 robustness), per scenario.

- Target attainment uses the planner's NATIVE status (PLANNED iff the selected verified plan's SBP3 point
  prediction <= target; planner.py lines 216 and 383). It is never recomputed here.
- The selected trajectory is re-verified with the independent M4 verifier; disagreement -> EVALUATION_ERROR.
- M5 output is copied verbatim into an M5Record.
"""
from __future__ import annotations

from typing import Optional

from ...knowledge.guidelines import InsufficientInformation, PatientProfile
from ...planner.action_space import bp_burden
from ...planner.planner import PlannerConfig, plan
from ...scm.model import Baseline
from ...uncertainty.robustness import RobustnessReport, UncertaintyConfig, analyse, trajectory_from_plan
from ...verification.verifier import VerifierConfig, verify
from .. import status as S
from ..config import EvalConfig
from ..records import Assignment, M5Record, ScenarioResult

# M3 integration constraint (found in M6.3-1): the planner and m1_bridge string-match derived atoms with the
# ASP patient constant "p" (planner.py lines 167-200; m1_bridge.force lines 115-125), while M4 uses profile.pid.
# Any other pid makes M3's derived-fact lookups miss. M1-M5 are not modified; the harness always uses "p".
M3_PATIENT_CONSTANT = "p"


def _iv(x) -> list[float]:
    return [x.point, x.low, x.high]


def cost_metrics(bp_path: tuple[str, str, str], remediation: Optional[str]) -> tuple[tuple[int, int], int, int]:
    """(burden_k3, cumulative_burden, changes) with the planner's definitions (planner._bp_key, lines 218-220).
    Reporting metrics only; pinned to the planner's Candidate fields by test_eval_b0."""
    burden3 = bp_burden(bp_path[2])
    cum = sum(sum(bp_burden(s)) for s in bp_path)
    changes = sum(1 for a, b in zip(bp_path, bp_path[1:]) if a != b) + (
        1 if remediation is not None and remediation != bp_path[0] else 0)
    return burden3, cum, changes


def m5_record(rep: RobustnessReport) -> M5Record:
    lip = None
    if rep.lipids is not None:
        L = rep.lipids
        lip = {"tc_goal_class": L.tc_goal_class, "tc_goal_evidence_grade": L.tc_goal_evidence_grade,
               "tc_absolute_evidence_grade": L.tc_absolute_evidence_grade,
               "hdl_absolute_evidence_grade": L.hdl_absolute_evidence_grade}
    return M5Record(
        m4_status=rep.m4_status, nominal_class=rep.nominal_class, bp_class_overall=rep.bp_class(),
        population=tuple({"c": p.c, "bp_class": p.bp_class, "bp_goal_class": p.bp_goal_class,
                          "violated": list(p.violated), "not_established": list(p.not_established)}
                         for p in rep.population),
        individual=tuple({"scenario": i.scenario, "tipping_sigma_u_safety": i.tipping_sigma_u_safety,
                          "tipping_sigma_u_goal": i.tipping_sigma_u_goal, "sensitive_to": list(i.sensitive_to),
                          "flags": list(i.flags)} for i in rep.individual),
        lipid=lip, evidence_grade_population=rep.evidence_grade_population,
        evidence_grade_individual=rep.evidence_grade_individual,
        assumptions=tuple(rep.assumptions), flags=tuple(rep.flags))


class B0Method:
    name = "B0"

    def evaluate(self, profile: PatientProfile, baseline: Baseline, cfg: EvalConfig,
                 assignment: Assignment) -> ScenarioResult:
        try:
            return self._evaluate(profile, baseline, cfg, assignment)
        except InsufficientInformation as e:
            return ScenarioResult(self.name, assignment, S.INSUFFICIENT, missing=tuple(e.missing))
        except Exception as e:          # recorded, counted as non-success, and fails the run (never hidden)
            return ScenarioResult(self.name, assignment, S.EVALUATION_ERROR, error=f"{type(e).__name__}: {e}")

    def _evaluate(self, profile, baseline, cfg, assignment) -> ScenarioResult:
        if profile.pid != M3_PATIENT_CONSTANT:
            raise ValueError(f"M3 planner requires profile.pid == {M3_PATIENT_CONSTANT!r} (got {profile.pid!r})")
        p = plan(profile, baseline, PlannerConfig(target_sbp=cfg.target_sbp, lipid_mode=cfg.lipid_mode,
                                                  lipid_source=cfg.lipid_source,
                                                  remediate_baseline=cfg.remediate_baseline,
                                                  glyc_extended=cfg.glyc_extended))
        base = dict(method=self.name, assignment=assignment, planner_status=p.status, planner_verified=p.verified,
                    missing=tuple(p.missing))
        if p.status not in ("PLANNED", "PLANNED_GOAL_NOT_MET"):
            return ScenarioResult(m6_status=S.planner_to_m6(p.status, p.verified, None), **base)

        traj = trajectory_from_plan(p)
        rep = verify(profile, baseline, traj, VerifierConfig(remediate_baseline=cfg.remediate_baseline,
                                                             glyc_extended=cfg.glyc_extended,
                                                             lipid_source=cfg.lipid_source))
        m6 = S.planner_to_m6(p.status, p.verified, rep.status)
        burden3, cum, changes = cost_metrics(p.bp_path, traj.remediation)
        attain = next((st.k for st in p.stages if st.sbp.point <= cfg.target_sbp), None)
        detail = dict(
            recheck_status=rep.status, bp_path=tuple(p.bp_path), statin_path=tuple(p.statin_path),
            glycemic_path=tuple(p.glycemic_path), remediation=traj.remediation,
            stages=tuple({"k": st.k, "bp_state": st.bp_state, "statin_tier": st.statin_tier,
                          "sbp": _iv(st.sbp), "dbp": _iv(st.dbp), "tc": _iv(st.tc), "hdl": _iv(st.hdl)}
                         for st in p.stages),
            attainment_stage=attain, burden_k3=burden3, cumulative_burden=cum, changes=changes,
            violated_rules=tuple(rep.violated_rules), review_flags=tuple(rep.review_flags),
            assumed_branches=tuple(p.assumed_branches))
        if m6 == S.EVALUATION_ERROR:
            return ScenarioResult(m6_status=m6, error=(f"planner/verifier disagreement: planner {p.status} "
                                                        f"(verified={p.verified}), M4 re-check {rep.status}"),
                                  **base, **detail)
        m5 = None
        if cfg.run_m5:
            m5 = m5_record(analyse(profile, baseline, traj, UncertaintyConfig(
                c_values=cfg.m5_c_values, target_sbp=cfg.target_sbp, lipid_source=cfg.lipid_source,
                remediate_baseline=cfg.remediate_baseline, glyc_extended=cfg.glyc_extended)))
        return ScenarioResult(m6_status=m6, m5=m5, **base, **detail)
