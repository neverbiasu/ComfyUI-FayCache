"""Model adapter protocols and source-grounded compatibility helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from cacheforge.policies.base import GenericIntervalCachePolicy, TeaCacheResidualPolicy

_CONFIG_CLASS_MAP: dict[str, str] = {
    "Flux": "flux-like-dit",
    "HunyuanVideo": "flux-like-dit",
    "WAN21_T2V": "flux-like-dit",
    "SDXL": "sdxl-unet",
    "SDXLRefiner": "sdxl-unet",
}


def resolve_family_from_model_config(model_config: object) -> str | None:
    """Map a ComfyUI model_config class name to a CacheForge model family.

    Returns None when model_config is None or its class is unrecognized.
    """
    if model_config is None:
        return None
    name = getattr(type(model_config), "__name__", None)
    if name is None:
        return None
    return _CONFIG_CLASS_MAP.get(name)


def get_model_config(model: object) -> object | None:
    """Extract model_config from a ComfyUI ModelPatcher.

    Path: ModelPatcher.model.model_config
    """
    base_model = getattr(model, "model", None)
    if base_model is None:
        return None
    return getattr(base_model, "model_config", None)


@runtime_checkable
class ComfyModelAdapter(Protocol):
    """Thin compatibility layer for a ComfyUI MODEL / ModelPatcher."""

    model_family: str
    capabilities: set[str]

    def supports(self, model: object) -> bool:
        """Return whether this adapter can handle a concrete ComfyUI model."""

    def install(self, model: object, config: dict) -> None:
        """Install a cache pass-through wrapper on the cloned model."""


ModelAdapter = ComfyModelAdapter


def _install_teacache_wrapper(
    model: object,
    set_wrapper: object,
    previous_wrapper: object | None,
    policy_instance: TeaCacheResidualPolicy,
    config: dict,
) -> None:
    """Install a real TeaCache FLUX-family residual cache wrapper.
    
    Uses an injected signal function (config['_modulated_signal_fn']) when available,
    or falls back to the input itself as a proxy signal. The signal drives the
    accumulated-distance decision; the residual operates on model input/output.
    """
    _state: dict = {
        "residual": None,
        "step_counter": 0,
        "error": None,
        "compute_count": 0,
        "skip_count": 0,
        "fallback_count": 0,
        "reset_count": 0,
    }

    diffusion = getattr(getattr(model, "model", None), "diffusion_model", None)
    if diffusion is not None:
        diffusion.cacheforge_cache_state = _state

    _modulated_signal_fn = config.get("_modulated_signal_fn")

    def _get_modulated_signal(inp: object, timestep: object) -> object:
        if _modulated_signal_fn is not None:
            return _modulated_signal_fn(inp, timestep)
        if diffusion is not None:
            fn = getattr(diffusion, "cacheforge_modulated_signal", None)
            if fn is not None:
                return fn(inp, timestep)
        if hasattr(inp, "value"):
            return inp.value
        if hasattr(inp, "item"):
            try:
                return inp.item()
            except Exception:
                pass
        return inp

    def _to_scalar(x):
        if hasattr(x, "item"):
            try:
                return x.item()
            except Exception:
                pass
        if hasattr(x, "__getitem__"):
            try:
                return x[0]
            except Exception:
                pass
        return x

    def _detect_new_run(sample_sigmas, timestep, sigmas, step_counter):
        if sample_sigmas is None or step_counter == 0:
            return False
        if hasattr(sample_sigmas, "__getitem__"):
            try:
                if len(sample_sigmas) == 0:
                    return False
            except Exception:
                pass
            first_sigma_scalar = _to_scalar(sample_sigmas[0])
            ts_scalar = _to_scalar(timestep)
            try:
                if abs(float(ts_scalar) - float(first_sigma_scalar)) < 1e-6:
                    return True
            except (TypeError, ValueError):
                pass
            if sigmas is not None and hasattr(sigmas, "__getitem__"):
                try:
                    if len(sigmas) == 0:
                        return False
                except Exception:
                    pass
                sig0 = _to_scalar(sigmas[0])
                try:
                    if abs(float(sig0) - float(first_sigma_scalar)) < 1e-6:
                        return True
                except Exception:
                    pass
        return False

    def _compute_output(apply_model, args):
        if previous_wrapper is not None:
            return previous_wrapper(apply_model, args)
        return apply_model(
            args["input"], args["timestep"], **args.get("c", {})
        )

    total_steps: int | None = None

    def unet_wrapper(apply_model, args):
        nonlocal total_steps
        step_idx = _state["step_counter"]

        transformer_options = args.get("c", {}).get("transformer_options", {})
        sample_sigmas = transformer_options.get("sample_sigmas")
        sigmas = transformer_options.get("sigmas")

        if total_steps is None and sample_sigmas is not None:
            try:
                total_steps = max(len(sample_sigmas) - 1, 0)
            except Exception:
                pass

        if _detect_new_run(sample_sigmas, args["timestep"], sigmas, step_idx):
            policy_instance.reset()
            _state["residual"] = None
            _state["step_counter"] = 0
            _state["error"] = None
            _state["reset_count"] += 1
            step_idx = 0
            if sample_sigmas is not None:
                try:
                    total_steps = max(len(sample_sigmas) - 1, 0)
                except Exception:
                    pass

        inp = args["input"]
        signal = _get_modulated_signal(inp, args["timestep"])

        decision = policy_instance.should_compute("uncond", step_idx, total_steps, signal)

        if decision.compute or _state["residual"] is None:
            _state["compute_count"] += 1
            output = _compute_output(apply_model, args)
            try:
                residual = output - inp
                _state["residual"] = residual
                _state["error"] = None
            except Exception as e:
                _state["residual"] = None
                _state["error"] = f"residual_compute_failed: {e}"
            policy_instance.record_compute("uncond", step_idx, signal, _state.get("residual"))
            _state["step_counter"] += 1
            return output

        try:
            output = inp + _state["residual"]
            _state["error"] = None
            _state["skip_count"] += 1
            policy_instance.record_skip("uncond", step_idx, signal)
            _state["step_counter"] += 1
            return output
        except Exception as e:
            _state["error"] = f"residual_reconstruction_failed: {e}"
            _state["fallback_count"] += 1
            output = _compute_output(apply_model, args)
            try:
                _state["residual"] = output - inp
            except Exception:
                _state["residual"] = None
            policy_instance.record_compute("uncond", step_idx, signal, _state.get("residual"))
            _state["step_counter"] += 1
            return output

    set_wrapper(unet_wrapper)


@dataclass(frozen=True)
class StubModelAdapter:
    model_family: str
    capabilities: set[str]

    def supports(self, model: object) -> bool:
        return False

    def install(self, model: object, config: dict) -> None:
        set_wrapper = getattr(model, "set_model_unet_function_wrapper", None)
        if set_wrapper is None:
            raise RuntimeError(
                f"CacheForge: {type(model).__name__} does not implement "
                "set_model_unet_function_wrapper — cannot install cache wrapper"
            )

        previous_wrapper = getattr(model, "model_options", {}).get(
            "model_function_wrapper"
        )

        policy_name = config.get("policy", "")

        # Teacache real residual cache
        if policy_name == "teacache-residual":
            policy_instance = config.get("_policy_instance")
            if not isinstance(policy_instance, TeaCacheResidualPolicy):
                raise RuntimeError(
                    "CacheForge: teacache-residual requires a "
                    "TeaCacheResidualPolicy instance in config['_policy_instance']"
                )
            _install_teacache_wrapper(model, set_wrapper, previous_wrapper, policy_instance, config)
            return

        # Pass-through for schema-only / unimplemented policies
        if policy_name != "generic-interval-cache":
            def _passthrough_wrapper(apply_model, args):
                if previous_wrapper is not None:
                    return previous_wrapper(apply_model, args)
                return apply_model(args["input"], args["timestep"], **args.get("c", {}))
            set_wrapper(_passthrough_wrapper)
            return

        policy_instance = config.get("_policy_instance")
        if not isinstance(policy_instance, GenericIntervalCachePolicy):
            raise RuntimeError(
                "CacheForge: generic-interval-cache requires a "
                "GenericIntervalCachePolicy instance in config['_policy_instance']"
            )

        _state = {
            "residual": None,
            "step_counter": 0,
            "error": None,
            "compute_count": 0,
            "skip_count": 0,
            "fallback_count": 0,
            "reset_count": 0,
        }

        diffusion = getattr(getattr(model, "model", None), "diffusion_model", None)
        if diffusion is not None:
            diffusion.cacheforge_cache_state = _state

        def get_state():
            return _state

        def _to_scalar(x):
            if hasattr(x, "item"):
                try:
                    return x.item()
                except Exception:
                    pass
            if hasattr(x, "__getitem__"):
                try:
                    return x[0]
                except Exception:
                    pass
            return x

        def _detect_new_run(sample_sigmas, timestep, sigmas, step_counter):
            if sample_sigmas is None or step_counter == 0:
                return False
            if hasattr(sample_sigmas, "__getitem__"):
                try:
                    if len(sample_sigmas) == 0:
                        return False
                except Exception:
                    pass
                first_sigma_scalar = _to_scalar(sample_sigmas[0])
                ts_scalar = _to_scalar(timestep)
                try:
                    if abs(float(ts_scalar) - float(first_sigma_scalar)) < 1e-6:
                        return True
                except (TypeError, ValueError):
                    pass
                if sigmas is not None and hasattr(sigmas, "__getitem__"):
                    try:
                        if len(sigmas) == 0:
                            return False
                    except Exception:
                        pass
                    sig0 = _to_scalar(sigmas[0])
                    try:
                        if abs(float(sig0) - float(first_sigma_scalar)) < 1e-6:
                            return True
                    except Exception:
                        pass
            return False

        def _compute_output(apply_model, args):
            if previous_wrapper is not None:
                return previous_wrapper(apply_model, args)
            return apply_model(
                args["input"], args["timestep"], **args.get("c", {})
            )

        def unet_wrapper(apply_model, args):
            state = get_state()
            step_idx = state["step_counter"]

            transformer_options = args.get("c", {}).get("transformer_options", {})
            sample_sigmas = transformer_options.get("sample_sigmas")

            if _detect_new_run(sample_sigmas, args["timestep"], transformer_options.get("sigmas"), step_idx):
                policy_instance.reset()
                state["residual"] = None
                state["step_counter"] = 0
                state["error"] = None
                state["reset_count"] += 1
                step_idx = 0

            inp = args["input"]

            if state["residual"] is None:
                state["compute_count"] += 1
                output = _compute_output(apply_model, args)
                try:
                    state["residual"] = output - inp
                    state["error"] = None
                except Exception as e:
                    state["error"] = f"residual_compute_failed: {e}"
                policy_instance.record_compute(step_idx)
                state["step_counter"] += 1
                return output

            decision = policy_instance.should_compute(step_idx)

            if decision.compute:
                state["compute_count"] += 1
                output = _compute_output(apply_model, args)
                try:
                    state["residual"] = output - inp
                    state["error"] = None
                except Exception as e:
                    state["residual"] = None
                    state["error"] = f"residual_compute_failed: {e}"
                policy_instance.record_compute(step_idx)
                state["step_counter"] += 1
                return output

            try:
                output = inp + state["residual"]
                state["error"] = None
                state["skip_count"] += 1
                policy_instance.record_skip(step_idx)
                state["step_counter"] += 1
                return output
            except Exception as e:
                state["error"] = f"residual_reconstruction_failed: {e}"
                state["fallback_count"] += 1
                output = _compute_output(apply_model, args)
                try:
                    state["residual"] = output - inp
                except Exception:
                    state["residual"] = None
                policy_instance.record_compute(step_idx)
                state["step_counter"] += 1
                return output

        set_wrapper(unet_wrapper)


class FluxLikeDiTAdapter(StubModelAdapter):
    def __init__(self) -> None:
        super().__init__(
            model_family="flux-like-dit",
            capabilities={"dit-transformer-blocks", "residual-stream", "timestep-embedding"},
        )

    def supports(self, model: object) -> bool:
        config = get_model_config(model)
        return resolve_family_from_model_config(config) == "flux-like-dit"


class SDXLUNetAdapter(StubModelAdapter):
    def __init__(self) -> None:
        super().__init__(
            model_family="sdxl-unet",
            capabilities={"unet-blocks", "residual-stream"},
        )

    def supports(self, model: object) -> bool:
        config = get_model_config(model)
        return resolve_family_from_model_config(config) == "sdxl-unet"
