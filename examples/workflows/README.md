# CacheForge Workflow Fixtures

These JSON files are **smoke / schema fixtures** — not runnable generation workflows.

## Purpose

Each fixture shows the `CacheForgeCacheModel` node schema with a specific cache
policy. They serve as stable, inspectable snapshots of the v1 parameter contract.

- `cacheforge_interval_smoke.json` — interval policy
- `cacheforge_teacache_smoke.json` — TeaCache residual policy

## What they contain

- A placeholder `CheckpointLoaderSimple` node (no real model asset path).
- A single `CacheForgeCacheModel` node with all v1 backend parameters set.
- A link connecting the placeholder model output to the CacheModel input.
- No KSampler, prompts, images, VAE decoding, or generation graph.

## Why no assets

The backend declares every v1 parameter in `INPUT_TYPES`. JavaScript may
hide/show widgets for a policy, but it must not define the only copy of a
parameter schema. These fixtures test that the backend schema is the source
of truth.

## Validation

```bash
# Check that all .py files compile
python -m compileall cacheforge nodes tests

# Run the node-contract tests (no ComfyUI import needed)
python tests/test_comfyui_contracts.py

# Run existing runtime tests
python tests/test_cache_model_runtime.py
python tests/test_interval_policy.py
python tests/test_model_adapters.py
```
