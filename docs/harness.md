# CacheForge Harness Contract

## Contracts

### `ComfyModelAdapter`

An adapter is not a model implementation and does not replace ComfyUI's model system.

In CacheForge, an adapter is a thin compatibility layer around a ComfyUI `MODEL` / `ModelPatcher`. It:

- Detects the loaded architecture from ComfyUI's source-verified model metadata, primarily `model_config`.
- Exposes capabilities for support checks.
- Installs cache hooks through ComfyUI's official wrapper API.
- Keeps model-family knowledge out of cache policies.

```python
class ComfyModelAdapter(Protocol):
    model_family: str
    capabilities: set[str]

    def supports(self, model) -> bool:
        """Check if this adapter supports the ComfyUI model_config."""

    def install(self, model, config: dict) -> None:
        """Install cache hooks on the *cloned* ModelPatcher.
        Must use model.set_model_unet_function_wrapper().
        config comes from policy.config.
        The caller has already called model.clone(); install must not clone again.
        """
```

### `CachePolicy`

```python
class CachePolicy(Protocol):
    name: str
    required_capabilities: set[str]
    experimental: bool = False

    @property
    def config(self) -> dict:
        """Policy-specific parameters."""
```

### `CacheForgeRegistry`

```python
class CacheForgeRegistry:
    def register_policy(self, policy: CachePolicy) -> None: ...
    def register_adapter(self, adapter: ComfyModelAdapter) -> None: ...
    def _support_entry(self, adapter: ComfyModelAdapter, policy: CachePolicy) -> SupportTableEntry: ...
```

### `SupportTableEntry`

```python
@dataclass
class SupportTableEntry:
    status: SupportStatus  # ADAPTER_COMPATIBLE | NEEDS_CALIBRATION | UNSUPPORTED
    reason: str            # Human-readable explanation
```

## Detection Strategy

Use ComfyUI's loaded model metadata as the primary source. ComfyUI detects architecture while loading checkpoint state dicts and stores the result on the `MODEL` / model wrapper as `model_config`.

```python
base_model = getattr(model, "model", None)
model_config = getattr(base_model, "model_config", None)
family = resolve_family_from_model_config(model_config)
```

Source grounding from `/tmp/cacheforge-references/ComfyUI`:

- `comfy/sd.py:1853-1905` loads checkpoint state dicts with `load_state_dict_guess_config()`, calls `model_detection.model_config_from_unet()`, then creates the model with `model_config.get_model()` and wraps it in `ModelPatcher`.
- `comfy/model_detection.py:44-86` starts `detect_unet_config()` from state-dict keys/shapes; `comfy/model_detection.py:1130-1144` turns that `unet_config` into a supported `model_config`.
- `comfy/supported_models_base.py:56-65` matches supported model classes by `unet_config` keys and required state-dict keys.
- `comfy/model_base.py:151-168` stores the selected config on `BaseModel.model_config` and constructs `diffusion_model` from `unet_config`.

Therefore CacheForge should inspect `model.model.model_config` first. It must not reimplement checkpoint key matching in node runtime.

Guard: if no verified `model_config` is available, return unsupported. `diffusion_model` attribute checks are fallbacks only when source review proves `model_config` is insufficient.

## Model Patching Requirements

1. **Must `model.clone()` before modification.** Never patch input in-place.
2. **Must use ComfyUI's wrapper/patch APIs.** Direct monkey-patching of `diffusion_model.forward` breaks composition.
3. `install()` must not clone again. It mutates the clone it receives.
4. `set_model_unet_function_wrapper()` is a single `model_options["model_function_wrapper"]` slot in current ComfyUI (`comfy/model_patcher.py:610-611`). If CacheForge needs to preserve an existing wrapper, it must explicitly compose with the previous value.
5. Register hooks once during install, or implement all cache behavior inside the wrapper. Never register new hooks on every forward call.

```python
def install(self, model, config: dict) -> None:
    previous_wrapper = model.model_options.get("model_function_wrapper")
    diffusion = model.model.diffusion_model

    def unet_wrapper(apply_model, args):
        # ComfyUI calls wrappers as:
        # wrapper(model.apply_model, {"input": x, "timestep": t, "c": c, ...})
        def call_original(inner_args):
            if previous_wrapper is not None:
                return previous_wrapper(apply_model, inner_args)
            return apply_model(
                inner_args["input"],
                inner_args["timestep"],
                **inner_args["c"],
            )

        return self._forward(call_original, args, config)

    model.set_model_unet_function_wrapper(unet_wrapper)
```

