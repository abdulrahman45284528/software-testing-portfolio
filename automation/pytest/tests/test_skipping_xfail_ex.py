import pytest

from src.skipping_xfail_ex import add


@pytest.mark.skip(reason="Teaching example of @pytest.mark.skip; no application defect")
def test_add_num():
    assert add(1, 2) == 3


def test_add_str():
    assert add("a", "b") == "ab"

def test_add_list():
    assert add([1], [2]) == [1, 2]
