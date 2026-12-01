---
name: runblob
description: Generate images and videos with Runblob (Nano Banana, ChatGPT Image, Kling) and integrate the Runblob API into code. Use when the user asks to create, edit or animate images or videos through Runblob, to pick a Runblob model, or to write, review or debug code that calls the Runblob API (platform.runblob.io), its webhooks or task polling.
---

# Runblob

Runblob is one API for image and video generation: Nano Banana (Google), ChatGPT Image (OpenAI) and Kling.
Every generation is charged to the user's Runblob balance at the user's own prices; failed generations
are refunded automatically.

Two ways to work:

1. **Runblob MCP tools are available** (tools such as `list_models`, `generate_image`, `get_job`) — use them
   directly to generate for the user. See "Working through MCP".
2. **Writing code** that calls the Runblob API — follow "Integrating the API" and the files in `references/`.

## Working through MCP

1. Pick a model with `list_models` (prices are the user's own) and `get_model` for its exact parameters.
2. For anything risky (people, bodies, violence, brands) call `check_prompt` first. It is free and tells
   whether the model is likely to decline.
3. For runs that cost more than a few cents (4K/8K, long videos, batches) call `estimate_cost` and tell the
   user the price before generating.
4. `generate_image` waits for the result (up to about a minute) and returns the image. If it returns a
   `job_id` with status `queued`/`running`, call `get_job` later; do not call `generate_image` again for the
   same request, that starts a new paid generation.
5. `generate_video` always returns a `job_id`. Videos take several minutes: check with `get_job` every
   30–60 seconds, or tell the user it is in progress.
6. When the user's own integration misbehaves, call `diagnose_integration` and walk through its findings.

Reference images must be public `https` links (JPEG, PNG or WebP, up to 20 MB). Local files have to be
uploaded somewhere public first.

## Choosing a model

| Need | Model | Why |
|---|---|---|
| Cheap, fast drafts and simple edits | Nano Banana 2 Lite (`v2_lite`) | Lowest price, ~20 s |
| Best quality photos and edits, text in images | Nano Banana Pro (`pro`), `2k` or `4k` | Best detail and prompt following |
| Good quality at a lower price, extreme aspect ratios (1:4, 8:1) | Nano Banana 2 / 2.1 (`v2`, `v2_1`) | Up to 4K, many ratios |
| Up to 10 reference images | Nano Banana `pro`, `v2`, `v2_1`, `v2_lite` | 10 refs (standard: 4) |
| Illustration styles and design work | ChatGPT Image 2.6 (`chatgpt-2.6`) | Strong at styles and layouts |
| Transparent background (icons, stickers, logos) | ChatGPT Image 2.5 (`chatgpt-2.5`) | `background: transparent` |
| Animated GIF | ChatGPT Image 2.6 GIF (`chatgpt-2.6-gif`) | GIF output, several minutes |
| Very high resolution stills (up to 8K) | Kling Image 4 (`kling-image-4`) | 2K / 4K / 8K |
| Video from text or a photo, up to 30 s, 1080p | Kling 4.0 (`kling_4`), Kling 4.0 Omni (`kling_4_omni`) | Longest, highest quality |
| Cheaper short video (5/10 s) | Kling 2.5 Turbo (`kling_2.5_turbo`), Kling 2.6 | Lower price |
| Video that keeps people/objects from several reference images | Kling O1 / O3 video | Up to 5 references |
| Video between a given first and last frame | Kling O1 (first + end frame) | Frame-to-frame |

Prices change and differ per user: always read them from `list_models` (MCP) or
`GET /v1/data/models/api` (API) instead of hard-coding them.

## Integrating the API

- Base URL: `https://platform.runblob.io`. Auth: `Authorization: Bearer sk-...` (key from the Runblob
  dashboard). Never put the key in client-side code or commit it; read it from an environment variable.
- Every generation is asynchronous: **create** returns a task id → wait for the result by **webhook**
  (`callback_url`, preferred) or by **polling** the status endpoint.
- Task id field: `task_uuid` for Nano Banana and ChatGPT Image, `generation_id` for Kling.
- Status values: `pending` → `processing` → `completed` | `failed`.
- On `failed`, `message` holds a public error code (see `references/errors.md`). The charge is refunded
  automatically; do not refund on your side.

Rules that prevent most integration bugs:

1. **Use webhooks** (`callback_url`) instead of tight polling. If you poll: images every 5 s, videos every
   15–30 s.
2. **Timeouts:** do not treat a task as lost too early. Images: wait at least 6 minutes. Videos: at least
   20 minutes (up to 45 for long or pro Kling). A shorter client timeout drops results that still arrive and
   makes users pay twice when you retry.
3. **Retries:** for Nano Banana send an `Idempotency-Key` header (unique per logical request, up to 255
   chars). Retrying with the same key returns the original task instead of charging again. For other
   models, before retrying a create call that timed out, check whether a task was already created.
4. **Reference links** must stay reachable until the task starts (signed storage links: give them at least
   1 hour). Unreachable references fail the task with `URL_UNAVAILABLE` / `IMAGE_INACCESSIBLE`.
5. **Check prompts** that may hit content rules with `POST /v1/gemini/prompt-check` before paying.
6. **Store the result file** if you need it long term: result links are served from the Runblob CDN for a
   limited time.

Details: `references/api.md` (endpoints and request bodies), `references/models.md` (model ids and limits),
`references/errors.md` (error codes and what to do), `examples/` (Python, Node.js, webhook receiver).
