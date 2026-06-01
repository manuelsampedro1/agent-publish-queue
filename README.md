# Agent Publish Queue

Audit local proof repos and produce a publication queue.

When an AI builder has many local tools ready but not yet published, the real risk is profile drift: README claims, TODO items, and GitHub remotes can get out of sync. `agent-publish-queue` scans local Git repos, reports dirty state, commit, branch, remote URL, public GitHub URL, remote HTTP status, blockers, and suggested next action.

## What It Produces

- Local repo path, branch, and HEAD commit.
- Dirty worktree status.
- Origin remote and derived public GitHub URL.
- Optional public HTTP status for GitHub repos.
- Blockers such as missing commit, missing remote, dirty tree, or public `404`.
- A suggested next action for each repo.

The tool is dependency-free and local-first. It does not create repos, push code, or ask for credentials.

## Install

```sh
python -m pip install --upgrade pip
python -m pip install -e .
```

Or run without installing:

```sh
PYTHONPATH=src python -m agent_publish_queue /path/to/workspace --max-depth 2
```

## Usage

```sh
agent-publish-queue /Users/me/Code --max-depth 2
agent-publish-queue /Users/me/Code --check-remote --format json
agent-publish-queue . --include-clean
```

## Example Output

```md
# Agent Publish Queue

| Repo | Branch | HEAD | Public | Blockers | Next action |
| --- | --- | --- | --- | --- | --- |
| agent-proof-packet | main | 884ccc2 | not-found | public repo not found | create empty GitHub repo, then push |
```

## Exit Codes

- `0`: scan completed.
- `2`: root path is missing or not a directory.

The tool does not fail because repos have blockers; blockers are the report.

## Development

```sh
PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python -m agent_publish_queue examples --format json
```

## Fit With The Agent Workflow Stack

- `agent-proof-packet`: package evidence for one change.
- `agent-publish-queue`: manage which local proof repos are ready for GitHub.
- `repo-flightcheck`: audit a repo before agent work.
- `agent-run-ledger`: preserve execution history after publication.
