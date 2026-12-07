# Daily portfolio maintenance on Windows

This utility runs the owner's requested maintenance task at **09:00 Europe/Berlin** using the existing local Codex login. It is local automation, not a hosted ChatGPT schedule. The PC must be on, awake, signed in, and connected to the internet. Windows notifications must be enabled for the completion notice to be visible.

Each execution clones the current GitHub `main` into `.maintenance/workspaces/YYYY-MM-DD`, uses a dedicated `portfolio/daily-YYYY-MM-DD` branch, and keeps the original checkout untouched. A process lock and dated receipts prevent overlapping or duplicate runs. The prompt reviews issues, PRs and recent reports, rotates technical areas, and permits no commit when there is no justified improvement. The owner must approve every merge separately.

The agent runs relevant checks and creates one verified improvement commit. The publishing helper accepts only the authorized daily branch and repository. It pushes that branch and attempts to open a PR using the existing Git credential privately in memory. Credentials are never written to reports or copied into a scheduled task. If permissions do not allow publication or PR creation, the report records the local commit and required manual action. This utility contains no merge or auto-merge operation.

## Install or update

From the repository root in PowerShell:

```powershell
python -m unittest discover -s automation/maintenance/tests -v
./automation/maintenance/install-task.ps1 -ValidateOnly
./automation/maintenance/install-task.ps1
```

The installer checks the repository and Berlin Windows timezone, resolves Python, Codex and Node.js, copies the reviewed runtime into ignored `.maintenance/installed`, verifies prerequisites, and registers **QA Portfolio Daily Maintenance** for the next upcoming 09:00. It runs with the signed-in user's ordinary permissions and stores no login password. A missed run starts when Windows can run the task again. Windows' `W. Europe Standard Time` timezone follows Berlin daylight-saving changes; if that OS timezone changes, the runner reports a blocker instead of silently using the wrong zone.

The installed copy stays available even when the checkout switches branches. Code changes in this directory take effect only after rerunning the installer. Execution is bounded to 45 minutes, with a 60-minute Task Scheduler limit. Codex uses workspace-write with automatic approval review; approval failures are reported, and safeguards are not bypassed.

## Reports and controls

Reports are local and ignored by Git:

- `.maintenance/reports/YYYY-MM-DD.md`: date, component, changes, actual test commands/results, observed commit SHA, PR URL, blockers and next recommendation.
- `.maintenance/reports/YYYY-MM-DD.json`: the structured receipt used for deduplication and rotation history.
- `.maintenance/reports/YYYY-MM-DD.events.jsonl`: local Codex execution log for troubleshooting.

Windows receives a completion notification after a report is saved, including blocked or skipped runs. This does not send a ChatGPT message or an email. Windows quiet-hours settings may hide the notification; the report remains on disk.

```powershell
Get-ScheduledTask -TaskName 'QA Portfolio Daily Maintenance'
Get-ScheduledTaskInfo -TaskName 'QA Portfolio Daily Maintenance'
python .maintenance/installed/runner.py --runtime-root .maintenance --check
# Explicitly trigger a real maintenance run:
Start-ScheduledTask -TaskName 'QA Portfolio Daily Maintenance'
# Pause future executions:
Disable-ScheduledTask -TaskName 'QA Portfolio Daily Maintenance'
# Remove the task while preserving reports and review workspaces:
Unregister-ScheduledTask -TaskName 'QA Portfolio Daily Maintenance' -Confirm
```

If the login expires, sign back into Codex and recheck prerequisites. Do not delete a dated receipt to create extra activity. Preserve interrupted workspaces for review. Skips, blocked runs, and the teaching/live-test skips documented elsewhere are reported honestly.

## Verification

The automated tests use fake Git/API responses; they exercise branch restrictions, credentials redaction, duplicate handling, failure reports, process locking, and commit evidence. They do not claim a successful live PR or a future scheduled run. The setup also performs a real, read-only unattended Codex authentication smoke check before activation. Hosted tests cover this utility on the existing Python OS/version matrix.
