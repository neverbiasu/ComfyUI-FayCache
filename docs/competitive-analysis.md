# CacheForge Competitive Analysis

## Study Set

Seven repositories were analyzed for patterns, anti-patterns, and design strategies:

| Repo | Stars | Focus | Key Files |
|------|-------|-------|-----------|
| ComfyUI-TeaCache | ~500 | TeaCache residual caching for FLUX | `teacache.py`, `__init__.py` |
| ComfyUI-GGUF | ~200 | GGUF model loading with ModelPatcher | `model_management.py`, nodes |
| rgthree-comgy | ~500 | Flexible InputTypes, JS node hierarchy | `rgthree/types.py`, web/ext |
| controlnet_aux | ~800 | Lazy imports, INPUT enum, optional deps | `__init__.py`, `node_wrappers/` |
| WanVideoWrapper | ~200 | EXPERIMENTAL flag, deferred fallback | `nodes.py`, `__init__.py` |
| Comfy-Org/rfcs | N/A | Official node standards RFC | `*.md` files |
| Comfy-Org/docs | N/A | Official API docs | Example node |

## Adoption Patterns by Repo

| Aspect | TeaCache | GGUF | rgthree | controlnet_aux | WanVideo | RFCs | CacheForge |
|--------|----------|------|---------|----------------|----------|------|------------|
| model.clone() | ❌ | ✅ | N/A | N/A | N/A | ✅ | ✅ |
| set_model_unet_function_wrapper | ❌ (monkey-patch) | ✅ | N/A | N/A | N/A | ✅ | ✅ |
| ComfyUI model_config detection | N/A | ✅ | N/A | N/A | N/A | N/A | ✅ pending source review |
| Dynamic widget per policy | ❌ | ❌ | ❌ | N/A | ✅ (basic) | N/A | ✅ |
| EXPERIMENTAL lifecycle | N/A | N/A | N/A | N/A | ✅ (ad-hoc) | ✅ (proposed) | ✅ |
| Per-block forward hooks | ✅ | N/A | N/A | N/A | N/A | N/A | ✅ |
| Accumulated distance | ✅ | N/A | N/A | N/A | N/A | N/A | ✅ |
| Support matrix algorithm | N/A | N/A | N/A | N/A | N/A | N/A | ✅ |

## Anti-Patterns to Avoid (Found in Repos)

### 1. Direct monkey-patching (TeaCache)

TeaCache replaces `diffusion_model.forward` directly with `unittest.mock.patch.multiple`:

```python
# TeaCache — breaks composability
with patch.multiple(diffusion_model, forward=patched_forward):
    yield
```

This breaks when ControlNet, LoRA, or other nodes also need to wrap the forward pass. ComfyUI provides `set_model_unet_function_wrapper()` for this purpose. **CacheForge must use the wrapper API.**

### 2. Parallel architecture detection

GGUF-style key scanning can work for specialized loaders:

```python
for key in state_dict:
    if "double_blocks" in key:
        architecture = "flux"
```

CacheForge should not invent a parallel runtime detection path until current ComfyUI source is reviewed. ComfyUI already detects model configuration while loading checkpoints; CacheForge should use `model.model_config` or the source-verified equivalent as the primary detection surface.

### 3. Node overload with monolithic config (TeaCache, WanVideo)

TeaCache's single function accepts 10+ keyword arguments:

```python
def teacache_model_patch(model, timestep, step, total_step, ...)  # 15+ params
```

This makes the interface hard to extend. CacheForge separates policy config from the node, using dynamic widgets so the user only sees relevant parameters.

### 4. Silent unsupported pass-through (some nodes)

Some nodes return the model unmodified on unsupported input. This is dangerous because the user thinks caching is active. **CacheForge: always raise `RuntimeError` on unsupported combinations.**

### 5. Global mutable state (anti-pattern in some repos)

Storing cache state on module-level dicts creates memory leaks and cross-sampling contamination. **CacheForge: state lives on the model clone's `diffusion_model` attribute, naturally garbage-collected.**

## Key Strengths CacheForge Should Maintain

### From ComfyUI-GGUF
- **ModelPatcher lifecycle understanding**: `clone()` before modification, proper cleanup
- **Two-tier node approach**: basic (policy + strength) vs advanced (full control)

### From rgthree-comfy
- **Flexible input patterns**: `AnyType("*")` for future-proof input ports
- **JS extension quality**: focused, scoped, well-guarded

### From WanVideoWrapper
- **EXPERIMENTAL flag**: honest about calibration state, not hiding limitations
- **Lazy imports**: optional dependency handling without breaking core

### From Comfy-Org/rfcs
- **`RETURN_NAMES` standard**: mandatory for multi-output nodes
- **`DESCRIPTION` class attribute**: tooltip text for users
- **EXPERIMENTAL/DEPRECATED**: class-level lifecycle metadata

### From controlnet_aux
- **Module-level try/except**: one module failing doesn't break the whole package
- **INPUT enum pattern**: clean separation of input metadata

## Competitive Position

### What CacheForge Does That No One Else Does

| Feature | CacheForge | TeaCache | Other |
|---------|------------|----------|-------|
| Multi-model detection (model_config) | ✅ pending source review | FLUX-only | SD-only |
| Capability-based registry | ✅ | ❌ | ❌ |
| Policy/adapter separation | ✅ | ❌ | ❌ |
| Support matrix algorithm | ✅ | ❌ | ❌ |
| Dynamic policy widgets | ✅ | ❌ | ❌ |
| ComfyUI wrapper API (composable) | ✅ | ❌ | varies |
| Explicit state lifecycle | ✅ | basic | ❌ |

### Adjacent Space

- **TeaCache official**: Research-first, single-model, monkey-patch based. CacheForge's teacache policy is a reimplementation using ComfyUI-correct patterns.
- **AnimateDiff**: Cache-like but for motion module, not sampling step skip. Their node chaining pattern (Load→Configure→Apply via custom types) is the right approach for when CacheForge needs config nodes in later phases.
- **Interval baseline (general)**: CacheForge's interval policy is an engineering
  baseline for lifecycle/performance testing, not a paper-backed cache method.

### Risk Map

| Risk | Severity | Mitigation |
|------|----------|------------|
| New model releases break detection | High | Follow ComfyUI `model_config` contract; add source-grounded fixtures/tests |
| ComfyUI changes `set_model_unet_function_wrapper` | Medium | Abstract install behind adapter.install(); swap implementation |
| Performance worse than TeaCache due to wrapper overhead | Low | Wrapper overhead is negligible vs. model forward pass; measure during calibration |
| Users train without resetting cache state | Medium | Enforce reset at step 0; log warning if cache_state persists across samplings |

## Calibration & Timing Targets

TeaCache targets must be grounded in the TeaCache paper/project. Interval targets
are CacheForge benchmark hypotheses only and must not be presented as paper
claims.

| Model | Method | Target Speedup | Target Quality Loss |
|-------|--------|----------------|---------------------|
| FLUX.1-dev | teacache (rel_l1=0.15) | paper/project-derived starting point | needs CacheForge calibration |
| SDXL | interval baseline (N=3) | project benchmark hypothesis | visual inspection plus metrics |
| HunyuanVideo | teacache (tuned) | paper/project-derived starting point | needs CacheForge calibration |

Calibration = finding the `change_threshold` (teacache) or `compute_interval` (interval) that hits these targets for each model.
