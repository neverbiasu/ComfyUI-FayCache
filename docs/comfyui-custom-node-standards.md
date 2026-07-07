# ComfyUI Custom Node Standards

These standards define how CacheForge exposes functionality as ComfyUI custom nodes.

## Entrypoint

- The repository root `__init__.py` exports `NODE_CLASS_MAPPINGS` and `NODE_DISPLAY_NAME_MAPPINGS`.
- Node implementations live in `nodes/`.
- Runtime logic lives in `cacheforge/`, not in node files.
- JS extensions live in `web/js/`, loaded via `WEB_DIRECTORY = "./web"`.

Source anchors:

- KJNodes builds mappings from `NODE_CONFIG` in `/tmp/cacheforge-references/ComfyUI-KJNodes/__init__.py:376-390` and exports `WEB_DIRECTORY = "./web"`.
- AnimateDiff-Evolved exports node mappings and `WEB_DIRECTORY = "./web"` from `/tmp/cacheforge-references/ComfyUI-AnimateDiff-Evolved/__init__.py:6-14`.
- Both KJNodes and AnimateDiff-Evolved include Comfy Registry metadata under `[tool.comfy]` in their `pyproject.toml`.

## V1 Product Decision

CacheForge v1 uses one `CacheModel` node. It does not expose a separate `CacheConfig` node and does not define `CACHE_CONFIG` chaining yet.

The backend must declare every v1 parameter in `INPUT_TYPES`. JavaScript may hide/show method-specific widgets, but it must not create the only copy of a parameter schema. This keeps workflow JSON and ComfyUI API mode stable.

## Dynamic Module Loading

Use the controlnet_aux pattern: each module exports its own mappings, `__init__.py` discovers them.

For CacheForge v1, prefer explicit imports while the node count is small. Move to dynamic module loading once optional model-family nodes or optional dependencies exist.

```python
# nodes/cache/__init__.py
NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

for mod_name in ["interval", "teacache", "tome", "taylorseer"]:
    try:
        mod = importlib.import_module(f".{mod_name}", __name__)
        NODE_CLASS_MAPPINGS.update(mod.NODE_CLASS_MAPPINGS)
        NODE_DISPLAY_NAME_MAPPINGS.update(mod.NODE_DISPLAY_NAME_MAPPINGS)
    except Exception:
        logging.warning(f"CacheForge: cache node '{mod_name}' not loaded")
```

Failed imports log a warning and skip — the rest of the extension still works.

## Node Shape

Every node class must define:

```python
class CacheModel:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "model": ("MODEL",),
                "policy": (["interval", "teacache"],),
                "policy_strength": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01}),
                "start_step": ("INT", {"default": 0, "min": 0}),
                "end_step": ("INT", {"default": -1, "min": -1}),
                "compute_interval": ("INT", {"default": 3, "min": 1}),
                "change_threshold": ("FLOAT", {"default": 0.15, "min": 0.0, "max": 1.0, "step": 0.01}),
                "max_skip_steps": ("INT", {"default": 3, "min": 1}),
            },
        }

    RETURN_TYPES = ("MODEL", "STRING")
    RETURN_NAMES = ("MODEL", "debug_info")
    FUNCTION = "apply"
    CATEGORY = "CacheForge/"
    DESCRIPTION = "Apply a cache policy to a diffusion model."
    SEARCH_ALIASES = ["cache", "skip", "reuse"]
    EXPERIMENTAL = False
```

Rules:

- `RETURN_TYPES` and `RETURN_NAMES` — always present. Labels help users understand outputs.
- v1 uses `CATEGORY = "CacheForge/"`. Introduce subcategories only when there are 3+ user-facing nodes.
- `DESCRIPTION` is a class-level string. Shown in tooltip and comfyregistry.org.
- `SEARCH_ALIASES` (list of strings) for discoverability in the node search (KJNodes). Keywords the node should match but doesn't by name.
- `EXPERIMENTAL = True` marks cache methods that need calibration. Shown as experimental in registry.
- `DEPRECATED = True` hides the node from the menu but keeps old workflows loading.
- `@classmethod INPUT_TYPES(s)` uses `s` parameter (not `cls`/`self`), following KJNodes convention.
- `"optional"` dict is for non-mandatory connection inputs in v2+.
- `"required"` for mandatory inputs (model, policy) and all v1 widgets.
- `forceInput: True` on widgets that should not be editable as node body fields.
- Avoid relying on `**kwargs` for v1 policy parameters. Explicit backend signatures preserve validation.

## Input/Output Types

Use standard ComfyUI type strings:

| Type | Meaning |
|------|---------|
| `"MODEL"` | Diffusion model |
| `"LATENT"` | Latent image/video tensor |
| `"CONDITIONING"` | Text conditioning |
| `"IMAGE"` | Image tensor |
| `"MASK"` | Mask tensor |
| `"INT"` | Integer widget |
| `"FLOAT"` | Float widget |
| `"STRING"` | Text widget / multiline text |
| `"BOOLEAN"` | Toggle widget |

Custom types for chaining: uppercase with underscores: `"CACHE_CONFIG"`, `"CACHE_STATE"`, `"AD_SETTINGS"`.

## Widget Options

```python
# Integer
("INT", {"default": 0, "min": -1, "max": 10000, "step": 1, "display": "number"})

# Float
("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01, "round": 0.01})

# String
("STRING", {"multiline": True, "default": "", "placeholder": "JSON config..."})

# Boolean
("BOOLEAN", {"default": False, "label_on": "enabled", "label_off": "disabled"})

# Combo / Dropdown
(["policy_a", "policy_b", "policy_c"], {"default": "policy_a"})
```

