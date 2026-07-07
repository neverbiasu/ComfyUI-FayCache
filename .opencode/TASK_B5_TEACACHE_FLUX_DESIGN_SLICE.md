# OpenCode Task: B5 TeaCache FLUX Design Slice

## Active Board Card

`docs/kanban.md` card B5: TeaCache FLUX design slice.

## Task

Create a source-reviewed TeaCache FLUX design slice for CacheForge.

This is documentation/design only. Do not implement TeaCache runtime behavior,
do not port code, and do not modify policy/adapter/node runtime files.

## Required Reading

- `AGENTS.md`
- `docs/kanban.md`
- `docs/harness.md`
- `docs/design.md`
- `docs/reference-projects.md`
- `plans/cache-interface-design.md`
- `/tmp/cacheforge-references/TeaCache/TeaCache4FLUX/README.md`
- `/tmp/cacheforge-references/TeaCache/TeaCache4FLUX/teacache_flux.py`
- `/tmp/cacheforge-references/TeaCache/README.md`

## Ownership

OpenCode may edit only:

- `docs/teacache-flux-design.md`
- `docs/reference-projects.md`
- `docs/design.md`
- `plans/cache-interface-design.md`
- `docs/kanban.md`

Do not edit runtime code, tests, examples, JavaScript, README, pyproject, or
docs outside the Ownership list.

## Source Facts To Capture

Ground the design in local TeaCache source paths and line numbers.

At minimum capture:

- `TeaCache4FLUX/README.md` states reported FLUX thresholds:
  - `rel_l1_thresh=0` original
  - `0.25` about 1.5x
  - `0.4` about 1.8x
  - `0.6` about 2.0x
  - `0.8` about 2.25x
- `TeaCache4FLUX/teacache_flux.py:105-124`
  - TeaCache is gated by `enable_teacache`.
  - It clones `hidden_states` and timestep embedding `temb`.
  - It obtains `modulated_inp` from `transformer_blocks[0].norm1(inp, emb=temb_)`.
  - First step and last step force compute and reset accumulated distance.
  - Intermediate steps compute relative L1 against `previous_modulated_input`.
  - Relative L1 is rescaled by a FLUX-specific polynomial:
    `[4.98651651e+02, -2.83781631e+02, 5.58554382e+01, -3.82021401e+00, 2.64230861e-01]`.
  - Accumulated distance below `rel_l1_thresh` skips; otherwise compute and
    reset the accumulator.
  - It stores `previous_modulated_input`, increments `cnt`, and resets `cnt`
    after `num_steps`.
- `TeaCache4FLUX/teacache_flux.py:126-214`
  - skip path adds `previous_residual` to `hidden_states`.
  - compute path stores `ori_hidden_states`, runs transformer blocks, then sets
    `previous_residual = hidden_states - ori_hidden_states`.
- `TeaCache4FLUX/teacache_flux.py:312-326`
  - upstream example monkey-patches `FluxTransformer2DModel.forward` and stores
    state on the transformer class.
  - CacheForge must not copy that strategy; it should re-express the behavior
    through ComfyUI clone/wrapper/adapter contracts.
- `TeaCache/README.md:143-144`
  - upstream suggests coefficients can transfer only between similar model
    structures, reinforcing per-family calibration.

## Required Design Content

Create `docs/teacache-flux-design.md` with:

- Purpose and non-goals.
- Source-reviewed behavior summary.
- Parameter mapping table from TeaCache source to CacheForge UI/policy:
  - `rel_l1_thresh` -> `change_threshold`
  - threshold presets -> `policy_strength` mapping proposal
  - polynomial coefficients -> FLUX-family preset, not user-facing v1 widget
  - `num_steps` / `cnt` -> sampling lifecycle derived from
    `transformer_options["sample_sigmas"]`
  - `previous_modulated_input`, `previous_residual`, accumulated distance ->
    per-sampling cache state
  - first/last step compute -> policy invariant
  - `max_skip_steps` -> CacheForge safety cap beyond upstream FLUX example
- Capability requirements:
  - `dit-transformer-blocks`
  - `residual-stream`
  - `timestep-embedding`
  - any open question around `cfg-separate-streams`
- ComfyUI implementation strategy:
  - clone once in `CacheModel`
  - install through `set_model_unet_function_wrapper`
  - do not monkey-patch diffusers classes
  - do not store global/class-level state
  - use adapter hooks or wrapped forward only after source review of ComfyUI
    FLUX block layout
- Risk/open questions:
  - ComfyUI FLUX block names may differ from diffusers
  - how to get equivalent modulated input from ComfyUI FLUX
  - CFG cond/uncond state separation
  - controlnet / LoRA wrapper composition
  - exact timestep index detection
  - calibration needed before claiming native support
- A small Mermaid flowchart of the TeaCache decision cycle.

Also update:

- `docs/reference-projects.md` TeaCache row to link the new design doc and list
  reviewed source ranges.
- `docs/design.md` TeaCache section to point at the design slice and mention
  FLUX coefficients stay as presets.
- `plans/cache-interface-design.md` TeaCache section to correct coefficient
  tuple length if needed and link the design slice.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_comfyui_contracts.py
python tests/test_cache_model_runtime.py
python tests/test_interval_policy.py
python tests/test_model_adapters.py
```

No runtime files are expected to change, but these commands prove the docs-only
slice did not break imports/tests.

If you try pytest and it segfaults, report the exact command and exit code.

## Kanban Update

If implementation and validation pass:

- Move B5 from Backlog to Done in `docs/kanban.md`.
- Add concise source-review evidence.
- Update the Current Snapshot if needed.
- Add an Update Log entry.

If blocked:

- Move B5 to Blocked and state the blocker.

## Final Report

```text
Summary:
- ...

Changed files:
- ...

Validation:
- ...

Notes / blockers:
- ...
```
