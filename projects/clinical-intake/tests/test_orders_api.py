"""API behavior: independent contract, validation boundaries, retrieval and isolation."""

from uuid import uuid4

import pytest


def test_health_is_reachable(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("test_code,priority", [
    ("CBC", "routine"), ("CBC", "urgent"), ("CRP", "routine"), ("CRP", "urgent"),
])
def test_create_order_matches_contract_and_can_be_retrieved(
    client, order_payload, order_contract, test_code, priority,
):
    payload = order_payload(test_code=test_code, priority=priority)
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 201
    assert response.headers["content-type"].startswith("application/json")
    created = response.json()
    order_contract.validate(created)
    assert {key: created[key] for key in payload} == payload
    assert created["status"] == "accepted"
    assert response.headers["location"] == f"/api/orders/{created['id']}"
    retrieved = client.get(response.headers["location"])
    assert retrieved.status_code == 200
    assert retrieved.json() == created
    assert client.get("/api/orders").json() == {"items": [created]}


@pytest.mark.parametrize("patient_ref", ["DEMO-0000", "DEMO-9999"])
def test_patient_reference_boundaries_are_accepted(client, order_payload, patient_ref):
    response = client.post("/api/orders", json=order_payload(patient_ref=patient_ref))
    assert response.status_code == 201
    assert response.json()["patient_ref"] == patient_ref


@pytest.mark.parametrize("change", [
    {"patient_ref": "DEMO-123"},
    {"patient_ref": "DEMO-12345"},
    {"patient_ref": "PATIENT-1001"},
    {"patient_ref": "demo-1001"},
    {"patient_ref": "DEMO-１２３４"},
    {"patient_ref": " DEMO-1001"},
    {"patient_ref": ""},
    {"patient_ref": 1001},
    {"patient_ref": None},
    {"test_code": "MRI"},
    {"test_code": "cbc"},
    {"priority": "emergency"},
    {"priority": None},
    {"patient_name": "Do not accept personal data"},
], ids=[
    "reference-too-short", "reference-too-long", "non-synthetic-reference",
    "reference-case", "non-ascii-digits", "leading-space", "empty-reference",
    "numeric-reference", "null-reference", "unsupported-test", "test-code-case",
    "unsupported-priority", "null-priority", "unknown-field",
])
def test_invalid_order_is_rejected_without_storage(client, order_payload, change):
    response = client.post("/api/orders", json=order_payload(**change))
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)
    assert client.get("/api/orders").json() == {"items": []}


@pytest.mark.parametrize("missing_field", ["patient_ref", "test_code", "priority"])
def test_required_field_is_enforced(client, order_payload, missing_field):
    payload = order_payload()
    del payload[missing_field]
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 422
    assert any(error["loc"][-1] == missing_field for error in response.json()["detail"])


@pytest.mark.parametrize("body", ["{broken json", "[]", "null"])
def test_malformed_or_wrong_shape_body_is_rejected(client, body):
    response = client.post("/api/orders", content=body, headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert client.get("/api/orders").json() == {"items": []}


def test_unknown_order_returns_404(client):
    response = client.get(f"/api/orders/{uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Order not found"}


def test_malformed_order_identifier_returns_422(client):
    assert client.get("/api/orders/not-a-uuid").status_code == 422


def test_each_app_instance_has_independent_storage(client_factory, order_payload):
    first = client_factory()
    second = client_factory()
    created = first.post("/api/orders", json=order_payload()).json()
    assert first.get(f"/api/orders/{created['id']}").status_code == 200
    assert second.get(f"/api/orders/{created['id']}").status_code == 404
    assert second.get("/api/orders").json() == {"items": []}


def test_distinct_submissions_remain_distinct(client, order_payload):
    first = client.post("/api/orders", json=order_payload()).json()
    second = client.post("/api/orders", json=order_payload(patient_ref="DEMO-1002")).json()
    assert first["id"] != second["id"]
    assert first["external_reference"] != second["external_reference"]
    listed = client.get("/api/orders").json()["items"]
    assert {item["id"] for item in listed} == {first["id"], second["id"]}
