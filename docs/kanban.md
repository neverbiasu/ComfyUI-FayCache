# CacheForge Kanban

Last updated: 2026-07-08

This board is the shared progress surface for the user, Codex, and OpenCode. Update it whenever a task is accepted, blocked, split, or moved to implementation.

## Board Rules

- Keep cards small enough for one OpenCode run or one Codex review.
- Move a card only when its exit criteria are true.
- Link each implementation card to a plan or task prompt.
- Record blockers explicitly instead of hiding them in notes.
- Runtime implementation starts only after the relevant source-grounded design card is done.

## Status Flow

```mermaid
flowchart LR
    B["Backlog"] --> R["Ready"]
    R --> P["In Progress"]
    P --> V["Review"]
    V --> D["Done"]
    P --> X["Blocked"]
    X --> R
    V --> R
```

## Backlog

| Card | Owner | Exit Criteria | Links |
| --- | --- | --- | --- |

## Ready

| Card | Owner | Exit Criteria | Links |
| --- | --- | --- | --- |
| R2: Normalize naming in README and old roadmap text | OpenCode | `ModelAdapter` wording consistently says Comfy model compatibility adapter; `method` wording is replaced where it means policy | `README.md`, `plans/000-roadmap.md` |

## In Progress

| Card | Owner | Exit Criteria | Links |
| --- | --- | --- | --- |

## Review

| Card | Owner | Exit Criteria | Links |
| --- | --- | --- | --- |
| V1: OpenCode viability for source research | User/Codex | Decide whether OpenCode should be used for broad source research or only smaller implementation tasks | `.opencode/TASK_SOURCE_GROUNDED_COMFYUI.md` |

## Done

