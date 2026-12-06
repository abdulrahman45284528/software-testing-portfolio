# Requirement-to-test traceability

Baseline: [requirements v1.0](requirements.md). This matrix describes coverage, not execution status. Actual outcomes belong in a dated run record and generated reports. Manual case status is recorded separately in the [checklist](regression_checklist.md).

Python node IDs below are relative to `projects/clinical-intake/`. Add that prefix when selecting a test from the repository root, for example:

```bash
python -m pytest -c projects/clinical-intake/pytest.ini projects/clinical-intake/tests/test_lab_integration.py::test_failed_submission_preserves_previously_accepted_order
```

Parametrized functions execute multiple named data cases. The matrix lists their stable function IDs rather than copying all generated parameter suffixes.

| Requirement | Python test node IDs | Playwright scenario IDs | Local Postman request names | Manual cases |
| --- | --- | --- | --- | --- |
| REQ-001 valid acceptance | `tests/test_orders_api.py::test_create_order_matches_contract_and_can_be_retrieved`; `tests/test_orders_api.py::test_patient_reference_boundaries_are_accepted`; `tests/test_orders_api.py::test_distinct_submissions_remain_distinct`; `tests/test_lab_integration.py::test_outbound_contract_and_lab_reference_are_preserved` | UI-001 | `Create accepted order` | TC-001, TC-002 |
| REQ-002 input validation | `tests/test_orders_api.py::test_invalid_order_is_rejected_without_storage`; `tests/test_orders_api.py::test_required_field_is_enforced`; `tests/test_orders_api.py::test_malformed_or_wrong_shape_body_is_rejected`; `tests/test_lab_integration.py::test_invalid_request_never_reaches_lab` | UI-002 | `Reject invalid patient`; `Reject unsupported test`; `Reject unknown fields` | TC-003, TC-004 |
| REQ-003 retrieval and isolation | `tests/test_orders_api.py::test_create_order_matches_contract_and_can_be_retrieved`; `tests/test_orders_api.py::test_unknown_order_returns_404`; `tests/test_orders_api.py::test_malformed_order_identifier_returns_422`; `tests/test_orders_api.py::test_each_app_instance_has_independent_storage` | UI-001 | `Read created order`; `List orders`; `Missing order` | TC-001, TC-005, TC-012 |
| REQ-004 integration contract and atomicity | `tests/test_lab_integration.py::test_outbound_contract_and_lab_reference_are_preserved`; `tests/test_lab_integration.py::test_non_acknowledgement_is_502_and_does_not_store`; `tests/test_lab_integration.py::test_invalid_lab_contract_is_502_and_does_not_store`; `tests/test_lab_integration.py::test_non_json_lab_response_is_502`; `tests/test_lab_integration.py::test_connection_error_is_502`; `tests/test_lab_integration.py::test_failed_submission_preserves_previously_accepted_order`; `tests/test_lab_integration.py::test_each_submission_owns_and_closes_a_fresh_transport` | UI-003 checks the UI with intercepted failure only | No lab failure injection in collection | TC-006 |
| REQ-005 bounded timeout handling | `tests/test_lab_integration.py::test_lab_timeout_is_504_without_retry_or_storage`; `tests/test_lab_integration.py::test_outbound_contract_and_lab_reference_are_preserved` checks configured timeout values | UI-006 intercepts `504` and checks unknown-outcome guidance/no automatic retry; UI-007 aborts a browser request and checks unconfirmed-outcome guidance. Neither measures real lab timeouts. | No timeout injection in collection | TC-007 assisted |
| REQ-006 feedback, recovery, pending submit guard | API behavior supplies the lower-level prerequisites; frontend behavior is checked in browser | UI-001, UI-002, UI-003, UI-004, UI-005, UI-006, UI-007 | Not a browser check | TC-001, TC-003, TC-006, TC-007, TC-008, TC-009 |
| REQ-007 selected accessibility basics | No accessibility conformance claim | UI-002 checks invalid-input focus; UI-005 checks named alert/status and retry control. Page Object uses labeled controls in UI-001..004. | Not applicable | TC-009, TC-010, TC-011; keyboard, zoom, and assistive-technology execution pending |
| REQ-008 reproducible evidence | `tests/test_orders_api.py::test_health_is_reachable`; documented Python test commands and JUnit/HTML/coverage generation | Three-engine configuration, HTML report, screenshots, traces, and JUnit configuration | `Health`; collection execution with local environment | TC-013; CI execution must be verified after authorized publication |

Source links: [API tests](../projects/clinical-intake/tests/test_orders_api.py), [integration tests](../projects/clinical-intake/tests/test_lab_integration.py), [response schema](../projects/clinical-intake/contracts/order-response.schema.json), [browser scenarios](../playwright/tests/order-intake.spec.ts), [Postman collection](../api_testing/postman_collection.json), [local environment](../api_testing/local.postman_environment.json), [execution wrapper](../scripts/run_postman.py).

Coverage gaps are deliberate and visible: Postman cannot trigger private lab faults, browser-intercepted errors do not prove adapter error translation, automated role locators do not prove screen-reader usability, and local success does not prove a hosted GitHub Actions run.
