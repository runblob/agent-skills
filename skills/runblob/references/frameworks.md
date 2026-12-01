# Framework recipes

Copy-ready building blocks. They use the clients from `clients/` and follow `integration-patterns.md`.

## FastAPI: create endpoint + webhook + background worker

```python
import hmac, os
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from runblob import AsyncRunblob, ContentRejected, parse_webhook

app = FastAPI()
rb = AsyncRunblob()                                  # one client for the whole app
WEBHOOK_TOKEN = os.environ["RUNBLOB_WEBHOOK_TOKEN"]
CALLBACK = f"https://api.example.com/webhooks/runblob?token={WEBHOOK_TOKEN}"

@app.post("/images")
async def create_image(req: dict):
    check = await rb.check_prompt(req["prompt"])
    if check["risk"] == "high":
        raise HTTPException(422, "This prompt is likely to be declined; please rephrase it.")
    task = await rb.generate_image(req["prompt"], model="pro", quality="2k", callback_url=CALLBACK,
                                   idempotency_key=req["request_id"], wait=False)
    await db.save_task(req["request_id"], task.id, status="pending")          # your storage
    return {"status": "pending", "task_id": task.id}

@app.post("/webhooks/runblob")
async def webhook(request: Request, background: BackgroundTasks):
    if not hmac.compare_digest(request.query_params.get("token", ""), WEBHOOK_TOKEN):
        raise HTTPException(401)
    task_id, status, urls, error = parse_webhook(await request.json())
    if not await db.mark_once(task_id, status):      # idempotent: skip duplicates
        return {"ok": True}
    background.add_task(finish_task, task_id, status, urls, error)   # or push to your queue
    return {"ok": True}

@app.on_event("shutdown")
async def shutdown():
    await rb.aclose()
```

## Express (Node.js)

```ts
import express from "express";
import crypto from "node:crypto";
import { Runblob, parseWebhook } from "./runblob";

const app = express().use(express.json());
const rb = new Runblob();
const TOKEN = process.env.RUNBLOB_WEBHOOK_TOKEN!;

app.post("/images", async (req, res) => {
  const task = await rb.generateImage(req.body.prompt, {
    model: "v2_1", quality: "2k", wait: false, idempotencyKey: req.body.requestId,
    callbackUrl: `https://api.example.com/webhooks/runblob?token=${TOKEN}`,
  });
  await db.saveTask(req.body.requestId, task.id);
  res.status(202).json({ taskId: task.id });
});

app.post("/webhooks/runblob", async (req, res) => {
  const got = Buffer.from(String(req.query.token ?? "")), want = Buffer.from(TOKEN);
  if (got.length !== want.length || !crypto.timingSafeEqual(got, want)) return res.sendStatus(401);
  const ev = parseWebhook(req.body);
  res.sendStatus(200);                               // answer first
  if (await db.markOnce(ev.taskId, ev.status)) queue.add("runblob-result", ev);  // e.g. BullMQ
});
```

## Next.js (App Router) route handler

```ts
// app/api/webhooks/runblob/route.ts
import { parseWebhook } from "@/lib/runblob";
export async function POST(req: Request) {
  const url = new URL(req.url);
  if (url.searchParams.get("token") !== process.env.RUNBLOB_WEBHOOK_TOKEN) return new Response(null, { status: 401 });
  const ev = parseWebhook(await req.json());
  await enqueue(ev);                                 // do not process inline on serverless
  return Response.json({ ok: true });
}
```

On serverless platforms do not poll inside a request: create the task, return, and finish the work from
the webhook (or a scheduled job).

## Background workers

**Celery / RQ (Python):** a task `finish_task(task_id, status, urls, error)` that downloads the result,
uploads it to your storage and notifies the user. Set `acks_late=True` and make it idempotent by task id.

**BullMQ (Node.js):** queue `runblob-result`, `attempts: 5`, `backoff: { type: "exponential", delay: 2000 }`,
job id = Runblob task id (BullMQ then ignores duplicates).

**Fallback poller:** every 5 minutes select your tasks in `pending` older than 10 min (images) / 30 min
(videos) and call `get()` for each with limited concurrency.

## Stream a result to S3 / R2 (Python)

```python
import boto3, httpx

def store_result(url: str, key: str) -> str:
    s3 = boto3.client("s3")
    with httpx.stream("GET", url, timeout=120, follow_redirects=True) as r:
        r.raise_for_status()
        s3.upload_fileobj(r.stream, "my-bucket", key, ExtraArgs={"ContentType": r.headers["content-type"]})
    return f"https://cdn.example.com/{key}"
```

## Telegram bot (aiogram) pattern

1. On a user message: `msg = await bot.send_message(chat, "Generating…")`, create the task with
   `callback_url`, store `(task_id → chat_id, message_id)`.
2. In the webhook worker: `await bot.send_photo(chat_id, photo=url)` and delete or edit the "Generating…"
   message. On `ContentRejected` tell the user to rephrase; on other failures offer a retry button.
