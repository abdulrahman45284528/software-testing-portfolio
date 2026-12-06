from unittest.mock import Mock, call

import pytest

from src.shopping_cart import ShoppingCart
from item_database import ItemDatabase


@pytest.fixture
def cart():
    return ShoppingCart(5)


def test_can_add_item_to_cart(cart):
    cart.add("apple")
    assert cart.size() == 1


def test_when_item_added_then_cart_contains_item(cart):
    cart.add("apple")
    assert "apple" in cart.get_items()


def test_when_add_more_than_max_items_should_fail(cart):
    for _ in range(5):
        cart.add("apple")

    with pytest.raises(OverflowError):
        cart.add("apple")


def test_can_get_total_price(cart):
    cart.add("apple")
    cart.add("orange")
    item_database = Mock(spec=ItemDatabase)

    def mock_get_item(item: str):
        if item == "apple":
            return 1.0
        if item == "orange":
            return 2.0

    item_database.get = Mock(side_effect=mock_get_item)
    assert cart.get_total_price(item_database) == 3.0
    assert item_database.get.call_args_list == [call("apple"), call("orange")]


@pytest.mark.parametrize("capacity", [-1, 1.5, "5", True, None])
def test_invalid_capacity_is_rejected(capacity):
    with pytest.raises(ValueError, match="non-negative integer"):
        ShoppingCart(capacity)


def test_zero_capacity_cart_rejects_first_item():
    cart = ShoppingCart(0)
    with pytest.raises(OverflowError, match="cannot add more items"):
        cart.add("apple")
    assert cart.get_items() == []


def test_full_cart_rejection_preserves_contents():
    cart = ShoppingCart(1)
    cart.add("apple")
    with pytest.raises(OverflowError):
        cart.add("orange")
    assert cart.get_items() == ["apple"]


def test_returned_items_cannot_bypass_capacity():
    cart = ShoppingCart(1)
    cart.add("apple")
    returned_items = cart.get_items()
    returned_items.append("orange")
    assert cart.get_items() == ["apple"]
    assert cart.size() == 1


def test_missing_price_has_explicit_error(cart):
    cart.add("unknown")
    price_source = Mock(spec=ItemDatabase)
    price_source.get.return_value = None
    with pytest.raises(ValueError, match="missing price for unknown"):
        cart.get_total_price(price_source)


def test_empty_cart_total_does_not_query_database(cart):
    price_source = Mock(spec=ItemDatabase)
    assert cart.get_total_price(price_source) == 0.0
    price_source.get.assert_not_called()
