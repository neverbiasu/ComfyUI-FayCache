# OpenCode Iteration Loop

Use this loop when Codex asks OpenCode to implement CacheForge work.

OpenCode should use Superpowers from `opencode.json` plus the project skill at `.opencode/skills/cacheforge-harness/SKILL.md`.

## Single-Task Loop

1. Codex selects one plan item.
2. Codex fills `.opencode/TASK_TEMPLATE.md`.
3. OpenCode loads Superpowers and `cacheforge-harness`.
4. OpenCode reads the task, `AGENTS.md`, active plan, and harness docs.
5. OpenCode writes or updates design notes when the design is non-trivial.
6. Codex reviews the design when needed.
7. OpenCode edits only owned files.
8. OpenCode runs validation.
9. OpenCode reports results.
10. Codex reviews against acceptance criteria.
11. Codex updates the plan and durable docs with result and next task.

## Parallel Work Rule

Parallel OpenCode tasks are allowed only when ownership does not overlap.

Good parallel split:

- Task A owns `cacheforge/policies/interval.py` and its tests.
- Task B owns `docs/reference-projects.md`.

Bad parallel split:

- Two tasks both edit `cacheforge/registry.py`.
- One task changes a public protocol while another implements against it.

## Loop Guardrails

- Stop after one task unless Codex explicitly starts another iteration.
- Do not merge two plan items into one patch.
- Do not change support status semantics without updating docs and tests.
- Do not add a new model family and a new cache policy in the same task unless the plan calls for an integration slice.
- Let design settle before implementation when protocol, adapter, registry, or policy boundaries change.

## Codex Review Decision

After each task, Codex chooses one:

- Accept and update the plan.
- Request a fix inside the same ownership.
- Split follow-up work into a new task.
- Reject the patch if it violates the harness boundary.
