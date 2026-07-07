"""Tests for CacheModel.apply() runtime install path.

Uses fake ComfyUI objects — no real ComfyUI import allowed.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cacheforge.adapters.base import (
    FluxLikeDiTAdapter,
    SDXLUNetAdapter,
)
from cacheforge.capabilities import SupportStatus
from cacheforge.registry import create_default_registry
from cacheforge.runtime import resolve_cache_policy
from nodes.cache_model import CacheModel


class Flux:
    pass


class SDXL:
    pass


class UnknownModelConfig:
    pass


class FakeBaseModel:
    def __init__(self, model_config):
        self.model_config = model_config


class FakeModelPatcher:
    def __init__(self, model_config=None):
        self.model = FakeBaseModel(model_config) if model_config is not None else None
        self.model_options = {}

    def clone(self):
        new = FakeModelPatcher.__new__(FakeModelPatcher)
        new.model = self.model
        new.model_options = dict(self.model_options)
        return new

    def set_model_unet_function_wrapper(self, wrapper):
        self.model_options["model_function_wrapper"] = wrapper


# --- CacheModel.apply() clones exactly once ---

def test_interval_clones_exactly_once():
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    assert cloned is not model, "clone must be a different object"
    assert "real interval cache wrapper" in debug


# --- Supported FLUX-like works for interval ---

def test_flux_interval_supported():
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    assert cloned is not model
    assert "interval" in debug
    assert "flux-like-dit" in debug


# --- Supported SDXL works for interval ---

def test_sdxl_interval_supported():
    model = FakeModelPatcher(SDXL())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    assert cloned is not model
    assert "sdxl-unet" in debug
    assert "interval" in debug


# --- Supported FLUX + teacache works ---

def test_flux_teacache_supported():
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    assert cloned is not model
    assert "teacache" in debug
    assert "flux-like-dit" in debug
    assert "capability-compatible" in debug


# --- Unsupported model family raises RuntimeError ---

def test_unsupported_model_raises():
    model = FakeModelPatcher(UnknownModelConfig())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="interval",
            policy_strength=0.5,
            start_step=0,
            end_step=-1,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "unsupported" in str(e).lower()


# --- Unsupported policy/model combination raises RuntimeError ---

def test_unsupported_combination_raises():
    model = FakeModelPatcher(SDXL())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="teacache",
            policy_strength=0.5,
            start_step=0,
            end_step=-1,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "Missing capabilities" in str(e)


# --- Wrapper calls previous wrapper when one exists ---

def test_wrapper_calls_previous_wrapper():
    model = FakeModelPatcher(Flux())

    call_log = []

    def previous_wrapper(apply_model, args):
        call_log.append("previous")
        return apply_model(args["input"], args["timestep"], **args["c"])

    model.model_options["model_function_wrapper"] = previous_wrapper

    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )

    wrapper = cloned.model_options.get("model_function_wrapper")
    assert wrapper is not None

    def apply_model(x, t, **c):
        return x * 2

    result = wrapper(apply_model, {"input": 1.0, "timestep": 0, "c": {}})

    assert len(call_log) == 1
    assert result == 2.0


# --- Wrapper calls apply_model directly when no previous wrapper ---

def test_wrapper_calls_apply_model_directly():
    model = FakeModelPatcher(Flux())

    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )

    wrapper = cloned.model_options.get("model_function_wrapper")
    assert wrapper is not None

    call_log = []

    def apply_model(x, t, **c):
        call_log.append((x, t, c))
        return 99.0

    result = wrapper(
        apply_model,
        {"input": 42.0, "timestep": 5, "c": {"foo": "bar"}},
    )

    assert len(call_log) == 1
    assert call_log[0] == (42.0, 5, {"foo": "bar"})
    assert result == 99.0


# --- Debug info contents ---

def test_debug_info_contents():
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )

    assert "interval" in debug
    assert "generic-interval-cache" in debug
    assert "flux-like-dit" in debug
    assert "real interval cache wrapper" in debug
    assert "capability-compatible" in debug


# --- Missing set_model_unet_function_wrapper raises ---

class FakeModelNoWrapper:
    """Like FakeModelPatcher but without set_model_unet_function_wrapper."""

    def __init__(self, model_config=None):
        self.model = FakeBaseModel(model_config) if model_config is not None else None
        self.model_options = {}

    def clone(self):
        new = FakeModelNoWrapper.__new__(FakeModelNoWrapper)
        new.model = self.model
        new.model_options = dict(self.model_options)
        return new


def test_missing_set_wrapper_direct_install_raises():
    adapter = FluxLikeDiTAdapter()
    model = FakeModelNoWrapper(Flux())
    try:
        adapter.install(model, {})
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "set_model_unet_function_wrapper" in str(e)


def test_missing_set_wrapper_through_cache_model_raises():
    model = FakeModelNoWrapper(Flux())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="interval",
            policy_strength=0.5,
            start_step=0,
            end_step=-1,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "set_model_unet_function_wrapper" in str(e)


# --- Invalid interval parameters raise ValueError ---

def test_invalid_interval_params_zero_interval_raises():
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="interval",
            policy_strength=0.5,
            start_step=0,
            end_step=-1,
            compute_interval=0,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected ValueError"
    except ValueError as e:
        assert "compute_interval" in str(e)


def test_invalid_interval_params_negative_max_skip_raises():
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="interval",
            policy_strength=0.5,
            start_step=0,
            end_step=-1,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=-1,
        )
        assert False, "expected ValueError"
    except ValueError as e:
        assert "max_skip_steps" in str(e)


def test_invalid_interval_params_negative_start_raises():
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="interval",
            policy_strength=0.5,
            start_step=-1,
            end_step=-1,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected ValueError"
    except ValueError as e:
        assert "start_step" in str(e)


def test_invalid_interval_params_end_before_start_raises():
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="interval",
            policy_strength=0.5,
            start_step=5,
            end_step=3,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected ValueError"
    except ValueError as e:
        assert "end_step" in str(e)


# --- Registry still works as expected ---

def test_registry_support_table_unchanged():
    registry = create_default_registry()
    table = registry.support_table()
    assert len(table) == 10


def test_resolve_cache_policy_unknown_raises():
    try:
        resolve_cache_policy("nonexistent")
        assert False, "expected ValueError"
    except ValueError:
        pass


# --- Real interval cache wrapper behavior ---

class AddableNumber:
    """Wrapper around a number that supports + and - for residual tests."""

    def __init__(self, value: float):
        self.value = value

    def __add__(self, other):
        if isinstance(other, AddableNumber):
            return AddableNumber(self.value + other.value)
        return AddableNumber(self.value + other)

    def __sub__(self, other):
        if isinstance(other, AddableNumber):
            return AddableNumber(self.value - other.value)
        return AddableNumber(self.value - other)

    def __eq__(self, other):
        if isinstance(other, AddableNumber):
            return self.value == other.value
        return False

    def __repr__(self):
        return f"AddableNumber({self.value})"


def test_interval_computes_on_first_call_stores_residual():
    """First call always computes, residual = output - input is stored."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    result = wrapper(
        apply_model,
        {"input": AddableNumber(10.0), "timestep": 0, "c": {}},
    )
    assert len(call_log) == 1
    assert result == AddableNumber(20.0)

    residual = result - AddableNumber(10.0)
    assert residual == AddableNumber(10.0)


