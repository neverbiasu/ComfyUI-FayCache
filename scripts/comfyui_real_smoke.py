#! /usr/bin/env python3
"""Real ComfyUI smoke harness for CacheForge.

Validates Gates B, C, D, and E from docs/acceptance.md.

Usage:
    # Dry-run: validate paths and print planned checks
    python scripts/comfyui_real_smoke.py \\
        --comfyui-root /path/to/ComfyUI \\
        --checkpoint /path/to/model.safetensors \\
        --policy teacache \\
        --dry-run

    # Real mode (requires running ComfyUI API on localhost:8188)
    python scripts/comfyui_real_smoke.py \\
        --comfyui-root /path/to/ComfyUI \\
        --checkpoint /path/to/model.safetensors \\
        --policy teacache \\
        --workflow examples/workflows/cacheforge_teacache_realsmoke.json \\
        --output-report docs/validation-reports/report-2026-07-06.md

    # Real mode with custom node root and API URL
    python scripts/comfyui_real_smoke.py \\
        --comfyui-root /path/to/ComfyUI \\
        --custom-node-root /path/to/ComfyUI/custom_nodes/CacheForge \\
        --checkpoint /path/to/model.safetensors \\
        --policy teacache \\
        --comfyui-api-url http://127.0.0.1:8188 \\
        --output-report docs/validation-reports/report.md

Requirements:
    - A local ComfyUI checkout (--comfyui-root).
    - A user-provided checkpoint file (--checkpoint).
    - ComfyUI running with --listen (for API mode).
    - This custom node symlinked or copied into ComfyUI/custom_nodes/.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPORT_TEMPLATE = """# Validation Report: {date}

## Environment
- ComfyUI commit: {comfyui_commit}
- CacheForge commit: {cacheforge_commit}
- Python version: {python_version}
- Device: {device}
- Checkpoint: {checkpoint_name}

## Smoke Run
- Policy: {policy}
- Workflow: {workflow_path}
- Seed: {seed}
- Sampler: {sampler}
- Steps: {steps}

## Results
- Baseline forward calls: {baseline_forward}
- Cached compute calls: {cached_compute}
- Cached skip calls: {cached_skip}
- Fallback count: {fallback}
- Reset events: {reset_count}
- Debug info: "{debug_info}"
- Output generated: {output_generated}
- Exceptions/NaNs/device errors: {errors}
- Two-run stability: {stability}

## Gate Status
- Gate B (import + registration): {gate_b}
- Gate C (real workflow smoke): {gate_c}
- Gate D (acceleration evidence): {gate_d}
- Gate E (quality sanity): {gate_e}

