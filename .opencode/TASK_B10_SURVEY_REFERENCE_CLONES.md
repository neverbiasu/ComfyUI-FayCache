# B10: Survey-Derived Reference Clones

## Context

B9 cloned `Awesome-Diffusion-Acceleration-Cache` as a survey/index. Codex
review found that the survey still lists implementation repos not yet cloned or
source-reviewed in CacheForge.

This task is source intake only. Do not edit runtime code.

Important: do not use Explore/subagents for this task. Use shell commands,
`rg`, `sed`, `find`, and small bounded file reads only.

## Read First

- `AGENTS.md`
- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`
- `/tmp/cacheforge-references/cache-methods/Awesome-Diffusion-Acceleration-Cache/Paperlists.csv`

## Clone Location

Clone cache-method repos under:

```text
/tmp/cacheforge-references/cache-methods/
```

If a directory already exists, update or inspect it in place. Do not vendor
anything into this repository.

## Clone Targets

| Reference | URL | Reason |
| --- | --- | --- |
| FISEdit / diffusers-hetu | `https://github.com/Hankpipi/diffusers-hetu` | U-Net image-editing sparse/cache baseline from the survey. |
| T-GATE | `https://github.com/HaozheLiu-ST/T-GATE` | Attention gating/decomposition; adjacent acceleration family, useful for policy boundaries. |
| DiTFastAttn | `https://github.com/thu-nics/DiTFastAttn` | Attention compression/reuse for DiT; informs attention capability design. |
| FRDiff | `https://github.com/Jungwon-Lee/FRDiff` | Universal feature reuse / Auto-FR for U-Net style diffusion. |
| ToCa standalone | `https://github.com/Shenyi-Z/ToCa` | Original token-wise feature cache repo; compare with DuCa/Cache4Diffusion copies. |
| LazyDiT | `https://github.com/shawnricecake/lazydit` | Lazy-learning / dynamic layer skip for DiT; learned policy family. |
| CausalCache-VDM | `https://github.com/Dawn-LX/CausalCache-VDM` | Causal cache sharing for autoregressive video diffusion. |
| OpenDiT / PAB | `https://github.com/NUS-HPC-AI-Lab/OpenDiT` | Original survey-listed PAB implementation; compare with VideoSys docs. |
| CacheQuant | `https://github.com/BienLuky/CacheQuant` | Joint cache + quantization schedule for U-Net diffusion. |
| QuantCache | `https://github.com/JunyiWuCode/QuantCache` | Hierarchical latent/layer cache + quantization for video DiT. |
| Skip-DiT / SkipCache | `https://github.com/OpenSparseLLMs/Skip-DiT` | Skip branch / stable static cache for vision DiT. |
| GOC | `https://github.com/qiujx0520/GOC_ICCV2025` | Gradient-optimized cache for DiT. |

Also re-inspect the existing clone:

```text
/tmp/cacheforge-references/cache-methods/Cache4Diffusion
```

Look specifically for survey-named methods now hosted there:

- FeMO
- FoCa
- HiCache
- WaveEx
- Z-Cache

## Documentation Requirements

Update:

- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`

For each cloned or re-inspected reference, record:

- Local path.
- License status.
- Paper title and arXiv/venue from README or survey.
- Source anchors reviewed.
- Whether it is a cache policy candidate, adjacent acceleration reference, or
  reference-only.
- Copying restrictions when license is GPL, absent, unclear, or noncommercial.

Do not claim a method is implementation-ready unless the source anchors support
the required model hooks and the license allows reuse.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_cache_model_runtime.py
python tests/test_comfyui_contracts.py
```

## Final Report

Report:

- Cloned repos and failed repos.
- Newly source-backed method candidates.
- License concerns.
- Docs changed.
- Validation result.
- Any next clone candidates still left after this pass.
