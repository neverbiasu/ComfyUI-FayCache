# OpenCode Loop Design

This document describes how CacheForge should use OpenCode after Superpowers is installed.

## Installation Contract

Project-level `opencode.json` installs Superpowers:

```json
{
  "plugin": ["superpowers@git+https://github.com/obra/superpowers.git"]
}
```

After changing this file, restart OpenCode and verify with:

```text
Tell me about your superpowers
```

CacheForge-specific behavior lives in the project skill:

```text
.opencode/skills/cacheforge-harness/SKILL.md
```

OpenCode project skills have higher priority than personal or plugin-provided skills, so this skill should shape Superpowers usage for this repository.

## Design-First Loop

```mermaid
flowchart TD
    A["Codex selects roadmap item"] --> B["OpenCode loads Superpowers + cacheforge-harness skill"]
    B --> C["OpenCode reads AGENTS.md, harness docs, active plan"]
    C --> D["OpenCode writes design notes / updates plan"]
    D --> E{"Codex accepts design?"}
    E -- "No" --> D
    E -- "Yes" --> F["OpenCode implements one bounded task"]
    F --> G["OpenCode runs local validation"]
    G --> H["OpenCode final report"]
    H --> I["Codex review"]
    I --> J{"Task accepted?"}
    J -- "Fix needed" --> F
    J -- "Accepted" --> K["Plan and docs updated"]
    K --> L["Next task selected or loop stops"]
```

## Parallelization Model

```mermaid
flowchart LR
    P["Plan item"] --> A["Task A: policy behavior"]
    P --> B["Task B: docs/reference update"]
    P --> C["Task C: node UI copy"]

    A --> RA["Owns cacheforge/policies/* + tests"]
    B --> RB["Owns docs/*"]
    C --> RC["Owns nodes/* + tests"]

    RA --> M["Codex review merge point"]
    RB --> M
    RC --> M
```

Parallel work is allowed only when ownership does not overlap. Protocol or registry changes should usually be serialized because many tasks depend on them.

## Design Artifact Rule

For non-trivial work, OpenCode should produce or update a design artifact before implementation:

- A plan section in `plans/<id>.md`.
- A design note in `docs/`.
- A task prompt derived from `.opencode/TASK_TEMPLATE.md`.

The design artifact should state:

- Goal.
- Files owned.
- Runtime boundary.
- Acceptance criteria.
- Validation command.
- Known risks.

## Final Documentation Rule

At the end of a loop, Codex should ensure the durable docs match the implementation:

- `docs/harness.md` for cross-agent rules.
- `docs/comfyui-custom-node-standards.md` for node conventions.
- `docs/support-matrix-principles.md` for support semantics.
- `docs/reference-projects.md` for references.
- Relevant plan files for task history and next steps.
