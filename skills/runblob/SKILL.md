---
name: runblob
description: Generate images and videos with runblob (Nano Banana, ChatGPT Image, Kling, Seedance, MAGI-2, Veo) and integrate the runblob API into code. Use when the user asks to create, edit or animate images or videos through runblob, to pick a runblob model, or to write, review or debug code that calls the runblob API (platform.runblob.io), its webhooks or task polling.
---

# runblob

runblob is one API for image and video generation: Nano Banana (Google), ChatGPT Image (OpenAI), Kling,
Seedance (ByteDance), MAGI-2 (Sand AI) and Veo (Google).
Every generation is charged to the user's runblob balance at the user's own prices; failed generations
are refunded automatically.

Two ways to work:

1. **runblob MCP tools are available** (tools such as `list_models`, `generate_image`, `get_job`) — use them
   directly to generate for the user. See "Working through MCP".
2. **Writing code** that calls the runblob API — follow "Integrating the API" and the files in `references/`.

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

### Connecting the MCP server

If the user wants to generate directly but no runblob tools are available, offer to connect the server
`https://mcp.runblob.io`. Fastest: `npx runblob mcp install` adds it to every agent found on the computer
(Claude Code, Claude Desktop, Cursor, VS Code, Codex, Gemini CLI, opencode, Windsurf); `npx runblob mcp status`
shows where it is. Two ways in: **Sign in with runblob** (the app opens the runblob dashboard, the user
approves access, no key to copy) or a runblob API key (get one at https://runblob.io/?utm_source=agent-skill&utm_medium=skill&utm_campaign=agent-skills&utm_content=skill-get-key&utm_term=runblob-skill&rb_cl=skill-runblob).

- Claude Code, sign in: `claude mcp add --transport http -s user runblob https://mcp.runblob.io`, then `/mcp` →
  `runblob` → Authenticate. With a key instead: add `--header "Authorization: Bearer sk-..."`.
  (`--transport http` is required; `-s user` makes it available in every project.)
- Claude.ai, ChatGPT, Cursor, VS Code: add `https://mcp.runblob.io` as a custom connector / MCP server and sign in.
- Cursor / VS Code / Windsurf / Gemini CLI: server URL `https://mcp.runblob.io` with the header
  `Authorization: Bearer sk-...` in the client's MCP config.
- Apps that only take a URL and cannot sign in: `https://mcp.runblob.io/?key=sk-...` (suggest a separate key).

A connected app can be removed in the runblob dashboard (connected apps). A 401 with a key means the key is
missing or wrong; without a key the client should start the sign-in.
Never ask the user to paste the key into the chat; they put it into the command or config themselves.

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
| Video between a given first and last frame | Kling O1 (first + end frame), Seedance 2.0 Mini | Frame-to-frame |
| Cheapest video per second, 480p/720p | Seedance 2.0 Mini (`seedance-2.0-mini`) | Lowest per-second price |
| Video from many references (up to 30 images, 10 videos), up to 4K | Seedance 2.5 (`doubao-seedance-2.5-face`) | Most references |
| Fast mid-price video up to 30 s | Seedance 2.5 Flash (`seedance-2.5-flash`) | 480p/720p |
| 1080p video with sound, 4–30 s, any length in between | MAGI-2 (`magi-2`) | Per-second price, audio included |
| Text-to-video from Google, up to 4K | Veo 3 Fast / Quality (`veo_3_fast`, `veo_3_quality`) | Priced per video |

**The model list changes: the live catalog is the source of truth.** Before using a model you have not
used in this session, read it with `python3 scripts/models.py <model>` (fields, limits, a valid request
body, a curl), `get_model` (MCP) or `GET /v1/data/models`. A model missing from this table but present in
the catalog is real; use it the way the catalog describes. Prices change and differ per user: read them
from `list_models` (MCP), `scripts/models.py` with `RUNBLOB_API_KEY`, or `GET /v1/data/models/api`; never
hard-code them.

## Integrating the API

- Base URL: `https://platform.runblob.io`. Auth: `Authorization: Bearer sk-...` (key from the runblob
  dashboard). Never put the key in client-side code or commit it; read it from an environment variable.
- Every generation is asynchronous: **create** returns a task id → wait for the result by **webhook**
  (`callback_url`, preferred) or by **polling** the status endpoint.
- Task id field: `task_uuid` for Nano Banana, ChatGPT Image, Seedance and MAGI-2; `generation_id` for Kling
  and Veo (the catalog's `pollEndpoint` placeholder names it).
- Status values: `pending` → `processing` → `completed` | `failed`.
- Results: `result_image_url` (Nano Banana, ChatGPT Image), `image_url` / `video_url` (Kling, Veo),
  `output.video_urls` (Seedance, MAGI-2).
- On `failed`, the public error code is in `message` (Nano Banana, ChatGPT Image, Kling), `error.code`
  (Seedance, MAGI-2) or `error.message` (Veo); see `references/errors.md`. The charge is refunded
  automatically; do not refund on your side.

Rules that prevent most integration bugs:

1. **Use webhooks** (`callback_url`) instead of tight polling. If you poll: images every 5 s, videos every
   15–30 s.
2. **Timeouts:** do not treat a task as lost too early. Images: wait at least 6 minutes. Videos: at least
   20 minutes (up to 45 for long or pro Kling). A shorter client timeout drops results that still arrive and
   makes users pay twice when you retry.
3. **Retries:** for Nano Banana, Seedance and MAGI-2 send an `Idempotency-Key` header (unique per logical request, up to 255
   chars). Retrying with the same key returns the original task instead of charging again. For other
   models, before retrying a create call that timed out, check whether a task was already created.
4. **Reference links** must stay reachable until the task starts (signed storage links: give them at least
   1 hour). Unreachable references fail the task with `URL_UNAVAILABLE` / `IMAGE_INACCESSIBLE`.
5. **Check prompts** that may hit content rules with `POST /v1/gemini/prompt-check` before paying.
6. **Store the result file** if you need it long term: result links are served from the runblob CDN for a
   limited time.

## Ready clients — use them instead of hand-written HTTP calls

- Python: `clients/python/runblob.py` (sync `Runblob` and async `AsyncRunblob`; `pip install httpx`).
- TypeScript / JavaScript: `clients/typescript/runblob.ts` (no dependencies; Node 18+, Bun, Deno, edge).

Both implement the rules above: connection reuse, retries with backoff and jitter, idempotency keys,
waiting with per-model timeouts, bounded-concurrency batches, typed errors (`ContentRejected`,
`InsufficientBalance`, `InvalidInput`, `GenerationFailed`, `TaskTimeout`…) and webhook parsing.
Copy the file into the user's project and adapt; keep `test_runblob.py` as the test template.

```python
from runblob import Runblob, ContentRejected
rb = Runblob()                                           # RUNBLOB_API_KEY
img = rb.generate_image("Product shot of a white sneaker", model="pro", quality="2k", aspect_ratio="4:5")
print(img.url)
```

```ts
import { Runblob } from "./runblob";
const rb = new Runblob();
const results = await rb.generateImages(prompts, { model: "v2_lite", concurrency: 8 });
```

## Where to look

| Task | File |
|---|---|
| Endpoints, request bodies, webhooks | `references/api.md` |
| Model ids, resolutions, durations, limits (live: `scripts/models.py`) | `references/models.md` |
| Error codes and what to do | `references/errors.md` |
| Architecture, retries, timeouts, speed, cost, testing | `references/integration-patterns.md` |
| FastAPI, Express, Next.js, Celery/BullMQ, S3, Telegram recipes | `references/frameworks.md` |
| Writing prompts, editing with references, avoiding refusals | `references/prompting.md` |
| Runnable scripts | `examples/` |
