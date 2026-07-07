"""Small runtime helpers for ComfyUI nodes."""

from __future__ import annotations

from cacheforge.policies import (
    CachePolicy,
    EasyCachePolicy,
    FBCachePolicy,
    GenericIntervalCachePolicy,
    IntervalPolicyConfig,
    MagCachePolicy,
    TeaCacheConfig,
    TeaCacheResidualPolicy,
)
from cacheforge.registry import CacheForgeRegistry, create_default_registry


def get_default_registry() -> CacheForgeRegistry:
    return create_default_registry()


def resolve_cache_policy(ui_policy: str, **params: object) -> CachePolicy:
    if ui_policy == "interval":
        config = IntervalPolicyConfig(
            start_step=int(params.get("start_step", 0)),
            end_step=int(params.get("end_step", -1)),
            compute_interval=int(params.get("compute_interval", 3)),
            max_skip_steps=int(params.get("max_skip_steps", 3)),
        )
        return GenericIntervalCachePolicy(config)
    if ui_policy == "teacache":
        config = TeaCacheConfig(
            change_threshold=float(params.get("change_threshold", 0.15)),
            start_step=int(params.get("start_step", 0)),
            end_step=int(params.get("end_step", -1)),
            max_skip_steps=int(params.get("max_skip_steps", 3)),
        )
        return TeaCacheResidualPolicy(config)
    if ui_policy == "fbcache":
        return FBCachePolicy()
    if ui_policy == "magcache":
        return MagCachePolicy()
    if ui_policy == "easycache":
        return EasyCachePolicy()
    raise ValueError(f"CacheForge: unknown policy {ui_policy!r}")
