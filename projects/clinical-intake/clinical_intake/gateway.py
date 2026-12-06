"""HTTP integration boundary with bounded timeouts and an offline lab simulator."""

import json
from typing import Callable
from uuid import uuid4

import httpx
from pydantic import ValidationError

from clinical_intake.models import LabAcknowledgement, OrderRequest


class LabUnavailable(Exception):
    """The lab could not accept an order or violated its response contract."""


class LabTimeout(Exception):
    """An order's outcome is unknown because the lab exceeded its time limit."""


def simulated_lab(request: httpx.Request) -> httpx.Response:
    """Local substitute, reached through the same HTTP adapter used by tests."""
    if request.method != "POST" or request.url.path != "/orders":
        return httpx.Response(404, json={"detail": "Unknown simulated lab endpoint"})
    OrderRequest.model_validate(json.loads(request.content))
    return httpx.Response(
        201,
        json={"external_reference": f"LAB-{uuid4().hex}", "status": "accepted"},
    )


class LabGateway:
    """One client and one fresh owned transport per submission."""

    def __init__(self, transport_factory: Callable[[], httpx.BaseTransport] | None = None):
        self.transport_factory = (
            transport_factory if transport_factory is not None
            else lambda: httpx.MockTransport(simulated_lab)
        )

    def submit(self, order: OrderRequest) -> LabAcknowledgement:
        try:
            with httpx.Client(
                base_url="https://lab.invalid", transport=self.transport_factory(),
                timeout=httpx.Timeout(2.0), trust_env=False,
            ) as client:
                response = client.post("/orders", json=order.model_dump())
            if response.status_code != 201:
                raise LabUnavailable("Lab did not acknowledge the order")
            return LabAcknowledgement.model_validate(response.json())
        except httpx.TimeoutException as exc:
            raise LabTimeout("Lab acknowledgement timed out") from exc
        except (httpx.RequestError, ValidationError, ValueError) as exc:
            raise LabUnavailable("Lab acknowledgement is unavailable or invalid") from exc
