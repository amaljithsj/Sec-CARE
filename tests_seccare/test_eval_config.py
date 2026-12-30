"""M6.3-1: evaluation configuration, snapshots and authorization guards."""
from __future__ import annotations

import pytest

from sec_care.eval.config import EvalConfig, canonical_json
from sec_care.eval.methods import get_method


def test_snapshot_hash_is_stable_and_order_independent():
    a = EvalConfig(scenario_budget=10)
    b = EvalConfig.from_dict({"scenario_budget": 10, "target_sbp": 130.0, "mode": "synthetic"})
    assert a.snapshot() == b.snapshot()
    assert a.snapshot()[1] != EvalConfig(scenario_budget=11).snapshot()[1]
    assert canonical_json({"b": 1, "a": [1.5, None]}) == '{"a":[1.5,null],"b":1}'


def test_main_mode_requires_explicit_budget():
    with pytest.raises(ValueError):
        EvalConfig(mode="main").validate()
    EvalConfig(mode="main", scenario_budget=50).validate()


@pytest.mark.parametrize("bad", [dict(scenario_budget=0), dict(scenario_budget=True), dict(methods=("B5",)),
                                 dict(methods=()), dict(mode="dry-run"), dict(lipid_mode="target"),
                                 dict(m5_c_values=())])
def test_invalid_configs_rejected(bad):
    with pytest.raises(ValueError):
        EvalConfig(**bad).validate()


def test_unknown_keys_rejected():
    with pytest.raises(ValueError):
        EvalConfig.from_dict({"scenario_budget": 5, "budget": 5})


def test_b5_not_available():
    with pytest.raises(ValueError):
        get_method("B5")
    assert get_method("B0").name == "B0"
