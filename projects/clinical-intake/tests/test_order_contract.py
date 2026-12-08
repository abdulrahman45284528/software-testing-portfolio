"""Check reference boundaries in the independent response contract."""

from jsonschema import ValidationError
import pytest


@pytest.fixture
def accepted_order():
    return {
        "id": "12345678-1234-4234-8234-123456789abc",
        "patient_ref": "DEMO-1001",
        "test_code": "CBC",
        "priority": "routine",
        "status": "accepted",
        "external_reference": "LAB-1234567890abcdef1234567890abcdef",
    }


@pytest.mark.parametrize("field,value", [
    ("patient_ref", "DEMO-0000"),
    ("patient_ref", "DEMO-9999"),
    ("external_reference", "LAB-" + "0" * 32),
    ("external_reference", "LAB-" + "f" * 32),
])
def test_reference_boundaries_match_contract(order_contract, accepted_order, field, value):
    accepted_order[field] = value
    order_contract.validate(accepted_order)


@pytest.mark.parametrize("field", ["patient_ref", "external_reference"])
def test_contract_rejects_trailing_newline_in_reference(order_contract, accepted_order, field):
    order_contract.validate(accepted_order)
    accepted_order[field] += "\n"
    with pytest.raises(ValidationError):
        order_contract.validate(accepted_order)
