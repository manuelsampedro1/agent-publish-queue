from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class RepoStatus:
    name: str
    path: str
    branch: str
    head: str
    dirty: bool
    remote: str
    public_url: str
    public_status: str
    blockers: list[str]
    next_action: str


def run_git(repo: Path, args: list[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def discover_repos(root: Path, max_depth: int) -> list[Path]:
    repos: list[Path] = []
    root = root.resolve()
    for current, dirs, _files in os.walk(root):
        path = Path(current)
        rel_parts = path.relative_to(root).parts
        if len(rel_parts) > max_depth:
            dirs[:] = []
            continue
        if ".git" in dirs:
            repos.append(path)
            dirs[:] = [entry for entry in dirs if entry != ".git"]
    return sorted(repos)


def github_public_url(remote: str) -> str:
    remote = remote.strip()
    if not remote:
        return ""
    ssh_match = re.match(r"git@github\.com:([^/]+)/(.+?)(?:\.git)?$", remote)
    if ssh_match:
        owner, repo = ssh_match.groups()
        return f"https://github.com/{owner}/{repo}"
    https_match = re.match(r"https://github\.com/([^/]+)/(.+?)(?:\.git)?$", remote)
    if https_match:
        owner, repo = https_match.groups()
        return f"https://github.com/{owner}/{repo}"
    return ""


def check_public_status(public_url: str, timeout: float = 5.0) -> str:
    if not public_url:
        return "missing"
    request = urllib.request.Request(public_url, method="GET", headers={"User-Agent": "agent-publish-queue"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = getattr(response, "status", 0)
    except urllib.error.HTTPError as error:
        status = error.code
    except (urllib.error.URLError, TimeoutError):
        return "unknown"
    if status == 200:
        return "public"
    if status == 404:
        return "not-found"
    return f"http-{status}"


def next_action_for(blockers: list[str]) -> str:
    if not blockers:
        return "push or promote after CI passes"
    if "dirty worktree" in blockers:
        return "commit, stash, or discard local changes intentionally"
    if "missing origin remote" in blockers:
        return "add origin remote before publication"
    if "public repo not found" in blockers:
        return "create empty GitHub repo, then push"
    if "missing local commit" in blockers:
        return "create an initial commit"
    return "resolve blockers before profile promotion"


def audit_repo(repo: Path, check_remote: bool) -> RepoStatus:
    branch = run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"]) or "unknown"
    head = run_git(repo, ["rev-parse", "--short", "HEAD"]) or ""
    status = run_git(repo, ["status", "--porcelain"])
    remote = run_git(repo, ["remote", "get-url", "origin"])
    public_url = github_public_url(remote)
    public_status = check_public_status(public_url) if check_remote else "unchecked"
    blockers: list[str] = []
    if not head:
        blockers.append("missing local commit")
    if status:
        blockers.append("dirty worktree")
    if not remote:
        blockers.append("missing origin remote")
    if remote and not public_url:
        blockers.append("origin is not a GitHub remote")
    if public_status == "not-found":
        blockers.append("public repo not found")
    return RepoStatus(
        name=repo.name,
        path=str(repo),
        branch=branch,
        head=head,
        dirty=bool(status),
        remote=remote,
        public_url=public_url,
        public_status=public_status,
        blockers=blockers,
        next_action=next_action_for(blockers),
    )


def build_queue(root: Path, max_depth: int, check_remote: bool, include_clean: bool) -> list[RepoStatus]:
    statuses = [audit_repo(repo, check_remote) for repo in discover_repos(root, max_depth)]
    if include_clean:
        return statuses
    return [status for status in statuses if status.blockers]


def render_markdown(statuses: list[RepoStatus]) -> str:
    lines = [
        "# Agent Publish Queue",
        "",
        "| Repo | Branch | HEAD | Public | Blockers | Next action |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for status in statuses:
        blockers = ", ".join(status.blockers) if status.blockers else "none"
        head = status.head or "none"
        public = status.public_status
        lines.append(
            f"| {status.name} | {status.branch} | {head} | {public} | {blockers} | {status.next_action} |"
        )
    if not statuses:
        lines.append("| none | - | - | - | - | - |")
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent-publish-queue")
    parser.add_argument("root", help="Workspace root to scan for Git repositories.")
    parser.add_argument("--max-depth", type=int, default=2, help="Maximum directory depth to scan.")
    parser.add_argument("--check-remote", action="store_true", help="Check public GitHub URLs over HTTP.")
    parser.add_argument("--include-clean", action="store_true", help="Include repos with no blockers.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser()
    if not root.exists() or not root.is_dir():
        print(f"Root path is not a directory: {root}", file=sys.stderr)
        return 2
    statuses = build_queue(root, args.max_depth, args.check_remote, args.include_clean)
    if args.format == "json":
        print(json.dumps([asdict(status) for status in statuses], indent=2))
    else:
        print(render_markdown(statuses), end="")
    return 0
