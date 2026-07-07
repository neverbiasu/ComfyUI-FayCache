"""Tests for TeaCache policy core logic.
No ComfyUI imports. Pure policy state machine validation.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cacheforge.policies import (
    TeaCacheConfig,
    TeaCacheResidualPolicy,
    _polynomial,
    _relative_l1,
)


# --- Config validation ---

def test_teacache_config_default():
    c = TeaCacheConfig()
    assert c.change_threshold == 0.15
    assert c.start_step == 0
    assert c.end_step == -1
    assert c.max_skip_steps == 3
    assert len(c.coefficients) == 5


def test_teacache_config_negative_max_skip_raises():
    try:
        TeaCacheConfig(max_skip_steps=-1)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "max_skip_steps" in str(e)


def test_teacache_config_negative_start_raises():
    try:
        TeaCacheConfig(start_step=-1)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "start_step" in str(e)


def test_teacache_config_end_before_start_raises():
    try:
        TeaCacheConfig(start_step=5, end_step=3)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "end_step" in str(e)


def test_teacache_config_wrong_coeff_length_raises():
    try:
        TeaCacheConfig(coefficients=(1.0, 2.0, 3.0))
        assert False, "expected ValueError"
    except ValueError as e:
        assert "coefficients" in str(e)


# --- _relative_l1 helper ---

def test_relative_l1_zero_prev():
    result = _relative_l1(10.0, 0.0)
    assert result > 0


def test_relative_l1_identical():
    result = _relative_l1(5.0, 5.0)
    assert abs(result) < 1e-10


def test_relative_l1_different():
    result = _relative_l1(15.0, 10.0)
    assert abs(result - 0.5) < 1e-6, f"expected 0.5, got {result}"


class MeanItemNumber:
    def __init__(self, value):
        self.value = float(value)

    def __sub__(self, other):
        return MeanItemNumber(self.value - other.value)

    def abs(self):
        return MeanItemNumber(abs(self.value))

    def mean(self):
        return self

    def item(self):
        return self.value


def test_relative_l1_tensor_like_mean_item():
    result = _relative_l1(MeanItemNumber(15.0), MeanItemNumber(10.0))
    assert abs(result - 0.5) < 1e-6, f"expected 0.5, got {result}"


# --- _polynomial helper ---

def test_polynomial_zero_input():
    coeffs = (4.98651651e+02, -2.83781631e+02, 5.58554382e+01, -3.82021401e+00, 2.64230861e-01)
    result = _polynomial(coeffs, 0.0)
    assert abs(result - coeffs[-1]) < 1e-6, f"expected {coeffs[-1]}, got {result}"


def test_polynomial_constant():
    result = _polynomial((5.0,), 10.0)
    assert abs(result - 5.0) < 1e-6


def test_polynomial_linear():
    result = _polynomial((2.0, 3.0), 4.0)
    assert abs(result - 11.0) < 1e-6


# --- Policy decision logic ---

def test_first_step_always_computes():
    policy = TeaCacheResidualPolicy()
    decision = policy.should_compute("uncond", 0, 25, 5.0)
    assert decision.compute is True
    assert "first step" in decision.reason


def test_last_step_always_computes():
    policy = TeaCacheResidualPolicy()
    policy.record_compute("uncond", 0, 5.0, 10.0)
    decision = policy.should_compute("uncond", 24, 25, 5.0)
    assert decision.compute is True
    assert "last step" in decision.reason


def test_before_start_always_computes():
    policy = TeaCacheResidualPolicy(TeaCacheConfig(start_step=5))
    decision = policy.should_compute("uncond", 2, 25, 5.0)
    assert decision.compute is True
    assert "outside active window" in decision.reason


def test_after_end_always_computes():
    policy = TeaCacheResidualPolicy(TeaCacheConfig(end_step=10))
    decision = policy.should_compute("uncond", 12, 25, 5.0)
    assert decision.compute is True
    assert "outside active window" in decision.reason


def test_no_prev_signal_computes():
    """When prev_modulated is None (after first compute), should compute."""
    policy = TeaCacheResidualPolicy()
    policy.record_compute("uncond", 0, 5.0, 10.0)
    policy.reset()
    decision = policy.should_compute("uncond", 1, 25, 5.0)
    assert decision.compute is True


def test_zero_threshold_computes():
    policy = TeaCacheResidualPolicy(TeaCacheConfig(change_threshold=0.0))
    policy.record_compute("uncond", 0, 5.0, 10.0)
    decision = policy.should_compute("uncond", 1, 25, 5.0)
    assert decision.compute is True


def test_skip_when_accumulated_below_threshold():
    """With very high threshold, accumulated stays below -> skip."""
    policy = TeaCacheResidualPolicy(TeaCacheConfig(change_threshold=1000.0))
    policy.record_compute("uncond", 0, 5.0, 10.0)
    decision = policy.should_compute("uncond", 1, 25, 5.0)
    assert decision.compute is False
    assert "accumulated" in decision.reason


def test_skip_accumulates_distance_across_steps():
    """TeaCache accumulates distance across skipped steps before forcing compute."""
    policy = TeaCacheResidualPolicy(TeaCacheConfig(
        change_threshold=0.15,
        coefficients=(0.0, 0.0, 0.0, 1.0, 0.0),
    ))
    policy.record_compute("uncond", 0, 100.0, 10.0)

    decision = policy.should_compute("uncond", 1, 25, 110.0)
    assert decision.compute is False
    policy.record_skip("uncond", 1, 110.0)
    assert abs(policy._state["uncond"].accumulated - 0.1) < 1e-6

    decision = policy.should_compute("uncond", 2, 25, 121.0)
    assert decision.compute is True
    assert "accumulated" in decision.reason


def test_compute_when_accumulated_exceeds_threshold():
    """With very low threshold, accumulated exceeds -> compute."""
    policy = TeaCacheResidualPolicy(TeaCacheConfig(change_threshold=1.0))
    policy.record_compute("uncond", 0, 5.0, 10.0)
    decision = policy.should_compute("uncond", 1, 25, 100.0)
    assert decision.compute is True
    assert "accumulated" in decision.reason


def test_max_skip_steps_triggers_compute():
    policy = TeaCacheResidualPolicy(TeaCacheConfig(change_threshold=1000.0, max_skip_steps=2))
    policy.record_compute("uncond", 0, 5.0, 10.0)
    policy.record_skip("uncond", 1, 5.0)
    decision = policy.should_compute("uncond", 2, 25, 5.0)
    assert decision.compute is False, "skip 1, under limit"
    policy.record_skip("uncond", 2, 5.0)

    decision = policy.should_compute("uncond", 3, 25, 5.0)
    assert decision.compute is True, "skip 2, max_skip_steps triggers"
    assert "max_skip_steps" in decision.reason


def test_reset_clears_state():
    policy = TeaCacheResidualPolicy()
    policy.record_compute("uncond", 0, 5.0, 10.0)
    policy.record_skip("uncond", 1, 5.0)
    assert policy._state["uncond"].has_computed_in_window is True
    assert policy._state["uncond"].consecutive_skips == 1

    policy.reset()
    assert policy._state["uncond"].has_computed_in_window is False
    assert policy._state["uncond"].consecutive_skips == 0

    decision = policy.should_compute("uncond", 0, 25, 5.0)
    assert decision.compute is True


def test_per_stream_state_independent():
    policy = TeaCacheResidualPolicy()
    policy.record_compute("uncond", 0, 5.0, 10.0)
    policy.record_compute("cond", 0, 5.0, 10.0)

    policy.record_skip("uncond", 1, 5.0)
    assert policy._state["uncond"].consecutive_skips == 1
    assert policy._state["cond"].consecutive_skips == 0

    policy.record_skip("cond", 1, 5.0)
    assert policy._state["cond"].consecutive_skips == 1


def test_or_decision_logic():
    """OR logic: if any stream needs compute, both compute.
    This is enforced by the wrapper, not the policy. The policy
    per-stream decisions are independent.
    
    Use custom coefficients so polynomial(x) = x^4 provides
    clear separation: big delta -> huge value, small delta -> tiny value.
    """
    policy = TeaCacheResidualPolicy(TeaCacheConfig(
        change_threshold=50.0,
        coefficients=(1.0, 0.0, 0.0, 0.0, 0.0),
    ))
    policy.record_compute("uncond", 0, 5.0, 10.0)
    policy.record_compute("cond", 0, 5.0, 10.0)

    d_uncond = policy.should_compute("uncond", 1, 25, 100.0)
    d_cond = policy.should_compute("cond", 1, 25, 5.1)

    assert d_uncond.compute is True, "big signal change -> compute"
    assert d_cond.compute is False, "small signal change -> skip"


def test_config_property():
    policy = TeaCacheResidualPolicy(TeaCacheConfig(
        change_threshold=0.3, start_step=2, end_step=10, max_skip_steps=5,
    ))
    cfg = policy.config
    assert cfg["policy"] == "teacache-residual"
    assert cfg["change_threshold"] == 0.3
    assert cfg["start_step"] == 2
    assert cfg["end_step"] == 10
    assert cfg["max_skip_steps"] == 5
    assert len(cfg["coefficients"]) == 5


def test_default_config_property():
    policy = TeaCacheResidualPolicy()
    cfg = policy.config
    assert cfg["policy"] == "teacache-residual"
    assert cfg["change_threshold"] == 0.15
    assert cfg["start_step"] == 0
    assert cfg["end_step"] == -1
    assert cfg["max_skip_steps"] == 3


def test_experimental_flag():
    policy = TeaCacheResidualPolicy()
    assert policy.experimental is True
    assert "dit-transformer-blocks" in policy.required_capabilities
    assert "timestep-embedding" in policy.required_capabilities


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
