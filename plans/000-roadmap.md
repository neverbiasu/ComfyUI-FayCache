# 000 Roadmap

## North Star

Build a ComfyUI custom node framework that can host 10+ diffusion cache acceleration methods while making model support explicit and testable.

## Non-goals

- Do not claim universal support across all diffusion models.
- Do not port every cache paper before the adapter/policy contract is proven.
- Do not hide unsupported combinations behind runtime failures.

## Architecture

```text
nodes/
  cache_model.py

cacheforge/
  capabilities.py
  registry.py
  runtime.py
  adapters/
    flux.py
    sdxl_unet.py
  policies/
    teacache.py
    interval.py
```

## Milestones

### M0: Repository Skeleton

Deliverables:

- README.
- Codex/OpenCode workflow docs.
- Initial implementation plan.
- Architecture notes.

Acceptance:

- A new agent can understand the project direction in under 10 minutes.
- OpenCode can pick up `plans/001-mvp-skeleton.md` without extra context.

### M1: ComfyUI Node Skeleton

Deliverables:

- Importable custom node package.
- `NODE_CLASS_MAPPINGS`.
- Stub `CacheModel` and `CacheSupportInspector`.
- No real model patching yet.

Acceptance:

- Python import smoke test passes.
- Nodes have stable input/output contracts.

### M2: Capability Registry

Deliverables:

- Capability enum or constants.
- `ModelAdapter` protocol.
- `CachePolicy` protocol.
- Registry that computes support status.

Acceptance:

- Unit tests cover supported, unsupported, and needs-calibration combinations.

### M3: First Real Policy

Deliverables:

- Generic interval residual reuse policy. This is an engineering baseline, not
  a paper-backed method; paper-backed policies must be recorded in
  `docs/cache-method-provenance.md`.
- Minimal model adapter for one ComfyUI model family.
- Sampling lifecycle state reset.

Acceptance:

- A toy or mocked forward path demonstrates skip/reuse behavior.
- State does not leak across sampling runs.

### M4: TeaCache-like Policy

Deliverables:

- TeaCache-style policy.
- FLUX-like adapter.
- Preset thresholds.

Acceptance:

- The adapter/policy split remains intact.
- The policy declares capabilities instead of hard-coding one model.

### M5: SDXL UNet Route

Deliverables:

- SDXL/UNet adapter.
- DeepCache-like or branch interval baseline.

Acceptance:

- UNet-specific capabilities do not pollute DiT adapters.

## Open Questions

- Support matrix: runtime-derived (REJECTED static YAML — would drift from code).
- Should the first real adapter target FLUX, Wan2.1, or SDXL?
- How much of ComfyUI-TeaCache can be referenced without copying code?
- How should benchmark workflows be stored without large model assets?
