from collections.abc import Iterable

from app.collectors.base import Collector, RawGrant


class FixtureCollector(Collector):
    """In-memory Collector for local development and pipeline tests, so the
    normalize/match/classify/aggregate pipeline can be exercised without a
    real Google Workspace domain. Not wired to any API endpoint."""

    def __init__(self, grants: Iterable[RawGrant]) -> None:
        self._grants = list(grants)

    def collect(self) -> Iterable[RawGrant]:
        return list(self._grants)
