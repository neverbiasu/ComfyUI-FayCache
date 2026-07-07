"""Tests for ComfyUI node contract and workflow fixtures.

Does NOT import ComfyUI. Tests backend-declared schema, node mappings,
and fixture structure.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from importlib import import_module


FIXTURE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "workflows")


# --- Root __init__.py exports ---

def test_root_init_exports():
    mod = import_module("__init__")
    assert hasattr(mod, "NODE_CLASS_MAPPINGS")
    assert hasattr(mod, "NODE_DISPLAY_NAME_MAPPINGS")
    assert hasattr(mod, "WEB_DIRECTORY")
    assert mod.WEB_DIRECTORY == "./web"


def test_cacheforge_model_in_mappings():
    mod = import_module("__init__")
    assert "CacheForgeCacheModel" in mod.NODE_CLASS_MAPPINGS
    assert "CacheForgeSupportInspector" in mod.NODE_CLASS_MAPPINGS


def test_display_name_mappings():
    mod = import_module("__init__")
    assert mod.NODE_DISPLAY_NAME_MAPPINGS["CacheForgeCacheModel"] == "CacheForge Cache Model"
    assert mod.NODE_DISPLAY_NAME_MAPPINGS["CacheForgeSupportInspector"] == "CacheForge Support Inspector"


# --- CacheModel INPUT_TYPES ---

def test_input_types_required_keys():
    from nodes.cache_model import CacheModel
    required = CacheModel.INPUT_TYPES()["required"]

    expected_keys = {
        "model", "policy", "policy_strength", "start_step",
        "end_step", "compute_interval", "change_threshold", "max_skip_steps",
    }
    assert set(required.keys()) == expected_keys, f"Missing keys: {expected_keys - set(required.keys())}"


def test_input_types_model_connection():
    from nodes.cache_model import CacheModel
    required = CacheModel.INPUT_TYPES()["required"]
    assert required["model"] == ("MODEL",), "model must be a MODEL connection input"


def test_input_types_policy_dropdown():
    from nodes.cache_model import CacheModel
    required = CacheModel.INPUT_TYPES()["required"]
    assert required["policy"] == (["interval", "teacache", "fbcache", "magcache", "easycache"],)


def test_input_types_policy_strength_default():
    from nodes.cache_model import CacheModel
    params = CacheModel.INPUT_TYPES()["required"]["policy_strength"]
    assert params[0] == "FLOAT"
    assert params[1]["default"] == 0.5
    assert params[1]["min"] == 0.0
    assert params[1]["max"] == 1.0


def test_input_types_start_step_default():
    from nodes.cache_model import CacheModel
    params = CacheModel.INPUT_TYPES()["required"]["start_step"]
    assert params[0] == "INT"
    assert params[1]["default"] == 0
    assert params[1]["min"] == 0


def test_input_types_end_step_default():
    from nodes.cache_model import CacheModel
    params = CacheModel.INPUT_TYPES()["required"]["end_step"]
    assert params[0] == "INT"
    assert params[1]["default"] == -1
    assert params[1]["min"] == -1


def test_input_types_compute_interval_default():
    from nodes.cache_model import CacheModel
    params = CacheModel.INPUT_TYPES()["required"]["compute_interval"]
    assert params[0] == "INT"
    assert params[1]["default"] == 3
    assert params[1]["min"] == 1


def test_input_types_change_threshold_default():
    from nodes.cache_model import CacheModel
    params = CacheModel.INPUT_TYPES()["required"]["change_threshold"]
    assert params[0] == "FLOAT"
    assert params[1]["default"] == 0.15
    assert params[1]["min"] == 0.0
    assert params[1]["max"] == 1.0


def test_input_types_max_skip_steps_default():
    from nodes.cache_model import CacheModel
    params = CacheModel.INPUT_TYPES()["required"]["max_skip_steps"]
    assert params[0] == "INT"
    assert params[1]["default"] == 3
    assert params[1]["min"] == 1


# --- RETURN_TYPES and RETURN_NAMES ---

def test_return_types():
    from nodes.cache_model import CacheModel
    assert CacheModel.RETURN_TYPES == ("MODEL", "STRING")


def test_return_names():
    from nodes.cache_model import CacheModel
    assert CacheModel.RETURN_NAMES == ("MODEL", "debug_info")


# --- Fixture parsing ---

def _load_fixture(name):
    path = os.path.join(FIXTURE_DIR, name)
    with open(path) as f:
        return json.load(f)


def test_interval_fixture_parses():
    data = _load_fixture("cacheforge_interval_smoke.json")
    assert "cacheforge_fixture" in data
    assert data["cacheforge_fixture"] is True


def test_teacache_fixture_parses():
    data = _load_fixture("cacheforge_teacache_smoke.json")
    assert "cacheforge_fixture" in data
    assert data["cacheforge_fixture"] is True


def test_interval_fixture_has_cacheforge_node():
    data = _load_fixture("cacheforge_interval_smoke.json")
    nodes = [n for n in data["nodes"] if n["type"] == "CacheForgeCacheModel"]
    assert len(nodes) == 1, "Expected exactly one CacheForgeCacheModel node"


def test_teacache_fixture_has_cacheforge_node():
    data = _load_fixture("cacheforge_teacache_smoke.json")
    nodes = [n for n in data["nodes"] if n["type"] == "CacheForgeCacheModel"]
    assert len(nodes) == 1, "Expected exactly one CacheForgeCacheModel node"


def test_interval_fixture_widget_values():
    data = _load_fixture("cacheforge_interval_smoke.json")
    node = next(n for n in data["nodes"] if n["type"] == "CacheForgeCacheModel")
    widgets = node["widgets_values"]

    assert widgets[0] == "interval", "policy should be interval"
    assert widgets[1] == 0.5, "policy_strength"
    assert widgets[2] == 0, "start_step"
    assert widgets[3] == -1, "end_step"
    assert widgets[4] == 3, "compute_interval"
    assert widgets[5] == 0.15, "change_threshold"
    assert widgets[6] == 3, "max_skip_steps"
    assert len(widgets) == 7


def test_teacache_fixture_widget_values():
    data = _load_fixture("cacheforge_teacache_smoke.json")
    node = next(n for n in data["nodes"] if n["type"] == "CacheForgeCacheModel")
    widgets = node["widgets_values"]

    assert widgets[0] == "teacache", "policy should be teacache"
    assert widgets[1] == 0.5, "policy_strength"
    assert widgets[2] == 0, "start_step"
    assert widgets[3] == -1, "end_step"
    assert widgets[4] == 3, "compute_interval"
    assert widgets[5] == 0.15, "change_threshold"
    assert widgets[6] == 3, "max_skip_steps"
    assert len(widgets) == 7


def test_fixture_widgets_match_v1_params_count():
    from nodes.cache_model import CacheModel
    required = CacheModel.INPUT_TYPES()["required"]
    v1_widget_keys = {k for k in required if k != "model"}

    for name in ("cacheforge_interval_smoke.json", "cacheforge_teacache_smoke.json"):
        data = _load_fixture(name)
        node = next(n for n in data["nodes"] if n["type"] == "CacheForgeCacheModel")
        assert len(node["widgets_values"]) == len(v1_widget_keys), (
            f"{name}: widget values count {len(node['widgets_values'])} "
            f"does not match v1 widget param count {len(v1_widget_keys)}"
        )


def test_interval_fixture_model_link():
    data = _load_fixture("cacheforge_interval_smoke.json")
    node = next(n for n in data["nodes"] if n["type"] == "CacheForgeCacheModel")
    model_input = next(inp for inp in node["inputs"] if inp["name"] == "model")
    assert model_input["link"] == 1, "model input should be linked to placeholder"


def test_teacache_fixture_model_link():
    data = _load_fixture("cacheforge_teacache_smoke.json")
    node = next(n for n in data["nodes"] if n["type"] == "CacheForgeCacheModel")
    model_input = next(inp for inp in node["inputs"] if inp["name"] == "model")
    assert model_input["link"] == 1, "model input should be linked to placeholder"


def test_fixture_widget_values_within_backend_ranges():
    from nodes.cache_model import CacheModel
    required = CacheModel.INPUT_TYPES()["required"]
    backend = {
        "policy_strength": required["policy_strength"][1],
        "start_step": required["start_step"][1],
        "end_step": required["end_step"][1],
        "compute_interval": required["compute_interval"][1],
        "change_threshold": required["change_threshold"][1],
        "max_skip_steps": required["max_skip_steps"][1],
    }

    for name in ("cacheforge_interval_smoke.json", "cacheforge_teacache_smoke.json"):
        data = _load_fixture(name)
        node = next(n for n in data["nodes"] if n["type"] == "CacheForgeCacheModel")
        widgets = node["widgets_values"]

        assert widgets[1] >= backend["policy_strength"]["min"]
        assert widgets[1] <= backend["policy_strength"]["max"]

        assert widgets[2] >= backend["start_step"]["min"]

        assert widgets[4] >= backend["compute_interval"]["min"]

        assert widgets[5] >= backend["change_threshold"]["min"]
        assert widgets[5] <= backend["change_threshold"]["max"]

        assert widgets[6] >= backend["max_skip_steps"]["min"]


# --- No model asset paths in fixtures ---

def test_fixtures_no_asset_paths():
    for name in ("cacheforge_interval_smoke.json", "cacheforge_teacache_smoke.json"):
        data = _load_fixture(name)
        content = json.dumps(data)
        assert ".safetensors" not in content or "placeholder" in content, (
            f"{name} should use placeholders, not real asset paths"
        )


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