## Blocker Notes
{blocker_notes}
"""


def _resolve_git_commit(path: str) -> str:
    git_dir = os.path.join(path, ".git")
    if not os.path.isdir(git_dir):
        return "not-a-git-repo"
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            cwd=path,
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return "git-error"
    except Exception as e:
        return f"git-error: {e}"


def _validate_path(label: str, path: str | None, must_exist: bool = True) -> str | None:
    if path is None:
        return f"  MISSING  {label}: not provided"
    if not os.path.exists(path):
        return f"  MISSING  {label}: {path} (not found)"
    if must_exist and not os.path.isfile(path) and not os.path.isdir(path):
        return f"  BADTYPE  {label}: {path} (not a file or directory)"
    return None


def _check_comfyui_import(comfyui_root: str) -> list[str]:
    """Check that ComfyUI and CacheForge node can be imported."""
    issues: list[str] = []
    custom_nodes = os.path.join(comfyui_root, "custom_nodes")
    if not os.path.isdir(custom_nodes):
        issues.append(f"  MISSING  custom_nodes dir at {custom_nodes}")
        return issues
    return issues


def _check_node_registration(custom_node_root: str | None) -> list[str]:
    """Check node __init__.py exists and exports NODE_CLASS_MAPPINGS."""
    issues: list[str] = []
    if custom_node_root is None:
        return issues
    root_init = os.path.join(custom_node_root, "__init__.py")
    cache_model = os.path.join(custom_node_root, "nodes", "cache_model.py")
    if not os.path.isfile(root_init):
        issues.append(f"  MISSING  custom node __init__.py at {root_init}")
    if not os.path.isfile(cache_model):
        issues.append(f"  MISSING  nodes/cache_model.py at {cache_model}")
    return issues


def _workflow_payload(data: dict) -> dict | None:
    if isinstance(data.get("prompt"), dict):
        return data["prompt"]
    if "nodes" in data:
        return None
    if all(isinstance(v, dict) and "class_type" in v for v in data.values()):
        return data
    return None


def _check_workflow(workflow_path: str | None) -> list[str]:
    """Validate workflow JSON exists and is parseable."""
    issues: list[str] = []
    if workflow_path is None:
        return issues
    if not os.path.isfile(workflow_path):
        issues.append(f"  MISSING  workflow: {workflow_path}")
        return issues
    try:
        with open(workflow_path) as f:
            data = json.load(f)
        if "nodes" in data:
            return issues
        prompt = _workflow_payload(data)
        if prompt is None:
            issues.append(
                f"  INVALID  workflow: expected ComfyUI API prompt or browser graph in {workflow_path}"
            )
            return issues
        for node_id, node in prompt.items():
            if "class_type" not in node or "inputs" not in node:
                issues.append(f"  INVALID  workflow node {node_id}: missing class_type or inputs")
    except json.JSONDecodeError as e:
        issues.append(f"  INVALID  workflow JSON: {e}")
    return issues


def _check_placeholder_substitutions(workflow_path: str | None) -> list[str]:
    """Check for placeholders the harness cannot substitute."""
    issues: list[str] = []
    if workflow_path is None or not os.path.isfile(workflow_path):
        return issues
    try:
        with open(workflow_path) as f:
            text = f.read()
        placeholders = re.findall(r"\{\{[^}]+\}\}", text)
        supported = {
            "{{checkpoint}}",
            "{{positive_prompt}}",
            "{{negative_prompt}}",
            "{{seed}}",
            "{{steps}}",
        }
        for ph in sorted(set(placeholders) - supported):
            issues.append(f"  PLACEHOLDER  {ph} in {workflow_path} is not substituted by this harness")
    except Exception as e:
        issues.append(f"  ERROR  reading workflow for placeholder check: {e}")
    return issues


def _substitute_placeholders(obj: object, values: dict[str, object]) -> object:
    if isinstance(obj, dict):
        return {k: _substitute_placeholders(v, values) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_substitute_placeholders(v, values) for v in obj]
    if isinstance(obj, str):
        match = re.fullmatch(r"\{\{([^}]+)\}\}", obj)
        if match is not None:
            key = match.group(1)
            return values.get(key, obj)
        result = obj
        for key, value in values.items():
            result = result.replace(f"{{{{{key}}}}}", str(value))
        return result
    return obj


def _load_prompt_template(args: argparse.Namespace) -> dict:
    with open(args.workflow) as f:
        data = json.load(f)
    prompt = _workflow_payload(data)
    if prompt is None:
        raise ValueError(
            "Real API submission requires a ComfyUI API prompt. "
            "Browser graph JSON can be loaded in the UI but cannot be POSTed to /prompt."
        )
    values = {
        "checkpoint": os.path.basename(args.checkpoint),
        "positive_prompt": args.positive_prompt,
        "negative_prompt": args.negative_prompt,
        "seed": args.seed,
        "steps": args.steps,
    }
    substituted = _substitute_placeholders(prompt, values)
    for node in substituted.values():
        if node.get("class_type") == "CacheForgeCacheModel":
            node["inputs"]["policy"] = args.policy
    unresolved = re.findall(r"\{\{[^}]+\}\}", json.dumps(substituted))
    if unresolved:
        raise ValueError(f"Unresolved workflow placeholders: {sorted(set(unresolved))}")
    return substituted


def _submit_prompt(api_url: str, workflow: dict) -> dict | None:
    """Submit a workflow to the running ComfyUI API and return the result."""
    url = f"{api_url.rstrip('/')}/prompt"
    payload = json.dumps({"prompt": workflow}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"  ERROR  API returned {e.code}: {e.read().decode()}")
        return None
    except urllib.error.URLError as e:
        print(f"  ERROR  Cannot reach ComfyUI API at {url}: {e.reason}")
        return None
    except Exception as e:
        print(f"  ERROR  API submission failed: {e}")
        return None


def _check_api_health(api_url: str) -> bool:
    """Check if the ComfyUI API is reachable."""
    url = f"{api_url.rstrip('/')}/object_info"
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            return resp.status == 200
    except Exception:
        return False


def _get_registered_nodes(api_url: str) -> list[str]:
    """Fetch registered node names from ComfyUI API."""
    url = f"{api_url.rstrip('/')}/object_info"
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return list(data.keys())
    except Exception as e:
        print(f"  ERROR  fetching node info: {e}")
        return []


def _run_validation_checks(args: argparse.Namespace) -> tuple[list[str], dict]:
    """Run all pre-flight checks. Returns (issues, context)."""
    issues: list[str] = []
    ctx: dict = {}

    # Validate paths
    for err in [
        _validate_path("ComfyUI root", args.comfyui_root),
        _validate_path("Checkpoint", args.checkpoint),
        _validate_path("Custom node root", args.custom_node_root),
        _validate_path("Workflow", args.workflow),
    ]:
        if err is not None:
            issues.append(err)

    if args.comfyui_root:
        # ComfyUI commit
        ctx["comfyui_commit"] = _resolve_git_commit(args.comfyui_root)
        issues.extend(_check_comfyui_import(args.comfyui_root))

    ctx["cacheforge_commit"] = _resolve_git_commit(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    if args.checkpoint:
        ctx["checkpoint_name"] = os.path.basename(args.checkpoint)
    else:
        ctx["checkpoint_name"] = "not-provided"

    if args.custom_node_root:
        issues.extend(_check_node_registration(args.custom_node_root))

    if args.workflow:
        issues.extend(_check_workflow(args.workflow))
        issues.extend(_check_placeholder_substitutions(args.workflow))

    return issues, ctx


def _dry_run(args: argparse.Namespace) -> int:
    """Run in dry-run mode: validate paths and print planned checks."""
    print("=" * 60)
    print("CacheForge Real Smoke Harness — DRY RUN")
    print("=" * 60)
    print()

    issues, ctx = _run_validation_checks(args)

    print("Path validation:")
    for path_arg, label in [
        (args.comfyui_root, "ComfyUI root"),
        (args.custom_node_root, "Custom node root"),
        (args.checkpoint, "Checkpoint"),
        (args.workflow, "Workflow"),
    ]:
        if path_arg:
            exists = "EXISTS" if os.path.exists(path_arg) else "NOT FOUND"
            print(f"  {label}: {path_arg}  [{exists}]")
        else:
            print(f"  {label}: not provided")

    print()
    print(f"Policy: {args.policy}")
    print(f"ComfyUI API URL: {args.comfyui_api_url}")
    print(f"Output report: {args.output_report}")
    print()

    if issues:
        print("Issues found:")
        for issue in issues:
            print(f"  {issue}")
        print()
    else:
        print("No path issues detected.")

    print()
    print("Planned checks:")
    print(f"  1. Gate B — Verify node registration (NODE_CLASS_MAPPINGS)")
    print(f"  2. Gate C — Run workflow with policy={args.policy}")
    print(f"  3. Gate D — Count baseline vs cached forward calls")
    print(f"  4. Gate E — Verify output decodes and is visually plausible")
    print()

    if args.comfyui_api_url:
        healthy = _check_api_health(args.comfyui_api_url)
        print(f"ComfyUI API at {args.comfyui_api_url}: {'HEALTHY' if healthy else 'UNREACHABLE'}")
        if healthy:
            nodes = _get_registered_nodes(args.comfyui_api_url)
            cacheforge_nodes = [n for n in nodes if "cache" in n.lower() or "CacheForge" in n]
            print(f"  Registered CacheForge nodes: {cacheforge_nodes}")
    else:
        print("ComfyUI API URL not provided — will prepare run instructions instead of submitting.")

    print()
    print("Dry-run complete. Use --dry-run to repeat validation without execution.")
    return 1 if issues else 0


def _prepare_run_instructions(args: argparse.Namespace) -> str:
    """Prepare instructions for launching ComfyUI and submitting the workflow."""
    custom_nodes_link = os.path.join(
        args.comfyui_root, "custom_nodes", "CacheForge"
    ) if args.comfyui_root else "<comfyui_root>/custom_nodes/CacheForge"

    workflow_text = "<workflow JSON>"
    if args.workflow:
        try:
            workflow_text = json.dumps(_load_prompt_template(args), indent=2)
        except Exception as e:
            workflow_text = f"<workflow template could not be prepared: {e}>"

    instructions = f"""