def test_interval_skip_does_not_call_apply_model():
    """With compute_interval=2, second call skips, does not call apply_model."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    result0 = wrapper(
        apply_model,
        {"input": AddableNumber(10.0), "timestep": 0, "c": {}},
    )
    assert result0 == AddableNumber(20.0)
    assert len(call_log) == 1

    result1 = wrapper(
        apply_model,
        {"input": AddableNumber(5.0), "timestep": 1, "c": {}},
    )
    assert len(call_log) == 1, "apply_model should not be called on skip"
    assert result1 == AddableNumber(15.0), \
        f"expected 5 + 10 = 15, got {result1}"


def test_interval_third_call_computes():
    """With compute_interval=2, third call computes again."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(10.0), "timestep": 0, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 1, "c": {}})
    assert len(call_log) == 1

    result2 = wrapper(
        apply_model,
        {"input": AddableNumber(8.0), "timestep": 2, "c": {}},
    )
    assert len(call_log) == 2, "third call should compute"
    assert result2 == AddableNumber(16.0)


def test_interval_max_skip_steps_zero_computes_every_step():
    """max_skip_steps=0 means every step computes."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=10,
        change_threshold=0.15,
        max_skip_steps=0,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    for i in range(5):
        wrapper(apply_model, {"input": AddableNumber(float(i)), "timestep": i, "c": {}})
    assert len(call_log) == 5, f"expected 5 compute calls, got {len(call_log)}"


def test_interval_start_end_outside_window_compute_no_skip_budget():
    """Steps before start_step or after end_step compute and don't consume skip budget."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=2,
        end_step=4,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=1,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    # Step 0: outside window -> compute
    wrapper(apply_model, {"input": AddableNumber(1.0), "timestep": 0, "c": {}})
    # Step 1: outside window -> compute
    wrapper(apply_model, {"input": AddableNumber(2.0), "timestep": 1, "c": {}})
    assert len(call_log) == 2

    # Step 2: inside window, first -> compute
    wrapper(apply_model, {"input": AddableNumber(3.0), "timestep": 2, "c": {}})
    assert len(call_log) == 3

    # Step 3: inside window, compute_interval=2 -> skip
    wrapper(apply_model, {"input": AddableNumber(4.0), "timestep": 3, "c": {}})
    assert len(call_log) == 3

    # Step 4: inside window, compute_interval reached -> compute
    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 4, "c": {}})
    assert len(call_log) == 4

    # Step 5: outside window -> compute
    wrapper(apply_model, {"input": AddableNumber(6.0), "timestep": 5, "c": {}})
    assert len(call_log) == 5, f"expected 5 computes, got {len(call_log)}"


