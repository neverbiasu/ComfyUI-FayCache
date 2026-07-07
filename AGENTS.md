# CacheForge Agent Instructions

This file is the canonical entrypoint for coding agents working in this repository.

## Read First

Before editing, read:

- `docs/architecture.md`
- `docs/design.md`
- `docs/harness.md`
- `docs/competitive-analysis.md`
- `docs/comfyui-custom-node-standards.md`
- The active plan in `plans/`
- The task prompt, if one exists

OpenCode should also load the project skill:

- `.opencode/skills/cacheforge-harness/SKILL.md`

## Project Taste

- ComfyUI-first: nodes should feel native in ComfyUI and expose stable input/output contracts.
- Explicit support: unsupported adapter/policy combinations are product states, not hidden failures.
- Adapter/policy separation: Comfy model adapters know model-family compatibility; policies know required capabilities.
- Small patches: one bounded task should be easy to review.
- Calibration humility: mark cache methods as experimental or needs-calibration until tested.
- Follow community standards from top repos (KJNodes, ComfyUI_essentials, AnimateDiff-Evolved, ComfyOrg).
- Source-grounded: claims about ComfyUI internals must come from current ComfyUI source, not guesses.

## ComfyUI Community Standards

These standards are informed by the most successful and actively maintained ComfyUI custom node repositories.

### Node Registration

```python
NODE_CONFIG = {
    "CacheForgeCacheModel": {"class": CacheModel, "name": "CacheForge Cache Model"},
}

def generate_node_mappings(cfg):
    mappings = {}
    for key, info in cfg.items():
        mappings[key] = info["class"]
    return mappings, {k: v.get("name", v["class"].__name__) for k, v in cfg.items()}
```

### Node Implementation

Every node class must define:

```python
class CacheModel:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "model": ("MODEL",),
                "policy": (["teacache", "interval"],),
                "policy_strength": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01}),
                "start_step": ("INT", {"default": 0, "min": 0}),
                "end_step": ("INT", {"default": -1, "min": -1}),
                "compute_interval": ("INT", {"default": 3, "min": 1}),
                "change_threshold": ("FLOAT", {"default": 0.15, "min": 0.0, "max": 1.0, "step": 0.01}),
                "max_skip_steps": ("INT", {"default": 3, "min": 1}),
            },
        }

    RETURN_TYPES = ("MODEL", "STRING",)
    RETURN_NAMES = ("MODEL", "debug_info",)
    FUNCTION = "apply"
    CATEGORY = "CacheForge/"
    DESCRIPTION = "Apply a cache policy to a diffusion model."
    SEARCH_ALIASES = ["cache", "skip", "reuse"]
```

Rules:
- `CATEGORY` uses two-level hierarchy: `"CacheForge/<subcategory>"`
- `DESCRIPTION` is a class-level string, shown in tooltip.
- `RETURN_NAMES` always present when `RETURN_TYPES` has multiple outputs.
- `@classmethod INPUT_TYPES(s)` follows the `s` parameter convention (not `cls` or `self`).
- `"required"` for mandatory inputs (model, policy) and core widgets.
- v1 uses a single node. Backend declares every v1 parameter; JS may hide/show widgets but must not be the only schema source.
- No separate Config nodes in v1.
- Default `CATEGORY = "CacheForge/"` until 3+ nodes exist; then split into subcategories.
- `forceInput: True` on widgets that should not be editable in the node body.
- Use `**kwargs` in FUNCTION to accept JS-dynamic widgets (KJNodes pattern).

### Category Convention

```
CacheForge/            # root category in ComfyUI menu (v1 default until 3+ nodes)
CacheForge/cache       # cache method nodes
CacheForge/config      # configuration/helper nodes
CacheForge/inspector   # diagnostic/info nodes
CacheForge/legacy      # deprecated nodes (prefix with DEPR in name)
```

v1 uses `CacheForge/` (root) only. Subcategories are introduced when 3+ nodes exist.

