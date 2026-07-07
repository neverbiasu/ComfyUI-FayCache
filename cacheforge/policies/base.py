"""Cache policy protocols and MVP stub policies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CachePolicy(Protocol):
    name: str
    required_capabilities: set[str]
    experimental: bool


@dataclass(frozen=True)
class StubCachePolicy:
    name: str
    required_capabilities: set[str]
    experimental: bool = False

    @property
    def config(self) -> dict:
        return {}


# ── TeaCache real policy ──────────────────────────────────────────────

FLUX_COEFFICIENTS = (
    4.98651651e+02,
    -2.83781631e+02,
    5.58554382e+01,
    -3.82021401e+00,
    2.64230861e-01,
)


@dataclass(frozen=True)
class TeaCacheConfig:
    change_threshold: float = 0.15
    start_step: int = 0
    end_step: int = -1
    max_skip_steps: int = 3
    coefficients: tuple[float, ...] = FLUX_COEFFICIENTS

    def __post_init__(self) -> None:
        if self.max_skip_steps < 0:
            raise ValueError(
                f"max_skip_steps must be >= 0, got {self.max_skip_steps}"
            )
        if self.start_step < 0:
            raise ValueError(f"start_step must be >= 0, got {self.start_step}")
        if self.end_step < -1:
            raise ValueError(f"end_step must be >= -1, got {self.end_step}")
        if self.end_step != -1 and self.end_step < self.start_step:
            raise ValueError(
                f"end_step ({self.end_step}) must be >= start_step ({self.start_step}) when end_step != -1"
            )
        if len(self.coefficients) != 5:
            raise ValueError(
                f"coefficients must have 5 elements, got {len(self.coefficients)}"
            )


@dataclass(frozen=True)
class TeaCacheDecision:
    compute: bool
    reason: str


@dataclass
class TeaCacheStreamState:
    accumulated: float = 0.0
    prev_modulated: Any = None
    prev_residual: Any = None
    consecutive_skips: int = 0
    has_computed_in_window: bool = False


class TeaCacheResidualPolicy(StubCachePolicy):
    """Real TeaCache FLUX-family residual cache policy with accumulated-distance decision."""

    def __init__(self, config: TeaCacheConfig | None = None) -> None:
        super().__init__(
            name="teacache-residual",
            required_capabilities={"dit-transformer-blocks", "residual-stream", "timestep-embedding"},
            experimental=True,
        )
        object.__setattr__(self, "_config", config or TeaCacheConfig())
        object.__setattr__(self, "_state", {
            "uncond": TeaCacheStreamState(),
            "cond": TeaCacheStreamState(),
        })

    @property
    def config(self) -> dict:
        c = self._config
        return {
            "policy": self.name,
            "change_threshold": c.change_threshold,
            "coefficients": c.coefficients,
            "start_step": c.start_step,
            "end_step": c.end_step,
            "max_skip_steps": c.max_skip_steps,
        }

    def should_compute(
        self,
        stream_id: str,
        step_index: int,
        total_steps: int | None,
        modulated_signal: object,
    ) -> TeaCacheDecision:
        c = self._config
        state = self._state[stream_id]

        if not self._in_window(step_index):
            return TeaCacheDecision(compute=True, reason="outside active window")

        if step_index == 0:
            return TeaCacheDecision(compute=True, reason="first step always computes")

        if total_steps is not None and step_index >= total_steps - 1:
            return TeaCacheDecision(compute=True, reason="last step always computes")

        if state.consecutive_skips >= c.max_skip_steps:
            return TeaCacheDecision(
                compute=True,
                reason=f"max_skip_steps ({c.max_skip_steps}) reached",
            )

        if state.prev_modulated is None or c.change_threshold <= 0:
            return TeaCacheDecision(compute=True, reason="no prev signal or zero threshold")

        try:
            rel_l1 = _relative_l1(modulated_signal, state.prev_modulated)
            acc_delta = _polynomial(c.coefficients, rel_l1)
            new_accumulated = state.accumulated + acc_delta
        except Exception as e:
            return TeaCacheDecision(compute=True, reason=f"signal error: {e}")

        if new_accumulated >= c.change_threshold:
            return TeaCacheDecision(
                compute=True,
                reason=f"accumulated {new_accumulated:.6f} >= threshold {c.change_threshold}",
            )

        return TeaCacheDecision(
            compute=False,
            reason=f"accumulated {new_accumulated:.6f} < threshold {c.change_threshold}",
        )

    def record_compute(
        self, stream_id: str, step_index: int, modulated_signal: object, residual: Any
    ) -> None:
        if not self._in_window(step_index):
            return
        state = self._state[stream_id]
        state.accumulated = 0.0
        state.prev_modulated = modulated_signal
        state.prev_residual = residual
        state.consecutive_skips = 0
        state.has_computed_in_window = True

    def record_skip(
        self, stream_id: str, step_index: int, modulated_signal: object
    ) -> None:
        if not self._in_window(step_index):
            return
        state = self._state[stream_id]
        if state.prev_modulated is not None:
            try:
                rel_l1 = _relative_l1(modulated_signal, state.prev_modulated)
                state.accumulated += _polynomial(self._config.coefficients, rel_l1)
            except Exception:
                state.accumulated = 0.0
        state.prev_modulated = modulated_signal
        state.consecutive_skips += 1

    def reset(self) -> None:
        object.__setattr__(self, "_state", {
            "uncond": TeaCacheStreamState(),
            "cond": TeaCacheStreamState(),
        })

    def _in_window(self, step_index: int) -> bool:
        c = self._config
        if step_index < c.start_step:
            return False
        if c.end_step != -1 and step_index > c.end_step:
            return False
        return True


def _relative_l1(current: object, previous: object) -> float:
    diff = _abs_value(current - previous)
    norm = _abs_value(previous)
    return _to_float(diff) / (_to_float(norm) + 1e-8)


def _abs_value(value: object) -> object:
    if hasattr(value, "abs"):
        return value.abs()
    return abs(value)


def _to_float(value: object) -> float:
    if hasattr(value, "mean"):
        value = value.mean()
    if hasattr(value, "item"):
        value = value.item()
    return float(value)


def _polynomial(coeffs: tuple[float, ...], x: float) -> float:
    result = 0.0
    for i, c in enumerate(coeffs):
        result += c * (x ** (len(coeffs) - 1 - i))
    return result


# ── Unimplemented policy stubs (schema-only) ──────────────────────────


class FBCachePolicy(StubCachePolicy):
    """First-Block Cache — schema only. Runtime not yet implemented."""

    def __init__(self) -> None:
        super().__init__(
            name="fbcache",
            required_capabilities={"residual-stream", "first-block-residual"},
            experimental=True,
        )


class MagCachePolicy(StubCachePolicy):
    """MagCache — schema only. Runtime not yet implemented."""

    def __init__(self) -> None:
        super().__init__(
            name="magcache",
            required_capabilities={"residual-stream", "dit-transformer-blocks", "timestep-embedding", "magnitude-observation"},
            experimental=True,
        )


class EasyCachePolicy(StubCachePolicy):
    """EasyCache — schema only. Runtime not yet implemented."""

    def __init__(self) -> None:
        super().__init__(
            name="easycache",
            required_capabilities={"residual-stream", "dit-transformer-blocks", "timestep-embedding", "transformation-vector"},
            experimental=True,
        )


@dataclass(frozen=True)
class IntervalPolicyConfig:
    start_step: int = 0
    end_step: int = -1
    compute_interval: int = 3
    max_skip_steps: int = 3

    def __post_init__(self) -> None:
        if self.compute_interval < 1:
            raise ValueError(
                f"compute_interval must be >= 1, got {self.compute_interval}"
            )
        if self.max_skip_steps < 0:
            raise ValueError(
                f"max_skip_steps must be >= 0, got {self.max_skip_steps}"
            )
        if self.start_step < 0:
            raise ValueError(f"start_step must be >= 0, got {self.start_step}")
        if self.end_step < -1:
            raise ValueError(f"end_step must be >= -1, got {self.end_step}")
        if self.end_step != -1 and self.end_step < self.start_step:
            raise ValueError(
                f"end_step ({self.end_step}) must be >= start_step ({self.start_step}) when end_step != -1"
            )


@dataclass(frozen=True)
class IntervalDecision:
    compute: bool
    reason: str


@dataclass
class IntervalPolicyState:
    steps_since_compute: int = 0
    consecutive_skips: int = 0
    has_computed_in_window: bool = False


class GenericIntervalCachePolicy(StubCachePolicy):
    def __init__(self, config: IntervalPolicyConfig | None = None) -> None:
        super().__init__(
            name="generic-interval-cache",
            required_capabilities={"residual-stream"},
            experimental=False,
        )
        object.__setattr__(self, "_config", config or IntervalPolicyConfig())
        object.__setattr__(self, "_state", IntervalPolicyState())

    @property
    def config(self) -> dict:
        return {
            "policy": self.name,
            "start_step": self._config.start_step,
            "end_step": self._config.end_step,
            "compute_interval": self._config.compute_interval,
            "max_skip_steps": self._config.max_skip_steps,
        }

    def should_compute(
        self, step_index: int, total_steps: int | None = None
    ) -> IntervalDecision:
        if not self._in_window(step_index):
            return IntervalDecision(compute=True, reason="outside active window")
        if not self._state.has_computed_in_window:
            return IntervalDecision(
                compute=True, reason="first step in active window"
            )
        if self._state.steps_since_compute >= self._config.compute_interval - 1:
            return IntervalDecision(
                compute=True,
                reason=f"compute_interval ({self._config.compute_interval}) reached",
            )
        if self._state.consecutive_skips >= self._config.max_skip_steps:
            return IntervalDecision(
                compute=True,
                reason=f"max_skip_steps ({self._config.max_skip_steps}) reached",
            )
        return IntervalDecision(compute=False, reason="within skip budget")

    def record_compute(self, step_index: int) -> None:
        if not self._in_window(step_index):
            return
        self._state.steps_since_compute = 0
        self._state.consecutive_skips = 0
        self._state.has_computed_in_window = True

    def record_skip(self, step_index: int) -> None:
        if not self._in_window(step_index):
            return
        self._state.steps_since_compute += 1
        self._state.consecutive_skips += 1

    def reset(self) -> None:
        self._state = IntervalPolicyState()

    def _in_window(self, step_index: int) -> bool:
        if step_index < self._config.start_step:
            return False
        if self._config.end_step != -1 and step_index > self._config.end_step:
            return False
        return True