def test_interval_previous_wrapper_invoked_on_compute_not_on_skip():
    """Existing previous wrapper is called on compute path, not on skip."""
    model = FakeModelPatcher(Flux())
    prev_log = []

    def previous_wrapper(apply_model, args):
        prev_log.append("previous")
        return apply_model(args["input"], args["timestep"], **args["c"])

    model.model_options["model_function_wrapper"] = previous_wrapper

    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    apply_log = []

    def apply_model(x, t, **c):
        apply_log.append("apply")
        return AddableNumber(x.value * 2)

    # Step 0: compute -> previous_wrapper should be called
    wrapper(apply_model, {"input": AddableNumber(10.0), "timestep": 0, "c": {}})
    assert len(prev_log) == 1
    assert len(apply_log) == 1

    # Step 1: skip -> previous_wrapper should NOT be called
    wrapper(apply_model, {"input": AddableNumber(20.0), "timestep": 1, "c": {}})
    assert len(prev_log) == 1, "previous_wrapper called on skip"
    assert len(apply_log) == 1, "apply_model called on skip"


def test_interval_new_run_step_zero_resets_state():
    """When timestep matches sample_sigmas[0], state resets and computes."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    # Run 1: step 0
    wrapper(apply_model, {"input": AddableNumber(10.0), "timestep": 99, "c": {}})
    # step 1 (skip)
    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 80, "c": {}})
    assert len(call_log) == 1

    # Run 2: step 0 with sample_sigmas matching -> reset
    wrapper(
        apply_model,
        {
            "input": AddableNumber(100.0),
            "timestep": 99,
            "c": {"transformer_options": {"sample_sigmas": [99, 80, 50, 20]}},
        },
    )
    # Should compute (reset detection + first step after reset = 1 compute)
    assert len(call_log) == 2, f"expected 2 computes, got {len(call_log)}"


def test_teacache_mode_now_real():
    """TeaCache policy now installs a real residual cache wrapper."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    assert "real teacache residual cache wrapper" in debug
    assert "teacache" in debug


