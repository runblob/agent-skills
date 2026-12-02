# Production integration patterns

How to build a runblob integration that is fast, does not lose results, and never charges twice.
Ready clients implementing these rules: `clients/python/runblob.py`, `clients/typescript/runblob.ts`.

## 1. Architecture: never block a user request on a generation

Generations take 20 s – several minutes (video: up to 45 min). Do not hold an HTTP request open for that.

```
user request ──► your API: validate, check_prompt (optional), create runblob task, save task id → 202
                                                     │
Runblob ──webhook──► your /webhooks/runblob ──► queue ──► worker: download result, store, notify user
                                                     │
            (fallback) poller job ──► GET status for tasks older than N min without a webhook
```

- Persist every task id **before** answering your user, together with your own request id. It is the only
  way to recover a result after a crash or a timeout.
- Webhooks are the primary channel; a slow poller (every few minutes, only for stale tasks) is the safety
  net in case a webhook was lost.
- Telegram / chat bots: send "generating…" right away, edit the message when the webhook arrives.

## 2. Idempotency and retries (the double-charge problem)

A create call can time out on your side while the task was created on runblob. Retrying blindly creates
a second paid task.

- Generate one idempotency key per **logical** request (e.g. `order-1842-image-1` or a UUID stored with
  the request) and send it as `Idempotency-Key` on every retry of that request. Nano Banana returns the
  original task for a repeated key. Never reuse a key for a different request.
- Kling and ChatGPT Image do not support idempotency. If a create gets no answer (timeout, dropped
  connection, 500/502/504), the task may already exist: do **not** resend it blindly — check your recent
  tasks (`GET /v1/chatgpt-images/generations`, your webhook log, your own store) first. Retrying is safe only
  when the request surely never started a task: connection refused, `429`, `503`. The bundled clients follow
  this rule and raise `OutcomeUnknown` instead of retrying.
- Store "create in progress" with your request id before calling, so a crash between "sent" and "saved the
  task id" can be resolved by looking up the task instead of creating a second one.
- Retry only what can succeed: network errors, `429`, `5xx` → exponential backoff with jitter
  (0.5 s, 1 s, 2 s, 4 s… capped, ±50 % random), honour `Retry-After`. Do **not** retry `400/401/402/422`.
- A failed task (`status: failed`) is already refunded. Retrying a content refusal with the same input
  fails again; change the prompt or references first. Technical failures (`API_ERROR`, `TIMEOUT`) can be
  retried as a new task with a new idempotency key.

## 3. Timeouts that do not lose results

| What | Value |
|---|---|
| HTTP timeout per request (create / status) | 30 s |
| Wait for an image result | ≥ 6 min |
| Wait for a video result | ≥ 20 min (45 min for long or pro Kling) |
| Poll interval | images: start 2 s, grow to 5 s; videos: start 10 s, grow to 20 s |

When your wait expires, keep the task id and check later — the result usually still arrives. Use the
recommended timeouts from `GET /v1/data/diagnostics` for your own traffic.

## 4. Throughput and speed

- **Reuse one HTTP client** (connection pool, keep-alive). Creating a client per request adds a TLS
  handshake to every call.
- **Bounded concurrency** for batches: a semaphore / worker pool (8–32 in flight is a good start), not
  `Promise.all` over thousands of prompts. Ramp up gradually and back off on `429`.
- **Pick the model for the latency you need**: drafts and previews with `v2_lite` (~20 s), final assets
  with `pro`. Generate a cheap preview first and the expensive version only for what the user picks.
- **Smaller is faster**: request `standard`/`2k` unless the user needs 4K/8K; 4K files are 10–20 MB and
  slower to download.
- **References**: host them on a fast public CDN close to the internet backbone; resize huge photos to
  ~2048 px on the long side before uploading — it does not reduce quality of the result and cuts fetch time.
- **Dedupe** identical requests: hash `(model, prompt, params, reference hashes)`; if the same hash is
  already in progress or done, reuse its task instead of paying again.
- **Do not poll in tight loops** across thousands of tasks; one webhook per task is cheaper and faster.

## 5. Webhooks done right

- Public `https` endpoint with a valid certificate; answer `200` within a few seconds and do the work
  asynchronously (queue). Slow or failing endpoints get retried (up to 5 times), then dropped.
- Make the handler idempotent: the same event can arrive more than once. Key by `(task id, status)`.
- Protect the endpoint: put a secret in the callback URL (`https://app.com/webhooks/runblob?token=…`)
  and compare it in constant time; reject unknown task ids (you stored them at create time).
- Use `parse_webhook` / `parseWebhook` from the clients to normalize payloads of all products.

## 6. Storing results

Result links are served by the runblob CDN for a limited time. If you need the file later:

- Download it in the worker that handles the webhook and upload it to your own storage (S3, R2, GCS).
- Stream the download to storage instead of loading 20 MB into memory; verify `Content-Type`.
- Save metadata next to it: task id, model, prompt hash, cost, created at.

## 7. Cost control

- Read prices once per few minutes from `GET /v1/data/models/api` (they are per user) and show the price
  in your UI before expensive actions (4K/8K, long videos, batches).
- Check `GET /v1/data/api-balance` before a large batch and stop the batch when it drops below a
  threshold — `402 INSUFFICIENT_CREDITS` mid-batch is harder to recover.
- Run `POST /v1/gemini/prompt-check` for user-generated prompts: a high-risk prompt is likely to be
  declined, so you can ask the user to rephrase before spending time and money.

## 8. Observability

- Log one line per task: your request id, runblob task id, model, status transitions, duration, error code.
  Never log API keys.
- Metrics worth a dashboard: success rate per model, p50/p95 time to result, refusal rate, webhook lag.
- When something looks off, `GET /v1/data/diagnostics?hours=24` summarizes your recent tasks with fixes.

## 9. Testing

- Unit tests: mock HTTP (`httpx.MockTransport`, `msw`, `nock`) and cover: create → processing →
  completed, failed with `MODERATION_FAILED`, `429` then success, network error on create then retry with
  the same idempotency key, timeout keeping the task id. `clients/python/test_runblob.py` is a template.
- Integration smoke test in CI: one `v2_lite` image per deploy (cheap) with a short prompt.
