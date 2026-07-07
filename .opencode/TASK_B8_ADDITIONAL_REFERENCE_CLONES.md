# B8: Additional Cache Method and ComfyUI Integration Reference Clones

## Context

B7 cloned the first cache-method reference set under
`/tmp/cacheforge-references/cache-methods` and updated provenance docs.

This task adds two missing reference classes:

1. Additional paper-backed cache methods discovered after B7.
2. ComfyUI integration repos that show how cache methods are exposed in real
   custom nodes/wrappers.

## Read First

- `AGENTS.md`
- `docs/harness.md`
- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`
- `.opencode/skills/cacheforge-harness/SKILL.md`

## Ownership

You may edit only:

- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`
- `README.md` only if a newly confirmed method changes the public method list

Do not edit runtime code.
Do not vendor external source into this repository.

## Clone Locations

Paper/cache method repos:

```text
/tmp/cacheforge-references/cache-methods/
```

ComfyUI integration repos:

```text
/tmp/cacheforge-references/comfyui-cache-integrations/
```

## Clone Targets

### Additional Paper-Backed Cache Methods

| Method / Reference | URL | Why |
| --- | --- | --- |
| ICC | `https://github.com/ccccczzy/icc` | "Accelerating Diffusion Transformer via Increment-Calibrated Caching with Channel-Aware SVD" (arXiv:2505.05829). |
| Cache4Diffusion | `https://github.com/Shenyi-Z/Cache4Diffusion` | Hosts newer feature-cache papers from the ToCa/DuCa line, including SpeCa and ClusCa if present in source. |
| Learning-to-Cache | `https://github.com/horseee/learning-to-cache` | DeepCache follow-up for DiT; useful for learned/adaptive cache policy comparison. |

### ComfyUI Integration References

| Reference | URL | Why |
| --- | --- | --- |
| ComfyUI-TeaCache | `https://github.com/welltop-cn/ComfyUI-TeaCache` | Existing ComfyUI TeaCache integration named by upstream TeaCache README. |
| ComfyUI-WanVideoWrapper | `https://github.com/kijai/ComfyUI-WanVideoWrapper` | Widely used Wan wrapper; upstream TeaCache README says it supports TeaCache4Wan2.1. |
| ComfyUI-HunyuanVideoWrapper | `https://github.com/kijai/ComfyUI-HunyuanVideoWrapper` | Hunyuan video wrapper; upstream TeaCache README says it supports TeaCache4HunyuanVideo. |
| ComfyUI-TeaCacheHunyuanVideo | `https://github.com/facok/ComfyUI-TeaCacheHunyuanVideo` | Narrow TeaCache/Hunyuan integration named by upstream TeaCache README. |
| ComfyUI-TangoFlux | `https://github.com/LucipherDev/ComfyUI-TangoFlux` | TeaCache README names it as TangoFlux support; useful for FLUX-like transferability. |

If a URL 404s or clone fails, record exact failure and do not invent an
alternative unless a direct project page/source proves it.

## Documentation Requirements

Update `docs/cache-method-provenance.md`:

- Add ICC, SpeCa, ClusCa, OmniCache, or Learning-to-Cache only when source
  files/README prove the method exists in the cloned repo.
- Add local path, license status, source anchors, and CacheForge capability
  implications.

Update `docs/reference-projects.md`:

- Add each cloned repo to Local Source Review with files/line anchors.
- Mark ComfyUI integrations as integration references, not paper methods.

Update `docs/kanban.md`:

- Add B8 done/update log with cloned repos, failed clones, and unresolved items.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_cache_model_runtime.py
python tests/test_comfyui_contracts.py
```

## Final Report

Report:

- Repos cloned.
- Repos failed/unavailable.
- New methods confirmed.
- ComfyUI integration patterns worth reviewing next.
- Docs changed.
- Validation result.
