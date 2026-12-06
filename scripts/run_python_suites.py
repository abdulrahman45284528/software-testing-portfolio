"""Run independent pytest projects without import collisions; keep every report."""

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
SUITES = {
    "clinical": "projects/clinical-intake",
    "foundations": "automation/pytest",
    "requests": "api_testing/pytest_requests",
}


def main() -> int:
    (ROOT / "reports").mkdir(exist_ok=True)
    failed = []
    for name, directory in SUITES.items():
        command = [
            sys.executable, "-m", "pytest", "-c", f"{directory}/pytest.ini",
            f"{directory}/tests", "-ra",
            f"--junitxml=reports/{name}-junit.xml",
            f"--html=reports/{name}.html", "--self-contained-html",
        ]
        if name == "clinical":
            command.extend([
                "--cov=clinical_intake", "--cov-branch", "--cov-report=term-missing",
                "--cov-report=xml:reports/clinical-coverage.xml",
            ])
        print(f"\nRunning {name}", flush=True)
        if subprocess.run(command, cwd=ROOT, check=False).returncode:
            failed.append(name)
    if failed:
        print(f"Failed suites: {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
