# Verification record

Execution date: 2026-12-06 (Europe/Berlin). Baseline commit: `5313519`. The initial local results below were followed by successful GitHub-hosted verification of implementation commit `3f8bded` on `portfolio/qa-engineering-upgrade`.

## Environment and commands

Local verification uses Windows, Python 3.14.3 in `.venv`, Node.js 24.23.0, pytest 9.2.0, Playwright 1.65.2, TypeScript 7.0.2, and Newman 6.2.3. Direct Python requirements and the installed environment snapshot are checked in; npm packages have lockfiles. The locally downloaded Node runtime, browsers, and actionlint remain ignored in `.tools/`.

Commands are run from the repository root with the Python environment activated and Node on PATH:

```console
python -m pip check
python scripts/run_python_suites.py
npm --prefix playwright run typecheck
npm --prefix playwright test
python scripts/run_postman.py
python -m pytest -c api_testing/pytest_requests/pytest.ini api_testing/pytest_requests/tests --run-live -ra --junitxml=reports/requests-live-junit.xml --html=reports/requests-live.html --self-contained-html
node api_testing/node_modules/newman/bin/newman.js run api_testing/postman/jsonplaceholder_collection.json --reporters cli,junit,json --reporter-junit-export reports/postman/jsonplaceholder-junit.xml --reporter-json-export reports/postman/jsonplaceholder-results.json --timeout-request 10000 --timeout-script 5000
actionlint -shellcheck= -pyflakes= .github/workflows/pytest.yml
git diff --check
```

The host's Windows sandbox prevented pytest temporary-directory access. The affected checks must run outside that sandbox; this was an execution-environment issue, not a skipped application failure. The first sandboxed aggregate run returned a failing exit code for the file-fixture setup error and still executed the later Requests suite. Final successful results are recorded below after the unrestricted rerun. No pytest warning was suppressed to manufacture a pass.

## Measured results

The final aggregate Python command exited 0 after the reviewed transport-lifecycle and timeout-feedback fixes. The browser command also exited 0 with retries disabled.

| Check | Observed result | Evidence |
| --- | --- | --- |
| Python package consistency | No broken requirements | `python -m pip check` |
| Clinical API and integration | 54 passed; 97% combined statement/branch coverage | `reports/clinical-junit.xml`, `clinical.html`, `clinical-coverage.xml` |
| Python foundations | 47 passed, 1 intentional teaching skip | `reports/foundations-junit.xml`, `foundations.html` |
| Requests offline default | 8 passed, 4 explicitly opt-in live tests skipped | `reports/requests-junit.xml`, `requests.html` |
| Requests including opt-in public API checks | 12 passed; all four live tests executed | `reports/requests-live-junit.xml`, `reports/requests-live.html` |
| Playwright / TypeScript | Typecheck passed; 21 tests passed (7 per Chromium / Firefox / WebKit), 0 retries | `playwright/test-results/results.xml`, `playwright/playwright-report/index.html` |
| Local Postman collection | 8 requests, 19 assertions, 0 failures | `reports/postman/junit.xml`, `results.json` |
| Repaired original public Postman collection | 4 requests, 8 assertions, 0 failures | `reports/postman/jsonplaceholder-junit.xml`, `jsonplaceholder-results.json` |
| Workflow validation | actionlint 1.7.12: exit 0 | Syntax, expressions, actions inputs and job structure; shellcheck and pyflakes integrations unavailable and explicitly disabled |

Public JSONPlaceholder checks passed at this execution time. They remain optional because future service/network availability is outside this repository's control. The primary CI gate uses local and mocked services.

The default aggregate contains **109 passed and five skips**. Four skips are the separately verified live checks; the remaining skip demonstrates the pytest skip marker. Counting distinct Python scenarios including those four live checks gives **113 passed and one intentional skip**. The Requests live command also reruns the eight offline checks, which must not be double-counted.

