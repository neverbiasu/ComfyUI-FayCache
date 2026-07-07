# OpenCode Task: B6 Real Interval Cache MVP

## Active Board Card

New card: B6 Real interval cache acceleration MVP.

## Task

Implement the first real cache acceleration path: **generic interval full-model
residual reuse**.

This task should make `policy="interval"` actually skip model forward calls
inside the ComfyUI wrapper. Do not implement TeaCache runtime behavior in this
task.

## Required Reading

- `AGENTS.md`
- `docs/kanban.md`
- `docs/harness.md`
- `docs/architecture.md`
- `docs/design.md`
- `plans/cache-interface-design.md`
- `nodes/cache_model.py`
- `cacheforge/adapters/base.py`
- `cacheforge/policies/base.py`
- `tests/test_cache_model_runtime.py`
- `tests/test_interval_policy.py`

## Ownership

OpenCode may edit only:

- `cacheforge/adapters/base.py`
- `cacheforge/policies/base.py`
- `cacheforge/runtime.py`
- `nodes/cache_model.py`
- `tests/test_cache_model_runtime.py`
- `tests/test_interval_policy.py`
- `tests/test_registry.py`
- `docs/kanban.md`

Do not edit examples, JavaScript, README, pyproject, docs outside `docs/kanban.md`,
or TeaCache design docs. Do not implement TeaCache residual logic.

## Implementation Requirements

### Scope

- Implement real acceleration only for `GenericIntervalCachePolicy`.
- `TeaCacheResidualPolicy` must remain experimental/pass-through for runtime.
- The implementation may cache the **full model output residual**:
  - compute step: `output = original_model(input, timestep, **c)`;
    `cached_residual = output - input`
  - skip step: `output = input + cached_residual`
- This is an MVP baseline, not calibrated quality-preserving TeaCache.

### Policy/config contract

- The adapter currently receives only `config: dict`; add enough metadata so it
  can distinguish interval from teacache.
- Prefer adding `"policy": self.name` to policy `config` dictionaries, or adding
  it in `CacheModel.apply()` before `adapter.install(...)`.
- Keep compatibility with existing tests and direct fake objects.

### Wrapper behavior

For `policy == "generic-interval-cache"`:

- The installed wrapper must accept ComfyUI's real signature:
  `wrapper(apply_model, args)`.
- Compose existing wrapper for compute steps:
  - if `previous_wrapper` exists, compute path calls
    `previous_wrapper(apply_model, args)`.
  - otherwise compute path calls
    `apply_model(args["input"], args["timestep"], **args["c"])`.
- Skip path must not call `apply_model` or the previous wrapper.
- State must be per installed clone, not global/class-level.
- Prefer storing state on `model.model.diffusion_model.cacheforge_cache_state`
  when `model.model.diffusion_model` exists. A closure-local state fallback is
  acceptable for fake tests, but real ComfyUI path should use the diffusion
  object.
- Reset state when a new sampling run starts. Use best-effort source-grounded
  step detection:
  - `args["c"]["transformer_options"]["sample_sigmas"]` is the full schedule.
  - `args["c"]["transformer_options"]["sigmas"]` / `args["timestep"]` is the
    current timestep.
  - If exact index matching is not available in tests, support a deterministic
    fallback counter.
- Use `GenericIntervalCachePolicy.should_compute`, `record_compute`,
  `record_skip`, and `reset` instead of duplicating policy decision rules.
- Before the first residual exists, always compute even if the policy would skip.
- If residual math fails (for example unsupported object type), fall back to
  compute and keep the error visible in state/debug if simple. Do not silently
  claim a skip happened.

### Debug info

- For interval, debug_info should indicate real interval cache is installed, not
  just pass-through.
- For teacache, debug_info should still make clear it is not implemented as a
  real runtime cache yet, or remains pass-through/needs calibration.

## Tests

Extend `tests/test_cache_model_runtime.py` with fake ComfyUI objects. Do not
import ComfyUI.

Cover at minimum:

- `interval` wrapper computes on first call and stores residual.
- With `compute_interval=2`, second call skips and does **not** call
  `apply_model`; output is `input + cached_residual`.
- Third call computes again.
- `max_skip_steps=0` computes every step.
- `start_step` and `end_step` outside active window compute and do not consume
  skip budget.
- Existing previous wrapper is invoked on compute, not invoked on skip.
- A new run / step 0 resets state and computes.
- `teacache` runtime remains pass-through / not real cache.
- Debug info differentiates interval cache from pass-through.

Fake inputs may use numbers or tiny objects that implement `+` and `-`; tensors
are not required. If using numbers, keep tests explicit about expected residual.

If useful, add small focused tests in `tests/test_interval_policy.py`, but do not
duplicate the whole state-machine suite.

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

If you try pytest and it segfaults, report the exact command and exit code.

## Kanban Update

If implementation and validation pass:

- Add B6 to Done in `docs/kanban.md` with evidence.
- Update Current Snapshot.
- Add an Update Log entry.

If blocked:

- Add B6 to Blocked and state the blocker.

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
