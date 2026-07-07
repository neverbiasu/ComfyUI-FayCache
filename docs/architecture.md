# CacheForge Architecture

## Data Flow

```
ComfyUI Node → ComfyModelAdapter → Registry → CachePolicy → patched MODEL (via clone)
```

```
CacheModel(MODEL, policy, policy_strength, advanced params...) → (MODEL, debug_info)
```

## Module Map

```
cacheforge/
  __init__.py              # Public API: CacheForgeRegistry, SupportStatus
  capabilities.py          # SupportStatus enum, SupportTableEntry dataclass
  registry.py              # CacheForgeRegistry: register adapter/policy, compute support table
  runtime.py               # Runtime helpers for nodes

  adapters/
    __init__.py            # Explicit imports: FluxLikeDiTAdapter, SDXLUNetAdapter
    base.py                # ModelAdapter Protocol, model_config helpers, current built-in adapters

  policies/
    __init__.py            # Explicit imports
    base.py                # CachePolicy Protocol, interval core, current built-in policies

nodes/
  __init__.py              # Exports NODE_CLASS_MAPPINGS + NODE_DISPLAY_NAME_MAPPINGS
  cache_model.py           # CacheModel: single node with dynamic JS widgets
  support_inspector.py     # CacheSupportInspector (optional, for debugging)

web/js/
  cache_model.js           # Dynamic widget setup: hide/show declared fields per policy

tests/
  test_registry.py         # Registry support status tests
  test_interval_policy.py  # Interval cache logic unit tests
  test_teacache_policy.py  # TeaCache logic unit tests
```

## Node Design

### CacheModel (the only v1 node)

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

    RETURN_TYPES = ("MODEL", "STRING",)
    RETURN_NAMES = ("MODEL", "debug_info",)
    FUNCTION = "apply"
    CATEGORY = "CacheForge/cache"
    DESCRIPTION = "Apply a cache policy to a diffusion model."
    SEARCH_ALIASES = ["cache", "skip", "reuse"]

    def apply(self, model, policy, policy_strength, start_step, end_step, compute_interval, change_threshold, max_skip_steps):
        # 1. Clone model (NEVER patch in-place)
        model = model.clone()

        # 2. Detect model family from ComfyUI model metadata.
        # Exact model_config fields/classes must be verified from current ComfyUI source.
        adapter = resolve_adapter_from_model_config(model)
        if adapter is None:
            raise RuntimeError("CacheForge: unsupported model type")

        # 3. Check support
        cache_policy = resolve_policy(policy, policy_strength, start_step, end_step, compute_interval, change_threshold, max_skip_steps)
        registry = create_default_registry()
        entry = registry._support_entry(adapter, cache_policy)
        if entry.status == SupportStatus.UNSUPPORTED:
            raise RuntimeError(f"CacheForge: {entry.reason}")

        # 4. Install cache hooks (on the clone)
        adapter.install(model, cache_policy.config)

        return (model, f"policy={policy}, model={adapter.model_family}, {entry.reason}")
```

Key rules:
- **Always `model.clone()` first** — never modify the input model in-place. ComfyUI DAG semantics require this.
- **Use `model.set_model_unet_function_wrapper(fn)`** — the official ComfyUI extension point. Composability with ControlNet, LoRA, etc.
- **Return `("MODEL", "STRING",)`** — debug string lets users confirm what's active.

## Core Contracts

```python
class ComfyModelAdapter(Protocol):
    model_family: str
    capabilities: set[str]

    def supports(self, model) -> bool:
        """Check if this adapter can handle the ComfyUI model_config."""

    def install(self, model, config: dict) -> None:
        """Install cache hooks on the cloned ModelPatcher.
        Must use model.set_model_unet_function_wrapper() for lifecycle.
        Must NOT modify the original model (already cloned by caller)."""

class CachePolicy(Protocol):
    name: str
    required_capabilities: set[str]
    experimental: bool = False

    @property
    def config(self) -> dict:
        """Policy-specific parameters (threshold, interval, etc.)"""
