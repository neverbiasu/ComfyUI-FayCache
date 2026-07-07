"""ComfyUI entrypoint for CacheForge custom nodes."""

from pathlib import Path
import sys

CUSTOM_NODE_ROOT = Path(__file__).resolve().parent
if str(CUSTOM_NODE_ROOT) not in sys.path:
    sys.path.insert(0, str(CUSTOM_NODE_ROOT))

from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
