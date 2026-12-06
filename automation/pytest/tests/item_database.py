from typing import Protocol


class ItemDatabase(Protocol):
    """Explicit interface for the shopping-cart test double, not a database stub."""

    def get(self, item: str) -> float | None: ...
