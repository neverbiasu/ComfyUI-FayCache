"""ComfyUI node for inspecting adapter/policy support."""

from __future__ import annotations

from cacheforge.runtime import get_default_registry


class CacheSupportInspector:
    RETURN_TYPES = ("STRING",)
    FUNCTION = "inspect"
    CATEGORY = "CacheForge"

    @classmethod
    def INPUT_TYPES(cls) -> dict:
        return {"required": {}}

    def inspect(self) -> tuple[str]:
        registry = get_default_registry()
        rows = [
            {
                "adapter": entry.adapter,
                "policy": entry.policy,
                "status": entry.status.value,
                "reason": entry.reason,
                "experimental": entry.experimental,
            }
            for entry in registry.support_table()
        ]
        lines = ["adapter | policy | status | experimental | reason"]
        lines.extend(
            " | ".join(
                [
                    row["adapter"],
                    row["policy"],
                    row["status"],
                    str(row["experimental"]).lower(),
                    row["reason"],
                ]
            )
            for row in rows
        )
        return ("\n".join(lines),)