## Category Convention

```
CacheForge/            # root category in ComfyUI menu
CacheForge/cache       # cache method nodes (v2+)
CacheForge/config      # configuration/helper nodes
CacheForge/inspector   # diagnostic/info nodes
CacheForge/legacy      # deprecated nodes (prefix DEPR in class name)
```

## Two-Tier Nodes (ComfyUI-GGUF pattern)

Provide basic and advanced variants for the same feature:

```python
# Basic — common user, minimal knobs
class CacheModel:
    ...

# Advanced — all tuning params exposed
class CacheModelAdvanced:
    NAME = "cache_advanced"
    ...
```

## JavaScript Extensions

```javascript
app.registerExtension({
    name: "CacheForge.dynamic_params",
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        if (nodeData.name !== "CacheForgeCacheModel") return;

        nodeType.prototype.onNodeCreated = function () {
            setupMethodWidgets(this);
        };
    },
});

function setupMethodWidgets(node) {
    const policyWidget = node.widgets.find(w => w.name === "policy");
    if (!policyWidget) return;

    const POLICY_WIDGETS = {
        interval: new Set(["compute_interval"]),
        teacache: new Set(["change_threshold", "max_skip_steps"]),
    };

    const dynamicNames = new Set(Object.values(POLICY_WIDGETS).flatMap(names => [...names]));

    function rebuild() {
        const visibleNames = POLICY_WIDGETS[policyWidget.value] || new Set();
        for (const widget of node.widgets || []) {
            if (dynamicNames.has(widget.name)) {
                widget.hidden = !visibleNames.has(widget.name);
            }
        }
    }

    policyWidget.callback = () => rebuild();
}
```

Rules:
- Use `app.registerExtension()` with scoped name (`"CacheForge.xxx"`).
- Guard by `nodeData.name` to avoid processing unrelated nodes.
- Hook `onNodeCreated` for dynamic widget setup.
- Prefer hide/show for v1 because the backend declares all policy parameters.
- For live output label updates, hook `onExecuted` (or `onAfterExecuteNode` in newer ComfyUI).

## Custom Types / Chaining

Follow AnimateDiff's proven pattern in v2+ only, when policy configuration needs reuse across multiple nodes. v1 intentionally avoids this.

```python
# Future CacheConfig node outputs "CACHE_CONFIG"
RETURN_TYPES = ("CACHE_CONFIG",)
RETURN_NAMES = ("CACHE_CONFIG",)

# Future CacheModel node accepts optional "CACHE_CONFIG"
optional = {"cache_config": ("CACHE_CONFIG",)}
```

Type naming: uppercase with underscores: `"CACHE_CONFIG"`, `"CACHE_STATE"`, `"BLOCKSWAP_ARGS"`.

## Error Handling & Edge Cases

- Wrap optional/hardware-specific imports in `try/except` with `logging.warning`.
- Shape mismatches: validate and fail explicitly with clear messages.
- Device management: use `comfy.model_management.get_torch_device()`.
- Return UI data with `{"ui": {...}, "result": (...)}` for widget update patterns.
- Unsupported policy/model combinations must fail with clear messages — never silently pass through.
- Defer heavy imports: import detector models inside `execute()`, not at module level (controlnet_aux pattern).
- Memory hygiene: `del model` after use, manage GPU memory explicitly.
- For CFG models, maintain separate cache state per stream (0=uncond, 1=cond).

## Deprecation

- Keep old mapping keys for backward compatibility.
- Add `DEPR` prefix to deprecated class names.
- Add `DEPRECATED = True` class attribute to hide from menu.
- Optionally add `🚫` prefix to deprecated display names.
- Do not remove old nodes — mark them as legacy (AnimateDiff pattern).

## Packaging

```toml
[project]
name = "comfyui-cacheforge"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = []

[tool.comfy]
PublisherId = "cacheforge"
DisplayName = "CacheForge"
Icon = "url/to/icon.png"
```

## Optional Dependencies

```python
try:
    from .nodes.wan_nodes import WanCacheModel
    NODE_CONFIG["CacheForgeWanCacheModel"] = {"class": WanCacheModel, ...}
except Exception as e:
    logging.warning(f"CacheForge: Wan nodes could not be imported: {e}", exc_info=True)
```

## Node Loading

Use dynamic module loading (controlnet_aux, WanVideoWrapper style):

```python
# In nodes/policies/__init__.py
REQUIRED_MODULES = ["interval"]
OPTIONAL_MODULES = ["teacache", "tome", "taylorseer"]

NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

for mod_name in REQUIRED_MODULES:
    mod = importlib.import_module(f".{mod_name}", __name__)
    NODE_CLASS_MAPPINGS.update(mod.NODE_CLASS_MAPPINGS)
    NODE_DISPLAY_NAME_MAPPINGS.update(mod.NODE_DISPLAY_NAME_MAPPINGS)

for mod_name in OPTIONAL_MODULES:
    try:
        mod = importlib.import_module(f".{mod_name}", __name__)
        NODE_CLASS_MAPPINGS.update(mod.NODE_CLASS_MAPPINGS)
        NODE_DISPLAY_NAME_MAPPINGS.update(mod.NODE_DISPLAY_NAME_MAPPINGS)
    except Exception as e:
        logging.warning(f"CacheForge: optional module '{mod_name}' not loaded: {e}")
```
