---
name: cacheforge-harness
description: Use when working on ComfyUI-CacheForge tasks, especially adapter, policy, registry, ComfyUI node, plan, or OpenCode loop work.
---

# CacheForge Harness

Use this project skill together with Superpowers.

## Required Reading

Read these before editing:

- `AGENTS.md`
- `docs/harness.md`
- `docs/comfyui-custom-node-standards.md`
- The active plan in `plans/`

## Operating Loop

1. Clarify the bounded task from the active plan.
2. For ComfyUI integration behavior, clone and inspect current ComfyUI/reference source before writing conclusions.
3. Write or update the design notes before implementation when the design is still unsettled.
4. Implement only inside declared ownership.
5. Run validation.
6. Report summary, changed files, validation, blockers, source repos inspected, and next task.
7. Stop for review.

## Review Focus

- Adapter/policy separation.
- Explicit unsupported states.
- Stable ComfyUI node contracts.
- Local deterministic tests.
- No unsupported native support claims.

## Escalation Rule

If the task needs a new abstraction, first check whether `ModelAdapter`, `CachePolicy`, `CacheForgeRegistry`, or a preset/support-matrix file already fits.

## Source Grounding Rule

Do not infer ComfyUI model detection from surface attributes alone. Verify against ComfyUI source first, especially `model.model_config`, loader state-dict detection, `ModelPatcher.clone()`, and `set_model_unet_function_wrapper()`.