The 97% clinical coverage figure combines statements and branches: 81 of 83 statements and five of six branch destinations were exercised. The unmeasured Python path serves the static UI (exercised separately by Playwright); another path handles an unsupported endpoint in the internal lab simulator. Coverage is a narrow execution measure, not proof of complete requirements coverage.

## GitHub-hosted verification

The [first hosted workflow run, number 17](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/runs/47703321571), completed successfully on 2026-12-06 for commit `3f8bdedd03d1866618b2db4eaef2fc689cbf9c59`. The job outcomes and artifact list were read back from GitHub after completion.

| Hosted job | Outcome |
| --- | --- |
| Python 3.12 / ubuntu-latest | Passed |
| Python 3.14 / ubuntu-latest | Passed |
| Python 3.14 / windows-latest | Passed |
| UI / chromium | Passed |
| UI / firefox | Passed |
| UI / webkit | Passed |
| Local API / Postman | Passed |

All seven artifacts were uploaded: three Python report bundles, three browser report bundles, and the Postman results. They are available from the run page for the configured 14-day retention period. The hosted jobs installed the checked-in Python and npm lockfiles; browser jobs also passed TypeScript checks. Opt-in public JSONPlaceholder checks remain local verification and are excluded from the hosted gate.

## Screenshot provenance

[clinical-intake.png](assets/clinical-intake.png) is copied from the Chromium UI-001 `accepted-order` attachment of the successful 21-case run. It shows the real local UI after submission, API readback, and reload; all references are synthetic. Each browser's original screenshot is also attached to the HTML report. It is not a visual-regression baseline or an invented report image. No failure traces were produced in this successful run; retain-on-failure tracing and failure screenshots are configured for future failures.

Screenshot SHA-256: `6fc55910184b38ea3bc07ee46e7976ba466b35f73b680763087dd23d9eea1713`.

## Dependency audit

`npm --prefix playwright install` reported zero known vulnerabilities at installation. The local Postman runner's unmodified Newman dependency tree reported 19 findings: six moderate, twelve high, and one critical. `npm --prefix api_testing audit fix` made no compatible changes and proposed a breaking downgrade with `--force`; that downgrade was not applied.

Seven explicit, same-major overrides for Handlebars, Lodash, Flatted, JOSE, node-forge, qs, and Underscore reduced the verified audit to **nine findings: four moderate, five high, zero critical**. The local and public collections both passed after the overrides. This is verified compatibility for these collections, not a full Newman regression test.

The remaining underlying advisories affect [Faker](https://github.com/advisories/GHSA-qxc2-j82w-r537), [csv-parse](https://github.com/advisories/GHSA-8cw4-87c7-c6xx), and [UUID](https://github.com/advisories/GHSA-w5hq-g745-h8pq), with affected parent packages counted by npm. Upgrading those across incompatible major versions needs upstream compatibility work. Do not interpret functional test success as a clean security audit. Run only the reviewed collection/scripts and synthetic local data with this runner. The application and Playwright projects do not depend on Newman.

```console
npm --prefix api_testing audit
npm --prefix playwright audit
```

The audit JSON is retained locally in `reports/postman/npm-audit.json`. No advisories are hidden through audit omission or forced exit-code success. Audit results describe the package database at the execution date and can change.

## Remaining verification boundaries

- The demo uses an HTTP transport simulator. It does not validate interoperability with a deployed lab, a medical standard, real timeout duration, or production network behavior.
- Manual screen-reader, zoom, and exploratory cases are documented but not marked as executed. Browser checks cover selected labels, keyboard behavior and feedback, not accessibility conformance.
- Starlette emits a deprecation warning for its HTTPX TestClient integration; current tests pass. Newman emits a Node `fs.F_OK` deprecation warning. Neither warning is suppressed.
- The in-memory, unauthenticated, single-process application lacks durable transactions, idempotency, reconciliation, and operational security. Timeout feedback states that the downstream outcome may be unknown.
- Historical HTML reports under the original pytest project remain labeled as historical. They are excluded from current results.

Generated reports are ignored by Git. They are available locally after running the commands and as the verified hosted run's artifacts during its retention period.
