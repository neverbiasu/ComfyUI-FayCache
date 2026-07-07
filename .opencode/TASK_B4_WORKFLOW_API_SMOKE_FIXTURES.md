# OpenCode Task: B4 ComfyUI Workflow/API Smoke Fixtures

## Active Board Card

`docs/kanban.md` card B4: Add ComfyUI workflow/API smoke fixtures.

## Task

Add minimal ComfyUI workflow/API smoke fixtures and deterministic schema checks.

This task must not change runtime behavior. It should document and test that the
`CacheModel` node schema is fully backend-declared and does not rely on
JavaScript-only parameters.

## Required Reading

- `AGENTS.md`
- `docs/kanban.md`
- `docs/comfyui-custom-node-standards.md`
- `docs/harness.md`
- `nodes/cache_model.py`
- `nodes/__init__.py`
- root `__init__.py`

## Ownership

OpenCode may edit only:

- `examples/workflows/cacheforge_interval_smoke.json`
- `examples/workflows/cacheforge_teacache_smoke.json`
- `examples/workflows/README.md`
- `tests/test_comfyui_contracts.py`
- `docs/kanban.md`

Do not edit runtime code, node implementation, JavaScript, README, plan files,
or docs outside `docs/kanban.md`.

## Fixture Requirements

Add two small workflow/API-style JSON fixtures:

- `cacheforge_interval_smoke.json`
- `cacheforge_teacache_smoke.json`

They should be lightweight examples centered on `CacheForgeCacheModel`.
They do not need real checkpoints, KSampler graphs, prompts, images, or model
assets. They should make the CacheModel node schema inspectable and stable.

Each fixture must include enough structure to show:

- node class/type key is `CacheForgeCacheModel`
- `policy` is explicitly set (`interval` or `teacache`)
- all v1 backend parameters are represented:
  - `policy_strength`
  - `start_step`
  - `end_step`
  - `compute_interval`
  - `change_threshold`
  - `max_skip_steps`
- model input is represented as a link placeholder, not a model asset path.
- no generated images, model weights, benchmark outputs, or large binary data.

Prefer clear JSON over cleverness. If you include a metadata marker, use
`"cacheforge_fixture": true`.

## README Requirements

Create `examples/workflows/README.md` explaining:

- fixtures are smoke/schema examples, not runnable generation workflows
- they intentionally avoid model paths and assets
- backend declares all v1 parameters; JS may hide/show but does not define schema
- validation command(s)

## Test Requirements

Create `tests/test_comfyui_contracts.py` without importing ComfyUI.

Cover:

- root `__init__.py` exposes `NODE_CLASS_MAPPINGS`, `NODE_DISPLAY_NAME_MAPPINGS`,
  and `WEB_DIRECTORY == "./web"`.
- `CacheForgeCacheModel` exists in node mappings.
- `CacheModel.INPUT_TYPES()["required"]` declares every v1 parameter listed
  above, plus `model` and `policy`.
- `CacheModel.RETURN_TYPES == ("MODEL", "STRING")`.
- `CacheModel.RETURN_NAMES == ("MODEL", "debug_info")`.
- each workflow fixture parses as JSON and contains exactly one
  `CacheForgeCacheModel` fixture node.
- fixture widget/input values include all v1 parameters and the expected policy.
- fixture values are internally consistent with backend defaults/ranges where
  simple to check.

Use a direct `python tests/test_comfyui_contracts.py` runner like existing tests
because full pytest currently segfaults locally.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_comfyui_contracts.py
python tests/test_cache_model_runtime.py
python tests/test_interval_policy.py
python tests/test_model_adapters.py
```

If you try pytest and it segfaults, report the exact command and exit code.

## Kanban Update

If implementation and validation pass:

- Move B4 from Backlog to Done in `docs/kanban.md`.
- Add concise validation evidence.
- Update the Current Snapshot if needed.
- Add an Update Log entry.

If blocked:

- Move B4 to Blocked and state the blocker.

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
