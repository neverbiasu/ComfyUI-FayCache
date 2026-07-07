# CacheForge Acceptance Gates

This document defines the bar for calling CacheForge production-ready.
Direct unit tests are necessary, but they are not the final acceptance line.

## Gate A: Static and Contract Validation

Required for every implementation task:

- Python files compile:
  `python -m compileall cacheforge nodes tests`
- Direct fake-object tests pass without importing ComfyUI:
  - `python tests/test_cache_model_runtime.py`
  - `python tests/test_interval_policy.py`
  - `python tests/test_model_adapters.py`
  - `python tests/test_registry.py`
  - `python tests/test_comfyui_contracts.py`
  - policy-specific tests such as `python tests/test_teacache_policy.py`
- ComfyUI node schema fixtures parse and match backend `INPUT_TYPES`.
- Unsupported policy/model combinations fail loudly with a reason.

Passing Gate A means "code contract is coherent", not "the node is accepted".

## Gate B: ComfyUI Import and Node Registration

Required before any runtime claim:

- Install or symlink this repo into a real ComfyUI `custom_nodes` directory.
- Start ComfyUI without import errors.
- Confirm `CacheForgeCacheModel` appears in `NODE_CLASS_MAPPINGS`.
- Confirm browser/API mode sees the same policy dropdown:
  `interval`, `teacache`, `fbcache`, `magcache`, `easycache`.
- Confirm FBCache/MagCache/EasyCache surface clear unsupported states instead
  of pass-through behavior.

Evidence to record:

- ComfyUI commit hash.
- Python version.
- GPU/CPU device.
- Startup log excerpt.
- Node registration output or API response.

## Gate C: Real Workflow Smoke

Required before calling a policy "works in ComfyUI":

- Run a real ComfyUI workflow with an actual model checkpoint.
- Run a baseline workflow without CacheForge.
- Run the same workflow with `CacheModel(policy=...)`.
- Use a fixed seed and identical sampler settings.
- Verify the workflow completes and writes output.
- Verify there are no exceptions, NaNs, device mismatch errors, or memory leaks
  across two consecutive runs.
- Capture `debug_info` from the node.

Artifacts must not be committed:

- model weights
- generated images
- benchmark output directories
- large logs

Store only a small text report under `docs/validation-reports/` or an
equivalent lightweight path.

For AutoDL/SeeTaCloud runs, follow `docs/autodl-validation-runbook.md`.

## Gate D: Acceleration Evidence

Required before claiming acceleration:

- Instrument the patched model path to count compute vs skip calls.
- Baseline compute count must be recorded.
- Cached run must show fewer expensive model/block calls than baseline.
- The cache policy must report skip decisions and fallback decisions.
- At least one repeated run must reset cache state correctly.

Minimum acceptance:

```text
baseline_forward_calls > cached_forward_calls
cached_skip_count > 0
fallback_count == 0 for the accepted smoke workflow
```

For TeaCache specifically:

- Validate that the signal used for accumulated relative-L1 is the intended
  ComfyUI FLUX modulated input, not only the current proxy signal.
- Until that hook is verified, TeaCache remains `NEEDS_CALIBRATION`.

## Gate E: Quality Sanity

Required before calling a policy usable:

- Generated output exists and decodes successfully.
- Conservative settings produce visually plausible output.
- Aggressive settings may be experimental, but failures must be documented.
- Compare baseline vs cached output with at least one lightweight metric or
  reviewer note. This is not a benchmark paper; it is a smoke-level guardrail.

## Gate F: Release Readiness

Required before "professional custom node" status:

- `pyproject.toml` and package metadata are valid.
- Example workflows include real runnable variants and schema-only variants.
- README lists supported policies with status labels:
  `implemented`, `needs-calibration`, `schema-only`, `unsupported`.
- Known limitations are visible in docs and debug output.
- No external code is vendored without license review.
- No model weights, generated images, or benchmark artifacts are committed.

## Current Status

As of 2026-07-06 (updated B12):

- Gate A: passing via direct test runners.
- Gate B: not yet performed.
- Gate C: not yet performed.
- Gate D: not yet performed (counters are instrumented; see `docs/instrumentation-plan.md`).
- Gate E: not yet performed.
- Gate F: not yet complete.

B12 provides the harness (`scripts/comfyui_real_smoke.py`), report structure
(`docs/validation-reports/`), instrumentation plan, and cache wrapper counters.
All Gate B/C/D/E remain gated on a real ComfyUI checkout, user-provided
checkpoint, and actual workflow execution.
