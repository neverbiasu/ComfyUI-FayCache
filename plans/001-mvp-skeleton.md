# 001 MVP Skeleton Plan

## Goal

Create the minimal ComfyUI custom node project structure for ComfyUI-CacheForge without implementing real cache acceleration yet.

This iteration should make the repo executable, inspectable, and ready for the first OpenCode implementation task.

## Scope

OpenCode should create:

- Python package skeleton.
- ComfyUI node entrypoint.
- Registry and protocol stubs.
- Basic smoke tests.
- Development commands documented in README.

## Proposed Files

```text
__init__.py
pyproject.toml
cacheforge/
  __init__.py
  capabilities.py
  registry.py
  runtime.py
  adapters/
    __init__.py
    base.py
  policies/
    __init__.py
    base.py
nodes/
  __init__.py
  cache_model.py
  support_inspector.py
tests/
  test_registry.py
```

## API Sketch

```python
class ModelAdapter(Protocol):
    model_family: str
    capabilities: set[str]

    def supports(self, model: object) -> bool: ...
    def install(self, model: object, policy: "CachePolicy", config: dict) -> object: ...

class CachePolicy(Protocol):
    name: str
    required_capabilities: set[str]
    experimental: bool
```

Support statuses:

- `native`
- `adapter-compatible`
- `needs-calibration`
- `needs-port`
- `unsupported`

## Acceptance Criteria

- `python -m pytest` passes.
- Importing repo root as a ComfyUI custom node exposes `NODE_CLASS_MAPPINGS`.
- `CacheSupportInspector` can return a support table from registered stub adapters and policies.
- Unsupported combinations are explicit, not silent.
- No model weights, generated outputs, or large binaries are added.

## Constraints

- Keep implementation small and boring.
- Do not implement real FLUX/SDXL patching in this iteration.
- Do not vendor external repos.
- Do not add network-dependent tests.
- Do not mutate unrelated files outside this repo.

## Suggested OpenCode Task Prompt

Use `.opencode/TASK_TEMPLATE.md` and fill:

- Plan: `plans/001-mvp-skeleton.md`
- Task: implement the MVP skeleton exactly within the proposed files.
- Ownership: all files listed in this plan.
- Stop after tests pass and summarize changed files.
