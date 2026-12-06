
# Test plan: synthetic clinical intake

Baseline: [requirements v1.0](requirements.md), 2026-12-06. Application: [clinical intake](../projects/clinical-intake/README.md). This is an independent QA portfolio case study using a local simulated lab and synthetic identifiers, with no employer code or clinical-use claims.

## Objective and test object

Evaluate whether a synthetic order is validated, handed to the simulated lab through an HTTP adapter, stored only after a valid acknowledgement, and represented accurately in the UI and API. Give a reviewer a traceable route from requirements to executable checks and evidence.

The system under test includes FastAPI routing and validation, the HTTPX lab adapter, upstream acknowledgement validation, per-app memory storage, and the browser form/list workflow. The lab is a test double at the HTTP transport boundary. No test establishes compatibility with a deployed lab or a medical data standard.

## Risk-based approach

| Risk | Primary controls | Planned evidence |
| --- | --- | --- |
| UI reports acceptance after a rejected integration | Inject rejected statuses and malformed lab acknowledgements; assert `502`, no new local order, preservation of earlier order | Integration pytest cases; intercepted UI failure/recovery case |
| Invalid input reaches downstream lab | Input equivalence partitions, boundary identifiers, missing/extra fields; assert zero outbound calls | Parametrized API cases and transport spy |
| Timeout leads to hidden retries or false local acceptance | Inject read/connect timeout; assert one outbound attempt, `504`, empty local store | Integration tests; timeout limitation documented |
| Accepted data changes or disappears during normal use | Contract validation; API readback/list; browser reload against same server | API contract and UI-001 |
| Repeated pending submissions create multiple requests | Hold the UI request open; check disabled control and guarded submit event | UI-004; manual throttled-network check |
| Results are overstated or cannot be reproduced | Versioned commands, CI artifacts, explicit execution status and boundary descriptions | Run record and reviewer instructions |

## Test levels and scope

1. API tests exercise FastAPI in process using `TestClient`; each fixture creates isolated state. Response checks use an independently maintained JSON Schema.
2. Component integration tests exercise the real adapter with `httpx.MockTransport`. Fault injection covers statuses, malformed content, timeouts, and connection failures without a public service dependency.
3. Playwright tests exercise the local application over HTTP in Chromium, Firefox, and WebKit, with Page Objects, fixtures, role locators, failure screenshots/traces, and an HTML report. Browser-intercepted failures validate frontend behavior; they do not replace backend failure tests.
4. Postman/Newman executes a real local HTTP sequence: health, create, read, list, validation negatives, and not-found handling.
5. Manual cases cover keyboard navigation, zoom, visual feedback, and exploratory recovery. They remain unexecuted until a human or explicitly recorded manual session performs the steps.

The original pytest learning examples and opt-in JSONPlaceholder examples are separate regression suites, not evidence for the clinical intake requirements.

## Environment and test data

- Start from the repository root using the documented virtual environment and package files. Use `127.0.0.1:8000`; do not bind this unauthenticated demo to a public interface.
- Use one application worker. Restart before a clean manual session. Automated API fixtures are isolated; browser tests identify their own created UUIDs and can share a running server.
- Use only `DEMO-0000` through `DEMO-9999`, codes `CBC`/`CRP`, and priorities `routine`/`urgent`. No names, birth dates, medical histories, credentials, or employer data.
- Record OS, Python/Node versions, browser engine/version, Git branch/commit, command, date, and report path. A local Windows run and a planned Linux CI matrix are distinct execution environments.
- Dependency installation requires network access. The clinical test run itself uses local application/simulator boundaries. The opt-in external examples depend on JSONPlaceholder availability.

## Entry and exit criteria

Entry: requirements and contract readable; documented dependencies installed; local app health returns `200`; synthetic data prepared; evidence destination writable. Fault-injection cases require pytest or Playwright and must not be added as public API endpoints.

Exit for a review candidate: required automated commands succeed or a limitation is explicitly recorded; failures are triaged with reproductions; reports are retained; changed requirement-to-test links are reviewed; no clinical/compliance or hosted-CI success is claimed without evidence. Manual keyboard/zoom work may remain pending, but must be visible in the [checklist](regression_checklist.md), not represented as a pass.

## Execution and defect workflow

Use the [test cases](test_cases.md), [traceability matrix](traceability.md), and [regression checklist](regression_checklist.md). Record a run-specific result with actual evidence; do not overwrite planned expectations with an assumed pass. Generated reports are artifacts rather than enduring proof that the current branch passes.

For each failure capture the requirement/case, reproducible steps and data, expected/actual result, severity rationale, environment, commit, and attachments. Use the [bug report format and confirmed repository defects](bug_reports.md). Re-run the focused reproducer after a fix, then relevant regressions. Severity reflects effect on this demo/reviewer workflow, not patient safety.

## Deliverables and limitations

Deliverables: requirements, planned cases, traceability, defect examples, regression checklist, Python JUnit/HTML/coverage outputs, Playwright report/screenshots/traces, and Newman JUnit output when executed. See the repository's verification record for actual execution status.

The demo has in-memory, unauthenticated storage and no durable transactions or idempotency. Timeout injection validates error mapping rather than real elapsed timing. Role locators and visible focus are selected accessibility checks, not a WCAG audit. No IEC 62304, ISO 13485, GDPR, medical safety, or other regulatory validation is claimed.
