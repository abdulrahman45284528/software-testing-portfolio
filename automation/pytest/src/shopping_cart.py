from typing import Protocol


class PriceSource(Protocol):
    def get(self, item: str) -> float | None: ...


class ShoppingCart:
    def __init__(self, max_size: int) -> None:
        if isinstance(max_size, bool) or not isinstance(max_size, int) or max_size < 0:
            raise ValueError("max_size must be a non-negative integer")
        self._items: list[str] = []
        self._max_size = max_size

    @property
    def max_size(self) -> int:
        return self._max_size

    def add(self, item: str) -> None:
        if self.size() >= self.max_size:
            raise OverflowError("cannot add more items")
        self._items.append(item)

    def size(self) -> int:
        return len(self._items)

    def get_items(self) -> list[str]:
        return self._items.copy()

    def get_total_price(self, price_map: PriceSource) -> float:
        total_price = 0.0
        for item in self._items:
            price = price_map.get(item)
            if price is None:
                raise ValueError(f"missing price for {item}")
            total_price += price
        return total_price
