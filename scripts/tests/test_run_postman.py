"""Exercise the local Postman runner without network or real subprocesses."""

from contextlib import ExitStack, redirect_stderr
from io import StringIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, call, patch
from urllib.error import URLError

from scripts import run_postman


class PostmanRunnerTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.newman_file = self.root / "api_testing/node_modules/newman/bin/newman.js"
        self.newman_file.parent.mkdir(parents=True)
        self.newman_file.write_text("// Synthetic dependency marker.\n", encoding="utf-8")

        patches = ExitStack()
        self.addCleanup(patches.close)
        patches.enter_context(patch.object(run_postman, "ROOT", self.root))
        self.which = patches.enter_context(
            patch.object(run_postman.shutil, "which", return_value="synthetic-node")
        )
        socket_factory = patches.enter_context(patch.object(run_postman.socket, "socket"))
        self.probe = socket_factory.return_value.__enter__.return_value
        self.start_server = patches.enter_context(patch.object(run_postman.subprocess, "Popen"))
        self.server = self.start_server.return_value
        self.server.poll.return_value = None
        self.run_newman = patches.enter_context(patch.object(run_postman.subprocess, "run"))
        self.run_newman.return_value = SimpleNamespace(returncode=0)
        self.health = patches.enter_context(patch.object(run_postman, "urlopen"))
        self.health.return_value = self.health_response(200)
        # Bound every test even if readiness unexpectedly needs another attempt.
        self.clock = patches.enter_context(
            patch.object(run_postman.time, "monotonic", side_effect=[0, 0, 31])
        )
        self.sleep = patches.enter_context(patch.object(run_postman.time, "sleep"))

    @staticmethod
    def health_response(status):
        response = MagicMock()
        response.__enter__.return_value.status = status
        return response

    def assert_no_process_started(self):
        self.start_server.assert_not_called()
        self.run_newman.assert_not_called()
        self.health.assert_not_called()

    def assert_server_stopped(self):
        self.server.terminate.assert_called_once_with()
        self.server.wait.assert_called_once_with(timeout=5)
        self.server.kill.assert_not_called()
        self.assertEqual(self.server.method_calls[-2:], [call.terminate(), call.wait(timeout=5)])

    def test_missing_node_reports_installation_guidance_without_starting_processes(self):
        self.which.return_value = None
        stderr = StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(run_postman.main(), 1)
        self.assertIn("Install Node.js", stderr.getvalue())
        self.assertIn("npm --prefix api_testing ci", stderr.getvalue())
        self.assert_no_process_started()

    def test_missing_newman_reports_installation_guidance_without_starting_processes(self):
        self.newman_file.unlink()
        stderr = StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(run_postman.main(), 1)
        self.assertIn("npm --prefix api_testing ci", stderr.getvalue())
        self.assert_no_process_started()

    def test_occupied_port_is_rejected_without_using_or_stopping_an_existing_server(self):
        self.probe.bind.side_effect = OSError("Synthetic occupied port")
        stderr = StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(run_postman.main(), 1)
        self.probe.bind.assert_called_once_with(("127.0.0.1", 8001))
        self.assertIn("Port 8001 is occupied", stderr.getvalue())
        self.assert_no_process_started()
        self.server.terminate.assert_not_called()
        self.assertFalse((self.root / "reports").exists())

    def test_early_server_exit_prevents_collection_and_reaps_process(self):
        self.server.poll.return_value = 1
        with self.assertRaisesRegex(RuntimeError, "Demo server exited; inspect reports/postman/server.log"):
            run_postman.main()
        self.health.assert_not_called()
        self.run_newman.assert_not_called()
        self.assert_server_stopped()

    def test_server_launch_exception_prevents_collection_and_closes_log(self):
        self.start_server.side_effect = OSError("Synthetic server launch failure")
        with self.assertRaisesRegex(OSError, "Synthetic server launch failure"):
            run_postman.main()
        self.health.assert_not_called()
        self.run_newman.assert_not_called()
        self.server.terminate.assert_not_called()
        self.assertTrue(self.start_server.call_args.kwargs["stdout"].closed)

    def test_connection_errors_and_timeouts_are_retried_before_running_collection(self):
        self.clock.side_effect = [0, 0, 1, 2, 31]
        self.health.side_effect = [
            URLError("Synthetic connection refusal"), TimeoutError(), self.health_response(200),
        ]

        def run_after_readiness(*args, **kwargs):
            self.assertEqual(self.health.call_count, 3)
            self.server.terminate.assert_not_called()
            return SimpleNamespace(returncode=0)

        self.run_newman.side_effect = run_after_readiness
        self.assertEqual(run_postman.main(), 0)
        self.assertEqual(self.health.call_count, 3)
        for health_call in self.health.call_args_list:
            self.assertEqual(health_call, call("http://127.0.0.1:8001/api/health", timeout=1))
        self.assertEqual(self.sleep.call_count, 2)
        self.run_newman.assert_called_once()
        self.assert_server_stopped()

    def test_non_200_health_response_does_not_start_collection(self):
        self.health.return_value = self.health_response(202)
        with self.assertRaisesRegex(RuntimeError, "did not become ready within 30 seconds"):
            run_postman.main()
        self.health.assert_called_once()
        self.run_newman.assert_not_called()
        self.assert_server_stopped()

    def test_readiness_deadline_stops_server_without_running_collection(self):
        self.health.side_effect = URLError("Synthetic connection refusal")
        with self.assertRaisesRegex(RuntimeError, "did not become ready within 30 seconds"):
            run_postman.main()
        self.health.assert_called_once()
        self.run_newman.assert_not_called()
        self.assert_server_stopped()

    def test_newman_success_and_failure_codes_are_preserved_and_server_is_stopped(self):
        for returncode in (0, 1, 7):
            with self.subTest(returncode=returncode):
                self.clock.side_effect = [0, 0, 31]
                self.server.reset_mock()
                self.server.poll.return_value = None
                self.run_newman.return_value = SimpleNamespace(returncode=returncode)
                self.assertEqual(run_postman.main(), returncode)
                self.assert_server_stopped()

    def test_collection_uses_isolated_localhost_and_writes_expected_reports(self):
        self.assertEqual(run_postman.main(), 0)
        command = self.run_newman.call_args.args[0]
        self.assertEqual(command[:3], ["synthetic-node", str(self.newman_file), "run"])
        self.assertIn("api_testing/postman_collection.json", command)
        expected_options = {
            "-e": "api_testing/local.postman_environment.json",
            "--env-var": "baseUrl=http://127.0.0.1:8001",
            "--reporters": "cli,junit,json",
            "--reporter-junit-export": "reports/postman/junit.xml",
            "--reporter-json-export": "reports/postman/results.json",
            "--timeout-request": "5000",
            "--timeout-script": "5000",
        }
        for option, value in expected_options.items():
            with self.subTest(option=option):
                self.assertIn(option, command)
                self.assertEqual(command[command.index(option) + 1], value)
        self.assertEqual(self.run_newman.call_args.kwargs["cwd"], self.root)
        self.assertFalse(self.run_newman.call_args.kwargs["check"])
        server_command = self.start_server.call_args.args[0]
        self.assertEqual(server_command[server_command.index("--host") + 1], "127.0.0.1")
        self.assertEqual(server_command[server_command.index("--port") + 1], "8001")
        self.assertEqual(self.start_server.call_args.kwargs["cwd"], self.root)
        log = self.start_server.call_args.kwargs["stdout"]
        self.assertEqual(Path(log.name), self.root / "reports/postman/server.log")
        self.assertTrue(log.closed)
        self.assertTrue(Path(log.name).is_file())

    def test_newman_launch_exception_still_stops_server(self):
        self.run_newman.side_effect = OSError("Synthetic Newman launch failure")
        with self.assertRaisesRegex(OSError, "Synthetic Newman launch failure"):
            run_postman.main()
        self.assert_server_stopped()

    def test_shutdown_timeout_escalates_to_kill_and_wait_before_returning(self):
        self.run_newman.return_value = SimpleNamespace(returncode=7)
        self.server.wait.side_effect = [subprocess.TimeoutExpired("synthetic-server", 5), 0]
        self.assertEqual(run_postman.main(), 7)
        self.server.terminate.assert_called_once_with()
        self.server.kill.assert_called_once_with()
        self.assertEqual(self.server.method_calls[-4:], [
            call.terminate(), call.wait(timeout=5), call.kill(), call.wait(timeout=5),
        ])


if __name__ == "__main__":
    unittest.main()