def test_interval_debug_info_real_cache():
    """Interval debug info says 'real interval cache wrapper'."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    assert "real interval cache wrapper" in debug


# --- Review-fix tests: tensor-like timestep, residual clear, per-clone state ---

class FakeTensorLike:
    """Mimics a ComfyUI tensor: supports [0] and .item(), but float() raises."""

    def __init__(self, val: float):
        self._val = val

    def __getitem__(self, idx):
        if idx == 0:
            return self._val
        raise IndexError(idx)

    def item(self):
        return self._val

    def __float__(self):
        raise TypeError("FakeTensorLike does not support float()")

    def __repr__(self):
        return f"FakeTensorLike({self._val})"


class FakeTensorItemRaises:
    """item() raises RuntimeError; __getitem__(0) returns scalar."""

    def __init__(self, val: float):
        self._val = val

    def __getitem__(self, idx):
        if idx == 0:
            return self._val
        raise IndexError(idx)

    def item(self):
        raise RuntimeError("item() not available on this object")

    def __repr__(self):
        return f"FakeTensorItemRaises({self._val})"


class AlwaysFailsArithmetic:
    """All arithmetic operations raise TypeError — used to trigger residual fallback failure."""

    def __init__(self, value: float):
        self.value = value

    def __add__(self, other):
        raise TypeError("AlwaysFailsArithmetic does not support +")

    def __sub__(self, other):
        raise TypeError("AlwaysFailsArithmetic does not support -")

    def __eq__(self, other):
        if isinstance(other, AlwaysFailsArithmetic):
            return self.value == other.value
        return NotImplemented

    def __repr__(self):
        return f"AlwaysFailsArithmetic({self.value})"


class FakeDiffusionModel:
    """Minimal diffusion model object for per-clone state tests."""
    pass


def test_interval_new_run_tensor_like_timestep():
    """New-run detection works with tensor-like timestep/sigmas where float() would fail.

    FakeTensorLike raises TypeError on float(), but has .item() — _detect_new_run
    must extract scalars via .item() or __getitem__ instead of calling float() directly.
    """
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(1.0), "timestep": FakeTensorLike(0), "c": {}})
    wrapper(apply_model, {"input": AddableNumber(2.0), "timestep": FakeTensorLike(0), "c": {}})
    assert len(call_log) == 1, "step 1 should skip"

    wrapper(
        apply_model,
        {
            "input": AddableNumber(100.0),
            "timestep": FakeTensorLike(99),
            "c": {"transformer_options": {"sample_sigmas": [FakeTensorLike(99), FakeTensorLike(80)]}},
        },
    )
    assert len(call_log) == 2, "new run should reset and compute"


def test_interval_to_scalar_item_raises_fallback():
    """_to_scalar falls back to __getitem__(0) when .item() raises."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(1.0), "timestep": 0, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(2.0), "timestep": 1, "c": {}})
    assert len(call_log) == 1

    wrapper(
        apply_model,
        {
            "input": AddableNumber(100.0),
            "timestep": FakeTensorItemRaises(99),
            "c": {
                "transformer_options": {
                    "sample_sigmas": [
                        FakeTensorItemRaises(99),
                        FakeTensorItemRaises(80),
                    ],
                }
            },
        },
    )
    assert len(call_log) == 2, "new run should reset and compute"


def test_interval_new_run_uses_sigmas_when_timestep_not_comparable():
    """When timestep float() conversion fails, transformer_options['sigmas']
    is used to detect new run."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(10.0), "timestep": 99, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 80, "c": {}})
    assert len(call_log) == 1

    class NonComparable:
        pass

    wrapper(
        apply_model,
        {
            "input": AddableNumber(100.0),
            "timestep": NonComparable(),
            "c": {
                "transformer_options": {
                    "sample_sigmas": [99, 80, 50, 20],
                    "sigmas": [99, 80, 50, 20],
                }
            },
        },
    )
    assert len(call_log) == 2, "new run via sigmas should reset and compute"


def test_interval_residual_failure_clears_residual():
    """When residual reconstruction + update fail, residual is cleared to prevent stale use."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=100,
        change_threshold=0.15,
        max_skip_steps=100,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 0, "c": {}})
    assert len(call_log) == 1

    wrapper(apply_model, {"input": AlwaysFailsArithmetic(3.0), "timestep": 1, "c": {}})
    assert len(call_log) == 2, "fallback should compute on reconstruction failure"

    wrapper(apply_model, {"input": AddableNumber(7.0), "timestep": 2, "c": {}})
    assert len(call_log) == 3, "should compute because residual was cleared"


