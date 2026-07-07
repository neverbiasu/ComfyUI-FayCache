from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cacheforge import SupportStatus, create_default_registry
from nodes.support_inspector import CacheSupportInspector


def test_default_registry_reports_all_stub_combinations() -> None:
    registry = create_default_registry()

    table = registry.support_table()

    assert len(table) == 10
    expected_entries = {
        ("flux-like-dit", "teacache-residual", SupportStatus.NEEDS_CALIBRATION),
        ("flux-like-dit", "generic-interval-cache", SupportStatus.ADAPTER_COMPATIBLE),
        ("flux-like-dit", "fbcache", SupportStatus.UNSUPPORTED),
        ("flux-like-dit", "magcache", SupportStatus.UNSUPPORTED),
        ("flux-like-dit", "easycache", SupportStatus.UNSUPPORTED),
        ("sdxl-unet", "teacache-residual", SupportStatus.UNSUPPORTED),
        ("sdxl-unet", "generic-interval-cache", SupportStatus.ADAPTER_COMPATIBLE),
        ("sdxl-unet", "fbcache", SupportStatus.UNSUPPORTED),
        ("sdxl-unet", "magcache", SupportStatus.UNSUPPORTED),
        ("sdxl-unet", "easycache", SupportStatus.UNSUPPORTED),
    }
    actual_entries = {
        (entry.adapter, entry.policy, entry.status)
        for entry in table
    }
    assert expected_entries.issubset(actual_entries), (
        f"Missing expected entries: {expected_entries - actual_entries}"
    )
    # teacache on flux remains needs-calibration
    flux_teacache = next(
        e for e in table
        if e.adapter == "flux-like-dit" and e.policy == "teacache-residual"
    )
    assert flux_teacache.status == SupportStatus.NEEDS_CALIBRATION


def test_teacache_policy_requires_timestep_embedding():
    from cacheforge.policies import TeaCacheResidualPolicy

    policy = TeaCacheResidualPolicy()
    assert "timestep-embedding" in policy.required_capabilities
    assert "dit-transformer-blocks" in policy.required_capabilities


def test_flux_teacache_contract_holds():
    registry = create_default_registry()
    table = registry.support_table()
    entry = next(
        e
        for e in table
        if e.adapter == "flux-like-dit" and e.policy == "teacache-residual"
    )
    assert entry.status == SupportStatus.NEEDS_CALIBRATION
    assert entry.experimental is True


def test_unsupported_combinations_have_explicit_reasons() -> None:
    registry = create_default_registry()

    unsupported = [
        entry for entry in registry.support_table()
        if entry.status == SupportStatus.UNSUPPORTED
    ]

    assert unsupported
    for entry in unsupported:
        assert "Missing capabilities:" in entry.reason, (
            f"{entry.adapter}/{entry.policy}: missing 'Missing capabilities:' in '{entry.reason}'"
        )


def test_support_inspector_returns_table_text() -> None:
    (table_text,) = CacheSupportInspector().inspect()

    assert "adapter | policy | status | experimental | reason" in table_text
    assert "sdxl-unet | teacache-residual | unsupported" in table_text


def test_repo_root_exposes_comfyui_node_mappings() -> None:
    root_init = Path(__file__).resolve().parents[1] / "__init__.py"
    spec = importlib.util.spec_from_file_location("cacheforge_custom_node", root_init)
    assert spec is not None
    assert spec.loader is not None

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert "CacheForgeSupportInspector" in module.NODE_CLASS_MAPPINGS
    assert "CacheForgeCacheModel" in module.NODE_CLASS_MAPPINGS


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
