# TeaCache FLUX Design Slice

## Purpose

Define how CacheForge re-expresses the TeaCache FLUX accelerated-inference
method through ComfyUI adapter/policy contracts. This slice covers behavior,
parameter mapping, capability requirements, and open risks — it does not
implement or port TeaCache runtime code.

## Non-Goals

- Porting TeaCache's diffusers monkey-patch (`teacache_flux.py:312`) into
  CacheForge.
- Computing or re-calibrating polynomial coefficients for FLUX.
- Supporting TeaCache on non-FLUX model families in v1.
- Implementing UNet-style TeaCache (residual reuse across decoder blocks
  instead of full-model skip).

## Source-Reviewed Behavior Summary

From `TeaCache4FLUX/teacache_flux.py:105-124` and `126-214`:

### Decision Cycle

TeaCache for FLUX makes a per-step compute-vs-skip decision using accumulated
relative L1 distance on the modulated (norm1) input:

1. **Clone inputs** — `hidden_states` and timestep embedding `temb` are
   cloned at the start of the forward pass (`:105-107`).
2. **Obtain modulated input** — Run the first transformer block's `norm1`
   on the cloned `inp` with `emb=temb_` to get `modulated_inp` (`:108`).
3. **First and last step** — Always compute; reset accumulated distance
   (`:109-111`).
4. **Intermediate steps** — Compute relative L1 between current and previous
   `modulated_inp`, rescale through a FLUX-specific 5-coefficient polynomial,
   and accumulate (`:113-115`).
5. **Threshold check** — If accumulated distance < `rel_l1_thresh`, skip;
   otherwise compute and reset accumulator (`:116-120`).
6. **Record state** — Store `previous_modulated_input`, increment step
   counter `cnt`, wrap counter at `num_steps` (`:121-124`).

### Skip Path

```
hidden_states += previous_residual
```

(`:128`) — Add the cached residual to the current hidden states. No
transformer blocks run.

### Compute Path

1. Clone `ori_hidden_states = hidden_states.clone()` (`:130`).
2. Run all `transformer_blocks` (double-stream) and
   `single_transformer_blocks` (single-stream) (`:131-213`).
3. After both block groups, compute residual
   `previous_residual = hidden_states - ori_hidden_states` (`:214`).

This is the standard residual-caching pattern: output = input + residual on
skip; residual = output - input on compute.

### Upstream Integration Pattern (What NOT to Copy)

`teacache_flux.py:312-326` monkey-patches `FluxTransformer2DModel.forward`
with `teacache_forward` and stores TeaCache state as **class-level attributes**
on the transformer class (`enable_teacache`, `cnt`, `num_steps`,
`rel_l1_thresh`, `accumulated_rel_l1_distance`, `previous_modulated_input`,
`previous_residual`).

CacheForge must not copy this pattern. Instead, re-express through:
- ComfyUI `model.clone()` + `set_model_unet_function_wrapper()`
- Per-instance state on the diffusion model, not class-level globals
- Adapter hooks that understand ComfyUI FLUX block layout

## Parameter Mapping

