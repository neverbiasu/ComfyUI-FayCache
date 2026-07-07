# Reference Projects and Papers

This file records projects worth studying. Do not vendor code from these projects unless the license and attribution path are reviewed in a plan.

## ComfyUI Integrations

| Reference | Why It Matters | Usage Rule |
| --- | --- | --- |
| ComfyUI-TeaCache style integrations | Practical proof that model patching can accelerate ComfyUI workflows | Study adapter boundaries and UX; do not copy patch code blindly |
| ComfyUI custom node examples | Native node metadata, mappings, and packaging conventions | Follow conventions for entrypoints and node contracts |
| ComfyUI-TeaCache (welltop-cn) | Mature ComfyUI integration supporting 16+ model variants via single `TeaCache` node; uses `patch.multiple()` and `set_model_unet_function_wrapper()` | Study per-model adapters and `transformer_options` state; do not copy hardcoded model detection |
| ComfyUI-WanVideoWrapper (kijai) | Most widely used WanVideo wrapper; TeaCache/MagCache/EasyCache nodes output `CACHEARGS` custom type for config chaining | Study `CACHEARGS` custom type pattern and `set_transformer_cache_method()` dispatcher |
| ComfyUI-HunyuanVideoWrapper (kijai) | Widely used HunyuanVideo wrapper; delegates TeaCache to Comfy-WaveSpeed/FirstBlockCache | Study as example of delegate pattern — wrapper does not cache inline but links to external solutions |
| ComfyUI-TeaCacheHunyuanVideo (facok) | Narrow HunyuanVideo TeaCache integration reimplementing modulation for 5D video tensors | Study modulation-forward pattern for custom architectures not supported by upstream TeaCache |
| ComfyUI-TangoFlux (LucipherDev) | TangoFlux audio generation; TeaCache integration via monkey-patching `FluxTransformer2DModel.forward` | Study cross-domain (audio) TeaCache adaptation pattern; same monkey-patch approach as image/video |
| Comfy-WaveSpeed (chengzeyi) | All-in-one ComfyUI inference optimization: FBCache (First Block Cache), Enhanced torch.compile, Velocator, ParaAttention. HunyuanVideoWrapper delegates TeaCache to this project. | Study FBCache model-agnostic node pattern (`ApplyFBCacheOnModel` with per-model `diffusion_model.__class__.__name__` dispatch); MIT license. |

## Local Source Review

Reference repos cloned for source-grounded design:

