# OpenCode Task: B2 Interval Policy Core

## Active Board Card

`docs/kanban.md` card B2: Implement interval policy core.

## Task

Implement the minimal pure-Python generic interval cache policy core.

This is intentionally a policy/state-machine task. Do not install wrappers on
ComfyUI models and do not implement `CacheModel` runtime patching.

## Required Reading

- `AGENTS.md`
- `docs/kanban.md`
- `docs/harness.md`
- `docs/architecture.md`
- `docs/design.md`
- `plans/cache-interface-design.md`
- `plans/000-roadmap.md`

## Ownership

OpenCode may edit only:

- `cacheforge/policies/base.py`
- `cacheforge/policies/__init__.py`
- `tests/test_interval_policy.py`
- `docs/kanban.md`

Do not edit adapters, registry, nodes, JavaScript, README, plan files, or docs
outside `docs/kanban.md` in this task.

## Required Cleanup

Before or during B2, fix the B1 Kanban evidence count from `18 tests` to
`21 tests`, because Codex review validated `python tests/test_model_adapters.py`
as 21/21 passing.

## Implementation Requirements

Add a small deterministic interval policy core that can be used later by the
runtime wrapper.

Suggested names are acceptable, but keep them clear and boring:

- `IntervalPolicyConfig`
- `IntervalDecision`
- `IntervalPolicyState`
- `GenericIntervalCachePolicy.should_compute(step_index, total_steps=None)`
- `GenericIntervalCachePolicy.record_compute(step_index)`
- `GenericIntervalCachePolicy.record_skip(step_index)`
- `GenericIntervalCachePolicy.reset()`

Semantics:

- First eligible step computes.
- Steps before `start_step` always compute and must not consume interval skip
  budget.
- `end_step == -1` means no end gate.
- Steps after `end_step` always compute and must not consume interval skip
  budget.
- Within the active window, compute at least every `compute_interval` steps.
- `max_skip_steps` caps consecutive skips even if `compute_interval` is larger.
- `compute_interval < 1`, `max_skip_steps < 0`, `start_step < 0`, or
  `end_step < -1` should raise `ValueError`.
- If `end_step != -1` and `end_step < start_step`, raise `ValueError`.
- Decisions should include at least a boolean `compute` and a short `reason`.
- Keep `required_capabilities={"residual-stream"}` and `experimental=False`.
- Do not inspect model classes, adapters, ComfyUI objects, tensors, or state
  dicts from this policy.

If an equivalent API is cleaner after reading the existing code, use it, but
cover the semantics above with tests.

## Tests

Create `tests/test_interval_policy.py`.

Tests must not import ComfyUI. Cover:

- Config validation errors.
- First active step computes.
- Before/after active window always computes.
- `end_step == -1` keeps the active window open.
- `compute_interval` forces periodic compute.
- `max_skip_steps` caps consecutive skips.
- `reset()` clears policy state.
- Existing registry support behavior still works with the policy object shape if
  you changed the constructor.

Use a direct `python tests/test_interval_policy.py` runner like the existing
adapter test because full pytest currently segfaults locally.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_interval_policy.py
python tests/test_model_adapters.py
```

If you also try pytest and it segfaults, report the exact command and exit code.

## Kanban Update

If implementation and validation pass:

- Move B2 from Backlog to Done in `docs/kanban.md`.
- Add concise validation evidence.
- Update the Current Snapshot if needed.
- Add an Update Log entry.

If blocked:

- Move B2 to Blocked and state the blocker.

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
