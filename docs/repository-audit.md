# Repository audit and implementation decisions

Audit date: 2026-12-06. Baseline: `main` at `5313519` (37 commits). The working tree was clean before this work. The local tracked tree, every source/configuration file, documentation, report provenance, and the complete local commit history were inspected. The connected GitHub metadata confirmed the public repository and default branch `main`; no remote mutation was performed.

## Findings and disposition

| Area | Baseline evidence | Improvement |
| --- | --- | --- |
| Presentation | Main README has an unclosed code fence, copied editor fragments, unsupported claims of existing manual artifacts, and an undated historical result | Rewritten introduction, evidence links, clean setup commands, explicit execution record |
| Playwright | `playwright/playwright.config.ts` empty; no package, tests, or application | Local UI, POM, typed fixtures, seven scenarios across three browsers, reports and diagnostics |
| Manual testing | `manual_testing/test_plan.md` empty | Requirements, risk-based plan, cases, regression checklist, traceability, confirmed repository defect examples |
| Requests API tests | Leading spaces in three folder names, unresolved `src.client` import, missing-resource case expects `200` | Normal paths, explicit project configuration, deterministic client tests, opt-in live checks and corrected `404` |
| Postman | Empty root collection; earlier export has an incomplete user URL and duplicate todo request | Functional local collection with environment and assertions; repaired earlier collection retained separately |
| Python exercises | Useful fixtures and parametrization; cart exposes mutable internal state and lacks capacity validation; age uses days/365; files opened without context managers; arbitrary skips | Preserved exercises with focused correctness improvements, regression cases, and explicit teaching/demo boundaries |
| Dependencies | Python dependencies unpinned; Playwright dependency manifest missing | Pinned direct requirements, complete Python lock snapshot, npm lockfiles, update configuration; audit limitations documented in verification record |
| CI | Only original pytest exercises run; report upload skipped after failure; no API/browser/Postman jobs | Python OS/version matrix, browser matrix, Newman, timeouts, least-privilege token and `always()` artifacts |
| Generated files | Tracked `.pyc` caches with developer-specific paths and old HTML reports in active report locations | Bytecode removed from working tree; original HTML preserved and labeled as historical; generated outputs ignored |
| Integration validation | No concrete integration system or contract evidence | Local synthetic order API with HTTP dependency boundary, independent response schema, negative tests and failure integrity checks |

See [bug reports](../manual_testing/bug_reports.md) for reproduction details of confirmed baseline defects. Historical reports are retained as evidence of prior learning and are never used as current execution results.

## Scope decisions

One connected clinical-intake case study demonstrates several test layers against the same behavior. The original Python exercises and JSONPlaceholder examples remain visible as foundations. Public APIs are not required for the primary test gate: their availability and mutable data would otherwise make candidate evaluation unreliable.

The system under test is deliberately small. It has no production deployment, database, authentication, durable audit trail, idempotency, or actual clinical integration. The adapter's lab is simulated at the HTTP transport boundary. Tests validate software behavior, not medical suitability. All project code and data added here are independent portfolio material.

## Review boundaries

The initial review was prepared on `portfolio/qa-engineering-upgrade` before publication. Git history has not been rewritten; no valuable original project was discarded, and the MIT license remains in place. The owner subsequently authorized publication, and the development branch passed all seven hosted CI jobs. See the [review guide](review-and-publish.md) and [actual execution evidence](verification.md). No repository settings were changed.
