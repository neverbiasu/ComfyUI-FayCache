"""ComfyUI node exports."""

from .cache_model import CacheModel
from .support_inspector import CacheSupportInspector

NODE_CLASS_MAPPINGS = {
    "CacheForgeCacheModel": CacheModel,
    "CacheForgeSupportInspector": CacheSupportInspector,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "CacheForgeCacheModel": "CacheForge Cache Model",
    "CacheForgeSupportInspector": "CacheForge Support Inspector",
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
