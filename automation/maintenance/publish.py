"""Publish one verified daily-maintenance commit; never update or merge main.

Git credentials are used privately for an optional GitHub pull request. Only the
final, deliberately small result is written to stdout; Git and API errors are
reported with fixed messages so credentials cannot enter the daily report.
"""

from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


REPOSITORY = "abdulrahman45284528/software-testing-portfolio"
REMOTE_URL = f"https://github.com/{REPOSITORY}.git"
API_ROOT = f"https://api.github.com/repos/{REPOSITORY}"
WEB_ROOT = f"https://github.com/{REPOSITORY}"
BRANCH_PATTERN = re.compile(r"portfolio/daily-([0-9]{4}-[0-9]{2}-[0-9]{2})")
COMMIT_PATTERN = re.compile(r"[0-9a-f]{40}")
PR_URL_PATTERN = re.compile(re.escape(WEB_ROOT) + r"/pull/[1-9][0-9]*")


class PublishError(Exception):
    """An expected guard failure with a fixed, non-sensitive message."""


def git(workspace: Path, *arguments: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    """Capture subprocess output privately and disable credential interaction."""
    environment = os.environ.copy()
    environment.update({"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "Never"})
    try:
        return subprocess.run(
            ["git", *arguments], cwd=workspace, input=input_text,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=environment, timeout=120, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise PublishError("Git could not complete the publishing operation.") from exc


def git_value(workspace: Path, *arguments: str) -> str:
    result = git(workspace, *arguments)
    if result.returncode:
        raise PublishError("Git validation failed; no branch was published.")
    return result.stdout.strip()


def validate_branch(branch: str) -> None:
    match = BRANCH_PATTERN.fullmatch(branch)
    if not match:
        raise PublishError("Only portfolio/daily-YYYY-MM-DD branches may be published.")
    try:
        date.fromisoformat(match.group(1))
    except ValueError as exc:
        raise PublishError("The maintenance branch date is invalid.") from exc


def validate_workspace(workspace: Path, branch: str) -> str:
    """Validate the repository, exact branch, clean tree, and one real commit."""
    if not workspace.is_absolute() or not workspace.is_dir():
        raise PublishError("An existing absolute workspace directory is required.")
    top_level = Path(git_value(workspace, "rev-parse", "--show-toplevel")).resolve()
    if top_level != workspace.resolve():
        raise PublishError("The workspace must be the repository worktree root.")
    if git_value(workspace, "remote", "get-url", "origin") != REMOTE_URL:
        raise PublishError("The origin remote does not match the authorized portfolio repository.")
    if git_value(workspace, "remote", "get-url", "--push", "--all", "origin").splitlines() != [REMOTE_URL]:
        raise PublishError("The push destination does not match the authorized portfolio repository.")
    if git_value(workspace, "symbolic-ref", "--quiet", "--short", "HEAD") != branch:
        raise PublishError("The checked-out branch does not match the maintenance branch.")
    if git_value(workspace, "status", "--porcelain=v1", "--untracked-files=normal"):
        raise PublishError("The worktree must be clean before publishing.")
    if git(workspace, "merge-base", "--is-ancestor", "origin/main", "HEAD").returncode:
        raise PublishError("The maintenance commit must descend from origin/main.")
    if git_value(workspace, "rev-list", "--count", "origin/main..HEAD") != "1":
        raise PublishError("Exactly one new maintenance commit is required.")
    changed = git(workspace, "diff", "--name-only", "-z", "origin/main..HEAD")
    if changed.returncode or not any(changed.stdout.split("\0")):
        raise PublishError("The maintenance commit must contain actual file changes.")
    commit = git_value(workspace, "rev-parse", "--verify", "HEAD^{commit}")
    if not COMMIT_PATTERN.fullmatch(commit):
        raise PublishError("Git did not return a valid commit identifier.")
    return commit


def credential_token(workspace: Path) -> str | None:
    """Read an existing Git credential without ever logging or persisting it."""
    try:
        result = git(
            workspace, "-c", "credential.interactive=false", "credential", "fill",
            input_text="protocol=https\nhost=github.com\n\n",
        )
    except PublishError:
        return None
    if result.returncode:
        return None
    values = {}
    for line in result.stdout.splitlines():
        key, separator, value = line.partition("=")
        if separator:
            values[key] = value
    token = values.get("password")
    if not token or "\r" in token or "\n" in token:
        return None
    return token


def api_request(path: str, token: str, payload: dict[str, Any] | None = None) -> Any:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        API_ROOT + path, data=data, method="GET" if payload is None else "POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "software-testing-portfolio-maintenance",
        },
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def existing_pr(items: Any, branch: str) -> str | None:
    if not isinstance(items, list):
        raise PublishError("GitHub returned an unexpected pull-request response.")
    for item in items:
        if not isinstance(item, dict):
            continue
        url = item.get("html_url")
        if (
            item.get("head", {}).get("ref") == branch
            and item.get("base", {}).get("ref") == "main"
            and isinstance(url, str) and PR_URL_PATTERN.fullmatch(url)
        ):
            return url
    return None


def create_or_find_pr(workspace: Path, branch: str, title: str, body: str) -> tuple[str | None, str | None]:
    token = credential_token(workspace)
    if token is None:
        return None, "Branch pushed; GitHub API credentials are unavailable. Open the review link manually."
    query = urlencode({"state": "open", "head": f"{REPOSITORY.split('/')[0]}:{branch}", "base": "main"})
    path = f"/pulls?{query}"
    try:
        found = existing_pr(api_request(path, token), branch)
        if found:
            return found, None
        created = api_request("/pulls", token, {"title": title, "head": branch, "base": "main", "body": body})
        url = created.get("html_url") if isinstance(created, dict) else None
        if not isinstance(url, str) or not PR_URL_PATTERN.fullmatch(url):
            return None, "Branch pushed; GitHub did not return a valid pull-request URL. Check the review link manually."
        return url, None
    except HTTPError as exc:
        status = exc.code
        exc.close()
        if status == 422:
            # A parallel API client may have created the same PR after our GET.
            try:
                found = existing_pr(api_request(path, token), branch)
                if found:
                    return found, None
            except Exception:
                pass
        return None, f"Branch pushed; GitHub pull-request access failed (HTTP {status}). Open the review link manually."
    except (URLError, OSError, ValueError, PublishError):
        return None, "Branch pushed; GitHub pull-request verification failed. Open the review link manually."
    finally:
        token = None


def publish(workspace: str, branch: str, title: str, body_file: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "pushed": False, "commit": None, "branch": None,
        "pr_url": None, "review_url": None, "blocker": None,
    }
    try:
        validate_branch(branch)
        result["branch"] = branch
        if not title.strip() or len(title) > 256 or any(ord(character) < 32 for character in title):
            raise PublishError("A single-line pull-request title of 1 to 256 characters is required.")
        worktree = Path(workspace)
        if not worktree.is_absolute() or not worktree.is_dir():
            raise PublishError("An existing absolute workspace directory is required.")
        body_path = Path(body_file)
        if not body_path.is_absolute():
            raise PublishError("An existing absolute UTF-8 pull-request body file is required.")
        # Resolve the source before reading it. Keep the allowed scratch root
        # lexical after resolving the workspace, so a redirected scratch folder
        # or a file symlink cannot broaden this boundary to other local files.
        body_path = body_path.resolve()
        scratch_root = worktree.resolve() / ".qa-maintenance"
        if not body_path.is_relative_to(scratch_root):
            raise PublishError("The pull-request body must stay inside workspace/.qa-maintenance.")
        if not body_path.is_file() or body_path.stat().st_size > 262144:
            raise PublishError("An existing absolute UTF-8 pull-request body file is required.")
        try:
            body = body_path.read_bytes().decode("utf-8")
        except (OSError, UnicodeError) as exc:
            raise PublishError("The pull-request body file could not be read as UTF-8.") from exc
        if len(body) > 65536:
            raise PublishError("The pull-request body exceeds GitHub's length limit.")
        commit = validate_workspace(worktree, branch)
        result["commit"] = commit
        result["review_url"] = f"{WEB_ROOT}/compare/main...{branch}?expand=1"
        remote = git(worktree, "ls-remote", "--heads", "origin", f"refs/heads/{branch}")
        if remote.returncode:
            raise PublishError("The remote maintenance branch could not be checked safely.")
        if remote.stdout.strip():
            remote_commit = remote.stdout.split()[0]
            if remote_commit != commit:
                raise PublishError("A different remote maintenance commit already exists; it was not overwritten.")
        # Recheck mutable local state immediately before the only publishing call.
        if validate_workspace(worktree, branch) != commit:
            raise PublishError("The maintenance commit changed during validation; nothing was pushed.")
        pushed = git(worktree, "push", "-u", "origin", f"HEAD:refs/heads/{branch}")
        if pushed.returncode:
            raise PublishError("Git could not push the maintenance branch; check credentials and permissions.")
        result["pushed"] = True
        result["pr_url"], result["blocker"] = create_or_find_pr(worktree, branch, title, body)
    except PublishError as exc:
        result["blocker"] = str(exc)
    except Exception:
        # Never serialize raw OS, credential-helper, HTTP, or subprocess errors.
        result["blocker"] = "Publishing could not complete safely; inspect the local setup without exposing credentials."
    return result


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise PublishError("Invalid publishing arguments.")


def main(argv: list[str] | None = None) -> int:
    try:
        parser = SafeArgumentParser(description=__doc__)
        parser.add_argument("--workspace", required=True)
        parser.add_argument("--branch", required=True)
        parser.add_argument("--title", required=True)
        parser.add_argument("--body-file", required=True)
        arguments = parser.parse_args(argv)
        result = publish(arguments.workspace, arguments.branch, arguments.title, arguments.body_file)
    except PublishError:
        result = {
            "pushed": False, "commit": None, "branch": None,
            "pr_url": None, "review_url": None, "blocker": "Invalid publishing arguments.",
        }
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["pushed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
