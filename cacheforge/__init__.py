"""CacheForge runtime primitives."""

from .capabilities import SupportStatus, SupportTableEntry
from .registry import CacheForgeRegistry, create_default_registry

__all__ = [
    "CacheForgeRegistry",
    "SupportStatus",
    "SupportTableEntry",
    "create_default_registry",
]
