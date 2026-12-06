# Confirmed repository defects

These are real defects in the original repository baseline, commit `5313519`, not invented defects in the new clinical demonstration. Original work and Git history are preserved. Severity describes the portfolio's test/reviewer workflow, not patient safety.

## BUG-001: API tests cannot be collected because source directories contain leading spaces

- **Status:** Resolved; normalized package structure and regression checks are present.
- **Severity / priority:** Major / high. The API suite cannot execute, so it provides no test evidence.
- **Affected baseline:** `5313519`, original `api_testing/  pytest_requests/` tree. The child directories were named `    tests` and `     src`, while the test imported `from src.client import get`. The pytest configuration contained `testpaths = tests` and did not add the actual source location.
- **Environment:** Windows, Python 3.14.3; original files inspected at the baseline. Collection reproduced from an isolated byte-for-byte snapshot of baseline files on 2026-12-06 without changing the branch or Git history.

Reproduce on an isolated checkout of baseline `5313519` after installing its Python dependencies:

```bash
python -m pytest -c "api_testing/  pytest_requests/pytest.ini" "api_testing/  pytest_requests/    tests/test_jsonplaceholder.py" --collect-only -q -p no:cacheprovider
```

**Expected:** The four API scenarios collect and can be selected by name.

**Observed:** Collection stopped at `from src.client import get` with `ModuleNotFoundError: No module named 'src'`; zero tests collected. The local reproduction returned exit code `2`; output is retained at `reports/baseline-import.txt`.

**Cause and resolution:** Normalize the directories to [api_testing/pytest_requests](../api_testing/pytest_requests/README.md), use a real source package, and configure pytest's import path explicitly. The existing scenarios remain available rather than being replaced.

**Verification:** Collection and execution now reach [test_jsonplaceholder.py](../api_testing/pytest_requests/tests/test_jsonplaceholder.py). The verification run confirmed **12 passed**, comprising eight offline client checks and four live scenarios. See the repository verification record and generated API report for the run context. No claim is made that the old baseline tests passed.

## BUG-002: Missing-resource API test incorrectly expects HTTP 200

- **Status:** Resolved; corrected expectation verified against the live public demo API.
- **Severity / priority:** Moderate / high. Once imports are fixed, the negative scenario incorrectly reports a valid not-found response as a failure.
- **Affected baseline:** `5313519`, `test_negative_todo_does_not_exist` in the original `api_testing/  pytest_requests/    tests/test_jsonplaceholder.py`.
- **Precondition:** Correct or isolate BUG-001 before running the baseline scenario; otherwise collection fails before the HTTP request is made.

Reproduce the request:

```text
GET https://jsonplaceholder.typicode.com/todos/999999
```

Then compare the baseline test assertion, `assert r.status_code == 200`, with the response.

**Expected:** A nonexistent todo returns HTTP `404` and JSON `{}`. The negative test should accept that documented not-found outcome.

**Observed defect:** The baseline test expected `200`, so a valid `404` would fail at its status assertion. The original source expectation is confirmed by Git inspection, and the corrected scenario was successfully executed against the live public API.

**Resolution:** [test_negative_todo_does_not_exist](../api_testing/pytest_requests/tests/test_jsonplaceholder.py) now checks `404` and the empty response body. Public-service tests are explicitly separated from deterministic offline checks.

**Verification command:**

```bash
python -m pytest -c api_testing/pytest_requests/pytest.ini api_testing/pytest_requests/tests/test_jsonplaceholder.py::test_negative_todo_does_not_exist --run-live
```

Use the exact live-test flag documented in the [Requests project](../api_testing/pytest_requests/README.md) if its interface changes. The completed run reported all **12 API checks passed**, including the four live checks. A future outage of the external demonstration service is a separate environmental limitation, not evidence that the baseline `200` expectation was correct.

## Template for future findings

```text
ID and concise title:
Status / severity / priority with rationale:
Requirement and case IDs:
Affected commit / environment:
Preconditions and synthetic test data:
Reproduction steps:
Expected result:
Actual result:
Evidence path / report / screenshot:
Cause and proposed resolution:
Focused retest command and actual outcome:
Relevant regression outcome:
```

Do not invent an application defect to populate this template. Record an exploratory observation as unconfirmed until it has a reproducible expected-versus-actual difference.
