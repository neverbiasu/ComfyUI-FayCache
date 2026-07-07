"""Capability and support matrix types."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class SupportStatus(str, Enum):
    NATIVE = "native"
    ADAPTER_COMPATIBLE = "adapter-compatible"
    NEEDS_CALIBRATION = "needs-calibration"
    NEEDS_PORT = "needs-port"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class SupportTableEntry:
    adapter: str
    policy: str
    status: SupportStatus
    reason: str
    experimental: bool
