# OpenCode Task: B1 Model Compatibility Layer

## Active Board Card

`docs/kanban.md` card B1: Implement source-grounded model compatibility layer.

## Task

Implement the minimal source-grounded Comfy model compatibility layer.

This is a runtime implementation task, but it is intentionally narrow. Do not implement real model patching or cache policy behavior.

## Required Reading

- `AGENTS.md`
- `docs/kanban.md`
- `docs/harness.md`
- `docs/architecture.md`
- `docs/design.md`
- `plans/002-source-grounded-comfyui-contract.md`

## Source Contract

Use the source findings already recorded in docs:

- ComfyUI stores the selected config on `ModelPatcher.model.model_config`.
- The node input variable named `model` is a `ModelPatcher`, so the path is `model.model.model_config`.
- Do not scan checkpoint state dicts in CacheForge runtime.
- Do not infer the primary family from `diffusion_model` attributes.

## Ownership

OpenCode may edit only:

- `cacheforge/adapters/base.py`
- `cacheforge/adapters/__init__.py`
- `cacheforge/registry.py`
- `tests/test_model_adapters.py`
- `docs/kanban.md`

Do not edit node runtime, policy runtime, docs outside `docs/kanban.md`, or plan files in this task.

## Implementation Requirements

- Add helper(s) to extract `model.model.model_config`.
- Resolve at least these fake/source-verified config class names:
  - `Flux` -> `flux-like-dit`
  - `HunyuanVideo` -> `flux-like-dit`
  - `WAN21_T2V` -> `flux-like-dit`
  - `SDXL` -> `sdxl-unet`
  - `SDXLRefiner` -> `sdxl-unet`
- `FluxLikeDiTAdapter.supports(model)` and `SDXLUNetAdapter.supports(model)` should use that resolver.
- Add a registry helper only if needed by tests or the next CacheModel task.
- Keep `install()` unimplemented.
- Do not claim native support.

## Tests

Create `tests/test_model_adapters.py` with fake `ModelPatcher` / fake `BaseModel` objects. No ComfyUI import is allowed.

Test:

- FLUX-like config class resolves to `flux-like-dit`.
- WAN/Hunyuan config classes resolve to `flux-like-dit`.
- SDXL config class resolves to `sdxl-unet`.
- Unknown config returns unsupported.
- Missing `model.model.model_config` returns unsupported.
- Registry can resolve an adapter for a supported fake model if a helper is added.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
```

Also run targeted smoke tests manually if `python -m pytest` still segfaults in this local environment.

## Kanban Update

If implementation and validation pass:

- Move B1 from Backlog to Done in `docs/kanban.md`.
- Add validation evidence.

If blocked:

- Move B1 to Blocked and state the blocker.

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
