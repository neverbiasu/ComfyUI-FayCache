# OpenCode Task: Source-Grounded ComfyUI Contract

## Active Plan

`plans/002-source-grounded-comfyui-contract.md`

## Task

Clone current ComfyUI and key custom-node reference repositories outside this repo, inspect their source, and rewrite CacheForge's detection/patching/directory-structure design docs so they are source-grounded.

This task is research + design correction only. Do not implement runtime behavior.

## Required Setup

Use Superpowers and the project skill:

```text
Tell me about your superpowers
use skill tool to load cacheforge-harness
```

Clone references outside the repository, for example:

```bash
mkdir -p /tmp/cacheforge-references
cd /tmp/cacheforge-references
git clone https://github.com/Comfy-Org/ComfyUI
git clone https://github.com/ali-vilab/TeaCache
git clone https://github.com/kijai/ComfyUI-KJNodes
git clone https://github.com/Kosinkadink/ComfyUI-AnimateDiff-Evolved
```

Find a current ComfyUI TeaCache custom-node implementation if the upstream TeaCache repo is not enough. Clone it outside this repo too.

## Research Questions

Answer from source:

- How ComfyUI loads checkpoint state dicts and sets `model.model_config`.
- Where `detect_unet_config` or the current equivalent runs.
- Which `model_config` fields/classes distinguish SD1.x, SDXL, SD3, FLUX, Hunyuan/Wan/video families.
- How KSampler or built-in sampler/model nodes inspect `MODEL` objects.
- Exact `ModelPatcher.clone()` semantics.
- Exact `set_model_unet_function_wrapper()` signature and wrapper composition behavior.
- Where `transformer_options`, sigmas, CFG batching, cond/uncond metadata, and sampling step state are exposed.
- How reference custom nodes structure directories, JS, optional imports, deprecation, and examples.

## Ownership

You may edit only:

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

## Acceptance Criteria

- Detection contract is rewritten around source-verified `model.model_config` or equivalent.
- Patching contract cites source-verified `ModelPatcher.clone()` and `set_model_unet_function_wrapper()` behavior.
- Directory guidance is based on cloned reference repos.
- Docs include source file/function references and local clone paths.
- Ambiguities are listed under "Open Questions".
- No copied external source is committed.
- Runtime implementation files are untouched.

## Validation

Run:

```bash
python -m compileall cacheforge nodes
```

If pytest is attempted and crashes, report the exact command and exit status.

## Final Report Format

```text
Summary:
- ...

Source repos inspected:
- /tmp/cacheforge-references/ComfyUI: files/functions
- ...

Changed files:
- ...

Validation:
- command: result

Open Questions:
- ...

Notes / blockers:
- ...
```