`ModelPatcher.clone()` copies patches, object patches, `model_options`, callbacks, wrappers, injections, and hook state while retaining the underlying model reference unless a dynamic/deep clone path is used (`comfy/model_patcher.py:382-456`). CacheForge should patch the clone returned by `CacheModel.apply()`.

## Cache State Lifecycle

- **State dict** is stored on `diffusion_model.cache_state`
- **Reset** at `current_step_index == 0` — detected by matching `timestep[0]` against `transformer_options['sample_sigmas'][0]`
- **Stream isolation**: CFG models maintain separate state per stream with string keys:

```python
diffusion_model.cache_state = {
    "uncond": {"accumulated": 0.0, "prev_modulated": None, "prev_residual": None},
    "cond":  {"accumulated": 0.0, "prev_modulated": None, "prev_residual": None},
}
```

- **Tensor cleanup**: At `step == 0`, reset accumulators and clear tensor refs. At `step >= total_steps`, set all cached tensors to None. This prevents memory leaks across sampling runs.
- **Decision**: OR logic — if either stream needs compute, both compute.

Source grounding:

- `comfy/samplers.py:331-332` and `522-523` call `model_function_wrapper` with `(model.apply_model, args_dict)`, where `args_dict["c"]["transformer_options"]` contains the merged transformer options.
- `comfy/samplers.py:1220-1222` stores the full sampling sigma schedule under `model_options["transformer_options"]["sample_sigmas"]`.
- `comfy/samplers.py:310-326` merges model `transformer_options`, then writes `cond_or_uncond`, `uuids`, and current-step `sigmas` into the per-forward options.

## Node Output Contract

Every CacheModel node MUST return `("MODEL", "STRING",)` with `RETURN_NAMES = ("MODEL", "debug_info",)`.

The debug_info string contains the active policy, detected model family, and support status reason:

```
policy=teacache, model=flux-like-dit, Capability-compatible.
```

## Error Handling

| Situation | Behavior |
|-----------|----------|
| Unsupported model family | `RuntimeError("CacheForge: unsupported model type")` |
| Unsupported policy/model combination | `RuntimeError("CacheForge: {reason}")` |
| Missing source-verified model metadata | `supports()` returns False |
| Cache decision failure (bad shapes, NaN) | Fall back to compute, `logging.warning` |
| Device mismatch | Move cache tensors to input device |
| Optional dependency missing | `logging.warning`, node not registered |

Never silently pass through an unsupported combination.

## EXPERIMENTAL Flag Lifecycle

Policies with `experimental=True` get `NEEDS_CALIBRATION` status. This status is a product state — it means "capability-compatible but not yet calibrated for this model family." It does NOT block execution; nodes may still apply the policy with a warning in `debug_info`. The flag is removed when calibration passes for the target models.

## Validation

Run with:

```bash
python -m pytest
```

If pytest crashes in the local Python environment, report the exact command, exit code, and traceback. Smoke checks may supplement but not replace pytest unless a task explicitly allows it.

## Module File Map

| Module | Exports | Ownership |
|--------|---------|-----------|
| `cacheforge/__init__.py` | `CacheForgeRegistry`, `SupportStatus` | agent |
| `cacheforge/registry.py` | `CacheForgeRegistry` | agent |
| `cacheforge/adapters/base.py` | `ComfyModelAdapter`, model_config helpers, current built-in adapters | agent |
| `cacheforge/policies/base.py` | `CachePolicy`, interval core, current built-in policies | agent |
| `nodes/__init__.py` | Node mappings | agent/Codex |
| `nodes/cache_model.py` | `CacheModel` | agent/Codex |
| `web/js/cache_model.js` | Dynamic widgets | agent |
| `tests/test_registry.py` | Registry tests | agent |
| `tests/test_interval_policy.py` | Interval tests | agent |
| `tests/test_teacache_policy.py` | Teacache tests | agent |