| Repo | Local Path | Files / Functions Reviewed | CacheForge Takeaway |
| --- | --- | --- | --- |
| ComfyUI | `/tmp/cacheforge-references/ComfyUI` | `comfy/sd.py:1853-1905`, `comfy/model_detection.py:44-86`, `comfy/model_detection.py:1130-1144`, `comfy/model_base.py:151-168`, `comfy/model_patcher.py:382-456`, `comfy/model_patcher.py:610-611`, `comfy/samplers.py:310-326`, `comfy/samplers.py:1220-1222`, `nodes.py:1580-1607` | Use ComfyUI's `model_config` flow; clone once; wrapper slot must be composed if already set; `transformer_options` carries CFG stream and sigma data. |
| ComfyUI-KJNodes | `/tmp/cacheforge-references/ComfyUI-KJNodes` | `__init__.py:88-390`, `pyproject.toml:1-15`, `web/js/*`, `example_workflows/*` | `NODE_CONFIG` mapping generation, optional imports, `WEB_DIRECTORY`, registry metadata, example workflows. |
| ComfyUI-AnimateDiff-Evolved | `/tmp/cacheforge-references/ComfyUI-AnimateDiff-Evolved` | `__init__.py:1-19`, `pyproject.toml:1-15`, `web/js/*`, `documentation/*`, `video_formats/*` | Stable root exports, documentation formatting, JS extensions, packaged presets/formats. |
| TeaCache | `/tmp/cacheforge-references/TeaCache` | `TeaCache4FLUX/teacache_flux.py:105-124` (decision cycle), `:126-214` (skip/compute), `:312-326` (monkey-patch pattern — do not copy), `TeaCache4FLUX/README.md:4` (threshold presets), `TeaCache/README.md:143-144` (coefficient transferability) | Study residual reuse and accumulated-distance policy behavior; reimplement through ComfyUI patch APIs rather than copying monkey-patch patterns. See `docs/teacache-flux-design.md` for full design slice. |
| sd-perturbed-attention | `/tmp/cacheforge-references/cache-methods/sd-perturbed-attention` | `README.md` paper/citation mapping style; `LICENSE` MIT | Documentation precedent only; guidance methods are not cache acceleration. |
| TeaCache method clone | `/tmp/cacheforge-references/cache-methods/TeaCache` | `README.md:115-143`, `README.md:152-163`, `TeaCache4FLUX/teacache_flux.py:105-124`, `:126-214`, `:312-326` | Apache-2.0. Reuse as source reference only; install through ComfyUI wrapper instead of upstream monkey-patch. |
| DeepCache | `/tmp/cacheforge-references/cache-methods/DeepCache` | `README.md:50-88`, `stable_diffusion.py:46-64`, `stable_diffusion_xl.py:82-140` | Apache-2.0. Requires UNet branch/block capabilities. |
| FORA | `/tmp/cacheforge-references/cache-methods/FORA` | `README.md:2-6`, `src/models.py:133-162`, `src/models.py:224-230`, `src/sample.py:67-80`, `src/sample_ddp.py:125-151` | License unresolved in clone. DiT attention/MLP cache method. |
| DuCa / ToCa | `/tmp/cacheforge-references/cache-methods/DuCa` | `README.md:14-17`, `README.md:76-121`, `DuCa-DiT/cache_functions/cache_cutfresh.py:5-46`, `score_evaluate.py:17-76`, `diffusion/gaussian_diffusion.py:507-519` | GPL-3.0. Do not copy code; use only as research reference after license review. |
| FastCache-xDiT | `/tmp/cacheforge-references/cache-methods/FastCache` | `README.md:27-45`, `README.md:67-132`, `README.md:143-183`, `README.md:451-455` | Apache-2.0. Hidden-state/token/block-level cache with linear approximation. |
| EB/FEB-Cache | `/tmp/cacheforge-references/cache-methods/EB-Cache` | `README.md:1-28`, `src/diffusion/gaussian_diffusion.py:274-299`, `:464-507`, `:550-587`, `:753-775` | License unresolved in clone. Treat as reference only. |
| FasterCache | `/tmp/cacheforge-references/cache-methods/FasterCache` | `README.md:2-36`, `README.md:43-133`, `README.md:139-140`; code under `fastercache/` needs deeper implementation review | License unresolved in clone. Video-specific cache reference. |
| SmoothCache | `/tmp/cacheforge-references/cache-methods/SmoothCache` | `README.md:29-36`, `README.md:51-89`, `README.md:158-161`, `SmoothCache/smooth_cache_helper.py:21-46`, `:81-141`, `calibration/calibration_helper.py:48-115` | Apache-2.0. Requires calibration schedules and component-level wrappers. |
| AB-Cache | `/tmp/cacheforge-references/cache-methods/AB-Cache` | `readme.md:5-47`, `base.py:52-111`, `flux_our.py:52-111` | License unresolved in clone. Adams-Bashforth cached feature reuse candidate. |
| AdaCache | `/tmp/cacheforge-references/cache-methods/AdaCache` | `README.md:3-8`, `README.md:23-31`, `README.md:42-45`, `configs/sample_adacache.py:8-16`, `:31-38`, `configs/sample_adacache_moreg.py:8-21`, `:36-47` | Apache-2.0. Source-backed planned video DiT cache method. |
| PAB / VideoSys | `/tmp/cacheforge-references/cache-methods/VideoSys` | `README.md:14-15`, `README.md:127-131`, `README.md:178-182`, `docs/pab.md:17-39`, `docs/pab.md:52-84` | Apache-2.0. PAB source-backed through VideoSys; requires attention broadcast controls. |
| ICC | `/tmp/cacheforge-references/cache-methods/ICC` | `README.md:4` ICC paper link; `DiT/models/cache.py` cache core; `DiT/models/models_sp_step_decomp.py` per-step decomposed forward | No license in clone. Increment-calibrated caching with SVD-based calibration. |
| Cache4Diffusion (TaylorSeer/SpeCa/ClusCa) | `/tmp/cacheforge-references/cache-methods/Cache4Diffusion` | `README.md:18-36` three methods; `dit/speca-dit/`, `flux/speca-flux/`, `dit/clusca-dit/`, `flux/clusca-flux/`, `hunyuan_video/speca-*`, `hunyuan_video/clusca-*` implementations; `flux/taylorseer_flux/` | No license in clone. Unified framework hosting TaylorSeer (forecast), SpeCa (speculative), ClusCa (spatial clustering). |
| Learning-to-Cache | `/tmp/cacheforge-references/cache-methods/learning-to-cache` | `README.md:19-35` method description; `DiT/models/router_models.py` router; `DiT/train_router.py` training loop | No license in clone. Learned router-based layer caching for DiT/U-ViT. |
| ComfyUI-TeaCache | `/tmp/cacheforge-references/comfyui-cache-integrations/ComfyUI-TeaCache` | `nodes.py:842-1020` TeaCache class with per-model dispatch; `nodes.py:852-870` INPUT_TYPES; `nodes.py:889-945` `apply_teacache` with `patch.multiple()` for 16+ models; `__init__.py:1-6` standard node mapping export | Apache-2.0. Single-node TeaCache with model-type selector, per-model forward patching, `transformer_options` state. |
| ComfyUI-WanVideoWrapper | `/tmp/cacheforge-references/comfyui-cache-integrations/ComfyUI-WanVideoWrapper` | `cache_methods/nodes_cache.py:1-129` `WanVideoTeaCache`, `WanVideoMagCache`, `WanVideoEasyCache` nodes returning `CACHEARGS`; `cache_methods/cache_methods.py:1-50` `set_transformer_cache_method()` dispatcher | Apache-2.0. Demonstrates `CACHEARGS` custom type chaining pattern — config node outputs args dict, downstream applies. |
| ComfyUI-HunyuanVideoWrapper | `/tmp/cacheforge-references/comfyui-cache-integrations/ComfyUI-HunyuanVideoWrapper` | `readme.md:31` TeaCache reference via Comfy-WaveSpeed; `__init__.py:1-9` standard export; `nodes.py` sampler nodes without native cache | No license in clone. Wrapper delegates TeaCache to external solution (Comfy-WaveSpeed). |
| ComfyUI-TeaCacheHunyuanVideo | `/tmp/cacheforge-references/comfyui-cache-integrations/ComfyUI-TeaCacheHunyuanVideo` | `nodes.py:1-150` `TeaCacheHunyuanVideoSampler` class with `modulate()` for 5D tensors and teacache_forward for HunyuanVideo architecture | No license in clone. Narrow-scope single-sampler-node TeaCache integration. |
| ComfyUI-TangoFlux | `/tmp/cacheforge-references/comfyui-cache-integrations/ComfyUI-TangoFlux` | `nodes.py:16` teacache_forward import; `nodes.py:37` `enable_teacache` boolean widget; `nodes.py:100-113` TeaCache enable/disable with `FluxTransformer2DModel.forward = teacache_forward` | Stability AI Community License. Cross-domain (audio) TeaCache adaptation, same monkey-patch-forward pattern. |
| Comfy-WaveSpeed | `/tmp/cacheforge-references/comfyui-cache-integrations/Comfy-WaveSpeed` | `fbcache_nodes.py:10-83` `ApplyFBCacheOnModel` class with `residual_diff_threashold`, start/end percent, max_consecutive; `first_block_cache.py` `CacheContext` and FBCache core; `README.md` FBCache model-agnostic pattern for FLUX/LTXV/HunyuanVideo/SD3.5/SDXL | MIT. Model-agnostic FBCache (First Block Cache) using first transformer block residual as cache indicator. |
| MagCache | `/tmp/cacheforge-references/cache-methods/MagCache` | `README.md:34` arXiv:2506.09045 NeurIPS 2025; `MagCache4FLUX/magcache_flux.py` FLUX; `MagCache4HunyuanVideo/magcache_sample_video.py` HunyuanVideo; `MagCache4Wan2.1/magcache_generate.py` Wan2.1; also Open-Sora/FramePack/OmniGen2 | Apache-2.0. Magnitude-aware training-free caching for video/image diffusion. |
| EasyCache | `/tmp/cacheforge-references/cache-methods/EasyCache` | `README.md:16` arXiv:2507.02860; `EasyCache4HunyuanVideo/easycache_sample_video.py`; `EasyCache4Wan2.1/easycache_generate.py`; `EasyCache4Wan2.2/` | Apache-2.0. Runtime-adaptive caching, no offline profiling. |
| TaylorSeer (standalone) | `/tmp/cacheforge-references/cache-methods/TaylorSeer` | `README.md` ICCV 2025, arXiv:2503.06923; per-model dirs: `TaylorSeer-FLUX/`, `TaylorSeer-HunyuanVideo/`, `TaylorSeer-DiT/`, `TaylorSeer-Wan2.1/`, `TaylorSeer-HiDream/`, `TaylorSeer-FramePack/`; `TaylorSeers-Diffusers/`; `TaylorSeers-xDiT/` | GPL-3.0. Standalone TaylorSeer has broader model support than Cache4Diffusion clone (HiDream, Diffusers, xDiT). |
| Awesome-Diffusion-Acceleration-Cache | `/tmp/cacheforge-references/cache-methods/Awesome-Diffusion-Acceleration-Cache` | `README.md` overview; `Paperlists.csv` 52 categorized papers; maintained by EPIC Lab, SJTU | No license. Survey/index only. Useful for cache method discovery, not implementation. |
| FISEdit (diffusers-hetu) | `/tmp/cacheforge-references/cache-methods/diffusers-hetu` | `README.md` AAAI 2024 cache-enabled sparse diffusion; `edit_pipeline.py`, `normal_pipeline.py` | Apache-2.0. Adjacent U-Net sparse/cache reference for text-to-image editing. |
| T-GATE | `/tmp/cacheforge-references/cache-methods/T-GATE` | `README.md:93-111` cache/reuse phases (semantics-planning → fidelity-improving); `tgate/tgate_utils.py` attention gating; `tgate/SD.py`, `SDXL.py`, `PixArt_*.py` model implementations; `tgate/SD_DeepCache.py`, `SDXL_DeepCache.py` DeepCache integration | MIT. Adjacent attention-acceleration reference. |
| DiTFastAttn | `/tmp/cacheforge-references/cache-methods/DiTFastAttn` | `README.md:13` three redundancy types; `dit_fast_attention.py` core; `run_dit.py`, `run_opensora.py`, `run_pixart.py` model scripts | MIT. Adjacent attention-compression reference for DiT. |
| FRDiff | `/tmp/cacheforge-references/cache-methods/FRDiff` | `README.md:8` temporal redundancy / feature reuse; `Stable-Diffusion/frdiff.py` core; `DiT/models.py`, `DiT/diffusion/gaussian_diffusion.py` | No license in clone. Planned feature-reuse policy reference. |
| ToCa (standalone) | `/tmp/cacheforge-references/cache-methods/ToCa` | `README.md:99` DiT-ToCa sample command; `DiT-ToCa/cache_functions/` token cache logic; `DiT-ToCa/models.py`; also Open-Sora, PixArt-alpha, FLUX variants | GPL-3.0. Original ToCa repo with FLUX support. Do not copy code. |
| LazyDiT | `/tmp/cacheforge-references/cache-methods/lazydit` | `README.md` AAAI 2025; `lazydit/models/models_lazy_learning_imagenet.py` model; `lazydit/lazy_learning/lazy_learning_imagenet.py` training; `lazy_sample.py` lazy inference | No license in clone. Planned learned-policy reference. |
| CausalCache-VDM (Ca2-VDM) | `/tmp/cacheforge-references/cache-methods/CausalCache-VDM` | `README.md:9-15` kv-cache sharing + cache queue for autoregressive generation; `opensora/` model impl; ICML 2025, arXiv:2411.16375 | Apache-2.0. Planned video KV-cache policy. |
| OpenDiT / VideoSys (PAB) | `/tmp/cacheforge-references/cache-methods/OpenDiT` | `README.md:14-15` PAB; `docs/pab.md:17-39`, `:52-84` PAB mechanism; `videosys/core/pab/pab_mgr.py`; 21.6 FPS, 10.6× acceleration | Apache-2.0. Original PAB implementation. |
| CacheQuant | `/tmp/cacheforge-references/cache-methods/CacheQuant` | `README.md:6` CVPR 2025; `mainddpm/`, `mainldm/`, `quant/`, `err_add/` cache schedule + quantization code | No license in clone. Adjacent cache+quantization reference. |
| QuantCache | `/tmp/cacheforge-references/cache-methods/QuantCache` | `README.md:20` ICCV 2025; hierarchical latent caching + quantization + pruning for video DiT; 6.72× speedup on Open-Sora | README states Apache-2.0, but no separate top-level `LICENSE` file was found. Treat as source reference until license packaging is confirmed. |
| Skip-DiT | `/tmp/cacheforge-references/cache-methods/Skip-DiT` | `README.md:26` ICCV 2025; LSCs (Long-Skip-Connections) for stable cached inference; `text-to-image/`, `class-to-image/`, `text-to-video/` implementations | Apache-2.0. Adjacent architectural+cache reference. |
| GOC | `/tmp/cacheforge-references/cache-methods/GOC` | `README.md:1` ICCV 2025; `DiT/models/models.py` cache matrix; `1-blocks.py`, `2-block_pth_average.py` prior knowledge extraction; `sample.py`, `sample_ddp.py` | No license in clone. Planned DiT cache-schedule policy. |

