"""System validation through the real HTTP adapter, with a controlled lab boundary."""

import json

import httpx
import pytest

from clinical_intake.gateway import LabGateway
from clinical_intake.models import OrderRequest

pytestmark = pytest.mark.integration
LAB_REFERENCE = "LAB-1234567890abcdef1234567890abcdef"


def test_outbound_contract_and_lab_reference_are_preserved(client_factory, order_payload):
    received = []

    def lab(request):
        received.append(request)
        return httpx.Response(201, json={"external_reference": LAB_REFERENCE, "status": "accepted"})

    client = client_factory(lab)
    payload = order_payload(test_code="CRP", priority="urgent")
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 201
    assert response.json()["external_reference"] == LAB_REFERENCE
    assert len(received) == 1
    request = received[0]
    assert request.method == "POST"
    assert str(request.url) == "https://lab.invalid/orders"
    assert json.loads(request.content) == payload
    assert request.headers["content-type"] == "application/json"
    assert request.extensions["timeout"] == {"connect": 2.0, "read": 2.0, "write": 2.0, "pool": 2.0}


@pytest.mark.parametrize("status", [200, 202, 400, 401, 429, 500, 503])
def test_non_acknowledgement_is_502_and_does_not_store(client_factory, order_payload, status):
    def lab(request):
        return httpx.Response(status, json={"detail": "UPSTREAM-PRIVATE-DETAIL"})

    client = client_factory(lab)
    response = client.post("/api/orders", json=order_payload())
    assert response.status_code == 502
    assert "UPSTREAM-PRIVATE-DETAIL" not in response.text
    assert client.get("/api/orders").json() == {"items": []}


@pytest.mark.parametrize("lab_body", [
    {},
    {"external_reference": LAB_REFERENCE},
    {"external_reference": LAB_REFERENCE, "status": "rejected"},
    {"external_reference": 12, "status": "accepted"},
    {"external_reference": "", "status": "accepted"},
    {"external_reference": "LAB-invalid", "status": "accepted"},
    {"external_reference": LAB_REFERENCE + "\n", "status": "accepted"},
    {"external_reference": LAB_REFERENCE, "status": "accepted", "extra": True},
    [],
], ids=["empty", "missing-status", "wrong-status", "numeric-reference", "empty-reference",
        "bad-reference-format", "trailing-newline", "unknown-field", "wrong-shape"])
def test_invalid_lab_contract_is_502_and_does_not_store(client_factory, order_payload, lab_body):
    client = client_factory(lambda request: httpx.Response(201, json=lab_body))
    response = client.post("/api/orders", json=order_payload())
    assert response.status_code == 502
    assert client.get("/api/orders").json() == {"items": []}


def test_non_json_lab_response_is_502(client_factory, order_payload):
    client = client_factory(lambda request: httpx.Response(201, text="<html>Unavailable</html>"))
    response = client.post("/api/orders", json=order_payload())
    assert response.status_code == 502
    assert client.get("/api/orders").json() == {"items": []}


@pytest.mark.parametrize("error_type", [httpx.ReadTimeout, httpx.ConnectTimeout])
def test_lab_timeout_is_504_without_retry_or_storage(client_factory, order_payload, error_type):
    calls = []

    def lab(request):
        calls.append(request)
        raise error_type("UPSTREAM-PRIVATE-DETAIL", request=request)

    client = client_factory(lab)
    response = client.post("/api/orders", json=order_payload())
    assert response.status_code == 504
    assert response.json()["detail"] == (
        "Lab acknowledgement timed out; order was not stored locally and lab outcome is unknown"
    )
    assert "UPSTREAM-PRIVATE-DETAIL" not in response.text
    assert len(calls) == 1
    assert client.get("/api/orders").json() == {"items": []}


def test_connection_error_is_502(client_factory, order_payload):
    def lab(request):
        raise httpx.ConnectError("Connection refused", request=request)

    client = client_factory(lab)
    response = client.post("/api/orders", json=order_payload())
    assert response.status_code == 502
    assert client.get("/api/orders").json() == {"items": []}


def test_failed_submission_preserves_previously_accepted_order(client_factory, order_payload):
    calls = []

    def lab(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(201, json={"external_reference": LAB_REFERENCE, "status": "accepted"})
        return httpx.Response(503)

    client = client_factory(lab)
    accepted = client.post("/api/orders", json=order_payload()).json()
    failed = client.post("/api/orders", json=order_payload(patient_ref="DEMO-1002"))
    assert failed.status_code == 502
    assert client.get("/api/orders").json() == {"items": [accepted]}


@pytest.mark.parametrize("patient_ref", ["REAL-1001", "DEMO-1001\n"])
def test_invalid_request_never_reaches_lab(client_factory, order_payload, patient_ref):
    calls = []

    def lab(request):
        calls.append(request)
        return httpx.Response(500)

    client = client_factory(lab)
    response = client.post("/api/orders", json=order_payload(patient_ref=patient_ref))
    assert response.status_code == 422
    assert calls == []
    assert client.get("/api/orders").json() == {"items": []}


def test_each_submission_owns_and_closes_a_fresh_transport(order_payload):
    """A closed stateful transport cannot be reused by a later submission."""
    created = []

    class TrackingTransport(httpx.BaseTransport):
        def __init__(self):
            self.closed = False
            self.requests = 0

        def handle_request(self, request):
            if self.closed:
                raise RuntimeError("Closed transport was reused")
            self.requests += 1
            return httpx.Response(
                201, json={"external_reference": LAB_REFERENCE, "status": "accepted"},
            )

        def close(self):
            self.closed = True

    def transport_factory():
        transport = TrackingTransport()
        created.append(transport)
        return transport

    gateway = LabGateway(transport_factory)
    payload = OrderRequest(**order_payload())
    assert gateway.submit(payload).external_reference == LAB_REFERENCE
    assert gateway.submit(payload).external_reference == LAB_REFERENCE
    assert len(created) == 2
    assert all(transport.closed and transport.requests == 1 for transport in created)
