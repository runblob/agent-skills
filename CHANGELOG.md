# Changelog

## v1.0.0 — 2026-12-02

First stable release.

### Skill
- `runblob` agent skill: model picking, generation through the runblob MCP server, production integration rules.
- References: API, models and limits, error codes, integration patterns, framework recipes (FastAPI, Express,
  Next.js, Celery/BullMQ, S3/R2, Telegram bots), prompting guide, runnable examples.
- MCP setup for every agent: sign in with runblob (OAuth) or an API key; `npx runblob mcp install` connects
  Claude Code, Claude Desktop, Cursor, VS Code, Codex, Gemini CLI, opencode and Windsurf in one command.
- Kling prompts up to 8000 characters on every model.

### Clients (Python and TypeScript, one file each)
- Sync and async (Python), zero-dependency TypeScript for Node, Bun, Deno and edge runtimes.
- Retries with exponential backoff and jitter, `Retry-After`, waiting with per-model timeouts, parallel batches,
  typed errors, webhook parsing.
- No double charges: creates are resent only when safe — Nano Banana with the same `Idempotency-Key`; Kling and
  ChatGPT Image only when the request surely did not start a task (connection refused, 429, 503), otherwise
  `OutcomeUnknown` is raised.

### Project
- MIT license, CI running the client tests on Python 3.10–3.13 and Node 22, gallery of real runblob results.
