# Python testing foundations

Original portfolio exercises retained and improved: assertions, exceptions,
fixtures and fixture factories, parametrization, mocking, temporary files, captured
output, and a shopping-cart mini project. The local clinical-intake project is the
larger integration case study; this directory shows the learning foundations.

With a Python virtual environment active, run from the repository root:

```bash
python -m pip install -r automation/pytest/requirements.txt
python -m pytest -c automation/pytest/pytest.ini automation/pytest/tests
python -m pytest -c automation/pytest/pytest.ini automation/pytest/tests --html=reports/foundations.html --self-contained-html --junitxml=reports/foundations.xml --cov=automation/pytest/src --cov-report=term-missing
```

The shopping cart verifies capacity boundaries, invalid capacity, unchanged state
after a rejected addition, defensive copies, missing-price handling, and mocked
database interactions. Prices use floats for a small teaching example; this is not
a financial application. `ItemDatabase` is a test-double protocol, not an unfinished
database implementation.

The file-handling exercise serializes JSON before opening the destination. An
unsupported value or key, or a circular reference, raises without changing an
existing file or creating a new one. Tests check exact file preservation, UTF-8
content, successful replacement, and captured output: `saved` appears only after a
successful save. This small example holds the serialized document in memory;
filesystem writes are not atomic, so a disk or write failure can still alter the
destination.

One test is deliberately skipped to illustrate `pytest.mark.skip`. Its reason is
reported explicitly. Other addition tests run on all supported platforms; arbitrary
Python 3.7 restrictions and a hidden deliberate exception were removed.

The two Student examples preserve the original fixture exercises and share a
calendar-age helper. Tests inject fixed dates and check the day before, on, and
after a birthday. The explicit demonstration policy treats a 29 February birthday
as 28 February in non-leap years; leap years retain 29 February. This is a chosen
exercise policy, not a legal or clinical rule. References before birth are rejected.

The original committed HTML files are historical evidence only:
`pytest-report.html` says it was generated on **31 January 2026**, using Python
3.12.2 and pytest 9.0.2. `reports/report.html` is an empty placeholder. Neither file
represents current test results. New reports go to the ignored root `reports/`
directory and CI artifacts; current verified results are recorded in the root
[verification record](../../docs/verification.md). Tracked bytecode caches are removed as generated files.

Run this suite separately from `api_testing/pytest_requests`, since both original
teaching projects retain a package named `src`. The root Python suite runner starts
each project in its own process.
