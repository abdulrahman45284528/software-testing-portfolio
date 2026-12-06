# Evidence for QA applications in Germany

Use the portfolio as evidence alongside a CV tailored to a specific vacancy. These mappings reflect the requested target roles, not a claim that every German employer uses the same stack. Education, CTFL, and employment background in the main README were supplied by the owner; no dates, impact metrics, language proficiency, or seniority have been invented.

| Target role / useful German search term | Concrete material to review | Interview discussion |
| --- | --- | --- |
| Test Automation Engineer / Testautomatisierer | [Playwright tests](../playwright/tests/order-intake.spec.ts), [POM](../playwright/pages/OrderIntakePage.ts), typed fixture | Stable accessible locators, observable waits, isolation, cross-browser failures, retry policy |
| Software QA Engineer / Softwaretester | [Risk-based test plan](../manual_testing/test_plan.md), [cases](../manual_testing/test_cases.md), [defects](../manual_testing/bug_reports.md) | Choosing boundaries and negative cases; separating observed defects from hypothetical issues |
| Integration & Validation Engineer / Integrations- und Testingenieur | [Lab adapter](../projects/clinical-intake/clinical_intake/gateway.py), [integration tests](../projects/clinical-intake/tests/test_lab_integration.py), [contract](../projects/clinical-intake/contracts/order-response.schema.json) | Simulated dependency boundary, invalid acknowledgements, partial state, unknown outcomes after timeout |
| Python Automation Engineer | [API fixtures](../projects/clinical-intake/tests/conftest.py), [Requests tests](../api_testing/pytest_requests/README.md), [suite runner](../scripts/run_python_suites.py) | Reusable fixtures, parametrization, teardown, process exit codes, deterministic mocking |
| CI/CD or QA platform contributor | [Actions workflow](../.github/workflows/pytest.yml), lockfiles and reports | Parallel jobs, Linux/Windows differences, artifact retention, failure visibility; this is testing infrastructure rather than a production DevOps platform |
| Healthcare IT / Medizintechnik software testing | [Requirements and traceability](../manual_testing/traceability.md), synthetic clinical scenario | Risk-based verification, input restrictions, dependency failure integrity, limitations of demonstration evidence |

## A five-minute technical walkthrough

1. Show an accepted order in the local UI and retrieve the same UUID through OpenAPI.
2. Show `OrderRequest` and explain why unknown fields and invalid references fail before the lab adapter is called.
3. Run a focused integration test for an invalid acknowledgement or timeout and explain why no local order is stored. Discuss why an upstream timeout still leaves its true outcome unknown.
4. Open a Playwright HTML report, distinguish real HTTP happy-path execution from frontend error interception, and explain how a trace helps diagnose a failure.
5. Follow one requirement through a manual case, automated test, and CI artifact. State the untested production concerns plainly.

CTFL supports the stated testing background. This demonstration does not claim IEC 62304 / ISO 13485 compliance, medical-device validation approval, clinical effectiveness, or professional experience with standards not supplied by the owner. SQL, Linux, GitLab CI/CD and Jira belong to the supplied professional background; there is no SQL project or Jira integration in this repository.

## Suggested GitHub metadata (apply only after review)

Description:

> QA automation portfolio: Playwright/TypeScript, Python/pytest, API contracts, Postman, risk-based manual testing, and GitHub Actions with a local synthetic healthcare demo.

Suggested topics:

`qa-automation`, `software-testing`, `test-automation`, `playwright`, `typescript`, `python`, `pytest`, `api-testing`, `postman`, `fastapi`, `integration-testing`, `software-validation`, `github-actions`, `manual-testing`, `healthcare-it`

Keep the strongest clinical-intake evidence prominent and describe the older exercises as foundations. For each application, select the two or three relevant artifacts and discuss the engineering tradeoffs in your own words.
