# Cross-browser UI automation

Playwright + TypeScript tests exercise the local [Clinical Intake demonstration](../projects/clinical-intake/README.md). The suite uses a Page Object Model, typed fixtures, accessible locators, isolated browser contexts, and API readback to validate the visible workflow.

This is an independently created portfolio demonstration using synthetic references. It contains no Siemens Healthineers or Fraunhofer systems, code, or patient data.

## Run from a clean checkout

Requirements: Python 3.12+ and Node.js 22+ (Node.js 24 LTS recommended). Run Python dependency installation from the repository root in an activated virtual environment:

```bash
python -m pip install -r projects/clinical-intake/requirements.txt
cd playwright
npm ci
npx playwright install
npm run typecheck
npm test
```

On Linux, use `npx playwright install --with-deps` to install required browser system libraries. The test runner starts the local FastAPI server automatically at `http://127.0.0.1:8000`. Keep the Python virtual environment active so `python` resolves to the interpreter with the app dependencies. Outside CI, an existing local server is reused; restart it first for a fresh in-memory dataset. CI always starts a new server and fails if the port is occupied.

Useful focused commands:

```bash
npm run test:chromium
npm run test:headed
npx playwright test -g UI-003 --project=chromium
npm run report
```

## Coverage and test boundaries

| ID | Scenario | Evidence |
| --- | --- | --- |
| UI-001 | Submit an urgent CRP order using the keyboard, verify returned record through the API, reload and verify its row | Real browser, FastAPI validation, default simulated lab HTTP gateway; screenshot attached to HTML report |
| UI-002 | Invalid patient reference | Native form validation prevents the POST request |
| UI-003 | Gateway error, preserved inputs, successful retry | First POST intercepted with 502 to isolate frontend resilience; retry uses the real local API |
| UI-004 | Submission remains pending and a second submit event occurs | Interception holds the request; button and handler prevent a second POST |
| UI-005 | Order list fails to load and is retried | Intercepted 503; retry reads the real API |
| UI-006 | Lab acknowledgement times out, with no automatic resubmission | Intercepted 504; the UI preserves input and explicitly warns that the upstream outcome is unknown |
| UI-007 | Transport failure leaves the order unconfirmed, with no automatic resubmission | Aborted POST; the UI preserves input and asks the user to check status before another submission |
| UI-008 | Server validation rejection preserves all inputs and permits a successful retry | Browser interception changes the first outbound test code to `UNSUPPORTED`; the real local API returns `422`. After interception is removed, an unchanged form submission returns `201`, with UUID row and API readback checks. |

All eight scenarios run in Chromium, Firefox, and WebKit. Browser interception does not validate the backend gateway error mapping; that is covered by the Python integration suite. UI-008 mutates an outbound request to model client/server disagreement; the unsupported value cannot be selected through the current unmodified form options. It checks the real API's validation response and the UI's rejection guidance, preserved inputs, and recovery. A browser context is new for every test. Tests locate created orders by the returned UUID, so a shared app instance and parallel projects do not depend on row order, total count, or resetting another test's state. The browser test suite does not claim clinical validation, complete accessibility conformance, or visual regression coverage.

The app does not automatically retry failed submissions. A lost response or lab timeout can leave the upstream result unknown; the UI asks for a status check before another submission. UI-003 manually retries only after a deliberately intercepted rejection that never reached the backend. The demonstration does not implement idempotency or upstream reconciliation.

## Reports and diagnostics

- HTML: `playwright/playwright-report/index.html`, opened with `npm run report`.
- JUnit: `playwright/test-results/results.xml` for CI result consumers.
- Failed tests retain a trace ZIP and screenshot in `playwright/test-results/`. Inspect a trace with `npx playwright show-trace <path-to-trace.zip>`.
- UI-001 attaches an actual successful workflow screenshot for each browser to its HTML report. It is an execution artifact, not a pixel-comparison baseline.
- Retries are disabled so a flaky first attempt cannot silently become a passing run. There are no fixed sleeps.

Generated reports are ignored by Git and uploaded by GitHub Actions. A passing configuration is not evidence that a remote CI run has happened; consult the workflow run and the repository's verification record.
