# API testing

The primary API case study tests the local [synthetic clinical intake service](../projects/clinical-intake/README.md). The [Requests exercises](pytest_requests/README.md) and [JSONPlaceholder Postman collection](postman/about.md) preserve earlier learning work.

## Local Postman / Newman collection

From the repository root, install Python dependencies and Node.js 24, then:

```console
npm --prefix api_testing ci
python scripts/run_postman.py
```

The Python runner starts an isolated server on port 8001, waits for health, executes all eight requests in order, writes JUnit and JSON to `reports/postman/`, and stops the server even when assertions fail. It returns Newman's failure exit code. Port 8001 must be free. No external API or account is required after dependency installation.

Run the runner's failure and cleanup regressions from the repository root:

```console
python -m unittest discover -s scripts/tests -v
```

These standard-library tests use synthetic temporary files and replace process, socket, HTTP, and clock boundaries. They check missing dependencies, an occupied port, startup exit, health retries and timeout, Newman exit-code propagation and launch failure, and graceful or forced server cleanup without starting a server or waiting in real time. The Python CI matrix runs them on Linux and Windows. The real local collection run above remains the integration check.

For the Postman desktop app, start the demo on port 8000:

```console
python -m uvicorn clinical_intake.app:app --app-dir projects/clinical-intake --host 127.0.0.1 --port 8000
```

Import [postman_collection.json](postman_collection.json) and [local.postman_environment.json](local.postman_environment.json), select the localhost environment, and run the entire collection in order. `baseUrl` is the only environment setting; the created order ID is saved at runtime in collection variables. The Health request clears any stale ID. A standalone `npm --prefix api_testing test` expects an already running server on port 8000.

Assertions cover JSON content type, health, 201 creation, independent response schema, exact submitted values, Location header, retrieval equality, list membership, invalid patient/test/unknown fields (422), and missing UUID (404). Error paths involving the lab are injected and validated in the Python integration suite; this collection exercises the normal offline lab simulator.

The Requests project's live JSONPlaceholder checks require explicit opt-in and internet access; they do not gate the offline portfolio CI.

## Runner dependency status

Newman 6.2.3 pins older transitive libraries. This project applies seven targeted overrides within the affected libraries' existing major versions and reruns the collection to check compatibility. The verified audit fell from 19 findings (including one critical) to nine (five high, four moderate). The remaining findings involve Faker, UUID, CSV parsing, and packages that depend on them. Automatic compatible updates did not resolve them; a forced audit fix proposed downgrading Newman and was not applied.

This remains a known limitation of the runner. Use the checked-in collection and synthetic localhost data; avoid untrusted collections, scripts, or data files. Successful execution is not a security certification. See the [verification record](../docs/verification.md) for audit commands and the measured result. The Python and Playwright projects do not depend on Newman.