| TeaCache Source Symbol | CacheForge Equivalent | Notes |
|---|---|---|
| `rel_l1_thresh` | `change_threshold` | User-facing float; direct mapping. |
| `0, 0.25, 0.4, 0.6, 0.8` presets (TeaCache4FLUX/README.md:4) | `policy_strength` mapping proposal: `0.0→0`, `0.25→0.25`, `0.5→0.4`, `0.75→0.6`, `1.0→0.8` | Linear interpolation between presets; subject to calibration. |
| `[4.98651651e+02, -2.83781631e+02, 5.58554382e+01, -3.82021401e+00, 2.64230861e-01]` (`:113`) | FLUX-family preset, not a v1 user widget | 5 coefficients (note: existing plan had outdated `tuple[float, float, float]`). Stored per model family in policy config. |
| `num_steps`, `cnt` (`:122-124`) | Derived from `transformer_options["sample_sigmas"]` | Sampling lifecycle: `len(sigmas) - 1` = `num_steps`. Counter managed inside wrapper. |
| `previous_modulated_input` (`:121`) | Per-stream cache state key | Stored on `diffusion_model.cache_state[stream]["prev_modulated"]` |
| `previous_residual` (`:214`) | Per-stream cache state key | Stored on `diffusion_model.cache_state[stream]["prev_residual"]` |
| `accumulated_rel_l1_distance` (`:115`) | Per-stream cache state key | Stored on `diffusion_model.cache_state[stream]["accumulated"]` |
| First step (`cnt == 0`) and last step (`cnt == num_steps - 1`) always compute (`:109`) | Policy invariant | Hard-coded in policy decision logic; not parameterized. |
| `max_skip_steps` | CacheForge safety cap | Not present in upstream FLUX example; added to prevent excessive skip chains. |

### `policy_strength` to `change_threshold` Mapping

```
policy_strength=0.0  → change_threshold=0.0   (original, no skip)
policy_strength=0.25 → change_threshold=0.25  (~1.5x speedup)
policy_strength=0.5  → change_threshold=0.4   (~1.8x speedup)
policy_strength=0.75 → change_threshold=0.6   (~2.0x speedup)
policy_strength=1.0  → change_threshold=0.8   (~2.25x speedup)
```

Intermediate values are linearly interpolated. This mapping is a proposal and
requires calibration validation before claiming native support.

## Capability Requirements

| Capability | Required By | Why |
|---|---|---|
| `dit-transformer-blocks` | TeaCachePolicy | Must access `transformer_blocks[0].norm1` for modulated input |
| `residual-stream` | TeaCachePolicy | Residual caching (output - input on compute, add on skip) |
| `timestep-embedding` | TeaCachePolicy | Must clone `temb` for norm1 modulation query |
| `cfg-separate-streams` | Open question | FLUX CFG uses cond/uncond streams. TeaCache varies them independently. CacheForge design (harness.md:118-131) mandates per-stream state with OR decision logic, but the upstream FLUX example does not handle CFG separately — it relies on the batch dimension. CacheForge must validate whether per-stream state is needed or the batch approach suffices. |

## ComfyUI Implementation Strategy

### Architecture

```
CacheModel.apply()
  └─ model.clone()
  └─ resolve_adapter(model)  → FluxLikeDiTAdapter
  └─ resolve_policy("teacache", params)  → TeaCacheResidualPolicy
  └─ registry.check_support(adapter, policy)
  └─ adapter.install(model, policy.config)
       └─ model.set_model_unet_function_wrapper(wrapper)
```

### Wrapper Responsibilities

The wrapper installed via `set_model_unet_function_wrapper` must:

1. **Detect sampling start** — Match `timestep[0]` against
   `transformer_options["sample_sigmas"][0]` to reset cache state
   (`harness.md:119`).
2. **Extract per-stream info** — Read `cond_or_uncond` from
   `transformer_options` to identify CFG streams.
3. **Apply TeaCache decision** — For each stream, run the modulated-input
   query (via adapter hook into `transformer_blocks[0].norm1`), compute
   accumulated distance, decide compute/skip.
4. **OR decision** — If any stream needs compute, all streams compute.
5. **Execute** — On compute: call through to original wrapper/model and
   compute residual. On skip: add cached residual to input.
6. **Cleanup** — After last step, clear tensor references.

### What the Adapter Must Provide

`FluxLikeDiTAdapter` exposes:

- `norm1` hook — Access to `transformer_blocks[0].norm1(inp, emb=temb_)`
  to produce `modulated_inp`, `gate_msa`, `shift_mlp`, `scale_mlp`,
  `gate_mlp` (only `modulated_inp` is needed for TeaCache).
- Block structure information — Number and type of transformer blocks
  for source compatibility checks.