### JavaScript Extensions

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
```

- Use `app.registerExtension()` with scoped name (`"CacheForge.xxx"`).
- Guard by `nodeData.name` to avoid processing unrelated nodes.
- Hook `onNodeCreated` for dynamic widget setup.
- Use `addWidget()`/`removeInput()` for dynamic parameter rendering (KJNodes pattern).
- Hook `onExecuted` (`onAfterExecuteNode` in newer ComfyUI) for live output labels.

### Packaging

```toml
[project]
name = "cacheforge"
version = "0.1.0"
requires-python = ">=3.10"

[tool.comfy]
PublisherId = "cacheforge"         # ComfyUI Registry integration
DisplayName = "CacheForge"
```

### Error Handling & Edge Cases

- Wrap optional/hardware-specific imports in `try/except` with `logging.warning`.
- Shape mismatches: validate and fail explicitly, not silently.
- Device management: use `comfy.model_management.get_torch_device()`.
- Return UI data with `{"ui": {...}, "result": (...)}` for widget update patterns.
- Unsupported policy/model combinations must fail with clear messages — never silently pass through.

### Deprecation

- Keep old mapping keys for backward compatibility.
- Add `DEPR` prefix to deprecated class names.
- Optionally add `🚫` prefix to deprecated display names.
- Do not remove old nodes — mark them as legacy (AnimateDiff pattern).

### Custom Types / Chaining

- Use custom types (`CACHE_CONFIG`) for chaining configuration nodes to main nodes in v2+.
- Type names are uppercase with underscores: `"CACHE_CONFIG"`, `"AD_SETTINGS"`.
- Follow AnimateDiff's proven pattern: separate Load→Configure→Apply nodes connected by custom types.
- v1 does NOT use this pattern. Prefer single node with dynamic widgets (KJNodes) until a method requires too many parameters for inline widgets.

### Optional Dependencies

```python
try:
    from .nodes.wan_nodes import WanCacheModel
    NODE_CONFIG["CacheForgeWanCacheModel"] = {"class": WanCacheModel, ...}
except Exception as e:
    logging.warning(f"CacheForge: Wan nodes could not be imported: {e}", exc_info=True)
```

### Reference Repositories

| Repo | Stars | What to Learn |
|------|-------|---------------|
| kijai/ComfyUI-KJNodes | 2800+ | Dynamic JS widgets, NODE_CONFIG pattern, SEARCH_ALIASES, optional dep handling |
| cubiq/ComfyUI_essentials | 1100+ | Per-module splitting, RETURN_NAMES, consistent execute() function |
| Kosinkadink/ComfyUI-AnimateDiff-Evolved | 3400+ | Custom type chaining, node separation pattern, deprecation, emoji branding |
| ltdrdata/ComfyUI-Inspire-Pack | — | Dynamic node loading, backend caching, any_typ pattern |
| Comfy-Org/ComfyUI | 60000+ | Built-in node structure, example_node.py, official patterns |

## Deep Engineering Patterns

These patterns are distilled from studying the most well-engineered ComfyUI custom node repos.

### Model Architecture Detection

Primary detection should use the ComfyUI `MODEL` object's `model.model_config`, because ComfyUI already detects model architecture when loading checkpoint state dicts.

OpenCode must verify the exact fields from current ComfyUI source before implementation. Runtime `diffusion_model` attribute checks are allowed only as documented fallbacks or fine-grained capability checks.

```python
def detect_model_family(model) -> str | None:
    model_config = getattr(model, "model_config", None) or getattr(getattr(model, "model", None), "model_config", None)
    if model_config is None:
        return None
    # Inspect model_config fields/classes verified from ComfyUI source.
    return resolve_family_from_model_config(model_config)
```

Do not rerun state-dict key matching in the node. ComfyUI's loader owns that detection.

### Residual Caching (ComfyUI-TeaCache)

Cache `output - input` (residual), not raw output. Apply on skip steps via `output = input + cached_residual`:

```python
# On compute step:
residual = output - input
cached_residual = residual

# On skip step:
output = input + cached_residual   # reconstruction
```

Decision policy uses accumulated distance, not per-step threshold:
```python
# Accumulated distance prevents flickering on/off
accumulated += polynomial(coeffs, relative_l1(input_modulated, prev_input))
if accumulated >= threshold:
    do_compute()
    accumulated = 0
