# B12: ComfyUI Real Smoke Harness and Acceptance Reports

## Context

The user raised the acceptance bar: final acceptance requires real ComfyUI
workflow execution, not only fake-object/direct unit tests.

B11 implemented:

- Unified `CacheModel` policy schema:
  `interval`, `teacache`, `fbcache`, `magcache`, `easycache`.
- Real TeaCache residual-cache wrapper with direct tests.
- FBCache/MagCache/EasyCache schema-only unsupported states.

But B11 is not final acceptance. This task builds the real ComfyUI smoke
harness and report structure.

Do not use Explore/subagents.

## Read First

- `AGENTS.md`
- `docs/acceptance.md`
- `docs/harness.md`
- `docs/teacache-flux-design.md`
- `examples/workflows/README.md`
- `docs/kanban.md`

## Scope

Create a lightweight real-smoke harness that can run against a local ComfyUI
checkout and a user-provided checkpoint path.

The harness must not require committing model weights, generated images, or
large logs.

## Requirements

### 1. Acceptance Report Directory

Create:

```text
docs/validation-reports/
```

Add a README explaining:

- what evidence belongs there,
- what artifacts must never be committed,
- how to record ComfyUI commit, device, checkpoint family, policy, seed,
  workflow path, result, compute/skip counts, and blockers.

### 2. Real Smoke Script

Add a small script under an appropriate path such as:

```text
scripts/comfyui_real_smoke.py
```

The script should be safe by default and accept arguments such as:

- `--comfyui-root`
- `--custom-node-root`
- `--checkpoint`
- `--policy`
- `--workflow`
- `--output-report`
- `--dry-run`

Minimum useful behavior:

- In dry-run mode, validate paths and print the planned checks.
- In real mode, fail clearly if ComfyUI root, checkpoint, or workflow is
  missing.
- The script may either:
  - call a running ComfyUI API, or
  - prepare a reproducible command/instructions for launching ComfyUI and
    submitting the workflow.

Keep the implementation lightweight. If real API submission is too large for
this task, document the missing step explicitly and keep the harness ready for
the next implementation slice.

### 3. Workflow Fixtures

Keep existing schema-only fixtures.

Add real-smoke workflow templates only if they do not include asset paths or
large data. Use placeholders and document required substitutions.

### 4. Instrumentation Plan

Document how Gate D will count:

- baseline forward calls,
- cached compute calls,
- cached skip calls,
- fallback calls,
- reset events.

If code changes are needed to expose counts in `debug_info` or cache state,
make the smallest safe change and add direct tests.

### 5. Kanban

Update `docs/kanban.md`:

- Add B12 to In Progress while working.
- Move to Done only if the harness/report docs exist and direct validation
  passes.
- Do not mark Gate B/C/D/E complete unless an actual real ComfyUI run happened.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests scripts
python tests/test_cache_model_runtime.py
python tests/test_teacache_policy.py
python tests/test_comfyui_contracts.py
```

If `python -m pytest` hangs or crashes in this local environment, report it as
known environment issue and rely on direct runners for this task.

## Final Report

Report:

- Files changed.
- Whether any real ComfyUI run was actually performed.
- If not performed, exactly what remains needed: checkpoint path, running API,
  GPU/device, workflow template, etc.
- Validation result.