```

Adapters are thin compatibility layers over ComfyUI `MODEL` / `ModelPatcher` objects. They do not implement model architectures; ComfyUI still owns the loaded model. CacheForge adapters read source-verified ComfyUI model metadata, declare capabilities, and install hooks.

## Model Family Detection

ComfyUI `("MODEL",)` input is a `ModelPatcher`. Detect family from ComfyUI's already-detected model metadata, especially `model.model_config` or the source-verified equivalent.

```python
base_model = getattr(model, "model", None)
model_config = getattr(base_model, "model_config", None)
family = resolve_family_from_model_config(model_config)
```

- Do not rerun state-dict key matching in CacheForge runtime. ComfyUI loader owns that.
- Do not guess architecture from `diffusion_model` attributes until OpenCode verifies a source-backed need.
- The `adapter.supports()` method wraps source-verified model metadata checks.

Source checkpoints:

- `/tmp/cacheforge-references/ComfyUI/comfy/sd.py:1869-1905`: checkpoint load obtains `model_config`, builds model, wraps in `ModelPatcher`.
- `/tmp/cacheforge-references/ComfyUI/comfy/model_detection.py:44-86` and `1130-1144`: state-dict detection and model-config selection.
- `/tmp/cacheforge-references/ComfyUI/comfy/model_base.py:151-168`: `BaseModel.model_config` is set and `diffusion_model` is constructed.

## Cache State Lifecycle

- State stored as a dict on the **clone's** `diffusion_model`
- Reset at `current_step_index == 0` by matching timestep against `sample_sigmas`
- CFG models maintain separate per-stream state

```python
# Non-CFG state
diffusion_model.cache_state = {
    "accumulated": 0.0,
    "prev_modulated": None,
    "prev_residual": None,
}

# CFG state (string keys, not integers)
diffusion_model.cache_state = {
    "uncond": {"accumulated": 0.0, "prev_modulated": None, "prev_residual": None},
    "cond":  {"accumulated": 0.0, "prev_modulated": None, "prev_residual": None},
}
```

Cleanup:
- At `step == 0`: reset accumulators to 0, set tensor references to None
- At `step >= total_steps`: set all tensor references to None (memory hygiene)
- The clone going out of scope naturally garbage-collects the patched model

## Patching Strategy

**Use ComfyUI patch/wrapper APIs, not direct monkey-patching.**

Current ComfyUI stores `set_model_unet_function_wrapper()` as a single `model_options["model_function_wrapper"]` assignment (`/tmp/cacheforge-references/ComfyUI/comfy/model_patcher.py:610-611`). CacheForge must compose with any previous wrapper if one exists.

```python
def install(model, config):
    previous_wrapper = model.model_options.get("model_function_wrapper")
    diffusion = model.model.diffusion_model

    # Register per-block forward hooks
    hooks = []
    for block in diffusion.double_blocks:
        hooks.append(block.register_forward_hook(cache_hook_fn))

    # Wrap the main UNet forward for lifecycle management
    def unet_wrapper(apply_model, args):
        transformer_options = args["c"].get("transformer_options", {})
        sigmas = transformer_options.get("sample_sigmas")
        # Detect step 0 → reset cache state
        # Apply start_step/end_step gating
        # The per-block hooks handle individual cache decisions
        if previous_wrapper is not None:
            return previous_wrapper(apply_model, args)
        return apply_model(args["input"], args["timestep"], **args["c"])

    model.set_model_unet_function_wrapper(unet_wrapper)
```

`ModelPatcher.clone()` copies `model_options`, callbacks, wrappers, injections, hooks, and patch dictionaries (`/tmp/cacheforge-references/ComfyUI/comfy/model_patcher.py:382-456`). CacheForge should clone once in the node, then install onto that clone.

ComfyUI invokes `model_function_wrapper` as `wrapper(model.apply_model, args_dict)`, not as a direct UNet-style function call. The wrapper gets its merged `transformer_options` from `args_dict["c"]["transformer_options"]` (`/tmp/cacheforge-references/ComfyUI/comfy/samplers.py:331-332`, `522-523`).

This keeps ComfyUI's patching stack intact. Other nodes' wrappers (ControlNet, etc.) still work.

## Cache Decision Patterns

| Pattern | Formula | Example |
|---------|---------|---------|
| Interval baseline | `step % N == 0 → compute` | CacheForge engineering baseline, not a paper method |
| Accumulated threshold | `acc += poly(coeffs, rel_l1); if acc > T → compute` | TeaCache |

(ToMe is not a cache method and is out of scope for v1.)

## Policy Parameters

### Common (All Methods)

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `start_step` | int | 0 | First step to apply caching |
| `end_step` | int | -1 | Last step (-1 = all) |
| `compute_interval` | int | 3 | Max interval between computes |
| `policy_strength` | float | 0.5 | 0=conservative, 1=aggressive |

### Interval

Engineering baseline only. See `docs/cache-method-provenance.md`; do not cite
this as a paper-backed method.

| Name | Type | Default |
|------|------|---------|
| `compute_interval` | int | 3 |

### TeaCache

| Name | Type | Default | Note |
|------|------|---------|------|
| `change_threshold` | float | None | Auto from policy_strength if None |
| `coefficients` | tuple[3] | None | Per-model preset |
| `max_skip_steps` | int | 3 | |

## Capability Taxonomy

| Capability | Provided By | Used By |
|---|---|---|
| `residual-stream` | All adapters | interval, teacache |
| `dit-transformer-blocks` | DiT adapters | teacache |
| `unet-blocks` | UNet adapters | interval |
| `timestep-embedding` | All adapters | teacache |
| `cfg-separate-streams` | CFG-enabled adapters | teacache, interval |

## Support Matrix Algorithm

```python
def _support_entry(self, adapter, policy):
    missing = policy.required_capabilities - adapter.capabilities
    if missing:
        return SupportTableEntry(
            status=SupportStatus.UNSUPPORTED,
            reason="Missing: " + ", ".join(sorted(missing)),
        )
    if policy.experimental:
        return SupportTableEntry(
            status=SupportStatus.NEEDS_CALIBRATION,
            reason="Capability-compatible but needs calibration.",
        )
    return SupportTableEntry(
        status=SupportStatus.ADAPTER_COMPATIBLE,
        reason="Capability-compatible.",
    )
