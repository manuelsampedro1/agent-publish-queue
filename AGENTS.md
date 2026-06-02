# AGENTS.md

## Goal

Keep `agent-publish-queue` a small, local-first CLI that audits local proof repos and reports which ones are ready for GitHub publication or profile promotion.

## Constraints

- Prefer dependency-free Python in `src/agent_publish_queue/`.
- Do not create repositories, push code, request credentials, or store tokens.
- Keep remote checks optional and read-only.
- Do not commit secrets, `.env` files, generated package metadata, or fake queue rows.

## Verification

Run these before publishing changes:

```sh
make test
make lint
make build
make smoke
git diff --check
```

Use `repo-flightcheck --check-remote --strict --threshold 80` after a public push.
