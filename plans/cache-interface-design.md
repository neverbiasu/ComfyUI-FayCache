# Cache Interface Design

## Decision Record

User decisions for v1:

- One `CacheModel` node.
- No `CacheConfig` node or `CACHE_CONFIG` chaining in v1.
- Backend declares every v1 parameter; JavaScript may hide/show widgets but must not be the only source of schema truth.
- Use `policy`, not `method`, for the node selector.
- Keep a user-friendly strength knob, but expose advanced policy parameters from the start.
- Model-family detection must be source-grounded in ComfyUI's `model.model_config` flow, not guessed from `diffusion_model` attributes.
- Source check: current ComfyUI stores config at `ModelPatcher.model.model_config` after `comfy/sd.py:1853-1905` calls `model_detection.model_config_from_unet()`.

## CacheParams: Unified Config Structure

```python
@dataclass(frozen=True)
class CacheParams:
    policy: str                         # teacache / interval / ...
    policy_strength: float = 0.5        # 0=conservative 1=aggressive
    start_step: int = 0
    end_step: int = -1                  # -1 = until end
    compute_interval: int = 3           # max interval between computes
    change_threshold: float | None = None
    max_skip_steps: int = 3
```

v1 does NOT define a custom ComfyUI type (`CACHE_CONFIG`) for chaining. Parameters flow through node widgets only.

## Baseline 1: Generic Interval Cache

```python
@dataclass(frozen=True)
class IntervalCacheParams(CacheParams):
    policy: str = "interval"
    compute_interval: int = 3
```

- Provenance: this is not a paper method. It is an engineering baseline for
  proving wrapper lifecycle, cache reset, support checks, and benchmark harness
  behavior. Paper-backed methods are tracked in
  `docs/cache-method-provenance.md`.
- Simplest: skip block forward by interval
- Required capability: `residual-stream`
- Works with both DiT (FLUX) and UNet (SDXL) — no block-type-specific code

## Method 2: TeaCache

```python
@dataclass(frozen=True)
class TeaCacheParams(CacheParams):
    policy: str = "teacache"
    change_threshold: float | None = None   # None = auto from policy_strength
    coefficients: tuple[float, float, float, float, float] | None = None  # per-model preset
    max_skip_steps: int = 3
```

The FLUX-family coefficients are 5 floats (source:
`TeaCache4FLUX/teacache_flux.py:113`):
`[4.98651651e+02, -2.83781631e+02, 5.58554382e+01, -3.82021401e+00,
2.64230861e-01]`. Corrected from earlier 3-float placeholder. See
`docs/teacache-flux-design.md` for full parameter mapping and design details.

- Required capabilities: `dit-transformer-blocks` + `timestep-embedding`
- Required runtime behavior now exists for the residual-cache path:
  compute steps store `output - input`, skip steps reconstruct `input + residual`,
  and the policy uses accumulated relative-L1 distance with the FLUX coefficient
  preset. Real ComfyUI FLUX `norm1`/modulated-input extraction still needs
  in-app verification and calibration before claiming native quality support.
- v1 targets FLUX-like DiT only; UNet variant is future work.

## Schema-Only Policies

The single `CacheModel` node may list future policies before runtime support is
implemented, but unsupported combinations must be explicit product states, not
silent pass-throughs.

| Policy | Unified Params | Runtime Status |
| --- | --- | --- |
| `fbcache` | `change_threshold`, `start_step`, `end_step`, `max_skip_steps` | Schema/support only; requires `first-block-residual`. |
| `magcache` | `change_threshold`, `start_step`, `end_step`, `max_skip_steps` | Schema/support only; requires `magnitude-observation`. |
| `easycache` | `change_threshold`, `start_step`, `end_step` | Schema/support only; requires `transformation-vector`. |

## What v1 Does NOT Include

- **ToMe** (Token Merging): orthogonal to step-skip caching. If added later, it's a separate node.
- **DeepCache**: skip-type caching but per-block, not per-step. Future work.
- **CacheConfig node**: v1 uses single node with dynamic JS widgets. Config chaining is for v2+.

## ComfyUI Node Design

### CacheModel — Single Entry Node

```python
class CacheModel:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "model": ("MODEL",),
                "policy": (["interval", "teacache", "fbcache", "magcache", "easycache"],),
                "policy_strength": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01}),
                "start_step": ("INT", {"default": 0, "min": 0}),
                "end_step": ("INT", {"default": -1, "min": -1}),
                "compute_interval": ("INT", {"default": 3, "min": 1}),
                "change_threshold": ("FLOAT", {"default": 0.15, "min": 0.0, "max": 1.0, "step": 0.01}),
                "max_skip_steps": ("INT", {"default": 3, "min": 1}),
            },
        }

    RETURN_TYPES = ("MODEL", "STRING",)
    RETURN_NAMES = ("MODEL", "debug_info",)
    FUNCTION = "apply"
    CATEGORY = "CacheForge/"
    DESCRIPTION = "Apply a cache policy to a diffusion model."

    def apply(self, model, policy, policy_strength, start_step, end_step, compute_interval, change_threshold, max_skip_steps):
        model = model.clone()
        params = build_cache_params(policy, policy_strength, start_step, end_step, compute_interval, change_threshold, max_skip_steps)
        adapter = resolve_adapter(model)
        cache_policy = resolve_policy(policy, params)
        registry.check_support(adapter, cache_policy)
        adapter.install(model, cache_policy.config)
        return (model, f"policy={policy}, model={adapter.model_family}")
```

## Dynamic UI Rendering (JS Side)

`web/js/cache_model.js`:

```javascript
const POLICY_PARAMS = {
    interval: [
        {name: "compute_interval", visible: true},
    ],
    teacache: [
        {name: "change_threshold", visible: true},
        {name: "max_skip_steps", visible: true},
    ],
};

function setupPolicyWidgets(node) {
    const policyWidget = node.widgets.find(w => w.name === "policy");
    if (!policyWidget) return;

    const rebuild = () => {
        const policy = policyWidget.value;
        // v1 backend declares all fields; JS only hides or shows already-declared widgets.
    };

    policyWidget.callback = () => rebuild();
}
```

## Policy → Capability Mapping

| Policy | Required Capabilities | Initial Adapter |
|--------|----------------------|-----------------|
| interval | `residual-stream` | FluxLikeDiTAdapter, SDXLUNetAdapter |
| teacache | `dit-transformer-blocks`, `residual-stream`, `timestep-embedding` | FluxLikeDiTAdapter |
| fbcache | `residual-stream`, `first-block-residual` | none in v1 |
| magcache | `residual-stream`, `dit-transformer-blocks`, `timestep-embedding`, `magnitude-observation` | none in v1 |
| easycache | `residual-stream`, `dit-transformer-blocks`, `timestep-embedding`, `transformation-vector` | none in v1 |

## Next Steps

- [x] Architecture analysis and competitive review
- [x] Source review: verify ComfyUI `model.model_config`, checkpoint detection, clone, and wrapper behavior from cloned ComfyUI source
- [x] Replace old `hasattr(diffusion_model, ...)` detection notes with source-grounded `model_config` design
- [ ] Implement dynamic JS widget CacheModel MVP
- [ ] Implement Generic Interval Cache forward skip logic (M3)
- [ ] Initial FluxLikeDiTAdapter + interval policy
- [ ] State lifecycle management (sampling-level reset)