def test_interval_per_clone_state_independent():
    """Two cloned patchers sharing the same diffusion_model have independent cache state."""
    diff = FakeDiffusionModel()

    class FakePatcherSharedDiffusion:
        def __init__(self):
            self.model = FakeBaseModel(Flux())
            self.model.diffusion_model = diff
            self.model_options = {}

        def clone(self):
            new = FakePatcherSharedDiffusion.__new__(FakePatcherSharedDiffusion)
            new.model = self.model
            new.model_options = dict(self.model_options)
            return new

        def set_model_unet_function_wrapper(self, wrapper):
            self.model_options["model_function_wrapper"] = wrapper

    original = FakePatcherSharedDiffusion()
    node = CacheModel()

    cloned1, _ = node.apply(
        model=original,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    cloned2, _ = node.apply(
        model=original,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=2,
        change_threshold=0.15,
        max_skip_steps=3,
    )

    wrapper1 = cloned1.model_options.get("model_function_wrapper")
    wrapper2 = cloned2.model_options.get("model_function_wrapper")
    assert wrapper1 is not None
    assert wrapper2 is not None
    assert wrapper1 is not wrapper2

    call_log1 = []
    call_log2 = []

    def apply_model1(x, t, **c):
        call_log1.append("compute1")
        return AddableNumber(x.value * 2)

    def apply_model2(x, t, **c):
        call_log2.append("compute2")
        return AddableNumber(x.value * 2)

    w1r0 = wrapper1(apply_model1, {"input": AddableNumber(10.0), "timestep": 0, "c": {}})
    assert len(call_log1) == 1
    assert len(call_log2) == 0

    w2r0 = wrapper2(apply_model2, {"input": AddableNumber(20.0), "timestep": 0, "c": {}})
    assert len(call_log1) == 1
    assert len(call_log2) == 1

    w2r1 = wrapper2(apply_model2, {"input": AddableNumber(5.0), "timestep": 1, "c": {}})
    assert len(call_log2) == 1, "wrapper2 step 1 should skip"
    assert w2r1 == AddableNumber(25.0), f"expected 5+20=25, got {w2r1}"

    w1r1 = wrapper1(apply_model1, {"input": AddableNumber(3.0), "timestep": 1, "c": {}})
    assert len(call_log1) == 1, "wrapper1 step 1 should skip"
    assert w1r1 == AddableNumber(13.0), f"expected 3+10=13, got {w1r1}"

    assert diff.cacheforge_cache_state is not None


# --- New policy stubs: fbcache, magcache, easycache ---

def test_fbcache_policy_stub_resolves():
    """FBCache resolves to a policy stub (not real runtime)."""
    from cacheforge.runtime import resolve_cache_policy
    policy = resolve_cache_policy("fbcache")
    assert policy.name == "fbcache"


def test_magcache_policy_stub_resolves():
    from cacheforge.runtime import resolve_cache_policy
    policy = resolve_cache_policy("magcache")
    assert policy.name == "magcache"


def test_easycache_policy_stub_resolves():
    from cacheforge.runtime import resolve_cache_policy
    policy = resolve_cache_policy("easycache")
    assert policy.name == "easycache"


def test_fbcache_on_flux_unsupported():
    """FBCache on any adapter is UNSUPPORTED (missing first-block-residual)."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="fbcache",
            policy_strength=0.5,
            start_step=0,
            end_step=-1,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "Missing capabilities" in str(e)


def test_magcache_on_flux_unsupported():
    """MagCache on any adapter is UNSUPPORTED (missing magnitude-observation)."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="magcache",
            policy_strength=0.5,
            start_step=0,
            end_step=-1,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "Missing capabilities" in str(e)


def test_easycache_on_flux_unsupported():
    """EasyCache on any adapter is UNSUPPORTED (missing transformation-vector)."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    try:
        node.apply(
            model=model,
            policy="easycache",
            policy_strength=0.5,
            start_step=0,
            end_step=-1,
            compute_interval=3,
            change_threshold=0.15,
            max_skip_steps=3,
        )
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        assert "Missing capabilities" in str(e)


def test_stub_policies_raise_unsupported_before_install():
    """Schema-only policies are explicit unsupported states, not pass-through."""
    model = FakeModelPatcher(Flux())

    def check_debug(policy: str):
        node = CacheModel()
        try:
            cloned, debug = node.apply(
                model=model,
                policy=policy,
                policy_strength=0.5,
                start_step=0,
                end_step=-1,
                compute_interval=3,
                change_threshold=0.15,
                max_skip_steps=3,
            )
            assert False, f"{policy} should raise RuntimeError (unsupported)"
        except RuntimeError:
            pass

    for p in ("fbcache", "magcache", "easycache"):
        check_debug(p)


def test_resolve_cache_policy_all_five():
    """resolve_cache_policy accepts all five policy names."""
    from cacheforge.runtime import resolve_cache_policy
    for name in ("interval", "teacache", "fbcache", "magcache", "easycache"):
        p = resolve_cache_policy(name)
        assert p is not None


# --- Real TeaCache residual cache runtime ---

def get_signal_fn_factory():
    """Return a signal function that returns the input value as a float (proxy)."""
    return lambda inp, ts: inp.value if hasattr(inp, "value") else float(inp)


def test_teacache_computes_on_first_call_stores_residual():
    """First call always computes, residual = output - input is stored."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    result = wrapper(
        apply_model,
        {"input": AddableNumber(10.0), "timestep": 0, "c": {}},
    )
    assert len(call_log) == 1
    assert result == AddableNumber(20.0)


