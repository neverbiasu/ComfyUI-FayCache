# AutoDL Validation Runbook

This runbook records the CacheForge-specific AutoDL/SeeTaCloud validation flow.
Do not store SSH passwords, API tokens, model weights, generated images, or
large logs in this repository.

## Access Policy

- Before connecting to AutoDL, tell the user why remote access is needed and
  what will be run.
- Use interactive SSH prompts for credentials. Never write credentials to repo
  files, shell scripts, reports, or workflow JSON.
- Prefer installing CacheForge on AutoDL by pulling the public GitHub repo into
  `ComfyUI/custom_nodes/CacheForge`.
- Ask before uploading local source directly to a remote host.

## Network Rules

AutoDL mainland networking is route-sensitive.

- Do not enable `/etc/network_turbo` for `hf-mirror.com` downloads unless the
  user explicitly asks. It can make hf-mirror/Xet routes slower or less stable.
- Use `network_turbo` only when direct GitHub or Hugging Face access fails and
  the user has been told why.
- Prefer ModelScope mirrors for large public model fallbacks when available.
- Use resumable downloads for large files:

```bash
aria2c -c -x16 -s16 -k1M --file-allocation=none -d <target-dir> -o <name> <url>
```

## ComfyUI Layout

Expected runtime location:

```text
/root/autodl-tmp/ComfyUI/
  custom_nodes/CacheForge/
  models/diffusion_models/
  models/checkpoints/
  models/text_encoders/
  models/vae/
  workflows/
  output/
```

Use split FLUX workflows with:

- `models/diffusion_models/flux1-dev-fp8.safetensors`
- `models/text_encoders/clip_l.safetensors`
- `models/text_encoders/t5xxl_fp8_e4m3fn_scaled.safetensors`
- `models/vae/ae.safetensors`

## Startup Check

Start ComfyUI on loopback:

```bash
python main.py --listen 127.0.0.1 --port 8188 > /root/autodl-tmp/comfyui-cacheforge.log 2>&1 &
```

Before submitting workflows:

- Check the startup log has no CacheForge import failure.
- Query `http://127.0.0.1:8188/object_info`.
- Confirm `CacheForgeCacheModel` and `CacheForgeSupportInspector` are present.
- Confirm loader dropdowns contain the model filenames that the workflow uses.

## CacheForge Smoke Order

Run these with the same seed, sampler, scheduler, dimensions, model files, and
step count:

1. FLUX baseline without CacheForge.
2. FLUX with `CacheForgeCacheModel(policy="interval")`.
3. FLUX with `CacheForgeCacheModel(policy="teacache")`.

For each run, record:

- ComfyUI version, Python version, GPU, and VRAM.
- CacheForge commit hash.
- Workflow path and prompt id.
- `/history/{prompt_id}` status.
- Output filename, dimensions, and image mode.
- Key log lines, including execution time.
- Visual sanity note.

## Acceptance Interpretation

- Gate B passes when ComfyUI imports CacheForge and `object_info` exposes the
  nodes.
- Gate C passes when a real workflow completes and writes an output file.
- Gate D requires counters: baseline forward calls, cached forward calls, skip
  count, fallback count. Smoke success alone is not acceleration evidence.
- Gate E requires output sanity. Aggressive interval blur is a calibration
  failure, not necessarily a runtime failure.

## Current Known Evidence

On 2026-07-07, AutoDL FLUX smoke completed:

| Run | Prompt ID | Output | Result |
| --- | --- | --- | --- |
| Baseline | `c15ca91c-b435-4958-892c-6768d1f72d00` | `CacheForge_FLUX_baseline_00001_.png` | Success, 512x512 RGB |
| Interval | `8997284d-9bd4-47cb-8cbe-ac0f2a380623` | `CacheForge_FLUX_interval_00001_.png` | Success, 512x512 RGB; visually blurry under aggressive 4-step settings |
| TeaCache | `a04fc1de-2a55-43d4-b3ab-2f20cd51f60a` | `CacheForge_FLUX_teacache_00001_.png` | Success, 512x512 RGB |

The generated images remain remote/runtime artifacts and are not committed.
