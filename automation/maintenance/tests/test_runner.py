"""Exercise idempotency, success evidence and isolation without network or Codex."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("maintenance_runner", Path(__file__).parents[1] / "runner.py")
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


def improvement():
    return {"status": "improved", "component": "API contracts", "changes": ["Add a boundary check"],
            "tests": [{"command": "python -m pytest", "result": "1 passed", "passed": True}],
            "commit_hash": None, "pull_request_url": None, "blockers": [],
            "next_improvement": "Review UI resilience"}


class ResultValidationTests(unittest.TestCase):
    def setUp(self):
        self.branch = "portfolio/daily-2026-12-07"
        self.base = "a" * 40
        self.head = "b" * 40

    def git(self, args, cwd=None):
        operation = args[1:]
        values = {("branch", "--show-current"): self.branch,
                  ("rev-parse", "refs/heads/main"): self.base,
                  ("rev-parse", "HEAD"): self.head,
                  ("rev-list", "--count", f"{self.base}..HEAD"): "1",
                  ("status", "--porcelain"): "",
                  ("diff", "--name-only", self.base, "HEAD"): "tests/test_boundary.py"}
        return values[tuple(operation)]

    def test_success_uses_observed_commit_instead_of_inventing_hash(self):
        with patch.object(runner, "command", side_effect=self.git):
            report = runner.validate_result(improvement(), Path("workspace"), self.branch, self.base)
        self.assertEqual(report["commit_hash"], self.head)

    def test_success_cannot_hide_a_failed_or_unexecuted_check(self):
        for tests in ([], [{"command": "pytest", "result": "failed", "passed": False}]):
            with self.subTest(tests=tests), patch.object(runner, "command", side_effect=self.git):
                report = improvement()
                report["tests"] = tests
                with self.assertRaisesRegex(ValueError, "executed passing checks"):
                    runner.validate_result(report, Path("workspace"), self.branch, self.base)

    def test_reported_hash_must_match_actual_git_head(self):
        report = improvement()
        report["commit_hash"] = "c" * 40
        with patch.object(runner, "command", side_effect=self.git):
            with self.assertRaisesRegex(ValueError, "does not match Git"):
                runner.validate_result(report, Path("workspace"), self.branch, self.base)

    def test_main_branch_change_is_rejected(self):
        self.branch = "main"
        with patch.object(runner, "command", side_effect=self.git):
            with self.assertRaisesRegex(RuntimeError, "dedicated daily branch"):
                runner.validate_result(improvement(), Path("workspace"), "portfolio/daily-2026-12-07", self.base)

    def test_skipped_run_cannot_hide_a_commit(self):
        report = improvement()
        report.update(status="skipped", changes=[], tests=[])
        with patch.object(runner, "command", side_effect=self.git):
            with self.assertRaisesRegex(ValueError, "must not create or report"):
                runner.validate_result(report, Path("workspace"), self.branch, self.base)

    def test_external_pull_request_url_is_rejected(self):
        report = improvement()
        report["pull_request_url"] = "https://example.invalid/pull/1"
        with self.assertRaisesRegex(ValueError, "Unexpected pull request"):
            runner.validate_result(report, Path("workspace"), self.branch, self.base)

    def test_multiple_or_empty_activity_commits_are_rejected(self):
        def several(args, cwd=None):
            return "2" if args[1] == "rev-list" else self.git(args, cwd)
        with patch.object(runner, "command", side_effect=several):
            with self.assertRaisesRegex(RuntimeError, "exactly one"):
                runner.validate_result(improvement(), Path("workspace"), self.branch, self.base)


class RuntimeBehaviorTests(unittest.TestCase):
    def test_existing_receipt_prevents_second_agent_invocation(self):
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary)
            (runtime / "reports").mkdir()
            (runtime / "config.json").write_text("{}", encoding="utf-8")
            today = runner.datetime.now().astimezone().date().isoformat()
            receipt = runtime / "reports" / f"{today}.json"
            receipt.write_text('{"status":"skipped"}', encoding="utf-8")
            with patch.object(runner, "run_agent") as agent:
                self.assertEqual(runner.main(["--runtime-root", str(runtime)]), 0)
            agent.assert_not_called()
            self.assertEqual(json.loads(receipt.read_text())["status"], "skipped")

    def test_startup_failure_writes_report_and_attempts_notification(self):
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary)
            (runtime / "config.json").write_text("{}", encoding="utf-8")
            with patch.object(runner, "prerequisites", side_effect=RuntimeError("Login expired")), \
                    patch.object(runner, "notify") as notify:
                self.assertEqual(runner.main(["--runtime-root", str(runtime)]), 1)
            report = json.loads(next((runtime / "reports").glob("????-??-??.json")).read_text())
            self.assertEqual(report["status"], "blocked")
            self.assertEqual(report["tests"], [])
            self.assertIn("Login expired", report["blockers"][0])
            notify.assert_called_once()

    def test_lock_is_released_after_an_exception(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "run.lock"
            with self.assertRaisesRegex(RuntimeError, "simulated crash"):
                with runner.run_lock(path):
                    raise RuntimeError("simulated crash")
            with runner.run_lock(path):
                pass

    def test_overlapping_run_is_rejected_by_process_lock(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "run.lock"
            with runner.run_lock(path):
                with self.assertRaises(runner.RunBusy):
                    with runner.run_lock(path):
                        self.fail("An overlapping runner obtained the same lock")

    def test_missing_configuration_still_produces_a_blocker_report(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(runner, "notify") as notify:
            runtime = Path(temporary)
            self.assertEqual(runner.main(["--runtime-root", str(runtime)]), 1)
            report = json.loads(next((runtime / "reports").glob("????-??-??.json")).read_text())
            self.assertEqual(report["status"], "blocked")
            self.assertIn("FileNotFoundError", report["blockers"][0])
            notify.assert_called_once()

    def test_push_hook_allows_only_the_exact_daily_destination(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            (workspace / ".git/info").mkdir(parents=True)
            (workspace / ".git/hooks").mkdir()
            branch = "portfolio/daily-2026-12-07"
            runner.install_workspace_guards(workspace, branch)
            hook = (workspace / ".git/hooks/pre-push").read_text()
            self.assertIn(f'"refs/heads/{branch}"', hook)
            self.assertIn('if [ "$remote_ref" !=', hook)
            self.assertIn("exit 1", hook)
            self.assertIn(".qa-maintenance/", (workspace / ".git/info/exclude").read_text())

    def test_existing_workspace_is_preserved_instead_of_deleted(self):
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary)
            workspace = runtime / "workspaces/2026-12-07"
            workspace.mkdir(parents=True)
            valuable = workspace / "unreviewed.py"
            valuable.write_text("work in progress", encoding="utf-8")
            with patch.object(runner, "command") as command:
                with self.assertRaisesRegex(RuntimeError, "already exists"):
                    runner.run_agent({}, runtime, "2026-12-07", {})
            command.assert_not_called()
            self.assertEqual(valuable.read_text(), "work in progress")

    def test_readonly_check_never_launches_an_agent(self):
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary)
            (runtime / "config.json").write_text("{}", encoding="utf-8")
            with patch.object(runner, "prerequisites", return_value={"ready": True}), \
                    patch.object(runner, "run_agent") as agent:
                self.assertEqual(runner.main(["--runtime-root", str(runtime), "--check"]), 0)
            agent.assert_not_called()
            self.assertFalse((runtime / "reports").exists())

    def test_blocked_report_never_claims_passing_tests(self):
        report = runner.blocked_report("2026-12-07", "No network")
        text = runner.markdown(report)
        self.assertIn("No tests executed; no passing result is claimed", text)
        self.assertIsNone(report["commit_hash"])

    def test_interrupted_run_retains_an_observed_commit_without_claiming_tests(self):
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary)
            workspace = runtime / "workspaces/2026-12-07"
            (workspace / ".git").mkdir(parents=True)
            report = runner.blocked_report("2026-12-07", "Agent stopped")
            with patch.object(runner, "command", side_effect=["b" * 40, "a" * 40]):
                runner.retain_workspace_evidence(report, runtime, "2026-12-07")
            self.assertEqual(report["commit_hash"], "b" * 40)
            self.assertEqual(report["tests"], [])
            self.assertEqual(report["workspace"], str(workspace))


if __name__ == "__main__":
    unittest.main()
