# Requests API exercises

These exercises preserve the original JSONPlaceholder work and add deterministic
client tests. They are separate from the local healthcare demonstration.

From the repository root with the Python virtual environment active:

```bash
python -m pip install -r api_testing/pytest_requests/requirements.txt
python -m pytest -c api_testing/pytest_requests/pytest.ini api_testing/pytest_requests/tests
python -m pytest -c api_testing/pytest_requests/pytest.ini api_testing/pytest_requests/tests --run-live
```

The default run mocks the HTTP transport and explicitly skips four live tests.
It checks URL/query construction, timeout configuration, HTTP 404 propagation,
transport errors, and invalid paths. The live opt-in requires internet access and
the external service; failures are reported rather than silently retried or skipped.
The missing todo expects HTTP **404** and an empty object, correcting the original
200 expectation. Mocked responses are fixtures, not proof of live API behavior.

The leading spaces in the original folder names were removed, `src` is now a
package, and the standalone pytest configuration supplies its project import path.
Run the suites in separate Python processes, as both retained teaching projects
use the original `src` package name. The root suite runner does this for you.
