# 002 Source-Grounded ComfyUI Contract

## Goal

Replace speculative CacheForge detection and patching assumptions with a contract grounded in current ComfyUI source code and key custom-node reference projects.

Codex owns review. OpenCode owns source research, design notes, and bounded patches.

## Required Source Repos

OpenCode must clone these outside this repository, for example under `/tmp/cacheforge-references/`.

- `https://github.com/Comfy-Org/ComfyUI`
- `https://github.com/ali-vilab/TeaCache`
- A current ComfyUI TeaCache custom-node implementation, if distinct from the upstream research repo.
- `https://github.com/kijai/ComfyUI-KJNodes`
- `https://github.com/Kosinkadink/ComfyUI-AnimateDiff-Evolved`

Do not vendor copied source into CacheForge. Record findings and line references in docs.

## Research Questions

OpenCode must answer from source:

- How ComfyUI loads checkpoint state dicts and sets `model.model_config`.
- Where `detect_unet_config` or equivalent state-dict based detection runs.
- Which `model.model_config` fields distinguish SD1.x, SDXL, SD3, FLUX, Hunyuan/Wan/video families.
- How built-in sampler/model nodes inspect `MODEL` objects.
- Exact `ModelPatcher.clone()` semantics.
- Exact `set_model_unet_function_wrapper()` signature and wrapper composition behavior.
- Where `transformer_options`, sigmas, CFG batching, cond/uncond metadata, and sampling step state are exposed.
- How key reference custom nodes structure directories, JS, optional imports, deprecation, and workflow examples.

## Design Corrections To Make

- Prefer `model.model_config` as the primary architecture detection source.
- Treat state-dict key inspection as ComfyUI loader responsibility, not CacheForge runtime responsibility.
- Keep `diffusion_model` attribute checks only where source review proves `model_config` is insufficient.
- Keep the term "adapter" only if documented as a thin ComfyUI model compatibility/patch layer.
- If source review shows a better name than adapter, propose it before implementation.

## Ownership

OpenCode may edit:

- `plans/cache-interface-design.md`
- `docs/harness.md`
- `docs/architecture.md`
- `docs/design.md`
- `docs/comfyui-custom-node-standards.md`
- `docs/competitive-analysis.md`
- `docs/reference-projects.md`
- `AGENTS.md`
- `.opencode/WORKER_PROTOCOL.md`
- `.opencode/skills/cacheforge-harness/SKILL.md`

OpenCode must not edit runtime implementation files in this task unless Codex creates a follow-up implementation task.

## Acceptance Criteria

- The docs cite local cloned source paths and relevant file/function names.
- The detection contract is rewritten around `model.model_config`.
- The patching contract is rewritten around verified `ModelPatcher.clone()` and `set_model_unet_function_wrapper()` behavior.
- Directory-structure guidance is based on reference repos, not guessed patterns.
- Any unresolved source ambiguity is listed under "Open Questions".
- No external repository contents are copied into this repo.
- Final report includes clone paths, commands run, and files reviewed.

## Validation

Run:

```bash
python -m compileall cacheforge nodes
```

If pytest is attempted and crashes in this local environment, report the exact exit status and traceback.