### What the Policy Owns

`TeaCacheResidualPolicy` owns:

- The `rel_l1_thresh` / `change_threshold` parameter.
- The `policy_strength` → threshold mapping.
- The FLUX polynomial coefficients (as a per-family preset).
- The `max_skip_steps` safety cap.
- The first/last-step compute invariant.
- The `should_compute(stream_state, step)` decision function.
- The `required_capabilities` set.

## Decision Flowchart

```mermaid
flowchart TD
    START["Forward call for one stream"] --> CLONE["Clone hidden_states, temb"]
    CLONE --> MODULATED["Query norm1(inp, emb=temb_)<br/>→ modulated_inp"]
    MODULATED --> CHECK{"cnt == 0<br/>or<br/>cnt == num_steps-1?"}
    CHECK -->|Yes| COMPUTE["Compute: run blocks<br/>residual = output - input<br/>Reset accumulated distance"]
    CHECK -->|No| DISTANCE["Compute rel_l1(current, previous)<br/>rescale via polynomial<br/>accumulate"]
    DISTANCE --> THRESHOLD{"accumulated >=<br/>change_threshold?"}
    THRESHOLD -->|Yes| COMPUTE
    THRESHOLD -->|No| SKIP["Skip: output = input + cached_residual"]
    COMPUTE --> STORE["Store previous_modulated_input<br/>Store residual<br/>cnt += 1"]
    SKIP --> STORE
    STORE --> WRAP{"cnt == num_steps?"}
    WRAP -->|Yes| RESET["cnt = 0"]
    WRAP -->|No| DONE["Done"]
    RESET --> DONE
```

## Risk / Open Questions

| Risk | Impact | Mitigation |
|---|---|---|
| **ComfyUI FLUX block names differ from diffusers** | `transformer_blocks[0].norm1` may not exist or may have different structure. | Source-review ComfyUI's FLUX model construction before implementation. Use adapter hook to abstract block access. |
| **Equivalent modulated input from ComfyUI FLUX** | ComfyUI may apply norm1 inside a fused or custom block. The exact `modulated_inp` access point must be verified. | Document the expected ComfyUI FLUX block layout; fail with clear error if not found. |
| **CFG cond/uncond state separation** | Upstream FLUX TeaCache uses batch processing (cond+uncond in one forward). CacheForge may need per-stream state. | Implement per-stream state with OR decision; verify against batch approach during calibration. |
| **ControlNet / LoRA wrapper composition** | Existing wrappers on the model_options slot must be composed, not overwritten. | Use the compose-with-previous pattern from `harness.md:93-112`. |
| **Exact timestep index detection** | `sample_sigmas` matching may fail for non-standard sampler configurations. | Test against multiple samplers; fall back to a counter-based approach. |
| **Calibration needed** | Threshold mapping and polynomial coefficients are research results; CacheForge must calibrate before claiming native FLUX support. | Mark TeaCache on FLUX as `experimental` / `NEEDS_CALIBRATION` until validated. |
| **`max_skip_steps` interaction** | Upstream FLUX example has no skip-chain cap. Adding one may alter behavior at high thresholds. | Test both with and without cap during calibration. |

## References

- `TeaCache4FLUX/README.md:4` — threshold presets and speedup claims
- `TeaCache4FLUX/teacache_flux.py:105-124` — decision cycle
- `TeaCache4FLUX/teacache_flux.py:126-214` — skip/compute paths
- `TeaCache4FLUX/teacache_flux.py:312-326` — monkey-patch pattern (do not copy)
- `TeaCache/README.md:143-144` — coefficient transferability between similar structures
- `docs/harness.md:86-112` — ComfyUI wrapper contract
- `docs/harness.md:116-131` — cache state lifecycle and CFG stream isolation
- `docs/design.md:111-129` — existing TeaCache design overview
- `plans/cache-interface-design.md:44-57` — TeaCache params and capabilities