| Card | Owner | Evidence | Links |
| --- | --- | --- | --- |
| B6: Real interval cache acceleration MVP | OpenCode | Real interval full-model residual reuse wrapper installed on `policy="interval"`. `GenericIntervalCachePolicy.config` now includes `"policy"` key. `CacheModel.apply()` injects `_policy_instance` into config. `StubModelAdapter.install()` creates real caching wrapper with per-clone state (on `diffusion_model` when available), new-run step-0 detection via `sample_sigmas`, compute/skip decision via policy methods, residual store/reconstruct, and compute fallback on math errors. 10 new runtime tests cover: first-call compute+residual, skip without `apply_model` call, third-call recompute, `max_skip_steps=0` every-step compute, start/end window gating, previous-wrapper isolation, new-run reset+compute, teacache pass-through remains, and debug info differentiation. B6 review-fixes add guarded tensor-like scalar extraction, `transformer_options['sigmas']` fallback for new-run detection, stale-residual clearing, and per-clone state isolation. All 117 direct tests pass. | `.opencode/TASK_B6_REAL_INTERVAL_CACHE_MVP.md`, `cacheforge/adapters/base.py`, `cacheforge/policies/base.py`, `nodes/cache_model.py`, `tests/test_cache_model_runtime.py`, `tests/test_interval_policy.py` |
| B7: Clone cache-method references and source-review provenance | OpenCode/Codex | OpenCode cloned reference repos under `/tmp/cacheforge-references/cache-methods`. Its broad Explore review pass was stopped after hanging, so Codex completed local `rg`/file-anchor review. `docs/cache-method-provenance.md` and `docs/reference-projects.md` now record paper/repo/license/source anchors. AdaCache is now source-backed; Delta-DiT and TokenCache remain no-public-repo-pinned. | `.opencode/TASK_B7_CLONE_CACHE_METHOD_REFERENCES.md`, `docs/cache-method-provenance.md`, `docs/reference-projects.md` |
| B8: Additional cache method and ComfyUI integration reference clones | OpenCode | 8/8 repos cloned (no failures). ICC, Cache4Diffusion, Learning-to-Cache add 5 confirmed methods (ICC, TaylorSeer, SpeCa, ClusCa, L2C) to provenance. 5 ComfyUI cache integration repos cloned with pattern review. All docs updated. Validation passed. | `.opencode/TASK_B8_ADDITIONAL_REFERENCE_CLONES.md`, `docs/cache-method-provenance.md`, `docs/reference-projects.md` |
| B5: TeaCache FLUX design slice | OpenCode | Created `docs/teacache-flux-design.md` with source-reviewed behavior summary, parameter mapping from TeaCache source to CacheForge UI/policy, capability requirements, implementation strategy, decision flowchart, and risk/open questions. Updated `docs/reference-projects.md` (linked design doc, listed reviewed source ranges), `docs/design.md` (pointed at design slice, noted FLUX coefficients as presets), and `plans/cache-interface-design.md` (corrected coefficients tuple length to 5). Source facts grounded in line ranges from `TeaCache4FLUX/teacache_flux.py:105-124`, `:126-214`, `:312-326`. | `docs/teacache-flux-design.md`, `docs/reference-projects.md`, `docs/design.md`, `plans/cache-interface-design.md` |
| B4: Add ComfyUI workflow/API smoke fixtures | OpenCode | Two workflow JSON fixtures (`cacheforge_interval_smoke.json`, `cacheforge_teacache_smoke.json`) with all v1 backend params. `examples/workflows/README.md` explains smoke/schema purpose. `tests/test_comfyui_contracts.py` covers root exports, node mappings, INPUT_TYPES, RETURN_TYPES/NAMES, fixture JSON, widget values, and backend range consistency. 25 contract tests pass with no ComfyUI import. All existing test suites (16+32+21=69 tests) remain green. | `.opencode/TASK_B4_WORKFLOW_API_SMOKE_FIXTURES.md` |
| B1: Implement source-grounded model compatibility layer | OpenCode | `resolve_family_from_model_config()` maps `Flux`/`HunyuanVideo`/`WAN21_T2V`→`flux-like-dit` and `SDXL`/`SDXLRefiner`→`sdxl-unet` by `model_config.__class__.__name__`. `get_model_config()` extracts `model.model.model_config`. Adapters use resolver in `supports()`. Registry has `resolve_adapter()`. 21 tests pass with fake objects, no ComfyUI import. | `.opencode/TASK_B1_MODEL_COMPATIBILITY_LAYER.md` |
| B2: Implement interval policy core | OpenCode | `IntervalPolicyConfig` validates parameters; `GenericIntervalCachePolicy` supports compute/skip decisions, start/end gating, `compute_interval` and `max_skip_steps` semantics, `reset()` lifecycle. 32 deterministic unit tests, no ComfyUI import. | `plans/000-roadmap.md#M3` |
| B3: Implement CacheModel runtime install path | OpenCode | Clones once, resolves policy + compatibility adapter via registry, composes existing wrapper, returns MODEL + debug_info. `install()` sets pass-through wrapper on clone. 16 unit tests with fake ComfyUI objects. `install()` raises `RuntimeError` if model lacks `set_model_unet_function_wrapper`. | `.opencode/TASK_B3_CACHE_MODEL_RUNTIME_INSTALL.md` |
| P1/R1: Source-grounded ComfyUI contract review | Codex | Corrected wrapper contract to ComfyUI's real `(apply_model, args_dict)` signature; source anchors cover model_config, clone, wrapper slot, and transformer_options. Design is ready for B3 runtime install path. | `plans/002-source-grounded-comfyui-contract.md` |
| D1: MVP skeleton | OpenCode/Codex | Importable node mappings, registry stubs, smoke coverage | `plans/001-mvp-skeleton.md` |
| D2: Agent harness entrypoints | Codex | `AGENTS.md`, OpenCode protocol, Superpowers config, project skill | `AGENTS.md`, `.opencode/WORKER_PROTOCOL.md` |
| D3: ComfyUI custom-node standards draft | Codex | Node shape, JS, packaging, registry and reference repo conventions documented | `docs/comfyui-custom-node-standards.md` |
| D4: Source references cloned | Codex/OpenCode | Repos cloned under `/tmp/cacheforge-references` and source anchors recorded | `docs/reference-projects.md` |
| D5: AutoDL validation runbook and reusable skill | Codex | Repository runbook documents AutoDL access policy, mainland network rules, ComfyUI layout, startup checks, CacheForge smoke order, and 2026-07-07 FLUX evidence. Global skill `autodl-comfyui-validation` created and validated under `~/.codex/skills/`. | `docs/autodl-validation-runbook.md`, `~/.codex/skills/autodl-comfyui-validation/SKILL.md` |
| B9: Secondary reference clones from B8 findings | OpenCode/Codex | MagCache, EasyCache, Comfy-WaveSpeed, TaylorSeer, and Awesome-Diffusion-Acceleration-Cache cloned under `/tmp/cacheforge-references/cache-methods/` or `comfyui-cache-integrations/`. All 5 clones succeeded. MagCache (Apache-2.0, NeurIPS 2025), EasyCache (Apache-2.0), TaylorSeer standalone (GPL-3.0, ICCV 2025), Comfy-WaveSpeed (MIT, FBCache), Awesome-Diffusion-Acceleration-Cache (survey/index, 52 papers). All docs updated with source anchors and license status. | `.opencode/TASK_B9_SECONDARY_REFERENCE_CLONES.md`, `docs/cache-method-provenance.md`, `docs/reference-projects.md` |
| B10: Survey-derived reference clones | OpenCode/Codex | 12/12 new survey-listed repos cloned successfully (no failures). FISEdit (Apache-2.0), T-GATE (MIT), DiTFastAttn (MIT), FRDiff (no license), ToCa standalone (GPL-3.0), LazyDiT (no license), CausalCache-VDM (Apache-2.0), OpenDiT (Apache-2.0), CacheQuant (no license), QuantCache (README states Apache-2.0, no separate LICENSE file), Skip-DiT (Apache-2.0), GOC (no license). Cache4Diffusion re-inspected: FeMO/FoCa/HiCache/WaveEx/Z-Cache confirmed as not yet implemented (survey-listed only, no code pushed). All 3 docs updated with licenses and source anchors. Validation passed. | `.opencode/TASK_B10_SURVEY_REFERENCE_CLONES.md`, `docs/cache-method-provenance.md`, `docs/reference-projects.md` |
| B11: Unified policy interface and real TeaCache residual runtime | OpenCode/Codex | Single `CacheModel` now exposes interval/teacache/fbcache/magcache/easycache policy schema. TeaCache installs a real residual cache wrapper with accumulated-distance policy, residual store/reconstruct, start/end/max-skip gates, previous-wrapper composition, new-run reset, and direct tests. FBCache/MagCache/EasyCache are explicit schema/support-only states that resolve to `UNSUPPORTED` through missing capabilities, not silent pass-through. Real ComfyUI FLUX norm1/modulated-signal hook still needs in-app verification/calibration. | `.opencode/TASK_B11_UNIFIED_POLICY_INTERFACE_AND_TEACACHE.md`, `cacheforge/policies/base.py`, `cacheforge/adapters/base.py`, `nodes/cache_model.py`, `tests/test_teacache_policy.py` |
| B12: ComfyUI real smoke harness and acceptance reports | OpenCode | Real-smoke harness (`scripts/comfyui_real_smoke.py`), validation-report structure (`docs/validation-reports/`), instrumentation plan (`docs/instrumentation-plan.md`), real-smoke workflow templates, and Gate D counter implementation exist. All validation tests pass. Gate B/C/D/E are NOT marked complete — they require a real ComfyUI run. | `scripts/comfyui_real_smoke.py`, `docs/validation-reports/README.md`, `docs/instrumentation-plan.md`, `examples/workflows/*_realsmoke.json`, `cacheforge/adapters/base.py`, `tests/test_cache_model_runtime.py` |

