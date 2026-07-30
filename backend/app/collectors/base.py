from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class RawGrant:
    """One employee's grant of one third-party app. `user_ref` exists only
    for in-memory de-duplication/counting during a scan and must never be
    persisted — the pipeline's aggregation step is responsible for dropping it."""

    app_identifier: str
    display_name: str
    scopes: list[str] = field(default_factory=list)
    user_ref: str = ""
    org_unit: str | None = None


class Collector(ABC):
    """Read-only source of raw grants for one tenant. Implementations must
    never write to the IdP and must request the narrowest scopes that work."""

    @abstractmethod
    def collect(self) -> Iterable[RawGrant]:
        raise NotImplementedError
