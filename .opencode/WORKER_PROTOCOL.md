# OpenCode Worker Protocol

OpenCode executes bounded implementation tasks. Codex owns planning, review, and acceptance criteria.

## Setup

Superpowers is installed through the project-level `opencode.json` plugin entry. Restart OpenCode after plugin changes, then verify with:

```text
Tell me about your superpowers
```

For this repository, also load the project skill:

```text
use skill tool to load cacheforge-harness
```

## Rules

1. Read `AGENTS.md`, the active plan, and relevant harness docs before editing.
2. For non-trivial work, write or update design notes before implementation.
3. For ComfyUI integration contracts, inspect current ComfyUI source and relevant custom-node reference repos before changing docs or code.
4. Clone external reference repos outside this repository, such as `/tmp/cacheforge-references/`; do not vendor them.
5. Edit only files in the task ownership section.
6. Do not revert changes made by other agents.
7. Keep patches small and directly tied to acceptance criteria.
8. Add or update tests when behavior changes.
9. Prefer explicit unsupported states over implicit fallbacks.
10. Stop when the task is complete; do not start the next plan item without instruction.

## Final Report Format

```text
Summary:
- ...

Changed files:
- path

Validation:
- command: result

Notes / blockers:
- ...
```

## Review Contract

Codex will check:

- Whether the patch matches the active plan.
- Whether unsupported model/method combinations are explicit.
- Whether tests are local and deterministic.
- Whether the design keeps model adapters and cache policies separate.
- Whether ComfyUI behavior claims cite source files/functions from the cloned references.
