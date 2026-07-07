# CacheForge Instrumentation Plan — Gate D Counting

## Purpose

Gate D requires verifiable acceleration evidence:
`baseline_forward_calls > cached_forward_calls` and `cached_skip_count > 0`.

This document defines how each count is tracked, exposed, and validated.

## Counter Definitions

Every cache wrapper (interval and teacache) maintains a `_state` dict on the
wrapper closure and optionally exposes it on `diffusion_model.cacheforge_cache_state`.

| Counter | Key in `_state` | When Incremented |
|---------|-----------------|------------------|
| Baseline forward calls | `compute_count` | Every time `apply_model` is called through the wrapper (including fallback after reconstruction failure). This is the "expensive model path" call count. |
| Cached skip calls | `skip_count` | Every time the wrapper reconstructs output from cached residual without calling `apply_model`. |
| Fallback count | `fallback_count` | Every time skip path raises an exception (bad shapes, device mismatch) and falls back to `apply_model`. Incremented *in addition to* the `compute_count` that the fallback also triggers. |
| Reset events | `reset_count` | Every time new-run detection fires (timestep matches `sample_sigmas[0]`), clearing residual and resetting step counter. |

## How Baseline Is Recorded

Baseline runs (no CacheForge) do not go through a CacheForge wrapper, so they
have no counter. Two approaches:

1. **Instrumented baseline**: Run the workflow with `CacheModel(policy="interval", max_skip_steps=0, compute_interval=1)`. This produces a wrapper that *never skips* — `compute_count` on every step equals total forward calls.

2. **External counter**: During real ComfyUI runs, the baseline workflow has no
   CacheModel node. The total forward calls equal the number of diffusion steps,
   which can be computed from the KSampler's `steps` parameter (or from
   `len(sample_sigmas) - 1` in the wrapper).

For smoke validation, approach 2 (analytical baseline) is sufficient:
`baseline_forward_calls = steps`. The cached run's `compute_count` must be
strictly less than `steps`.

## Cache State Exposure

The wrapper state is accessible at runtime via:

```python
diffusion_model = cloned.model.diffusion_model
state = diffusion_model.cacheforge_cache_state
# state == {
#     "compute_count": 8,
#     "skip_count": 12,
#     "fallback_count": 0,
#     "reset_count": 1,
#     "residual": <tensor or None>,
#     "step_counter": 20,
#     "error": None,
# }
```

If no `diffusion_model` exists on the model, the state is closure-local and not
directly inspectable from outside the wrapper. In that case, the counts appear in
`debug_info` only if the node is updated to include them.

## Gate D Acceptance Criteria

```text
baseline_forward_calls > cached_forward_calls
cached_skip_count > 0
fallback_count == 0 for the accepted smoke workflow
reset_count == 1 (exactly one reset across two consecutive runs)
```

## Next Steps

To integrate into `debug_info` display, update `nodes/cache_model.py` to read
counters from `cloned.model.diffusion_model.cacheforge_cache_state` after the
workflow completes and include them in the debug string. This requires the
wrapper to survive beyond the single forward call — currently the wrapper state
persists on the diffusion_model object for the lifetime of the model clone.

For v1, the simplest integration point is a follow-up `CacheInspector` node or a
`debug_info` extension in a future task.
