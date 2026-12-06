"""Fresh application state per test and transport-level fault injection."""

from contextlib import ExitStack
import json
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
from jsonschema import Draft202012Validator, FormatChecker
import pytest

from clinical_intake.app import create_app
from clinical_intake.gateway import LabGateway


@pytest.fixture
def order_payload():
    def make(**overrides):
        return {"patient_ref": "DEMO-1001", "test_code": "CBC", "priority": "routine", **overrides}
    return make


@pytest.fixture
def client_factory():
    with ExitStack() as stack:
        def make(handler=None):
            gateway = LabGateway(lambda: httpx.MockTransport(handler)) if handler else LabGateway()
            return stack.enter_context(TestClient(create_app(gateway)))
        yield make


@pytest.fixture
def client(client_factory):
    return client_factory()


@pytest.fixture(scope="session")
def order_contract():
    path = Path(__file__).parents[1] / "contracts" / "order-response.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())
