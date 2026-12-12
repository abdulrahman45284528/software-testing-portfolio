# Synthetic clinical intake: API and integration validation

A local system under test for a QA portfolio: submit a synthetic laboratory order, validate its input, send it through an HTTP lab adapter, accept a valid acknowledgement, and retrieve the stored order. This project was created for this public portfolio. It contains no employer code, real patient data, medical decision logic, or evidence of regulatory compliance.

## What a reviewer can evaluate

- FastAPI request and response models with forbidden unknown fields and a restricted `DEMO-0000` to `DEMO-9999` reference format.
- pytest fixtures that construct a fresh application for each test, reusable payload factories, parametrized boundaries, and negative cases.
- A checked-in [JSON Schema](contracts/order-response.schema.json) used as an independent response contract, including UUID format validation.
- Integration tests that exercise the entire API -> HTTP adapter -> response validation -> in-memory storage path. HTTPX `MockTransport` replaces the external lab at the HTTP boundary; it does not replace the application or its adapter.
- Failure mapping, bounded outbound timeouts, preservation of existing orders after a failed submission, and assertions that invalid input never reaches the lab.

## Install and run

From the repository root, use Python 3.12 or newer in a virtual environment:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r projects/clinical-intake/requirements.txt
python -m uvicorn clinical_intake.app:app --app-dir projects/clinical-intake --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000> for the browser workflow and <http://127.0.0.1:8000/docs> for interactive OpenAPI documentation. The default lab is a local HTTP transport simulator, so test execution requires no public API or account after installing dependencies.

The application binds to the loopback interface in the documented command. Stop it with Ctrl+C. Restarting clears all orders; run one worker because storage is intentionally local to one process.

## Execute tests

From the repository root:

```bash
python -m pytest -c projects/clinical-intake/pytest.ini projects/clinical-intake/tests
python -m pytest -c projects/clinical-intake/pytest.ini projects/clinical-intake/tests -m integration
python -m pytest -c projects/clinical-intake/pytest.ini projects/clinical-intake/tests --junitxml=reports/clinical-junit.xml --html=reports/clinical.html --self-contained-html --cov=clinical_intake --cov-report=term-missing
```

Tests construct in-process applications and do not require a separately running server. UI and Postman tests use the same app over a real local HTTP server; see [Playwright](../../playwright/README.md), [Postman](../../api_testing/README.md), and the [manual test plan](../../manual_testing/test_plan.md).

## Public contract

| Endpoint | Expected behavior |
| --- | --- |
| `GET /api/health` | `200`, `{"status":"ok"}`; process health only |
| `POST /api/orders` | `201`, accepted order, `Location` retrieval header |
| `GET /api/orders` | `200`, `{"items":[...]}` |
| `GET /api/orders/{uuid}` | `200` for stored order; `404` for unknown UUID |
| `POST /api/orders` with invalid body | `422`; no lab call and no stored order |
| Lab timeout | `504`; no local order stored and no automatic retry |
| Lab status other than `201`, transport failure, or invalid acknowledgement | `502`; no local order stored |

Example request:

```json
{"patient_ref":"DEMO-1001","test_code":"CBC","priority":"routine"}
```

The only test codes are `CBC` and `CRP`; priority is `routine` or `urgent`. Every request field is required. An accepted response adds a generated UUID `id`, `status: "accepted"`, and `external_reference` in the form `LAB-` followed by 32 lowercase hexadecimal characters.

## Architecture and decisions

```mermaid
flowchart LR
    Browser[Browser / Playwright] --> API[FastAPI intake API]
    Postman[Postman / Newman] --> API
    Pytest[pytest TestClient] --> API
    API --> Validation[Strict input validation]
    Validation --> Adapter[LabGateway HTTP adapter]
    Adapter --> Lab[HTTPX simulated lab transport]
    Lab --> Contract[Validate lab acknowledgement]
    Contract --> Store[Per-app in-memory order store]
```

The application uses a factory so tests cannot leak state into one another. The outbound adapter validates a separate upstream model before anything is stored. Timeouts use two-second connect/read/write/pool limits. The default `lab.invalid` URL cannot be used as a real destination: `MockTransport` handles the request locally. A test can inject a transport factory through `create_app(LabGateway(lambda: httpx.MockTransport(handler)))`. Each submission creates and closes its own transport, so stateful closed transports are never reused. There is no public fault-injection or data-reset endpoint.

These are component integration tests with a simulated dependency. They verify HTTP request construction and failure handling, but they do not prove compatibility with a deployed lab system, real network behavior, or interoperability with a medical standard.

Transport lifecycle regressions observe closure after connect/read timeouts, connection errors, rejected statuses, invalid JSON, and invalid acknowledgements. Each case checks one outbound request, no failed order stored, and successful acceptance/retrieval of a distinct new order through the same application using a fresh transport. This is recovery coverage, not an automatic retry or proof that a timed-out upstream order was rejected.

## Known limitations and interview discussion

- Storage is in memory, unauthenticated, and unpaginated. There is no authorization, audit trail, database, encryption configuration, or operational deployment.
- Submission is not idempotent. A timeout may mean the upstream accepted an order whose acknowledgement was lost. The service deliberately does not retry, because retrying without an idempotency/reconciliation design can create duplicates. The local store is empty in this case, and the upstream outcome remains unknown.
- Repeating an accepted request creates another order. A production design would need a request key, durable transaction boundary, and reconciliation policy agreed with the downstream system.
- HTTPX's simulated transport raises timeouts deterministically; it does not measure elapsed time or network reliability.
- Reference restrictions encourage synthetic test data but do not constitute a privacy control or data anonymization.
- No medical safety, IEC 62304, ISO 13485, GDPR, or other compliance certification is claimed.

Useful interview topics: choosing a test double boundary, distinguishing `502` from `504`, preventing partial local state, contract evolution, avoiding flaky public APIs, and deciding which checks belong at the API versus UI layer.
