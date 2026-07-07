"""Tests for GenericIntervalCachePolicy core logic.

No ComfyUI imports. Pure policy state machine validation.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cacheforge.policies import (
    GenericIntervalCachePolicy,
    IntervalDecision,
    IntervalPolicyConfig,
)
from cacheforge.registry import create_default_registry


# --- Config validation ---

def test_config_compute_interval_zero_raises():
    try:
        IntervalPolicyConfig(compute_interval=0)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "compute_interval" in str(e)


def test_config_compute_interval_negative_raises():
    try:
        IntervalPolicyConfig(compute_interval=-1)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "compute_interval" in str(e)


def test_config_max_skip_steps_negative_raises():
    try:
        IntervalPolicyConfig(max_skip_steps=-1)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "max_skip_steps" in str(e)


def test_config_start_step_negative_raises():
    try:
        IntervalPolicyConfig(start_step=-1)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "start_step" in str(e)


def test_config_end_step_less_than_neg_one_raises():
    try:
        IntervalPolicyConfig(end_step=-2)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "end_step" in str(e)


def test_config_end_step_before_start_step_raises():
    try:
        IntervalPolicyConfig(start_step=5, end_step=3)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "end_step" in str(e)


# --- First active step computes ---

def test_first_step_in_window_computes():
    policy = GenericIntervalCachePolicy(IntervalPolicyConfig(start_step=5, end_step=10))
    decision = policy.should_compute(5)
    assert decision.compute is True
    assert "first step" in decision.reason


def test_first_step_in_window_with_zero_start():
    policy = GenericIntervalCachePolicy(IntervalPolicyConfig(start_step=0, end_step=10))
    decision = policy.should_compute(0)
    assert decision.compute is True
    assert "first step" in decision.reason


# --- Before / after active window always computes ---

def test_before_start_always_computes():
    policy = GenericIntervalCachePolicy(IntervalPolicyConfig(start_step=5, end_step=10))
    decision = policy.should_compute(3)
    assert decision.compute is True
    assert "outside active window" in decision.reason


def test_before_start_does_not_consume_budget():
    policy = GenericIntervalCachePolicy(IntervalPolicyConfig(start_step=5, end_step=10))
    policy.should_compute(0)
    policy.record_compute(0)
    policy.should_compute(1)
    policy.record_compute(1)
    state_before = policy._state.steps_since_compute
    assert state_before == 0


def test_after_end_always_computes():
    policy = GenericIntervalCachePolicy(IntervalPolicyConfig(start_step=0, end_step=5))
    decision = policy.should_compute(6)
    assert decision.compute is True
    assert "outside active window" in decision.reason


def test_outside_window_record_compute_does_not_affect_state():
    policy = GenericIntervalCachePolicy(IntervalPolicyConfig(start_step=0, end_step=5))
    policy.record_compute(0)
    policy.record_skip(1)
    ssc_before = policy._state.steps_since_compute
    policy.record_compute(6)
    assert policy._state.steps_since_compute == ssc_before


def test_outside_window_record_skip_does_not_affect_state():
    policy = GenericIntervalCachePolicy(IntervalPolicyConfig(start_step=0, end_step=5))
    policy.record_compute(0)
    policy.record_skip(1)
    ssc_before = policy._state.steps_since_compute
    policy.record_skip(6)
    assert policy._state.steps_since_compute == ssc_before


# --- end_step == -1 keeps the active window open ---

def test_end_step_neg_one_no_end_gate():
    policy = GenericIntervalCachePolicy(IntervalPolicyConfig(start_step=0, end_step=-1))
    decision = policy.should_compute(100)
    assert decision.compute is not None


def test_end_step_neg_one_high_steps_skip_within_budget():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=-1, compute_interval=5, max_skip_steps=3)
    )
    policy.record_compute(0)
    for i in range(1, 4):
        d = policy.should_compute(i)
        policy.record_skip(i)
    d = policy.should_compute(4)
    assert d.compute is True


def test_end_step_neg_one_skips_then_computes():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=-1, compute_interval=3, max_skip_steps=3)
    )
    policy.record_compute(0)
    policy.record_skip(1)
    d = policy.should_compute(2)
    assert d.compute is False
    policy.record_skip(2)
    d = policy.should_compute(3)
    assert d.compute is True


# --- compute_interval forces periodic compute ---

def test_compute_interval_one_computes_every_step():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=10, compute_interval=1, max_skip_steps=5)
    )
    for i in range(11):
        d = policy.should_compute(i)
        assert d.compute is True, f"step {i} should compute"
        policy.record_compute(i)


def test_compute_interval_two_skips_one_then_compute():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=10, compute_interval=2, max_skip_steps=5)
    )
    policy.record_compute(0)
    d = policy.should_compute(1)
    assert d.compute is False
    policy.record_skip(1)
    d = policy.should_compute(2)
    assert d.compute is True
    assert "compute_interval" in d.reason


def test_compute_interval_three_skips_two_then_compute():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=10, compute_interval=3, max_skip_steps=5)
    )
    policy.record_compute(0)
    policy.record_skip(1)
    policy.record_skip(2)
    d = policy.should_compute(3)
    assert d.compute is True
    assert "compute_interval" in d.reason


def test_skip_within_interval_allowed():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=10, compute_interval=4, max_skip_steps=5)
    )
    policy.record_compute(0)
    for i in range(1, 4):
        d = policy.should_compute(i)
        assert d.compute is False, f"step {i} should skip"
        assert "skip budget" in d.reason
        policy.record_skip(i)


# --- max_skip_steps caps consecutive skips ---

def test_max_skip_steps_zero_skips_allowed():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=10, compute_interval=10, max_skip_steps=0)
    )
    for i in range(11):
        d = policy.should_compute(i)
        assert d.compute is True, f"step {i} should compute with max_skip_steps=0"
        policy.record_compute(i)


def test_max_skip_steps_one_skips_one_then_compute():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=10, compute_interval=10, max_skip_steps=1)
    )
    policy.record_compute(0)
    d = policy.should_compute(1)
    assert d.compute is False
    policy.record_skip(1)
    d = policy.should_compute(2)
    assert d.compute is True
    assert "max_skip_steps" in d.reason


def test_max_skip_steps_three_caps_at_three():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=10, compute_interval=10, max_skip_steps=3)
    )
    policy.record_compute(0)
    for i in range(1, 4):
        d = policy.should_compute(i)
        assert d.compute is False, f"skip {i} should be allowed"
        policy.record_skip(i)
    d = policy.should_compute(4)
    assert d.compute is True
    assert "max_skip_steps" in d.reason


def test_max_skip_steps_tighter_than_compute_interval():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=20, compute_interval=10, max_skip_steps=2)
    )
    policy.record_compute(0)
    policy.record_skip(1)
    policy.record_skip(2)
    d = policy.should_compute(3)
    assert d.compute is True
    assert "max_skip_steps" in d.reason


# --- reset() clears policy state ---

def test_reset_clears_state():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=0, end_step=10, compute_interval=3, max_skip_steps=3)
    )
    d = policy.should_compute(0)
    policy.record_compute(0)
    policy.record_skip(1)
    assert policy._state.has_computed_in_window is True
    assert policy._state.steps_since_compute == 1
    assert policy._state.consecutive_skips == 1
    policy.reset()
    assert policy._state.has_computed_in_window is False
    assert policy._state.steps_since_compute == 0
    assert policy._state.consecutive_skips == 0
    d = policy.should_compute(0)
    assert d.compute is True
    assert "first step" in d.reason


def test_reset_allows_new_sampling_cycle():
    policy = GenericIntervalCachePolicy(
        IntervalPolicyConfig(start_step=3, end_step=8, compute_interval=2, max_skip_steps=2)
    )
    for i in range(9):
        d = policy.should_compute(i)
        if d.compute:
            policy.record_compute(i)
        else:
            policy.record_skip(i)
    policy.reset()
    d = policy.should_compute(3)
    assert d.compute is True
    assert "first step" in d.reason


# --- Registry support still works ---

def test_registry_still_works_with_updated_policy():
    registry = create_default_registry()
    table = registry.support_table()
    interval_entries = [
        e for e in table if e.policy == "generic-interval-cache"
    ]
    assert len(interval_entries) == 2
    for entry in interval_entries:
        assert entry.status.value in ("adapter-compatible", "unsupported")
        assert entry.experimental is False


def test_default_policy_has_correct_attributes():
    policy = GenericIntervalCachePolicy()
    assert policy.name == "generic-interval-cache"
    assert policy.required_capabilities == {"residual-stream"}
    assert policy.experimental is False


def test_policy_accepts_no_args_constructor():
    policy = GenericIntervalCachePolicy()
    d = policy.should_compute(0)
    assert d.compute is True


# --- Decision type integrity ---

def test_decision_is_interval_decision_type():
    policy = GenericIntervalCachePolicy()
    d = policy.should_compute(0)
    assert isinstance(d, IntervalDecision)
    assert hasattr(d, "compute")
    assert hasattr(d, "reason")


# --- config property ---

def test_config_property_returns_dict():
    cfg = IntervalPolicyConfig(start_step=2, end_step=8, compute_interval=4, max_skip_steps=2)
    policy = GenericIntervalCachePolicy(cfg)
    assert policy.config == {
        "policy": "generic-interval-cache",
        "start_step": 2,
        "end_step": 8,
        "compute_interval": 4,
        "max_skip_steps": 2,
    }


def test_default_config_property():
    policy = GenericIntervalCachePolicy()
    assert policy.config == {
        "policy": "generic-interval-cache",
        "start_step": 0,
        "end_step": -1,
        "compute_interval": 3,
        "max_skip_steps": 3,
    }


if __name__ == "__main__":
    failures = 0
    count = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            count += 1
            try:
                fn()
                print(f"  PASS  {name}")
            except AssertionError as e:
                print(f"  FAIL  {name}: {e}")
                failures += 1
            except Exception as e:
                print(f"  FAIL  {name}: {e}")
                failures += 1
    if failures:
        print(f"\n{'-' * 60}\n{failures}/{count} test(s) FAILED")
    else:
        print(f"\n{'-' * 60}\nAll {count} tests PASSED")
    sys.exit(1 if failures else 0)
