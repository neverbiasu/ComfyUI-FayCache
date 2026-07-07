# ComfyUI-CacheForge

ComfyUI-CacheForge is a ComfyUI-first cache acceleration framework for diffusion models.

The project goal is to make cache methods and model adapters evolve independently:

- Cache methods are implemented as policies.
- Model families are implemented as adapters.
- A capability matrix decides which combinations are supported, experimental, need calibration, or unsupported.
- Codex writes iteration plans and acceptance criteria.
- OpenCode executes bounded implementation tasks against those plans.

## Product Thesis

Most diffusion cache papers ship as narrow repos: one method, a few models, and model-specific patch code. ComfyUI users need a safer abstraction:

```text
ComfyUI Node -> ModelAdapter -> Capability Matrix -> CachePolicy -> Patched MODEL
```

The promise is not "every cache method supports every model". The credible promise is:

> A new model adapter unlocks every cache policy whose required capabilities are available.

## Initial Scope

Stable MVP:

- ComfyUI custom node skeleton.
- `CacheModel` node.
- `CacheSupportInspector` node.
- Capability registry.
- Two model adapters:
  - FLUX-like DiT adapter.
  - SDXL UNet adapter.
- Two cache policies:
  - TeaCache-like residual reuse, sourced from the TeaCache paper/project.
  - Generic interval cache baseline, an engineering control policy rather than
    a paper method.

Experimental after MVP:

- Wan2.1 / HunyuanVideo / LTX-Video adapters.
- DeepCache-like UNet branch cache.
- FORA / Delta-DiT / PAB style DiT block or attention-output policies.
- SmoothCache / FastCache style calibrated DiT policies.
- ICC / L2C calibration or learned-router policies.
- TaylorSeer / SpeCa / ClusCa forecast, speculative, and token-clustering policies.
- Video-specific policies such as FasterCache and AdaCache.
- TokenCache / ToCa / DuCa token-level policies.
- AB-Cache / EB-Cache / FEB-Cache correction or extrapolation policies.

## Repository Workflow

This repo is intentionally plan-driven.

1. Codex writes or updates a plan in `plans/`.
2. The plan is split into OpenCode-sized tasks.
3. OpenCode executes one task at a time.
4. Codex reviews the patch against acceptance criteria.
5. The plan is updated with what changed, what failed, and the next task.

Use:

- `AGENTS.md` for the canonical instructions agents should read first.
- `plans/000-roadmap.md` for the strategic plan.
- `plans/001-mvp-skeleton.md` for the first implementation iteration.
- `docs/harness.md` for architecture, taste, boundaries, and review criteria.
- `docs/comfyui-custom-node-standards.md` for ComfyUI node conventions.
- `docs/reference-projects.md` for projects and papers worth studying.
- `docs/cache-method-provenance.md` for exact paper/project provenance per
  cache method.
- `docs/kanban.md` for the shared task board and blockers.
- `docs/autodl-validation-runbook.md` for AutoDL/SeeTaCloud real-machine
  ComfyUI validation rules and CacheForge smoke workflow order.
- `docs/opencode-loop-design.md` for the design-first OpenCode loop and diagrams.
- `.opencode/WORKER_PROTOCOL.md` for how OpenCode should execute tasks.
- `.opencode/TASK_TEMPLATE.md` for individual task prompts.
- `.opencode/skills/cacheforge-harness/SKILL.md` for the project-specific OpenCode skill.
- `.opencode/ITERATION_LOOP.md` for bounded single-task and parallel iteration rules.
- `opencode.json` to install Superpowers for OpenCode.

## Status

MVP skeleton. Runtime package and ComfyUI node mappings are present, but model patching is intentionally not implemented yet.

## Development

Run tests with:

```bash
python -m pytest
```