## Cache Methods

Paper-backed cache methods live in `docs/cache-method-provenance.md`.

Important naming rule:

- `interval` / `generic-interval-cache` is a CacheForge engineering baseline,
  not a paper method.
- Paper-backed methods must list paper title, arXiv/venue, upstream repo, core
  idea, required capabilities, and implementation status before entering the
  roadmap.

| Method Family | CacheForge Role | Provenance |
| --- | --- | --- |
| TeaCache | First residual-reuse policy for DiT-style models | `docs/cache-method-provenance.md#paper-backed-methods` |
| Generic interval cache | Baseline policy for proving lifecycle and state reset | `docs/cache-method-provenance.md#cacheforge-policy-map` |
| DeepCache | Later UNet branch reuse policy | `docs/cache-method-provenance.md#paper-backed-methods` |
| FORA / Delta-DiT / PAB | Later DiT block or attention-output policy candidates | `docs/cache-method-provenance.md#paper-backed-methods` |
| SmoothCache / FastCache | Later calibrated DiT cache candidates | `docs/cache-method-provenance.md#paper-backed-methods` |
| TokenCache / ToCa / DuCa | Later token-level policies | `docs/cache-method-provenance.md#paper-backed-methods` |
| FasterCache / AdaCache | Later video-oriented policies | `docs/cache-method-provenance.md#paper-backed-methods` |
| AB-Cache / EB-Cache / FEB-Cache | Later extrapolation or correction policies | `docs/cache-method-provenance.md#paper-backed-methods` |
| ICC | Calibration-required DiT cache with SVD-based decomposition | `docs/cache-method-provenance.md#paper-backed-methods` |
| L2C (Learning-to-Cache) | Learned router-based layer caching for DiT/U-ViT | `docs/cache-method-provenance.md#paper-backed-methods` |
| TaylorSeer / SpeCa / ClusCa | Forecast-policy, speculative, and spatial-clustering token cache methods | `docs/cache-method-provenance.md#paper-backed-methods` |
| MagCache | Magnitude-aware training-free caching for video/image diffusion | `docs/cache-method-provenance.md#paper-backed-methods` |
| EasyCache | Runtime-adaptive transformation-vector reuse | `docs/cache-method-provenance.md#paper-backed-methods` |
| FISEdit | U-Net sparse cache for text-to-image editing | `docs/cache-method-provenance.md#paper-backed-methods` |
| T-GATE | Attention gating/decomposition for text-conditioned diffusion | `docs/cache-method-provenance.md#paper-backed-methods` |
| DiTFastAttn | DiT attention compression (spatial/temporal/conditional) | `docs/cache-method-provenance.md#paper-backed-methods` |
| FRDiff | Universal feature reuse for U-Net/DiT | `docs/cache-method-provenance.md#paper-backed-methods` |
| LazyDiT | Learned lazy-learning layer-skip for DiT | `docs/cache-method-provenance.md#paper-backed-methods` |
| CausalCache-VDM (Ca2-VDM) | Causal KV-cache sharing for autoregressive video diffusion | `docs/cache-method-provenance.md#paper-backed-methods` |
| CacheQuant | Joint cache schedule + quantization for U-Net | `docs/cache-method-provenance.md#paper-backed-methods` |
| QuantCache | Hierarchical latent/layer cache + quantization for video DiT | `docs/cache-method-provenance.md#paper-backed-methods` |
| Skip-DiT | Long-Skip-Connections enabling static cached inference for DiT | `docs/cache-method-provenance.md#paper-backed-methods` |
| GOC | Gradient-optimized cache schedule for DiT | `docs/cache-method-provenance.md#paper-backed-methods` |
| FeMO / FoCa / HiCache / WaveEx / Z-Cache | Survey-listed Cache4Diffusion methods (no code pushed yet) | `docs/cache-method-provenance.md#paper-backed-methods` |

## Study Questions

- What exact model hooks are needed for FLUX-like DiT residual reuse?
- What lifecycle event reliably resets policy state across sampling runs?
- Which thresholds are policy defaults and which must be model-family presets?
- Which capabilities are universal enough to belong in `cacheforge.capabilities`?
- Which behaviors require native support instead of generic adapter compatibility?

## Reference Intake Rule

When adding a new reference:

- Add the project or paper here.
- Add exact paper/project provenance to `docs/cache-method-provenance.md`.
- State what CacheForge should learn from it.
- State what must not be copied.
- Link it from the relevant plan if it affects implementation.
