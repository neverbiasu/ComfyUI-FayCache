"""Tests for model adapter compatibility detection.

Uses fake ComfyUI objects — no real ComfyUI import allowed.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cacheforge.adapters.base import (
    FluxLikeDiTAdapter,
    SDXLUNetAdapter,
    get_model_config,
    resolve_family_from_model_config,
)
from cacheforge.registry import CacheForgeRegistry, create_default_registry


class Flux:
    pass


class HunyuanVideo:
    pass


class WAN21_T2V:
    pass


class SDXL:
    pass


class SDXLRefiner:
    pass


class UnknownModelConfig:
    pass


class FakeBaseModel:
    def __init__(self, model_config):
        self.model_config = model_config


class FakeModelPatcher:
    def __init__(self, model_config=None):
        self.model = FakeBaseModel(model_config) if model_config is not None else None


def test_flux_resolves_to_flux_like_dit():
    config = Flux()
    assert resolve_family_from_model_config(config) == "flux-like-dit"


def test_hunyuan_video_resolves_to_flux_like_dit():
    config = HunyuanVideo()
    assert resolve_family_from_model_config(config) == "flux-like-dit"


def test_wan21_t2v_resolves_to_flux_like_dit():
    config = WAN21_T2V()
    assert resolve_family_from_model_config(config) == "flux-like-dit"


def test_sdxl_resolves_to_sdxl_unet():
    config = SDXL()
    assert resolve_family_from_model_config(config) == "sdxl-unet"


def test_sdxl_refiner_resolves_to_sdxl_unet():
    config = SDXLRefiner()
    assert resolve_family_from_model_config(config) == "sdxl-unet"


def test_unknown_config_returns_none():
    config = UnknownModelConfig()
    assert resolve_family_from_model_config(config) is None


def test_none_config_returns_none():
    assert resolve_family_from_model_config(None) is None


def test_get_model_config_extracts_config():
    config = Flux()
    patcher = FakeModelPatcher(config)
    assert get_model_config(patcher) is config


def test_get_model_config_missing_model_returns_none():
    patcher = object()
    assert get_model_config(patcher) is None


def test_get_model_config_missing_config_returns_none():
    patcher = FakeModelPatcher(None)
    assert get_model_config(patcher) is None


def test_flux_adapter_supports_flux():
    adapter = FluxLikeDiTAdapter()
    model = FakeModelPatcher(Flux())
    assert adapter.supports(model)


def test_flux_adapter_supports_hunyuan():
    adapter = FluxLikeDiTAdapter()
    model = FakeModelPatcher(HunyuanVideo())
    assert adapter.supports(model)


def test_flux_adapter_supports_wan():
    adapter = FluxLikeDiTAdapter()
    model = FakeModelPatcher(WAN21_T2V())
    assert adapter.supports(model)


def test_flux_adapter_rejects_sdxl():
    adapter = FluxLikeDiTAdapter()
    model = FakeModelPatcher(SDXL())
    assert not adapter.supports(model)


def test_sdxl_adapter_supports_sdxl():
    adapter = SDXLUNetAdapter()
    model = FakeModelPatcher(SDXL())
    assert adapter.supports(model)


def test_sdxl_adapter_rejects_flux():
    adapter = SDXLUNetAdapter()
    model = FakeModelPatcher(Flux())
    assert not adapter.supports(model)


def test_flux_adapter_declares_timestep_embedding():
    adapter = FluxLikeDiTAdapter()
    assert "timestep-embedding" in adapter.capabilities


def test_flux_adapter_declares_teacache_required_capabilities():
    adapter = FluxLikeDiTAdapter()
    required = {"dit-transformer-blocks", "residual-stream", "timestep-embedding"}
    assert required.issubset(adapter.capabilities)


def test_adapter_rejects_unknown():
    flux_adapter = FluxLikeDiTAdapter()
    sdxl_adapter = SDXLUNetAdapter()
    model = FakeModelPatcher(UnknownModelConfig())
    assert not flux_adapter.supports(model)
    assert not sdxl_adapter.supports(model)


def test_adapter_rejects_missing_config():
    flux_adapter = FluxLikeDiTAdapter()
    model = FakeModelPatcher(None)
    assert not flux_adapter.supports(model)


def test_registry_resolves_flux_adapter():
    registry = create_default_registry()
    model = FakeModelPatcher(Flux())
    adapter = registry.resolve_adapter(model)
    assert adapter is not None
    assert adapter.model_family == "flux-like-dit"


def test_registry_resolves_sdxl_adapter():
    registry = create_default_registry()
    model = FakeModelPatcher(SDXL())
    adapter = registry.resolve_adapter(model)
    assert adapter is not None
    assert adapter.model_family == "sdxl-unet"


def test_registry_returns_none_for_unknown():
    registry = create_default_registry()
    model = FakeModelPatcher(UnknownModelConfig())
    adapter = registry.resolve_adapter(model)
    assert adapter is None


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
