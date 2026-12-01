# Runblob API reference (for integrations)

Base URL `https://platform.runblob.io`, header `Authorization: Bearer sk-...`, JSON bodies.

## Create → wait → result

| Product | Create | Status | Task id | Result fields |
|---|---|---|---|---|
| Nano Banana | `POST /v1/gemini/generate` | `GET /v1/gemini/generations/{task_uuid}` | `task_uuid` | `result_image_url` |
| ChatGPT Image | `POST /v1/chatgpt-images/generate` | `GET /v1/chatgpt-images/generations/{task_uuid}` | `task_uuid` | `result_image_url` |
| Kling Image 4 | `POST /v1/kling/image/generate` | `GET /v1/kling/image/generations/{generation_id}` | `generation_id` | `image_url`, `image_urls` |
| Kling O1 / O3 photo | `POST /v1/kling/o1-photo/generate`, `/v1/kling/o3-photo/generate` | `GET /v1/kling/o1-photo/generations/{id}`, `/v1/kling/o3-photo/generations/{id}` | `generation_id` | `image_url` |
| Kling video | `POST /v1/kling/generate` | `GET /v1/kling/generations/{generation_id}` | `generation_id` | `video_url`, `video_urls` |
| Kling O1 / O3 video | `POST /v1/kling/o1-video/generate`, `/v1/kling/o3-video/generate` | `GET /v1/kling/o1-video/generations/{id}`, `/v1/kling/o3-video/generations/{id}` | `generation_id` | `video_url` |

Status responses also contain `status` and, for failed tasks, `message` with a public error code.

## Request examples

Nano Banana Pro, 2K, with references and a webhook:

```json
POST /v1/gemini/generate
Idempotency-Key: order-1842-image-1

{
  "model": "pro",
  "prompt": "Product photo of the sneaker from image 1 on a marble pedestal, soft daylight",
  "quality": "2k",
  "aspect_ratio": "4:5",
  "images": ["https://example.com/sneaker.jpg"],
  "callback_url": "https://your-app.com/webhooks/runblob"
}
→ 201 {"task_uuid": "…", "status": "pending", "price": "…"}
```

ChatGPT Image with a transparent background:

```json
POST /v1/chatgpt-images/generate
{"model": "chatgpt-2.5", "quality": "sunburst", "prompt": "Flat icon of a rocket", "background": "transparent"}
```

Kling 4.0 video from a photo, 10 s, 1080p:

```json
POST /v1/kling/generate
{"model": "kling_4", "prompt": "The camera slowly orbits the car", "duration": 10, "quality": 1080,
 "aspect_ratio": "16:9", "image_url": "https://example.com/car.jpg",
 "callback_url": "https://your-app.com/webhooks/runblob"}
→ 201 {"generation_id": "…", "status": "pending", "price": "…"}
```

## Webhooks

When `callback_url` is set, Runblob POSTs the final state once the task completes or fails
(retried up to 5 times if your endpoint does not answer 2xx):

- Nano Banana, ChatGPT Image: `{"task_uuid", "status", "result_image_url", "message"}`
- Kling images: `{"generation_id", "status", "image_url", "model", "message"}`
- Kling video: `{"generation_id", "status", "video_url", "video_urls", "model", "message"}`

Answer `200` quickly and process asynchronously. Handle duplicates: the same task can be delivered more
than once, so make the handler idempotent by task id. Endpoint must be public `https` with a valid
certificate.

## Other endpoints

| Endpoint | Purpose |
|---|---|
| `GET /v1/data/api-balance` | `{"balance": "12.34"}` (USD) |
| `GET /v1/data/models/api` | Model catalog with this key owner's prices |
| `POST /v1/gemini/prompt-check` | Free check: `{"prompt": "...", "images": ["https://..."]}` → `{"risk": "low|medium|high", "flags": [...]}` |
| `GET /v1/data/diagnostics?hours=24` | Problems in your integration from your recent tasks, with advice |
| `GET /v1/gemini/generations?limit=&offset=`, `GET /v1/chatgpt-images/generations` | Your recent tasks |

## Polling, if you cannot use webhooks

```
loop:
  GET status
  if status in (completed, failed): stop
  sleep 5 s for images, 15–30 s for videos
  give up only after 6 min (images) / 20–45 min (videos)
```