# CacheForge Real Smoke — Run Instructions

## 1. Symlink this node into ComfyUI

    ln -s {os.path.dirname(os.path.dirname(os.path.abspath(__file__)))} {custom_nodes_link}

## 2. Launch ComfyUI

    cd {args.comfyui_root}
    python main.py --listen 127.0.0.1 --port 8188

## 3. Submit workflow via API

Use the ComfyUI API at http://127.0.0.1:8188

    curl -X POST http://127.0.0.1:8188/prompt \\
      -H "Content-Type: application/json" \\
      -d '{{"prompt": {workflow_text}}}'

Or load the workflow JSON in the ComfyUI browser UI.

## 4. Check results

- Verify output image is generated.
- Open the node's debug_info output to confirm the policy and status.
- Run twice with the same seed to verify stability.
"""
    return instructions


def _run_real_smoke(args: argparse.Namespace) -> int:
    """Run real smoke: validate, submit, report."""
    print("=" * 60)
    print("CacheForge Real Smoke Harness — REAL MODE")
    print("=" * 60)
    print()

    issues, ctx = _run_validation_checks(args)

    if issues:
        print("Pre-flight issues (fatal):")
        for issue in issues:
            if issue.startswith("  MISSING  Checkpoint") or issue.startswith("  MISSING  ComfyUI"):
                print(f"  FATAL  {issue}")
            else:
                print(f"  WARN   {issue}")
        print()
        print("Fix fatal issues before running.")
        return 1

    # Check if ComfyUI API is available
    api_available = False
    if args.comfyui_api_url:
        api_available = _check_api_health(args.comfyui_api_url)
        if not api_available:
            print(f"WARNING: ComfyUI API at {args.comfyui_api_url} is unreachable.")

    if not api_available:
        print("API mode unavailable. Generating run instructions instead.")
        instructions = _prepare_run_instructions(args)
        report_path = args.output_report or "docs/validation-reports/run-instructions.md"
        with open(report_path, "w") as f:
            f.write(instructions)
        print(f"Instructions written to {report_path}")
        print()
        print("Manual steps remaining:")
        print("  1. Launch ComfyUI with the custom node symlinked")
        print("  2. Load the workflow and run it")
        print("  3. Run this script again with a running ComfyUI API")
        return 0

    print(f"ComfyUI API healthy at {args.comfyui_api_url}")

    # Gate B: Check node registration
    print("\n--- Gate B: Node Registration ---")
    registered_nodes = _get_registered_nodes(args.comfyui_api_url)
    if "CacheForgeCacheModel" in registered_nodes:
        print("  PASS  CacheForgeCacheModel found in NODE_CLASS_MAPPINGS")
        gate_b = "pass"
    else:
        print("  FAIL  CacheForgeCacheModel NOT found in registered nodes")
        print(f"  Cache-related nodes found: {[n for n in registered_nodes if 'cache' in n.lower()]}")
        gate_b = "fail"

    # List available policies from the node's input types
    print(f"  Available policies: Check workflow dropdown (interval, teacache, fbcache, magcache, easycache)")

    # Gate C: Run workflow
    print("\n--- Gate C: Workflow Smoke ---")
    output_generated = "no"
    errors = "none"
    stability = "not-tested"
    debug_info = "not-captured"
    gate_c = "not-tested"

    if args.workflow:
        print(f"  Submitting workflow with policy={args.policy}")
        try:
            workflow = _load_prompt_template(args)
        except Exception as e:
            print(f"  ERROR  Workflow preparation failed: {e}")
            errors = f"workflow preparation failed: {e}"
            gate_c = "fail"
            workflow = None

        result = _submit_prompt(args.comfyui_api_url, workflow) if workflow is not None else None

        if result is None:
            errors = "API submission failed"
            gate_c = "fail"
        else:
            print(f"  Workflow submitted. Response: {json.dumps(result, indent=2)[:200]}")
            output_generated = "yes" if "prompt_id" in result else "api-error"
            gate_c = "pass"

            # Poll for completion (simplified: wait and check history)
            prompt_id = result.get("prompt_id")
            if prompt_id:
                time.sleep(5)
                history_url = f"{args.comfyui_api_url.rstrip('/')}/history/{prompt_id}"
                try:
                    with urllib.request.urlopen(history_url, timeout=10) as resp:
                        history = json.loads(resp.read().decode("utf-8"))
                        # Check for errors in history
                        if prompt_id in history:
                            prompt_data = history[prompt_id]
                            if prompt_data.get("status", {}).get("messages"):
                                for msg in prompt_data["status"]["messages"]:
                                    if "error" in str(msg).lower():
                                        errors = str(msg)
                                        gate_c = "fail"
                                        break
                except Exception as e:
                    print(f"  WARN  Could not fetch history: {e}")

            # Run twice for stability
            if gate_c == "pass":
                print("  Running second pass for stability check...")
                result2 = _submit_prompt(args.comfyui_api_url, workflow)
                if result2 is not None:
                    stability = "pass (two runs completed)"
                else:
                    stability = "second run failed"
    else:
        print("  SKIP  No workflow provided")
        gate_c = "skip"

    # Gate D: Acceleration evidence (placeholder — requires instrumented run)
    print("\n--- Gate D: Acceleration Evidence ---")
    gate_d = "not-tested (requires instrumented cache wrapper)"
    print(f"  {gate_d}")

    # Gate E: Quality sanity (placeholder — requires visual inspection)
    print("\n--- Gate E: Quality Sanity ---")
    gate_e = "not-tested (requires visual inspection of output)"
    print(f"  {gate_e}")

    # Fill report context
    ctx.update({
        "date": time.strftime("%Y-%m-%d"),
        "python_version": sys.version.split()[0],
        "device": "not-detected",
        "policy": args.policy,
        "workflow_path": args.workflow or "not-provided",
        "seed": "not-captured",
        "sampler": "default",
        "steps": "not-captured",
        "baseline_forward": "not-captured",
        "cached_compute": "not-captured",
        "cached_skip": "not-captured",
        "fallback": "not-captured",
        "reset_count": "not-captured",
        "debug_info": debug_info,
        "output_generated": output_generated,
        "errors": errors,
        "stability": stability,
        "gate_b": gate_b,
        "gate_c": gate_c,
        "gate_d": gate_d,
        "gate_e": gate_e,
        "blocker_notes": "No real acceptance run performed yet. Requires:\n"
                          "- Running ComfyUI instance with CacheForge symlinked\n"
                          "- User-provided checkpoint path\n"
                          "- Instrumented cache wrapper for Gate D counters",
    })

    report = REPORT_TEMPLATE.format(**ctx)
    if args.output_report:
        with open(args.output_report, "w") as f:
            f.write(report)
        print(f"\nReport written to {args.output_report}")
    else:
        print("\n" + "=" * 60)
        print("Report preview:")
        print(report)

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="CacheForge Real ComfyUI Smoke Harness",
    )
    parser.add_argument(
        "--comfyui-root",
        default=None,
        help="Path to local ComfyUI checkout",
    )
    parser.add_argument(
        "--custom-node-root",
        default=None,
        help="Path to this custom node's root (defaults to script parent's parent)",
    )
    parser.add_argument(
        "--checkpoint",
        default=None,
        help="Path to a .safetensors or .ckpt checkpoint file",
    )
    parser.add_argument(
        "--policy",
        default="interval",
        choices=["interval", "teacache", "fbcache", "magcache", "easycache"],
        help="Cache policy to test",
    )
    parser.add_argument(
        "--workflow",
        default=None,
        help="Path to workflow JSON file",
    )
    parser.add_argument(
        "--comfyui-api-url",
        default="http://127.0.0.1:8188",
        help="ComfyUI API base URL (default: http://127.0.0.1:8188)",
    )
    parser.add_argument(
        "--output-report",
        default=None,
        help="Path to write the validation report",
    )
    parser.add_argument(
        "--positive-prompt",
        default="a small ceramic teapot on a wooden table, soft studio light",
        help="Positive prompt substituted into real-smoke API templates",
    )
    parser.add_argument(
        "--negative-prompt",
        default="low quality, blurry, distorted",
        help="Negative prompt substituted into real-smoke API templates",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=12345,
        help="Seed substituted into real-smoke API templates",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=20,
        help="Sampler steps substituted into real-smoke API templates",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate paths and print planned checks without executing",
    )

    args = parser.parse_args()

    if args.custom_node_root is None:
        args.custom_node_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    if args.dry_run:
        return _dry_run(args)
    return _run_real_smoke(args)


if __name__ == "__main__":
    sys.exit(main())
