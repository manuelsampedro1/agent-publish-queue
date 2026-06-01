import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from typing import Optional

from agent_publish_queue.cli import (
    build_queue,
    github_public_url,
    main,
    render_markdown,
    run_git,
)


def init_repo(path: Path, remote: Optional[str] = None) -> None:
    path.mkdir(parents=True, exist_ok=True)
    run_git(path, ["init", "-b", "main"])
    run_git(path, ["config", "user.name", "Test User"])
    run_git(path, ["config", "user.email", "test@example.com"])
    (path / "README.md").write_text("# Test\n", encoding="utf-8")
    run_git(path, ["add", "README.md"])
    run_git(path, ["commit", "-m", "initial"])
    if remote:
        run_git(path, ["remote", "add", "origin", remote])


class PublishQueueTests(unittest.TestCase):
    def test_github_public_url_from_ssh(self) -> None:
        self.assertEqual(
            github_public_url("git@github.com:manuelsampedro1/agent-proof-packet.git"),
            "https://github.com/manuelsampedro1/agent-proof-packet",
        )

    def test_build_queue_reports_missing_public_repo_when_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "agent-proof-packet"
            init_repo(repo, "git@github.com:manuelsampedro1/agent-proof-packet.git")
            statuses = build_queue(root, 1, False, True)

        self.assertEqual(len(statuses), 1)
        self.assertEqual(statuses[0].public_status, "unchecked")
        self.assertEqual(statuses[0].blockers, [])

    def test_dirty_worktree_is_blocker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "dirty-repo"
            init_repo(repo, "git@github.com:example/dirty-repo.git")
            (repo / "README.md").write_text("# Changed\n", encoding="utf-8")
            statuses = build_queue(root, 1, False, False)

        self.assertEqual(len(statuses), 1)
        self.assertIn("dirty worktree", statuses[0].blockers)

    def test_missing_remote_is_blocker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "local-only"
            init_repo(repo)
            statuses = build_queue(root, 1, False, False)

        self.assertEqual(len(statuses), 1)
        self.assertIn("missing origin remote", statuses[0].blockers)

    def test_render_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "local-only"
            init_repo(repo)
            markdown = render_markdown(build_queue(root, 1, False, False))

        self.assertIn("# Agent Publish Queue", markdown)
        self.assertIn("missing origin remote", markdown)

    def test_cli_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_repo(root / "local-only")
            stream = StringIO()

            with redirect_stdout(stream):
                exit_code = main([str(root), "--format", "json"])

            payload = json.loads(stream.getvalue())

        self.assertEqual(exit_code, 0)
        self.assertEqual(payload[0]["name"], "local-only")
        self.assertIn("missing origin remote", payload[0]["blockers"])


if __name__ == "__main__":
    unittest.main()