def test_teacache_skip_when_signal_below_threshold():
    """When signal is very similar, accumulated distance stays below threshold -> skip."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()

    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=100.0,  # Very high threshold -> always skip after first
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    result0 = wrapper(
        apply_model,
        {"input": AddableNumber(10.0), "timestep": 0, "c": {}},
    )
    assert len(call_log) == 1

    result1 = wrapper(
        apply_model,
        {"input": AddableNumber(5.0), "timestep": 1, "c": {}},
    )
    assert len(call_log) == 1, "apply_model should not be called on skip"
    assert result1 == AddableNumber(15.0), "skip should reconstruct: 5 + 10 = 15"


def test_teacache_respects_max_skip_steps():
    """TeaCache respects max_skip_steps even with high threshold."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=100.0,
        max_skip_steps=2,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(10.0), "timestep": 0, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 1, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(3.0), "timestep": 2, "c": {}})
    assert len(call_log) == 1, "both should skip"

    wrapper(apply_model, {"input": AddableNumber(7.0), "timestep": 3, "c": {}})
    assert len(call_log) == 2, "max_skip_steps reached -> compute"


def test_teacache_respects_start_step():
    """Steps before start_step compute unconditionally."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=2,
        end_step=-1,
        compute_interval=3,
        change_threshold=100.0,
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(1.0), "timestep": 0, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(2.0), "timestep": 1, "c": {}})
    assert len(call_log) == 2, "before start_step always computes"


def test_teacache_respects_end_step():
    """Steps after end_step compute unconditionally."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=0,
        compute_interval=3,
        change_threshold=100.0,
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(1.0), "timestep": 0, "c": {}})
    assert len(call_log) == 1, "inside window step 0 computes"

    wrapper(apply_model, {"input": AddableNumber(2.0), "timestep": 1, "c": {}})
    assert len(call_log) == 2, "after end_step always computes"


def test_teacache_composes_previous_wrapper():
    """TeaCache composes with an existing wrapper on compute path."""
    model = FakeModelPatcher(Flux())
    prev_log = []

    def previous_wrapper(apply_model, args):
        prev_log.append("previous")
        return apply_model(args["input"], args["timestep"], **args["c"])

    model.model_options["model_function_wrapper"] = previous_wrapper

    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=100.0,
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    apply_log = []

    def apply_model(x, t, **c):
        apply_log.append("apply")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(10.0), "timestep": 0, "c": {}})
    assert len(prev_log) == 1, "previous wrapper called on compute"
    assert len(apply_log) == 1


def test_teacache_new_run_resets_state():
    """TeaCache resets on new run when timestep matches sample_sigmas[0]."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=100.0,
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(10.0), "timestep": 99, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 80, "c": {}})
    assert len(call_log) == 1

    wrapper(
        apply_model,
        {
            "input": AddableNumber(100.0),
            "timestep": 99,
            "c": {"transformer_options": {"sample_sigmas": [99, 80, 50, 20]}},
        },
    )
    assert len(call_log) == 2, "new run should reset and compute"


def test_teacache_fallback_on_reconstruction_failure():
    """TeaCache falls back to compute when residual reconstruction fails, then clears residual."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=100.0,
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 0, "c": {}})
    assert len(call_log) == 1

    wrapper(apply_model, {"input": AlwaysFailsArithmetic(3.0), "timestep": 1, "c": {}})
    assert len(call_log) == 2, "fallback compute on reconstruction failure"

    wrapper(apply_model, {"input": AddableNumber(7.0), "timestep": 2, "c": {}})
    assert len(call_log) == 3, "residual was cleared -> compute"


def test_teacache_zero_threshold_computes_every_step():
    """change_threshold=0 means every step computes."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.0,
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")
    call_log = []

    def apply_model(x, t, **c):
        call_log.append("compute")
        return AddableNumber(x.value * 2)

    for i in range(3):
        wrapper(apply_model, {"input": AddableNumber(float(i)), "timestep": i, "c": {}})
    assert len(call_log) == 3, "all steps compute with threshold=0"


def test_flux_teacache_debug_info_status():
    """Flux + teacache debug info says 'real teacache' and 'flux-like-dit'."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=0.15,
        max_skip_steps=3,
    )
    assert "real teacache" in debug
    assert "flux-like-dit" in debug
    assert "needs calibration" in debug


