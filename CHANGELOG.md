# Changelog

## v1.1.0 — 2026-12-05

### Models
- Seedance (ByteDance): 2.0 Mini, 2.0 / 2.0 Fast, 2.5, 2.5 Flash, official 2.0 lines — up to 4K, 30 s, 30 image
  and 10 video references.
- MAGI-2 (Sand AI): 1080p video with sound, 4–30 s, up to 10 reference images.
- Veo 3 Fast / Quality (Google), up to 4K.

### Live catalog
- `scripts/models.py` (no dependencies) prints every model from the runblob catalog: endpoint, fields, limits,
  price (your own with `RUNBLOB_API_KEY`), a valid request body and a curl. The skill reads it before using a model,
  so new models work without a skill update.
- `references/models.md` explains how catalog fields map to a request.

### Clients
- Seedance, MAGI-2 and Veo routes; `generate_video(family=...)` with per-family defaults and reference fields
  (`image_urls`, Seedance Mini `reference_image_urls`); `Idempotency-Key` retries for Seedance and MAGI-2.
- Results under `output.video_urls`, error codes under `error.code` / `error.message`, in polling and webhooks.
- Families the client does not know are routed from the live catalog (`route("<slug>")`).
- Async `AsyncRunblob.generate_video` and `models()`.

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
