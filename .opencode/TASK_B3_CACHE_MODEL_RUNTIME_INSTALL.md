# OpenCode Task: B3 CacheModel Runtime Install Path

## Active Board Card

`docs/kanban.md` card B3: Implement CacheModel runtime install path.

## Task

Implement the first source-grounded `CacheModel` runtime install path.

This task proves the ComfyUI patching path without implementing real residual
skip/reuse behavior yet. It should install a pass-through wrapper that composes
with any existing ComfyUI model wrapper and returns a cloned MODEL plus debug
info.

## Required Reading

- `AGENTS.md`
- `docs/kanban.md`
- `docs/harness.md`
- `docs/architecture.md`
- `docs/design.md`
- `plans/cache-interface-design.md`
- `.opencode/TASK_B1_MODEL_COMPATIBILITY_LAYER.md`
- `.opencode/TASK_B2_INTERVAL_POLICY_CORE.md`

## Source Contract

Use the corrected source-grounded wrapper contract:

- `CacheModel.apply()` must call `model.clone()` exactly once before install.
- The node input named `model` is a ComfyUI `ModelPatcher`.
- Model family detection uses `model.model.model_config`.
- `set_model_unet_function_wrapper()` is a single wrapper slot.
- ComfyUI invokes wrappers as:

```python
model_function_wrapper(model.apply_model, {
    "input": input_x,
    "timestep": timestep_,
    "c": c,
    "cond_or_uncond": cond_or_uncond,
})
```

- Merged `transformer_options` are at `args["c"]["transformer_options"]`.
- If there is an existing wrapper, CacheForge must explicitly compose it.

## Ownership

OpenCode may edit only:

- `cacheforge/adapters/base.py`
- `cacheforge/adapters/__init__.py`
- `cacheforge/policies/base.py`
- `cacheforge/policies/__init__.py`
- `cacheforge/registry.py`
- `cacheforge/runtime.py`
- `nodes/cache_model.py`
- `tests/test_cache_model_runtime.py`
- `docs/kanban.md`

Do not edit JavaScript, README, plan files, or docs outside `docs/kanban.md`.

## Implementation Requirements

- Keep current file layout. Do not create `cacheforge/adapters/flux.py`,
  `cacheforge/adapters/sdxl_unet.py`, `cacheforge/policies/interval.py`, or
  `cacheforge/policies/teacache.py` in this task.
- Add policy construction for at least:
  - UI policy `"interval"` -> `GenericIntervalCachePolicy(IntervalPolicyConfig(...))`
  - UI policy `"teacache"` -> `TeaCacheResidualPolicy()` stub
- `CacheModel.apply()` should:
  1. Clone the incoming model exactly once.
  2. Resolve adapter with the default registry.
  3. Resolve/build the requested policy.
  4. Check support with the registry.
  5. Raise clear `RuntimeError` for unsupported model family or unsupported
     policy/model combination.
  6. Install through the adapter on the clone.
  7. Return `(cloned_model, debug_info)`.
- Adapter `install()` should be implemented enough to set a pass-through
  wrapper on the clone.
- The pass-through wrapper must:
  - Accept `(apply_model, args)`.
  - Call the previous wrapper if one existed before install.
  - Otherwise call `apply_model(args["input"], args["timestep"], **args["c"])`.
  - Not implement residual skip/reuse yet.
  - Not register hooks on every forward call.
- Debug info should include at least:
  - selected UI policy
  - policy implementation name
  - adapter/model family
  - support status or reason
  - a phrase such as `pass-through wrapper installed`
- Do not claim native acceleration or calibrated TeaCache support.

## Tests

Create `tests/test_cache_model_runtime.py` with fake ComfyUI objects. Do not
import ComfyUI.

Cover:

- `CacheModel.apply(... policy="interval" ...)` clones exactly once and returns
  the clone, not the original.
- Supported fake FLUX-like and SDXL models work for interval.
- Unsupported model family raises a clear `RuntimeError`.
- Unsupported policy/model combination, for example SDXL + `teacache`, raises a
  clear `RuntimeError`.
- The installed wrapper calls an existing previous wrapper when present.
- The installed wrapper calls `apply_model(input, timestep, **c)` when no
  previous wrapper exists.
- Debug info contains policy, model family, and pass-through wording.
- Invalid interval parameters surface as `ValueError` from policy config.

Use fake config class names matching B1 tests (`Flux`, `SDXL`,
`UnknownModelConfig`).

Use a direct `python tests/test_cache_model_runtime.py` runner like the existing
tests because full pytest currently segfaults locally.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_cache_model_runtime.py
python tests/test_interval_policy.py
python tests/test_model_adapters.py
```

If you also try pytest and it segfaults, report the exact command and exit code.

## Kanban Update

If implementation and validation pass:

- Move B3 from Backlog to Done in `docs/kanban.md`.
- Add concise validation evidence.
- Update the Current Snapshot if needed.
- Add an Update Log entry.

If blocked:

- Move B3 to Blocked and state the blocker.

## Final Report

```text
Summary:
- ...

Changed files:
- ...

Validation:
- ...

Notes / blockers:
- ...
```
