"""Registry for adapters, policies, and support inspection."""

from __future__ import annotations

from dataclasses import dataclass, field

from cacheforge.adapters import FluxLikeDiTAdapter, ModelAdapter, SDXLUNetAdapter
from cacheforge.capabilities import SupportStatus, SupportTableEntry
from cacheforge.policies import (
    CachePolicy,
    EasyCachePolicy,
    FBCachePolicy,
    GenericIntervalCachePolicy,
    MagCachePolicy,
    TeaCacheResidualPolicy,
)


@dataclass
class CacheForgeRegistry:
    adapters: list[ModelAdapter] = field(default_factory=list)
    policies: list[CachePolicy] = field(default_factory=list)

    def register_adapter(self, adapter: ModelAdapter) -> None:
        self.adapters.append(adapter)

    def register_policy(self, policy: CachePolicy) -> None:
        self.policies.append(policy)

    def support_table(self) -> list[SupportTableEntry]:
        entries: list[SupportTableEntry] = []
        for adapter in self.adapters:
            for policy in self.policies:
                entries.append(self._support_entry(adapter, policy))
        return entries

    def resolve_adapter(self, model) -> ModelAdapter | None:
        """Find the first registered adapter that supports the given model."""
        for adapter in self.adapters:
            if adapter.supports(model):
                return adapter
        return None

    def _support_entry(
        self, adapter: ModelAdapter, policy: CachePolicy
    ) -> SupportTableEntry:
        missing = policy.required_capabilities - adapter.capabilities
        if missing:
            return SupportTableEntry(
                adapter=adapter.model_family,
                policy=policy.name,
                status=SupportStatus.UNSUPPORTED,
                reason="Missing capabilities: " + ", ".join(sorted(missing)),
                experimental=policy.experimental,
            )

        status = (
            SupportStatus.NEEDS_CALIBRATION
            if policy.experimental
            else SupportStatus.ADAPTER_COMPATIBLE
        )
        reason = (
            "Stub policy is capability-compatible but needs calibration."
            if policy.experimental
            else "Stub policy is capability-compatible."
        )
        return SupportTableEntry(
            adapter=adapter.model_family,
            policy=policy.name,
            status=status,
            reason=reason,
            experimental=policy.experimental,
        )


def create_default_registry() -> CacheForgeRegistry:
    registry = CacheForgeRegistry()
    registry.register_adapter(FluxLikeDiTAdapter())
    registry.register_adapter(SDXLUNetAdapter())
    registry.register_policy(TeaCacheResidualPolicy())
    registry.register_policy(GenericIntervalCachePolicy())
    registry.register_policy(FBCachePolicy())
    registry.register_policy(MagCachePolicy())
    registry.register_policy(EasyCachePolicy())
    return registry
