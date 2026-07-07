# B9: Secondary Reference Clones from B8 Findings

## Context

B8 found additional references inside cloned integration repos:

- `ComfyUI-WanVideoWrapper/cache_methods/nodes_cache.py` names MagCache and
  EasyCache source repos.
- `ComfyUI-HunyuanVideoWrapper/readme.md:31` names Comfy-WaveSpeed /
  FirstBlockCache.
- `Cache4Diffusion/README.md` names TaylorSeer and an
  Awesome-Diffusion-Acceleration-Cache review repository.

Clone these secondary references and update docs. Do not edit runtime code.

## Read First

- `AGENTS.md`
- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`

## Clone Locations

Cache method/reference repos:

```text
/tmp/cacheforge-references/cache-methods/
```

ComfyUI integration repos:

```text
/tmp/cacheforge-references/comfyui-cache-integrations/
```

## Clone Targets

| Reference | URL | Location | Reason |
| --- | --- | --- | --- |
| MagCache | `https://github.com/Zehong-Ma/MagCache` | cache-methods | Named by WanVideoWrapper as supported cache type. |
| EasyCache | `https://github.com/H-EmbodVis/EasyCache` | cache-methods | Named by WanVideoWrapper as supported cache type. |
| Comfy-WaveSpeed | `https://github.com/chengzeyi/Comfy-WaveSpeed` | comfyui-cache-integrations | HunyuanVideoWrapper says it provides TeaCache-equivalent FirstBlockCache. |
| TaylorSeer | `https://github.com/Shenyi-Z/TaylorSeer` | cache-methods | Original TaylorSeer repo named by Cache4Diffusion. |
| Awesome-Diffusion-Acceleration-Cache | `https://github.com/Tammytcl/Awesome-Diffusion-Acceleration-Cache` | cache-methods | Survey/index named by Cache4Diffusion; useful for future source discovery, not implementation. |

If any clone fails, record exact failure.

## Documentation Requirements

Update:

- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`

Record:

- Local path.
- License status.
- README/paper/source anchors.
- Whether it is a paper method, ComfyUI integration, or index/reference only.
- New methods discovered, but only if source-backed.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_cache_model_runtime.py
python tests/test_comfyui_contracts.py
```

## Final Report

Report cloned repos, failed repos, docs changed, validation result, and any
newly discovered clone candidates.
