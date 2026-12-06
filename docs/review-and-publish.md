# Review and publish

The implementation is saved in a local review commit on `portfolio/qa-engineering-upgrade`, based on `5313519`. Nothing has been pushed, merged, or published. The owner must approve publication.

## Review locally

```console
git branch --show-current
git status --short
git log --oneline main..HEAD
git diff --stat main...HEAD
git diff --check main...HEAD
git diff main...HEAD -- README.md .github/workflows/pytest.yml
```

Read the [audit](repository-audit.md), [verification record](verification.md), and [limitations](../projects/clinical-intake/README.md#known-limitations-and-interview-discussion). Reproduce the [main README commands](../README.md#reproduce-the-portfolio). Generated environments, tool downloads and reports stay ignored. Any further review edits appear in `git status --short` and should be committed separately before publishing.

When Python dependencies change, update direct per-project requirements first, install the root `requirements.txt` in a fresh virtual environment, regenerate `requirements.lock.txt` with `python -m pip freeze`, and rerun the suites on the supported Python versions. The lockfile is a complete environment snapshot, not a cryptographically hashed lock. npm dependencies use `package-lock.json`; verify with `npm ci` after updating them.

Review the synthetic content, professional wording, CTFL claim, and the real execution limitations before including the repository in applications. Reproduce the collection and do not interpret a successful collection run as proof that its third-party runner has no security advisories.

## Publish only after owner approval

The following push is an instruction for a later approved publishing step, not an action already performed:

```console
git show --stat --oneline HEAD
git push -u origin portfolio/qa-engineering-upgrade
```

Before publishing, confirm that no `.tools/`, `.venv/`, `node_modules/`, newly generated reports, or credentials are included in the review commit. Original historical reports are intentionally retained. Open a pull request from `portfolio/qa-engineering-upgrade` into `main`, use the prepared PR template, and attach the first GitHub Actions run. Compare its results against the local verification record, download artifacts, and inspect browser failure traces if needed. Do not merge until the owner approves and required jobs pass.

GitHub Actions runs for `main`, `portfolio/**`, pull requests to `main`, or manual dispatch. The first pushed development branch should therefore test the new pipeline before merging. The connected GitHub app had read-only access during this work; pushing will require an appropriately authorized Git credential or owner action.

After the workflow has actually passed on `main`, a dynamic badge can be added:

```markdown
[![QA portfolio](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/workflows/pytest.yml/badge.svg?branch=main)](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/workflows/pytest.yml)
```

Apply the suggested repository description and topics from [role evidence](role-evidence.md) after review. No repository settings have been changed by this task.

## CI implementation references

The workflow follows the official [Playwright CI guidance](https://playwright.dev/docs/ci). Action major versions and inputs were checked against [checkout](https://github.com/actions/checkout), [setup-python](https://github.com/actions/setup-python), [setup-node](https://github.com/actions/setup-node), and [upload-artifact](https://github.com/actions/upload-artifact). Local actionlint validation does not substitute for a remote runner execution.