```

### Per-Stream CFG State

For CFG models, cond and uncond evolve differently. Maintain separate state per stream:

```python
# CFG state dict keyed by stream_id ("uncond"=0, "cond"=1)
cache_state = {
    "uncond": {"residual": ..., "modulated_input": ..., "accumulated": 0.0},
    "cond": {"residual": ..., "modulated_input": ..., "accumulated": 0.0},
}
# Decision uses OR: if either stream needs compute, both compute
```

### Dynamic Node Loading (controlnet_aux, WanVideoWrapper)

Each module file exports its own NODE_CLASS_MAPPINGS; __init__.py can discover them. CacheForge v1 prefers **explicit imports** but uses dynamic module loading for optional policies:

```python
# In cacheforge/adapters/__init__.py
from .flux import FluxLikeDiTAdapter
from .sdxl_unet import SDXLUNetAdapter

# In cacheforge/policies/__init__.py - optional policies
NODE_CLASS_MAPPINGS = {}
for module_name in ["interval", "teacache"]:
    try:
        mod = importlib.import_module(f".{module_name}", __name__)
        NODE_CLASS_MAPPINGS.update(mod.NODE_CLASS_MAPPINGS)
    except Exception as e:
        logging.warning(f"CacheForge: policy '{module_name}' not loaded: {e}")
```

### Flexible Input Types (rgthree)

For nodes that accept arbitrary/dynamic connection types:

```python
class AnyType(str):
    def __ne__(self, __value: object) -> bool:
        return False

any_type = AnyType("*")
```

### Cache Argument Chaining (WanVideoWrapper)

Unified custom type for cache parameters, chain from config node to main node:

```python
# CacheConfig node outputs "CACHE_ARGS"
RETURN_TYPES = ("CACHE_ARGS",)

# CacheModel node accepts optional "CACHE_ARGS"
optional = {"cache_args": ("CACHE_ARGS",)}
```

### RSIL Sampling Reset (ComfyUI-TeaCache + Built-in)

Cache state must reset at the start of each sampling run. Use `current_step_index == 0` detection via `sample_sigmas` matching:

```python
def reset_if_new_sampling(model, timestep, transformer_options):
    sigmas = transformer_options.get("sample_sigmas")
    if sigmas is not None and timestep[0] == sigmas[0]:
        model.teacache_state = {}
```

### Two-Tier Nodes (ComfyUI-GGUF)

Provide a basic and advanced variant for the same functionality:

```python
# Basic — just file selection
class CacheModelSimple:
    ...

# Advanced — policy_strength, start_step, end_step, device
class CacheModelAdvanced:
    ...
```

## Adapter Definition

CacheForge adapters do not implement or replace ComfyUI models. ComfyUI owns the `MODEL` object. A CacheForge adapter is only a compatibility layer that detects the loaded architecture, declares capabilities, and installs cache hooks through ComfyUI's wrapper API.

## Architecture Contract

```text
ComfyUI Node -> ComfyModelAdapter -> Capability Registry -> CachePolicy -> patched MODEL
```

- `nodes/` owns ComfyUI metadata, UI arguments, and formatting.
- `cacheforge/adapters/` owns model-family detection and patch installation.
- `cacheforge/policies/` owns cache decisions and required capabilities.
- `cacheforge/registry.py` owns support status computation.
- `tests/` owns local deterministic validation.

Policies must not inspect concrete model classes directly. They ask for capabilities; adapters provide them.

## OpenCode Loop

Use one bounded loop per task:

1. Read the active plan and harness docs.
2. Design the change in the plan or task notes before implementation.
3. Edit only declared ownership files.
4. Run local validation.
5. Report changed files, validation result, blockers, and next suggested task.
6. Stop for Codex review.

Parallel OpenCode work is allowed only when task ownership does not overlap.

## Validation

Default command:

```bash
python -m pytest
```

If pytest crashes or cannot run, report the exact command, exit status, and relevant output. Do not claim success from smoke checks unless the task explicitly accepts smoke validation.

## Do Not

- Do not vendor external repos.
- Do not add model weights, generated images, benchmark artifacts, or large binaries.
- Do not claim native support without tests and a plan note.
- Do not merge multiple roadmap items into one patch unless the plan explicitly says so.
