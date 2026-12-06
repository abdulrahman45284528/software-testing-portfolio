# Abdul Rahman | Software QA & Test Automation

I build automated checks that make software behavior and integration failures easier to understand. My background includes an MSc in Information and Communication Technology at FAU Erlangen–Nürnberg, software testing and test automation as a working student at Siemens Healthineers, and Python development and validation during an internship and working student position at Fraunhofer IWES. I hold the ISTQB Certified Tester Foundation Level (CTFL).

This portfolio focuses on Software QA, Test Automation, Integration & Validation, and Python Automation roles in Germany. All examples here are independent portfolio demonstrations using synthetic data. Employment experience is background context; these projects are not employer deliverables.

## Start with the clinical intake case study

A small local application accepts synthetic laboratory orders through a browser and REST API. An HTTP adapter validates a simulated lab acknowledgement before the application stores an order. Tests investigate what happens when inputs are invalid, a lab fails, an acknowledgement breaks its contract, or the UI receives an error.

| Review area | Evidence |
| --- | --- |
| End-to-end automation | [Playwright + TypeScript](playwright/README.md): Page Object Model, typed fixtures, Chromium / Firefox / WebKit, screenshots, traces, HTML and JUnit reports |
| API and integration validation | [FastAPI + pytest](projects/clinical-intake/README.md): isolated fixtures, parametrization, strict contracts, mocked HTTP dependency, timeout and failure integrity |
| REST API exploration and automation | [Postman + Newman](api_testing/README.md): environment, chained requests, schema and business assertions, reproducible local runner |
| Manual QA and traceability | [Test plan](manual_testing/test_plan.md), [test cases](manual_testing/test_cases.md), [traceability](manual_testing/traceability.md), [defect reports](manual_testing/bug_reports.md) |
| Python foundations | [Preserved and improved exercises](automation/pytest/README.md): shopping cart, mocks, boundaries, fixtures, file handling, assertions |
| Requests client testing | [Requests case study](api_testing/pytest_requests/README.md): deterministic mocked checks; public API checks require opt-in |
| CI/CD and review evidence | [GitHub Actions workflow](.github/workflows/pytest.yml), [execution record](docs/verification.md), [audit](docs/repository-audit.md) |

```mermaid
flowchart LR
    UI[Browser / Playwright] --> API[FastAPI intake API]
    PM[Postman / Newman] --> API
    PY[pytest API + integration] --> API
    API --> G[HTTP lab adapter]
    G --> L[Local lab simulator]
    G --> V[Acknowledgement validation]
    V --> S[In-memory order store]
    CI[GitHub Actions] -. executes suites / retains artifacts .-> PY
    CI -.-> UI
    CI -.-> PM
```

![Actual synthetic order workflow captured by Playwright](docs/assets/clinical-intake.png)

The screenshot is generated from a real local browser run. See the [execution record](docs/verification.md) for its provenance and the limits of the checks.

## Reproduce the portfolio

Prerequisites: Git, Python 3.12 or newer, and Node.js 24 LTS. Dependency and browser installation needs internet access; the primary suites then use local services and simulated dependencies.

```console
git clone https://github.com/abdulrahman45284528/software-testing-portfolio.git
cd software-testing-portfolio
python -m venv .venv
```

Activate the virtual environment before running the remaining commands:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
source .venv/bin/activate
```

```console
python -m pip install -r requirements.lock.txt
python scripts/run_python_suites.py
npm --prefix playwright ci
npm --prefix playwright exec -- playwright install --with-deps
npm --prefix playwright run typecheck
npm --prefix playwright test
npm --prefix api_testing ci
python scripts/run_postman.py
```

The Python runner executes each project in its own process to keep the original `src` imports isolated. It runs every suite even if one fails and returns a failing exit code when any suite fails. Playwright starts and stops the application on port 8000; the Postman runner manages a separate instance on port 8001. Keep both ports available. Run individual projects with the commands in their linked READMEs.

To explore the application manually:

```console
python -m uvicorn clinical_intake.app:app --app-dir projects/clinical-intake --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000> for the UI or <http://127.0.0.1:8000/docs> for OpenAPI. Restarting clears the in-memory data. Use one worker.

## Inspect the evidence

- Python: `reports/clinical.html`, `reports/foundations.html`, `reports/requests.html`, JUnit XML and clinical coverage XML.
- Browser: `playwright/playwright-report/index.html`; successful workflow screenshots are attached, and failures retain screenshots and traces. Open with `npm --prefix playwright run report`.
- Postman: `reports/postman/junit.xml`, `results.json`, and the local server log.
- CI: [Actions](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/workflows/pytest.yml) runs Python on Linux and Windows, all three browsers on Linux, and Newman. Artifacts are uploaded even after test failures and retained for 14 days. The [first hosted run](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/runs/47703321571) passed all seven jobs and uploaded all seven report artifacts.

Generated reports stay out of version control. Earlier committed reports are retained as historical artifacts and are not current verification. The [verification record](docs/verification.md) lists measured local results and remaining checks.

## Skills and role relevance

The code demonstrates Playwright, TypeScript, Python, pytest, FastAPI, REST API testing, Postman, contract validation, mocking, Git, and GitHub Actions. My professional background also includes GitLab CI/CD, Jira, Flask/FastAPI integration, SQL, Linux, and debugging; this repository does not claim to demonstrate every professional skill.

For role-specific review paths and interview discussion points, see [role evidence](docs/role-evidence.md). The healthcare scenario demonstrates testing discipline with synthetic data; it makes no medical-device, clinical-safety, or regulatory-compliance claim. State is in memory, there is no authentication or durable audit trail, and submissions are not idempotent. These are explicit [design limitations](projects/clinical-intake/README.md#known-limitations-and-interview-discussion).

## Review and publishing

The implementation was developed on `portfolio/qa-engineering-upgrade` from baseline `5313519`. Read the [audit](docs/repository-audit.md), [verified local and hosted results](docs/verification.md), and [review/publishing guide](docs/review-and-publish.md) for future updates.

[MIT license](LICENSE)
