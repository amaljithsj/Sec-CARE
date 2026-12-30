"""Evaluation configuration, canonical snapshots and hashes (M6.1 §9.5 reproducibility)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any, Optional

AUTHORIZED_METHODS = ("B0",)          # B5 and other comparators are not authorized in M6.3-1
MODES = ("synthetic", "main", "pilot")   # "pilot" = M6.3-5 feasibility only (frozen §4.5); no outcome tables


def canonical_json(obj: Any) -> str:
    """Deterministic JSON text: sorted keys, no whitespace variation, ASCII only."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class EvalConfig:
    target_sbp: float = 130.0                 # D-M6-09: 130 primary, 140 sensitivity
    scenario_budget: Optional[int] = None     # D-M6-16: deterministic scenario-count budget; value from the pilot
    methods: tuple[str, ...] = ("B0",)
    lipid_mode: str = "maintain"              # frozen primary configuration
    lipid_source: str = "stellar"
    remediate_baseline: bool = True
    glyc_extended: bool = False
    run_m5: bool = True
    m5_c_values: tuple[float, ...] = (1.0, 2.0)
    mode: str = "synthetic"                   # "main" requires an explicit budget (never silently unlimited)
    # M6.3-5 pilot stop rule (wall clock). Only read in pilot mode; an abort is a feasibility result, not a failure.
    pilot_stop_seconds_patient: Optional[int] = 1800
    pilot_stop_seconds_total: Optional[int] = 28800

    def validate(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        unknown = [m for m in self.methods if m not in AUTHORIZED_METHODS]
        if unknown or not self.methods:
            raise ValueError(f"methods {unknown or '()'} not authorized; authorized: {AUTHORIZED_METHODS}")
        if self.scenario_budget is not None and (isinstance(self.scenario_budget, bool)
                                                  or not isinstance(self.scenario_budget, int)
                                                  or self.scenario_budget < 1):
            raise ValueError("scenario_budget must be a positive integer or None")
        if self.mode == "main" and self.scenario_budget is None:
            raise ValueError("main mode requires an explicit scenario_budget (D-M6-16, fixed from the pilot)")
        if self.mode == "pilot":
            # frozen §4.5: feasibility only. The budget value is G7's, so the pilot may run unbounded under the
            # wall-clock stop rule, and only B0 may be evaluated.
            if tuple(self.methods) != ("B0",):
                raise ValueError("pilot mode evaluates only B0 (frozen §4.5; comparators need G2)")
            for f in ("pilot_stop_seconds_patient", "pilot_stop_seconds_total"):
                v = getattr(self, f)
                if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
                    raise ValueError(f"{f} must be a positive integer or None")
        if self.lipid_mode != "maintain":
            raise ValueError("M6.3-1 supports only the frozen primary lipid_mode='maintain'")
        if not self.m5_c_values:
            raise ValueError("m5_c_values must not be empty")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["methods"] = list(self.methods)
        d["m5_c_values"] = list(self.m5_c_values)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "EvalConfig":
        allowed = set(cls.__dataclass_fields__)
        extra = set(d) - allowed
        if extra:
            raise ValueError(f"unknown config keys: {sorted(extra)}")
        kw = dict(d)
        if "methods" in kw:
            kw["methods"] = tuple(kw["methods"])
        if "m5_c_values" in kw:
            kw["m5_c_values"] = tuple(float(c) for c in kw["m5_c_values"])
        cfg = cls(**kw)
        cfg.validate()
        return cfg

    def snapshot(self) -> tuple[str, str]:
        """(canonical JSON, SHA-256) of the validated configuration."""
        self.validate()
        text = canonical_json(self.to_dict())
        return text, sha256_text(text)