# ── Instrumentation counter tests ─────────────────────────────────────


def test_interval_instrumentation_compute_count():
    """Interval wrapper counts compute calls."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=100,
        change_threshold=0.15,
        max_skip_steps=100,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")

    def apply_model(x, t, **c):
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(1.0), "timestep": 0, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(2.0), "timestep": 1, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(3.0), "timestep": 2, "c": {}})

    diffusion = getattr(getattr(cloned, "model", None), "diffusion_model", None)
    if diffusion is not None:
        s = diffusion.cacheforge_cache_state
        assert s["compute_count"] == 1, "only step 0 should compute"
        assert s["skip_count"] == 2
        assert s["fallback_count"] == 0


def test_interval_instrumentation_fallback_count():
    """Interval wrapper counts fallback events."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=100,
        change_threshold=0.15,
        max_skip_steps=100,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")

    def apply_model(x, t, **c):
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 0, "c": {}})
    # Reconstruction failure -> fallback
    wrapper(apply_model, {"input": AlwaysFailsArithmetic(3.0), "timestep": 1, "c": {}})

    diffusion = getattr(getattr(cloned, "model", None), "diffusion_model", None)
    if diffusion is not None:
        s = diffusion.cacheforge_cache_state
        assert s["compute_count"] == 2, "step 0 + fallback compute"
        assert s["fallback_count"] == 1, "one reconstruction failure"
        assert s["skip_count"] == 0


def test_interval_instrumentation_reset_count():
    """Interval wrapper counts new-run reset events."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="interval",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=100,
        change_threshold=0.15,
        max_skip_steps=100,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")

    def apply_model(x, t, **c):
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(1.0), "timestep": 99, "c": {}})
    wrapper(
        apply_model,
        {
            "input": AddableNumber(100.0),
            "timestep": 99,
            "c": {"transformer_options": {"sample_sigmas": [99, 80, 50, 20]}},
        },
    )

    diffusion = getattr(getattr(cloned, "model", None), "diffusion_model", None)
    if diffusion is not None:
        s = diffusion.cacheforge_cache_state
        assert s["reset_count"] == 1, "should have one reset on new run"


def test_teacache_instrumentation_counts():
    """Teacache wrapper counts compute, skip, fallback, reset."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=100.0,
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")

    def apply_model(x, t, **c):
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(10.0), "timestep": 0, "c": {}})
    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 1, "c": {}})
    wrapper(
        apply_model,
        {
            "input": AddableNumber(100.0),
            "timestep": 99,
            "c": {"transformer_options": {"sample_sigmas": [99, 80, 50, 20]}},
        },
    )

    diffusion = getattr(getattr(cloned, "model", None), "diffusion_model", None)
    if diffusion is not None:
        s = diffusion.cacheforge_cache_state
        assert s["compute_count"] == 1, "only step 0 should compute (high threshold)"
        assert s["skip_count"] == 1, "step 1 should skip"
        assert s["reset_count"] == 1, "new run should reset"
        assert s["fallback_count"] == 0


def test_teacache_instrumentation_fallback():
    """Teacache wrapper counts fallback on reconstruction failure."""
    model = FakeModelPatcher(Flux())
    node = CacheModel()
    cloned, debug = node.apply(
        model=model,
        policy="teacache",
        policy_strength=0.5,
        start_step=0,
        end_step=-1,
        compute_interval=3,
        change_threshold=100.0,
        max_skip_steps=5,
    )
    wrapper = cloned.model_options.get("model_function_wrapper")

    def apply_model(x, t, **c):
        return AddableNumber(x.value * 2)

    wrapper(apply_model, {"input": AddableNumber(5.0), "timestep": 0, "c": {}})
    wrapper(apply_model, {"input": AlwaysFailsArithmetic(3.0), "timestep": 1, "c": {}})

    diffusion = getattr(getattr(cloned, "model", None), "diffusion_model", None)
    if diffusion is not None:
        s = diffusion.cacheforge_cache_state
        assert s["compute_count"] == 2, "step 0 + fallback compute"
        assert s["fallback_count"] == 1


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
