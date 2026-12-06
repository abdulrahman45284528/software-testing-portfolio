"""Run the Postman collection against a managed, isolated local demo process."""

from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
PORT = 8001


def main() -> int:
    node = shutil.which("node")
    newman = ROOT / "api_testing/node_modules/newman/bin/newman.js"
    if not node or not newman.is_file():
        print("Install Node.js and run: npm --prefix api_testing ci", file=sys.stderr)
        return 1
    # Refuse to reuse another process: collection variables must describe this run.
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", PORT))
        except OSError:
            print(f"Port {PORT} is occupied. Stop its server and retry.", file=sys.stderr)
            return 1
    report_dir = ROOT / "reports/postman"
    report_dir.mkdir(parents=True, exist_ok=True)
    with (report_dir / "server.log").open("w", encoding="utf-8") as log:
        server = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "clinical_intake.app:app",
            "--app-dir", "projects/clinical-intake", "--host", "127.0.0.1",
            "--port", str(PORT),
        ], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if server.poll() is not None:
                    raise RuntimeError("Demo server exited; inspect reports/postman/server.log")
                try:
                    with urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except (URLError, TimeoutError):
                    time.sleep(0.1)
            else:
                raise RuntimeError("Demo server did not become ready within 30 seconds")
            return subprocess.run([
                node, str(newman), "run", "api_testing/postman_collection.json",
                "-e", "api_testing/local.postman_environment.json",
                "--env-var", f"baseUrl=http://127.0.0.1:{PORT}",
                "--reporters", "cli,junit,json",
                "--reporter-junit-export", "reports/postman/junit.xml",
                "--reporter-json-export", "reports/postman/results.json",
                "--timeout-request", "5000", "--timeout-script", "5000",
            ], cwd=ROOT, check=False).returncode
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