```

`SupportTableEntry` has `status` and `reason` only — no redundant `experimental` field.

## Error Handling Rules

- **Unsupported model/policy** → clear `RuntimeError`, never silent pass-through
- **Missing source-verified model metadata** → unsupported, no crash
- **Optional dependency** → `logging.warning`, node not registered, rest works
- **Cache decision failure** (bad shapes, NaN) → fall back to compute, log warning
- **Sampling state leak** → enforced reset at `step == 0`
- **Device mismatch** → move cache tensors to input's device, don't assume device

## JS Extension Contract

```javascript
app.registerExtension({
    name: "CacheForge.policy_widgets",
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        if (nodeData.name !== "CacheForgeCacheModel") return;

        nodeType.prototype.onNodeCreated = function () {
            const policyWidget = this.widgets.find(w => w.name === "policy");
            if (!policyWidget) return;

            const POLICY_WIDGETS = {
                interval: new Set(["compute_interval"]),
                teacache: new Set(["change_threshold", "max_skip_steps"]),
            };

            const dynamicNames = new Set(
                Object.values(POLICY_WIDGETS).flatMap(names => [...names])
            );

            function rebuild() {
                const visibleNames = POLICY_WIDGETS[policyWidget.value] || new Set();
                for (const widget of this.widgets || []) {
                    if (dynamicNames.has(widget.name)) {
                        widget.hidden = !visibleNames.has(widget.name);
                    }
                }
            }

            policyWidget.callback = () => rebuild();
            rebuild();
        };
    },
});
```

- Use `app.registerExtension()` with scoped name
- Guard by `nodeData.name`
- Hook `onNodeCreated` for dynamic widget setup
- The `policy` combo should match the actual loaded policies (backend-driven, not hardcoded)

## Module Loading

Use explicit imports, not dynamic `importlib`:

```python
# cacheforge/adapters/__init__.py
from .base import ComfyModelAdapter, ModelAdapter
from .flux import FluxLikeDiTAdapter
from .sdxl_unet import SDXLUNetAdapter

__all__ = ["ComfyModelAdapter", "ModelAdapter", "FluxLikeDiTAdapter", "SDXLUNetAdapter"]
```

For optional policies, wrap in try/except:

```python
try:
    from .policies.teacache import TeaCacheResidualPolicy
    POLICIES["teacache"] = TeaCacheResidualPolicy
except ImportError as e:
    logging.warning(f"CacheForge: teacache not available: {e}")
```

## Device Management

- Cache tensors use `comfy.model_management.get_torch_device()`
- On skip steps, move cached residual to input's device: `residual.to(input.device)`
- Store cache tensors on the model's offload device when not in use

## Reference Repos

| Repo | Key Patterns |
|------|-------------|
| ComfyUI-TeaCache | Residual caching, accumulated distance, per-stream CFG state, set_model_unet_function_wrapper |
| ComfyUI-GGUF | Two-tier nodes, ModelPatcher subclass lifecycle |
| controlnet_aux | INPUT enum, lazy imports in execute() |
| WanVideoWrapper | EXPERIMENTAL flag, deferred imports |
| rgthree-comfy | FlexibleOptionalInputType, AnyType, JS base node hierarchy |
| Comfy-Org/rfcs | DEPRECATED/EXPERIMENTAL class attributes, RETURN_NAMES standard |
