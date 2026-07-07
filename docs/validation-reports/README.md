# CacheForge Validation Reports

This directory stores lightweight text reports from real ComfyUI smoke runs.
Use these to pass Gates B through E of `docs/acceptance.md`.

## What Belongs Here

- Small text reports (`*.md` or `.txt`) recording a single smoke run.
- Debug info output captured from the `CacheForgeCacheModel` node.
- Baseline vs cached compute/skip/fallback counts.
- Workflow-level pass/fail and artifact paths (checkpoint name, seed, resolution).
- Known limitations or blockers observed during the run.

## What Must Never Be Committed

- Model weights (`.safetensors`, `.ckpt`, `.bin`, etc.).
- Generated images (`.png`, `.jpg`, `.webp`, etc.).
- Benchmark output directories.
- Large log files (>100 KB).
- GPU profiling traces.

## Report Template

Each report should include:

```text
# Validation Report: YYYY-MM-DD

## Environment
- ComfyUI commit: <hash>
- CacheForge commit: <hash>
- Python version: <version>
- Device: <GPU/CPU model>
- Checkpoint: <name> (<family, e.g. flux-like-dit>)

## Smoke Run
- Policy: <interval | teacache | fbcache | magcache | easycache>
- Workflow: <path to workflow JSON>
- Seed: <integer>
- Sampler: <name>
- Steps: <count>

## Results
- Baseline forward calls: <count>
- Cached compute calls: <count>
- Cached skip calls: <count>
- Fallback count: <count>
- Reset events: <count>
- Debug info: <string from node output>
- Output generated: <yes/no>
- Exceptions/NaNs/device errors: <none or description>
- Two-run stability: <pass/fail>

## Gate Status
- Gate B (import + registration): <pass/fail>
- Gate C (real workflow smoke): <pass/fail>
- Gate D (acceleration evidence): <pass/fail>
- Gate E (quality sanity): <pass/fail>

## Blocker Notes
<optional: what prevented a full pass>
```

## How to Record

1. Run a baseline workflow (no CacheForge node) and record forward calls.
2. Run the same workflow with `CacheForgeCacheModel` and the target policy.
3. Capture `debug_info` from the node.
4. If available, instrument the cache wrapper to count compute/skip/fallback/reset.
5. Write a report file here.
6. Update `docs/acceptance.md` with the gate status.
