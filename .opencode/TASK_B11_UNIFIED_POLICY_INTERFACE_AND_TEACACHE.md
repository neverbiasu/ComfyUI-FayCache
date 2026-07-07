# B11: Unified CacheModel Policy Interface + Real TeaCache FLUX Runtime

## Context

The user wants one unified ComfyUI node interface, not one node per cache method.

Current state:

- `CacheModel` exposes `policy=["interval", "teacache"]`.
- `interval` has a real full-model residual cache wrapper.
- `teacache` is still a pass-through wrapper.
- B7-B10 source intake cloned and reviewed TeaCache, ComfyUI-TeaCache,
  Comfy-WaveSpeed/FBCache, MagCache, EasyCache, and many other cache references.

This task should implement the next bounded runtime step:

1. Keep a single `CacheModel` node.
2. Expand the policy interface contract to include source-reviewed future
   policies (`fbcache`, `magcache`, `easycache`) without pretending they are
   implemented.
3. Implement real TeaCache FLUX-family residual caching through the existing
   ComfyUI wrapper path.

Do not create separate user-facing ComfyUI nodes for TeaCache/FBCache/MagCache/
EasyCache.

Do not use Explore/subagents.

## Read First

- `AGENTS.md`
- `docs/harness.md`
- `plans/cache-interface-design.md`
- `docs/teacache-flux-design.md`
- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`

Source anchors to inspect locally:

- `/tmp/cacheforge-references/cache-methods/TeaCache/TeaCache4FLUX/teacache_flux.py`
- `/tmp/cacheforge-references/comfyui-cache-integrations/ComfyUI-TeaCache/nodes.py`
- `/tmp/cacheforge-references/comfyui-cache-integrations/Comfy-WaveSpeed/fbcache_nodes.py`
- `/tmp/cacheforge-references/comfyui-cache-integrations/ComfyUI-WanVideoWrapper/cache_methods/nodes_cache.py`

## Design Contract

User-facing interface remains one node:

```text
CacheModel
  model: MODEL
  policy: interval / teacache / fbcache / magcache / easycache
  policy_strength: FLOAT
  start_step: INT
  end_step: INT
  compute_interval: INT
  change_threshold: FLOAT
  max_skip_steps: INT
```

Mapping:

| Upstream | CacheForge |
| --- | --- |
| TeaCache `rel_l1_thresh` | `change_threshold` |
| TeaCache coefficients | model-family preset in policy config |
| FBCache `residual_diff_threshold` | `change_threshold` |
| FBCache `max_consecutive_cache_hits` | `max_skip_steps` |
| FBCache `start/end` percent | not v1 UI; document as future percent mode |
| MagCache `magcache_thresh` | `change_threshold` |
| MagCache `magcache_K` | `max_skip_steps` |
| EasyCache `easycache_thresh` | `change_threshold` |

## Implementation Requirements

### 1. Policy Interface

Add policy classes or stubs for:

- `TeaCacheResidualPolicy` with real config.
- `FBCachePolicy` stub.
- `MagCachePolicy` stub.
- `EasyCachePolicy` stub.

Only `interval` and `teacache` should install real runtime behavior in this
task.

`fbcache`, `magcache`, and `easycache` should be accepted by the node selector
only if they produce clear product-state errors or `UNSUPPORTED` support-table
entries saying runtime is not implemented yet. Do not silently pass through.

### 2. TeaCache Runtime

Implement real TeaCache FLUX-family residual caching as source-grounded as
possible using ComfyUI wrapper API:

- Must use `model.clone()` from `CacheModel.apply()` only.
- Must install through `set_model_unet_function_wrapper()`.
- Must compose any previous wrapper.
- Must not monkey-patch `diffusion_model.forward`.
- Must store cache state per clone, not as class globals.
- Must fall back to compute with a warning/error state when TeaCache cannot
  safely inspect the model.

TeaCache behavior:

- Use `change_threshold` as `rel_l1_thresh`.
- If `change_threshold <= 0`, compute every call and do not skip.
- Use `policy_strength` only when `change_threshold` is missing/None in code
  paths; node currently always provides a float, so tests should cover direct
  threshold use.
- Use FLUX 5-coefficient preset from `docs/teacache-flux-design.md`.
- First step must compute.
- Last step should compute when total step count can be inferred.
- Respect `start_step`, `end_step`, and `max_skip_steps`.
- On compute, store residual as `output - input`.
- On skip, return `input + residual`.
- Reset on new sampling run using the same robust logic already used by
  interval cache.

Important practical constraint:

The current fake tests do not import ComfyUI or torch. Implement TeaCache in a
testable way with fake tensor-like objects. If exact FLUX modulated input cannot
be obtained from fake/unknown model objects, provide a small adapter helper that:

- Uses a source-grounded FLUX block/modulation path when available.
- Falls back to a deterministic proxy signal from `input` or `timestep` only in
  tests or when real hook is unavailable, while marking debug/error state.

Do not claim calibrated native FLUX support in docs/debug output until real
ComfyUI FLUX verification exists. `teacache` may remain `NEEDS_CALIBRATION`
while executing.

### 3. Capabilities

Add capabilities only if needed, but keep the architecture:

```text
CacheModel -> ComfyModelAdapter -> capability registry -> CachePolicy -> patched MODEL
```

FBCache should require something like `first-block-residual` or
`transformer-block-hook` if you introduce it. MagCache/EasyCache should declare
capabilities that make support-table limitations explicit.

### 4. Tests

Add/extend direct tests without ComfyUI import:

- `CacheModel.INPUT_TYPES()` includes policy options:
  `interval`, `teacache`, `fbcache`, `magcache`, `easycache`.
- `resolve_cache_policy()` resolves the new policies.
- `fbcache`/`magcache`/`easycache` do not silently install pass-through runtime.
- TeaCache FLUX-family support returns `NEEDS_CALIBRATION`, not unsupported.
- TeaCache wrapper:
  - computes first call,
  - stores residual,
  - can skip a later call when change signal is below threshold,
  - respects `max_skip_steps`,
  - respects `start_step` / `end_step`,
  - composes previous wrappers on compute,
  - does not call `apply_model` on skip,
  - resets on new run,
  - falls back to compute if residual reconstruction fails.

Keep tests deterministic and fake-object based.

### 5. Docs

Update:

- `plans/cache-interface-design.md`
- `docs/harness.md` if the capability contract changes.
- `docs/kanban.md` move B11 to Done or Review depending on validation.

Do not edit source provenance unless new source facts are added.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_cache_model_runtime.py
python tests/test_interval_policy.py
python tests/test_model_adapters.py
python tests/test_registry.py
python tests/test_comfyui_contracts.py
```

If full `python -m pytest` segfaults, do not use it as a blocker; report the
known local pytest crash and the direct test results.

## Final Report

Report:

- Files changed.
- Runtime behavior added.
- Which policies are real vs schema/support only.
- Validation results.
- Any source-grounding or ComfyUI-FLUX verification gaps.
