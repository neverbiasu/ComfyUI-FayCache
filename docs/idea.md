# Idea: ComfyUI Cache Acceleration Framework

## One-line Summary

Build a ComfyUI-first framework that hosts many diffusion cache acceleration methods through explicit model adapters, cache policies, and a support matrix.

## Why This Exists

TeaCache-style ComfyUI integration proves that model patching can work in practice, but each model family still needs custom handling. A credible library should make that reality visible instead of hiding it.

## Core Bet

The useful abstraction is not:

```text
cache_method(model) -> faster_model
```

The useful abstraction is:

```text
ModelAdapter.provides capabilities
CachePolicy.requires capabilities
Registry computes support status
ComfyUI node installs only valid combinations
```

## First Supported Families

- FLUX-like DiT models.
- SDXL/Stable Diffusion UNet models.

## First Policies

- Generic interval cache baseline. This is a CacheForge engineering baseline,
  not a paper method.
- TeaCache-like residual reuse.

## Later Policies

- DeepCache-like UNet branch reuse.
- SmoothCache.
- FastCache.
- ToCa.
- Duca.
- FasterCache.
- AdaCache.
- AB-Cache.
- EB/FEB-style cache.

Names without pinned paper/project provenance must stay out of the roadmap until
source discovery resolves what paper/repo they refer to.

Every paper-backed policy must be recorded in
`docs/cache-method-provenance.md` before implementation.

## Credibility Boundary

This project should say:

> We support many methods across many popular ComfyUI model families with explicit support levels.

It should not say:

> Every method automatically works on every model.
