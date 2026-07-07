# Support Matrix Principles

## Status Levels

| Status | Meaning |
| --- | --- |
| `native` | Implemented and tested for this model family. |
| `adapter-compatible` | Capability requirements match, but testing is lighter or generic. |
| `needs-calibration` | Mechanically works, but thresholds/presets need validation. |
| `needs-port` | The method is plausible but needs adapter work. |
| `unsupported` | Required capabilities are absent or conceptually mismatched. |

## Capability Examples

| Capability | Useful For |
| --- | --- |
| `sigma_schedule` | Start/end step gating, sampler-aware state reset. |
| `residual_stream` | TeaCache-like residual reuse, interval cache. |
| `modulated_input_delta` | TeaCache-style timestep embedding delta. |
| `transformer_blocks` | DiT block-level cache methods. |
| `attention_tokens` | ToCa/Duca-like token cache methods. |
| `unet_skip_branch` | DeepCache-like UNet methods. |
| `temporal_tokens` | Video cache methods. |

## Design Rule

A policy must never inspect a concrete model class directly. It asks for capabilities; the adapter owns model-specific knowledge.
