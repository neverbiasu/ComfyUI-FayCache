"""CacheModel node — apply a cache policy to a diffusion model."""

from __future__ import annotations

from cacheforge.capabilities import SupportStatus
from cacheforge.registry import create_default_registry
from cacheforge.runtime import resolve_cache_policy


class CacheModel:
    RETURN_TYPES = ("MODEL", "STRING")
    RETURN_NAMES = ("MODEL", "debug_info")
    FUNCTION = "apply"
    CATEGORY = "CacheForge/"
    DESCRIPTION = "Apply a cache policy to a diffusion model."
    SEARCH_ALIASES = ["cache", "skip", "reuse", "teacache", "interval"]

    @classmethod
    def INPUT_TYPES(s) -> dict:
        return {
            "required": {
                "model": ("MODEL",),
                "policy": (["interval", "teacache", "fbcache", "magcache", "easycache"],),
                "policy_strength": (
                    "FLOAT",
                    {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01},
                ),
                "start_step": ("INT", {"default": 0, "min": 0, "step": 1}),
                "end_step": ("INT", {"default": -1, "min": -1, "step": 1}),
                "compute_interval": ("INT", {"default": 3, "min": 1, "step": 1}),
                "change_threshold": (
                    "FLOAT",
                    {"default": 0.15, "min": 0.0, "max": 1.0, "step": 0.01},
                ),
                "max_skip_steps": ("INT", {"default": 3, "min": 1, "step": 1}),
            }
        }

    def apply(
        self,
        model: object,
        policy: str,
        policy_strength: float,
        start_step: int,
        end_step: int,
        compute_interval: int,
        change_threshold: float,
        max_skip_steps: int,
    ) -> tuple[object, str]:
        cloned = model.clone()

        registry = create_default_registry()
        adapter = registry.resolve_adapter(cloned)
        if adapter is None:
            raise RuntimeError("CacheForge: unsupported model type")

        cache_policy = resolve_cache_policy(
            policy,
            start_step=start_step,
            end_step=end_step,
            compute_interval=compute_interval,
            max_skip_steps=max_skip_steps,
            change_threshold=change_threshold,
            policy_strength=policy_strength,
        )

        entry = registry._support_entry(adapter, cache_policy)
        if entry.status == SupportStatus.UNSUPPORTED:
            raise RuntimeError(f"CacheForge: {entry.reason}")

        install_config = dict(cache_policy.config)
        install_config["_policy_instance"] = cache_policy
        adapter.install(cloned, install_config)

        if cache_policy.name == "generic-interval-cache":
            wrapper_desc = "real interval cache wrapper"
        elif cache_policy.name == "teacache-residual":
            wrapper_desc = "real teacache residual cache wrapper"
        else:
            wrapper_desc = "schema-only stub (runtime not implemented)"

        debug_info = (
            f"policy={policy}, "
            f"impl={cache_policy.name}, "
            f"model={adapter.model_family}, "
            f"{entry.reason}, "
            f"{wrapper_desc}"
        )

        return (cloned, debug_info)
