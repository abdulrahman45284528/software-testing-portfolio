# JSONPlaceholder Postman exercises

This collection retains the original public API learning project. It is separate
from the deterministic local clinical-intake collection at
`api_testing/postman_collection.json`.

Import `jsonplaceholder_collection.json` into Postman and select **Run collection**.
The collection variable `base_url` defaults to the public JSONPlaceholder host;
no token or private account is required. Four GET requests cover todo and user
contracts, user-filtered posts, and a missing todo (404 with an empty object).

From the repository root, after installing the local collection runner dependencies:

```bash
npm ci --prefix api_testing
npm exec --prefix api_testing -- newman run api_testing/postman/jsonplaceholder_collection.json --reporters cli,junit --reporter-junit-export reports/jsonplaceholder-postman.xml
```

This is an opt-in live demonstration. It requires internet access and depends on a
third-party service, so it is excluded from deterministic CI. A successful mocked
Python client test does not verify this external service. No live result is claimed
unless recorded in the root validation report.

Improvements over the original export: completed the URL and assertions for the
user request, replaced the duplicated todo request with the missing-resource case,
added a base URL variable, and made filtered-list checks inspect every returned post.
