"""Guardrail tests: no network or modification of the real repository."""

from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from automation.maintenance import publish


BRANCH = "portfolio/daily-2026-12-07"
COMMIT = "a" * 40
TOKEN = "credential-that-must-never-be-logged"
PR_URL = publish.WEB_ROOT + "/pull/12"


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.workspace = Path(__file__).resolve().parents[1]
        self.body_file = self.workspace / ".qa-maintenance/pr-body.txt"
        self.body = "A verified boundary fix.\n\nTests: 4 passed.\nLiteral: $(do-not-execute)\n"
        patch.object(Path, "is_file", return_value=True).start()
        original_stat = Path.stat

        def fixture_stat(path, *arguments, **kwargs):
            if path == self.body_file:
                return SimpleNamespace(st_size=len(self.body))
            return original_stat(path, *arguments, **kwargs)

        patch.object(Path, "stat", autospec=True, side_effect=fixture_stat).start()
        self.body_reader = patch.object(Path, "read_bytes", return_value=self.body.encode("utf-8")).start()
        self.commands = []
        self.overrides = {}
        self.runner = patch.object(publish.subprocess, "run", side_effect=self.fake_git).start()
        self.addCleanup(patch.stopall)

    def fake_git(self, command, **kwargs):
        arguments = tuple(command[1:])
        self.commands.append((arguments, kwargs))
        if arguments in self.overrides:
            status, stdout, stderr = self.overrides[arguments]
            return subprocess.CompletedProcess(command, status, stdout, stderr)
        values = {
            ("rev-parse", "--show-toplevel"): str(self.workspace),
            ("remote", "get-url", "origin"): publish.REMOTE_URL,
            ("remote", "get-url", "--push", "--all", "origin"): publish.REMOTE_URL,
            ("symbolic-ref", "--quiet", "--short", "HEAD"): BRANCH,
            ("status", "--porcelain=v1", "--untracked-files=normal"): "",
            ("merge-base", "--is-ancestor", "origin/main", "HEAD"): "",
            ("rev-list", "--count", "origin/main..HEAD"): "1",
            ("diff", "--name-only", "-z", "origin/main..HEAD"): "tests/test_boundary.py\0",
            ("rev-parse", "--verify", "HEAD^{commit}"): COMMIT,
            ("ls-remote", "--heads", "origin", f"refs/heads/{BRANCH}"): "",
            ("push", "-u", "origin", f"HEAD:refs/heads/{BRANCH}"): "",
            ("-c", "credential.interactive=false", "credential", "fill"):
                f"protocol=https\nhost=github.com\nusername=test-user\npassword={TOKEN}\n",
        }
        if arguments not in values:
            raise AssertionError(f"Unexpected Git operation: {arguments}")
        return subprocess.CompletedProcess(command, 0, values[arguments], "")

    def run_publish(self, **overrides):
        arguments = {
            "workspace": str(self.workspace), "branch": BRANCH,
            "title": "Fix an API boundary case", "body_file": str(self.body_file),
            **overrides,
        }
        return publish.publish(**arguments)

    def assert_no_push(self):
        self.assertFalse(any(arguments[0] == "push" for arguments, _ in self.commands))

    def test_only_exact_daily_branch_and_valid_calendar_date_are_accepted(self):
        for branch in ["main", "portfolio/daily-2026-02-30", "portfolio/daily-2026-12-07-extra", "other/daily-2026-12-07"]:
            with self.subTest(branch=branch):
                result = self.run_publish(branch=branch)
                self.assertFalse(result["pushed"])
                self.assertIsNone(result["branch"])
        self.runner.assert_not_called()

    def test_workspace_must_be_absolute_and_repository_root(self):
        result = self.run_publish(workspace="relative/worktree")
        self.assertFalse(result["pushed"])
        self.runner.assert_not_called()
        self.overrides[("rev-parse", "--show-toplevel")] = (0, str(self.workspace.parent), "")
        self.assertFalse(self.run_publish()["pushed"])
        self.assert_no_push()

    def test_external_body_files_are_rejected_before_reading_or_git(self):
        for body_file in (
            self.workspace / "pr-body.txt",
            self.workspace.parent / "private.json",
            self.workspace / ".qa-maintenance-other/pr-body.txt",
            self.workspace / ".qa-maintenance/../../private.json",
        ):
            with self.subTest(body_file=body_file):
                result = self.run_publish(body_file=str(body_file))
                self.assertFalse(result["pushed"])
                self.assertIn("must stay inside", result["blocker"])
        self.body_reader.assert_not_called()
        self.runner.assert_not_called()

    def test_resolved_symlink_escape_is_rejected_before_reading(self):
        original_resolve = Path.resolve

        def redirected(path, *arguments, **kwargs):
            if path == self.body_file:
                # Model the OS following a scratch-file or scratch-directory
                # symlink to a private file outside the permitted directory.
                return self.workspace.parent / "private.json"
            return original_resolve(path, *arguments, **kwargs)

        with patch.object(Path, "resolve", autospec=True, side_effect=redirected):
            result = self.run_publish()
        self.assertFalse(result["pushed"])
        self.assertIn("must stay inside", result["blocker"])
        self.body_reader.assert_not_called()
        self.runner.assert_not_called()

    def test_other_repository_main_dirty_tree_divergence_and_multiple_commits_cannot_push(self):
        cases = [
            (("remote", "get-url", "origin"), (0, "https://github.com/other/repo.git", "")),
            (("remote", "get-url", "--push", "--all", "origin"), (0, "https://github.com/other/repo.git", "")),
            (("remote", "get-url", "--push", "--all", "origin"), (0, publish.REMOTE_URL + "\nhttps://github.com/other/repo.git", "")),
            (("symbolic-ref", "--quiet", "--short", "HEAD"), (0, "main", "")),
            (("status", "--porcelain=v1", "--untracked-files=normal"), (0, " M app.py", "")),
            (("merge-base", "--is-ancestor", "origin/main", "HEAD"), (1, "", TOKEN)),
            (("rev-list", "--count", "origin/main..HEAD"), (0, "2", "")),
            (("rev-list", "--count", "origin/main..HEAD"), (0, "0", "")),
            (("diff", "--name-only", "-z", "origin/main..HEAD"), (0, "", "")),
        ]
        for command, output in cases:
            with self.subTest(command=command, output=output[0]):
                self.overrides = {command: output}
                result = self.run_publish()
                self.assertFalse(result["pushed"])
                self.assertNotIn(TOKEN, json.dumps(result))
        self.assert_no_push()

    def test_existing_different_remote_commit_is_preserved(self):
        self.overrides[("ls-remote", "--heads", "origin", f"refs/heads/{BRANCH}")] = (
            0, f"{'b' * 40}\trefs/heads/{BRANCH}\n", "",
        )
        self.assertFalse(self.run_publish()["pushed"])
        self.assert_no_push()

    def test_head_change_between_validation_and_push_aborts(self):
        original = self.fake_git
        heads = iter([COMMIT, "b" * 40])

        def changing_head(command, **kwargs):
            if command[1:] == ["rev-parse", "--verify", "HEAD^{commit}"]:
                return subprocess.CompletedProcess(command, 0, next(heads), "")
            return original(command, **kwargs)

        self.runner.side_effect = changing_head
        self.assertFalse(self.run_publish()["pushed"])
        self.assert_no_push()

    @patch.object(publish, "api_request")
    def test_success_pushes_only_daily_ref_and_preserves_exact_pr_body(self, api):
        api.side_effect = [[], {"html_url": PR_URL}]
        result = self.run_publish()
        self.assertTrue(result["pushed"])
        self.assertEqual(result["commit"], COMMIT)
        self.assertEqual(result["pr_url"], PR_URL)
        self.assertIsNone(result["blocker"])
        pushes = [arguments for arguments, _ in self.commands if arguments[0] == "push"]
        self.assertEqual(pushes, [("push", "-u", "origin", f"HEAD:refs/heads/{BRANCH}")])
        self.assertEqual(api.call_args_list[1].args[2]["body"], self.body)
        self.assertEqual(api.call_args_list[1].args[2]["base"], "main")
        self.assertFalse(any("merge" in arguments for arguments, _ in self.commands))

    @patch.object(publish, "api_request")
    def test_utf8_pr_body_preserves_crlf_and_literal_shell_text(self, api):
        body = "A boundary fix.\r\n\r\nGerman text: geprüft.\r\nLiteral: `$(do-not-run)`\r\n"
        api.side_effect = [[], {"html_url": PR_URL}]
        with patch.object(Path, "read_bytes", return_value=body.encode("utf-8")):
            result = self.run_publish()
        self.assertTrue(result["pushed"])
        self.assertEqual(api.call_args_list[1].args[2]["body"], body)

    @patch.object(publish, "api_request")
    def test_existing_pr_is_reused_without_duplicate_post(self, api):
        api.return_value = [{"html_url": PR_URL, "head": {"ref": BRANCH}, "base": {"ref": "main"}}]
        result = self.run_publish()
        self.assertEqual(result["pr_url"], PR_URL)
        api.assert_called_once()

    @patch.object(publish, "api_request")
    def test_missing_api_credentials_preserves_successful_push_and_manual_link(self, api):
        self.overrides[("-c", "credential.interactive=false", "credential", "fill")] = (1, "", TOKEN)
        result = self.run_publish()
        self.assertTrue(result["pushed"])
        self.assertIsNone(result["pr_url"])
        self.assertIn("/compare/main..." + BRANCH, result["review_url"])
        self.assertIn("credentials are unavailable", result["blocker"])
        self.assertNotIn(TOKEN, json.dumps(result))
        api.assert_not_called()

    @patch.object(publish, "api_request")
    def test_forbidden_api_response_is_reported_without_secret_or_fake_pr(self, api):
        api.side_effect = HTTPError(publish.API_ROOT + "/pulls", 403, TOKEN, {}, BytesIO(TOKEN.encode()))
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = publish.main([
                "--workspace", str(self.workspace), "--branch", BRANCH,
                "--title", "Fix a boundary", "--body-file", str(self.body_file),
            ])
        result = json.loads(stdout.getvalue())
        self.assertEqual(exit_code, 0)
        self.assertTrue(result["pushed"])
        self.assertIsNone(result["pr_url"])
        self.assertIn("HTTP 403", result["blocker"])
        self.assertNotIn(TOKEN, stdout.getvalue() + stderr.getvalue())
        self.assertEqual(stderr.getvalue(), "")

    @patch.object(publish, "api_request")
    def test_pr_creation_race_rechecks_existing_pr(self, api):
        api.side_effect = [
            [], HTTPError(publish.API_ROOT + "/pulls", 422, "already exists", {}, BytesIO()),
            [{"html_url": PR_URL, "head": {"ref": BRANCH}, "base": {"ref": "main"}}],
        ]
        self.assertEqual(self.run_publish()["pr_url"], PR_URL)

    @patch.object(publish, "api_request")
    def test_push_failure_does_not_attempt_api_or_log_git_error(self, api):
        self.overrides[("push", "-u", "origin", f"HEAD:refs/heads/{BRANCH}")] = (1, TOKEN, TOKEN)
        result = self.run_publish()
        self.assertFalse(result["pushed"])
        self.assertNotIn(TOKEN, json.dumps(result))
        api.assert_not_called()

    def test_interactive_credentials_are_disabled_for_every_git_command(self):
        self.overrides[("push", "-u", "origin", f"HEAD:refs/heads/{BRANCH}")] = (1, "", "")
        self.run_publish()
        for _, kwargs in self.commands:
            self.assertEqual(kwargs["env"]["GIT_TERMINAL_PROMPT"], "0")
            self.assertEqual(kwargs["env"]["GCM_INTERACTIVE"], "Never")
            self.assertTrue(kwargs["capture_output"])
            self.assertEqual(kwargs["timeout"], 120)

    @patch.object(publish, "urlopen")
    def test_api_uses_authorization_header_and_only_get_or_post_pull_endpoints(self, opened):
        response = BytesIO(b'{"html_url":"' + PR_URL.encode() + b'"}')
        opened.return_value.__enter__.return_value = response
        publish.api_request("/pulls", TOKEN, {"body": self.body})
        request = opened.call_args.args[0]
        self.assertEqual(request.full_url, publish.API_ROOT + "/pulls")
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.get_header("Authorization"), "Bearer " + TOKEN)
        self.assertEqual(json.loads(request.data)["body"], self.body)
        self.assertNotIn(TOKEN, request.full_url)

    def test_invalid_cli_arguments_do_not_echo_potential_secrets(self):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = publish.main(["--unknown", TOKEN])
        self.assertEqual(exit_code, 1)
        self.assertNotIn(TOKEN, stdout.getvalue() + stderr.getvalue())
        self.assertEqual(stderr.getvalue(), "")
        self.runner.assert_not_called()


if __name__ == "__main__":
    unittest.main()
