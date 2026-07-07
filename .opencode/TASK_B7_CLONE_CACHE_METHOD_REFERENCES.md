# B7: Clone Cache Method References and Source-Review Provenance

## Context

The user wants every cache method to have explicit paper/project provenance, in
the style of `pamparamm/sd-perturbed-attention`, before implementation work
continues.

`interval` / `generic-interval-cache` is not a paper method. It is a CacheForge
engineering baseline only.

## Read First

- `AGENTS.md`
- `docs/harness.md`
- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`
- `.opencode/skills/cacheforge-harness/SKILL.md`

## Ownership

You may edit only:

- `docs/cache-method-provenance.md`
- `docs/reference-projects.md`
- `docs/kanban.md`
- `plans/000-roadmap.md` only if a method should move into or out of roadmap
  scope based on source findings

Do not edit runtime code in this task.

## Clone Location

Clone external repositories under:

```text
/tmp/cacheforge-references/cache-methods/
```

Do not vendor external source into this repository.

If a directory already exists, update it with a non-destructive fetch/pull when
safe, or record that it already exists and inspect it.

## Required Reference Targets

Clone or source-discover these references:

| Method / Reference | Known URL or Search Target | Required Outcome |
| --- | --- | --- |
| Documentation style precedent | `https://github.com/pamparamm/sd-perturbed-attention` | Record README pattern/citation style only; this is not a cache method. |
| TeaCache | `https://github.com/ali-vilab/TeaCache` | Confirm source files, paper/arXiv, license, FLUX implementation anchors. |
| DeepCache | `https://github.com/horseee/DeepCache` | Confirm source files, paper/arXiv, license, U-Net cache anchors. |
| FORA | `https://github.com/prathebaselva/FORA` | Confirm repo exists, paper/arXiv, license, DiT cache anchors. |
| DuCa / ToCa | `https://github.com/Shenyi-Z/DuCa` | Confirm repo relation to ToCa and DuCa, paper/arXiv, license, cache anchors. |
| FastCache | `https://github.com/NoakLiu/FastCache-xDiT` | Confirm repo exists, paper/arXiv, license, cache anchors. |
| EB/FEB-Cache | `https://github.com/aSleepyTree/EB-Cache` | Confirm repo exists, paper/arXiv, license, cache anchors. |
| Delta-DiT | source discovery | Confirm whether a public repo exists. If not, mark `no public repo pinned`. |
| PAB | source discovery | Confirm whether a public repo exists. Check xDiT-related references if relevant. |
| TokenCache | source discovery | Confirm whether a public repo exists. |
| FasterCache | source discovery | Confirm whether a public repo exists. |
| SmoothCache | source discovery | Confirm whether a public repo exists. |
| AB-Cache | source discovery | Confirm whether a public repo exists. |
| AdaCache | source discovery only | Do not add to roadmap unless a precise paper/repo is found. |

## Documentation Requirements

Update `docs/cache-method-provenance.md` so each method has:

- Method name.
- Paper title.
- arXiv/venue URL.
- Upstream repo URL, or exact `no public repo pinned` status with search note.
- Local clone path if cloned.
- License status if available.
- Source files/functions/line anchors inspected.
- One-sentence algorithm summary grounded in source.
- CacheForge capability implications.
- Implementation status.

Update `docs/reference-projects.md` local source review table with the cloned
cache-method repos and the exact files/line ranges reviewed.

Update `docs/kanban.md`:

- Add/update a B7 card.
- Add an Update Log entry with cloned repos, unresolved methods, and blockers.

## Review Criteria

Codex will review for:

- No paper-backed method without a paper/source entry.
- No nickname-only roadmap item.
- `interval` still explicitly marked as baseline, not paper method.
- No external source vendored into the repo.
- Line anchors are real and useful enough for a future implementation task.
- Methods with no public repo are marked honestly, not guessed.

## Validation

Run:

```bash
python -m compileall cacheforge nodes tests
python tests/test_cache_model_runtime.py
python tests/test_comfyui_contracts.py
```

If validation is not relevant because only docs changed, still run the commands
and report exact results.

## Final Report

Report:

- Repos cloned and local paths.
- Methods with confirmed source.
- Methods with no public repo found.
- Docs changed.
- Validation results.
- Any method whose provenance remains ambiguous.
