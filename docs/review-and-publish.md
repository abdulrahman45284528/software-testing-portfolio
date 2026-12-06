# Review and publish

The implementation was developed on `portfolio/qa-engineering-upgrade` from baseline `5313519`. The owner approved publication, the branch was pushed, and its [first hosted CI run](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/runs/47703321571) passed all seven jobs. This guide describes how to inspect the implementation and review future updates.

## Review locally

```console
git branch --show-current
git status --short
git log --oneline 5313519..HEAD
git diff --stat 5313519..HEAD
git diff --check 5313519..HEAD
git diff 5313519..HEAD -- README.md .github/workflows/pytest.yml
```

Read the [audit](repository-audit.md), [verification record](verification.md), and [limitations](../projects/clinical-intake/README.md#known-limitations-and-interview-discussion). Reproduce the [main README commands](../README.md#reproduce-the-portfolio). Generated environments, tool downloads and reports stay ignored. Any further review edits appear in `git status --short` and should be committed separately before publishing.

When Python dependencies change, update direct per-project requirements first, install the root `requirements.txt` in a fresh virtual environment, regenerate `requirements.lock.txt` with `python -m pip freeze`, and rerun the suites on the supported Python versions. The lockfile is a complete environment snapshot, not a cryptographically hashed lock. npm dependencies use `package-lock.json`; verify with `npm ci` after updating them.

Review the synthetic content, professional wording, CTFL claim, and the real execution limitations before including the repository in applications. Reproduce the collection and do not interpret a successful collection run as proof that its third-party runner has no security advisories.

## Future changes

Start future work from an updated `main`, create a development branch, make the changes, and run the relevant README commands. Inspect the commit before publishing it:

```console
git show --stat --oneline HEAD
git diff --check main...HEAD
```

Before publishing future commits, confirm that no `.tools/`, `.venv/`, `node_modules/`, newly generated reports, or credentials are included. Original historical reports are intentionally retained. Push the development branch and open a pull request into `main` using the prepared PR template. Compare CI results against the verification record, download artifacts, and inspect failure traces if needed. Merge only with owner authorization and passing required checks.

GitHub Actions runs for `main`, `portfolio/**`, pull requests to `main`, or manual dispatch. A branch under `portfolio/` therefore tests the pipeline before merging. Publishing requires an appropriately authorized Git credential.

After the workflow has actually passed on `main`, a dynamic badge can be added:

```markdown
[![QA portfolio](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/workflows/pytest.yml/badge.svg?branch=main)](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/workflows/pytest.yml)
```

Apply the suggested repository description and topics from [role evidence](role-evidence.md) after review. No repository settings have been changed by this task.

## CI implementation references

The workflow follows the official [Playwright CI guidance](https://playwright.dev/docs/ci). Action major versions and inputs were checked against [checkout](https://github.com/actions/checkout), [setup-python](https://github.com/actions/setup-python), [setup-node](https://github.com/actions/setup-node), and [upload-artifact](https://github.com/actions/upload-artifact). Local actionlint validation does not substitute for a remote runner execution.
