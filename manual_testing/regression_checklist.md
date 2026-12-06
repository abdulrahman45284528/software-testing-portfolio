# Regression execution checklist

This document is a manual review template. **No manual session is recorded here.** Automated passes must be cited from the corresponding run report; they do not automatically complete a manual item. Replace `Not executed` only after performing the named check and recording executor, date, environment, commit, and evidence.

| Check | Related cases / requirements | Manual status | Evidence to record |
| --- | --- | --- | --- |
| Fresh install follows documented commands | TC-013 / REQ-008 | Not executed | OS, runtime versions, install output, commit |
| Process health and UI are reachable locally | TC-013 / REQ-008 | Not executed | Health body/status and browser URL |
| Routine CBC accepted, read back, and retained on reload | TC-001 / REQ-001, REQ-003, REQ-006 | Not executed | Created UUID, response, screenshot |
| Urgent CRP and synthetic identifier boundaries accepted | TC-002 / REQ-001 | Not executed | Request/response pairs |
| Invalid form input blocks submission and focuses field | TC-003 / REQ-002, REQ-006 | Not executed | Invalid value, Network panel, focused field |
| Invalid API payloads do not change list | TC-004 / REQ-002 | Not executed | `422` cases and list before/after |
| Unknown and malformed order IDs distinguished | TC-005 / REQ-003 | Not executed | `404` and `422` responses |
| Lab failure produces safe error and retry succeeds | TC-006 / REQ-004, REQ-006 | Not executed | Fault method, frontend result, backend report |
| Lab timeout maps to `504`; timeout/network UI states uncertainty and does not automatically retry | TC-007 / REQ-005, REQ-006 | Not executed; assisted by pytest and UI-006/UI-007 | Timeout parameter, request count, unknown-outcome feedback |
| Pending create cannot be submitted twice concurrently | TC-008 / REQ-006 | Not executed | Throttling/fault setup and create-request count |
| Failed list load has working keyboard-accessible retry | TC-009 / REQ-006, REQ-007 | Not executed | Alert, focus path, recovery |
| Keyboard-only path has usable focus order and no trap | TC-010 / REQ-007 | Not executed | Browser/version, focus observations |
| At 200% zoom controls and feedback remain usable | TC-011 / REQ-007 | Not executed | Zoom, viewport, screenshots |
| Server restart clears expected in-memory state | TC-012 / REQ-003 | Not executed | Before/after UUID and `404` |
| Reports correspond to tested branch and commands | TC-013 / REQ-008 | Not executed | Report paths, command log, branch/commit |
| GitHub Actions executes on review branch after approved push | REQ-008 | Verified by automated hosted CI; not a manual session | [Run 17](https://github.com/abdulrahman45284528/software-testing-portfolio/actions/runs/47703321571), commit `3f8bded`: all seven jobs and artifact uploads passed |

Run record template:

```text
Run ID / date:
Executor:
Branch / commit / working-tree state:
OS / Python / Node / browser versions:
Cases executed:
Actual outcomes:
Evidence paths or run URL:
Defects and retest outcome:
Unexecuted checks and reason:
```