## Blocked

| Card | Blocker | Next Action |
| --- | --- | --- |
| X1: Full pytest validation | Local Python 3.13 / pytest initialization segfaults with exit code 139 before test collection | Use `python -m compileall cacheforge nodes` and targeted smoke checks until environment is fixed |
| X2: Broad OpenCode source-research runs | OpenCode repeatedly hung after spawning Explore subagents | Prefer smaller OpenCode implementation tasks; Codex handles source review or prompts OpenCode with narrowly scoped file lists |
| X3: Final real-machine acceptance | Gate B/C/D/E require a real ComfyUI checkout, runnable workflow, and user-provided checkpoint/GPU context | Build B12 harness, then run real workflow smoke with explicit artifact/report policy |

## Current Snapshot

```mermaid
flowchart TD
    D["Done: skeleton, harness, standards, source refs, compat layer, interval policy, source contract, CacheModel runtime install path, workflow/API smoke fixtures, TeaCache FLUX design slice, real interval cache acceleration MVP, secondary reference clones, survey-derived reference clones, unified policy interface, TeaCache residual runtime"] --> R["Ready: normalize naming"]
    X["Blocked: pytest segfault, broad OpenCode source research"] -. constrains .-> R
```

## Update Log

| Date | Update |
| --- | --- |
| 2026-07-06 | Added board. Recorded OpenCode source-research hang, cloned reference repos, source-grounded docs in progress, and next implementation cards. |
| 2026-07-06 | B1 done: model_config resolver, adapter supports() with source-grounded class name map, registry.resolve_adapter(), 21 unit tests. |
| 2026-07-06 | B2 done: `IntervalPolicyConfig`, `IntervalDecision`, `GenericIntervalCachePolicy` core with should_compute/record_compute/record_skip/reset, 32 unit tests. |
| 2026-07-06 | P1/R1 done: corrected source-grounded wrapper contract to ComfyUI's actual `(apply_model, args_dict)` wrapper call before B3. |
| 2026-07-06 | B3 done: `CacheModel.apply()` clones, resolves adapter+policy, checks support, installs pass-through wrapper. `install()` composes with existing wrappers. 14 runtime tests. |
| 2026-07-06 | B3 review-fix: `StubModelAdapter.install()` now raises `RuntimeError` when model lacks `set_model_unet_function_wrapper`. Added 2 tests for missing-wrapper case. 16 runtime tests. |
| 2026-07-06 | B4 done: interval + teacache workflow smoke fixtures, README, 25 contract tests. Validates root exports, node mappings, INPUT_TYPES, RETURN_TYPES/NAMES, fixture JSON structure and widget values. All 94 tests pass. |
| 2026-07-06 | B5 done: `docs/teacache-flux-design.md` created with source-reviewed behavior, parameter mapping, decision flowchart, capability requirements, and risks. `docs/reference-projects.md`, `docs/design.md`, `plans/cache-interface-design.md` updated. Coefficients tuple corrected to 5 floats. |
| 2026-07-06 | B5 review-fix: `TeaCacheResidualPolicy.required_capabilities` now declares `timestep-embedding` (was only `dit-transformer-blocks` + `residual-stream`). `FluxLikeDiTAdapter.capabilities` now declares `timestep-embedding`. Three new tests assert the capability contract. All 101 tests pass. |
| 2026-07-06 | B6 done: real interval cache acceleration MVP. `policy="interval"` now skips model forward calls inside ComfyUI wrapper. Residual = output - input stored on compute steps, reconstructed on skip steps. Policy instance injected into install config. New-run detection via `sample_sigmas`. Teacache remains pass-through. 10 new runtime tests. All 112 tests pass. |
| 2026-07-06 | B6 review-fix: (1) `_detect_new_run` now handles tensor-like timestep/sigmas with `.item()`/`__getitem__` scalar extraction instead of bare `float()` — added `_to_scalar` helper and `test_interval_new_run_tensor_like_timestep`. (2) Residual is cleared on compute-fallback failure so later skips cannot use stale residual — added `state["residual"] = None` in both the force-compute and skip-fallback except blocks, added `test_interval_residual_failure_clears_residual`. (3) Per-clone cache state is closure-local (authoritative) and optionally exposed on `diffusion_model` for inspection; two wrappers on clones sharing the same `diffusion_model` now have independent state — added `test_interval_per_clone_state_independent`. All 115 tests pass. |
| 2026-07-06 | Provenance fix: added `docs/cache-method-provenance.md` and clarified that `interval` / `generic-interval-cache` is an engineering baseline, not a paper method. README, `docs/reference-projects.md`, `docs/design.md`, and `plans/cache-interface-design.md` now point paper-backed methods to explicit paper/project provenance. |
| 2026-07-06 | B7 started: OpenCode tasked to clone cache-method reference repos under `/tmp/cacheforge-references/cache-methods` and update provenance/source-review docs without editing runtime code. |
| 2026-07-06 | B7 done: OpenCode cloned `sd-perturbed-attention`, `TeaCache`, `DeepCache`, `FORA`, `DuCa`, `FastCache`, `EB-Cache`, `FasterCache`, `SmoothCache`, `AB-Cache`, `AdaCache`, and `VideoSys` under `/tmp/cacheforge-references/cache-methods`. Broad OpenCode Explore review hung and was interrupted; Codex completed local source-anchor review. Provenance docs now include license status and source anchors. |
| 2026-07-06 | B8 started: additional paper/cache repos and ComfyUI cache integration repos selected for clone/source intake. |
| 2026-07-06 | B8 done: Cloned ICC, Cache4Diffusion (TaylorSeer/SpeCa/ClusCa), Learning-to-Cache under `/tmp/cacheforge-references/cache-methods/`. Cloned ComfyUI-TeaCache, ComfyUI-WanVideoWrapper, ComfyUI-HunyuanVideoWrapper, ComfyUI-TeaCacheHunyuanVideo, ComfyUI-TangoFlux under `/tmp/cacheforge-references/comfyui-cache-integrations/`. All 8 clone targets succeeded. No 404s or clone failures. Methods confirmed: ICC (CVPR 2025), TaylorSeer (ICCV 2025), SpeCa (ACM MM 2025), ClusCa (ACM MM 2025), L2C (arXiv 2406.01733). OmniCache not found in Cache4Diffusion. Delta-DiT and TokenCache remain no-repo-pinned. ComfyUI integration patterns: ComfyUI-TeaCache uses single-node dispatch + patch.multiple(); WanVideoWrapper uses CACHEARGS custom type chaining. All docs updated. Validation passed. |
| 2026-07-06 | B9 started: secondary reference clones selected from B8 findings (`MagCache`, `EasyCache`, `Comfy-WaveSpeed`, `TaylorSeer`, `Awesome-Diffusion-Acceleration-Cache`). |
| 2026-07-06 | B9 done: All 5 secondary references cloned successfully. MagCache (Apache-2.0, NeurIPS 2025), EasyCache (Apache-2.0), TaylorSeer standalone (GPL-3.0, ICCV 2025, broader model support than Cache4Diffusion clone), Comfy-WaveSpeed (MIT, FBCache model-agnostic nodes), Awesome-Diffusion-Acceleration-Cache (52-paper survey/index). All docs updated. |
| 2026-07-06 | B10 started: Codex review found additional survey-listed implementation repos not yet cloned (`diffusers-hetu`, `T-GATE`, `DiTFastAttn`, `FRDiff`, `ToCa`, `lazydit`, `CausalCache-VDM`, `OpenDiT`, `CacheQuant`, `QuantCache`, `Skip-DiT`, `GOC_ICCV2025`) plus Cache4Diffusion-hosted methods to re-inspect. |
| 2026-07-06 | B10 done: 12/12 survey-listed repos cloned successfully under `/tmp/cacheforge-references/cache-methods/`. Newly source-backed methods: FISEdit (AAAI 2024, Apache-2.0), T-GATE (arXiv 2404.02747, MIT), DiTFastAttn (MIT), FRDiff (arXiv 2312.03517, no license), ToCa standalone (ICLR 2025, GPL-3.0), LazyDiT (AAAI 2025, no license), CausalCache-VDM (ICML 2025, Apache-2.0), OpenDiT/PAB (Apache-2.0), CacheQuant (CVPR 2025, no license), QuantCache (ICCV 2025, README states Apache-2.0 but no separate LICENSE file), Skip-DiT (ICCV 2025, Apache-2.0), GOC (ICCV 2025, no license). Cache4Diffusion re-inspection confirms FeMO/FoCa/HiCache/WaveEx/Z-Cache are survey-listed but not yet implemented (no code pushed). Docs updated. Validation passed. |
| 2026-07-06 | B11 started: unify `CacheModel` policy schema for interval/teacache/fbcache/magcache/easycache and implement real TeaCache FLUX-family residual cache runtime while keeping FBCache/MagCache/EasyCache as explicit schema/support-only states. |
| 2026-07-06 | B11 done: `CacheModel` policy dropdown now includes interval/teacache/fbcache/magcache/easycache. `TeaCacheResidualPolicy` now has real config, FLUX coefficients, accumulated relative-L1 decision, first/last/start/end/max-skip guards, per-stream state, and reset. Adapter installs a TeaCache residual wrapper through `set_model_unet_function_wrapper()` with previous-wrapper composition and residual fallback behavior. FBCache/MagCache/EasyCache are registered schema-only policies with explicit missing-capability `UNSUPPORTED` results. Direct validation passed; pytest still hangs in this local Python environment, so direct test runners remain authoritative for now. |
| 2026-07-06 | Acceptance bar raised: added `docs/acceptance.md` with Gate A-F. Direct tests are only Gate A. Final acceptance requires real ComfyUI import, real workflow smoke, acceleration evidence, and quality sanity. Added B12 as the next ready card for real-smoke harness/reporting. |
| 2026-07-08 | Added `docs/autodl-validation-runbook.md` and global `autodl-comfyui-validation` skill. Future AutoDL runs must announce remote access intent, avoid credential persistence, and follow the runbook's network/model/workflow checks. |
