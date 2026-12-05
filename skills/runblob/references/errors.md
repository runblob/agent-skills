# runblob error codes

Failed tasks are refunded automatically. HTTP errors on create mean nothing was started.

## On create (HTTP)

| HTTP | `detail` | What to do |
|---|---|---|
| 401 | `Missing credentials`, `Invalid API key format`, `Invalid or expired API key` | Check the `Authorization: Bearer sk-...` header and that the key is active |
| 402 | `INSUFFICIENT_CREDITS` | Top up the balance; check `GET /v1/data/api-balance` before batches |
| 409 | (Nano Banana) same `Idempotency-Key` still in progress | Wait and read the existing task |
| 422 / 400 | validation message | Fix the parameters: model id, aspect ratio, resolution, duration, number of references |
| 429 | rate limited | Back off and retry |
| 500 / 502 / 504 or no answer on create | the task may or may not exist | Nano Banana, Seedance, MAGI-2: retry with the same `Idempotency-Key`. Kling / ChatGPT Image / Veo: check your recent tasks before creating again (clients raise `OutcomeUnknown`) |
| 503 | `MAINTENANCE`, `MODEL_UNAVAILABLE` | Retry later or use another model |

## In a failed task (`message`)

| Code | Meaning | What to do |
|---|---|---|
| `MODERATION_FAILED`, `CONTENT_POLICY_VIOLATION`, `SENSITIVE_CONTENT`, `COPYRIGHT_RESTRICTED`, `OPENAI_DECLINED` | The prompt or a reference was declined by the model's content policy | Change the prompt or references; check them with `POST /v1/gemini/prompt-check` first. Retrying the same input fails again |
| `NO_CHARACTER_IN_IMAGE`, `NO_CHARACTER_IN_VIDEO` | Motion/character models found no person to animate | Use a reference with a clearly visible person |
| `URL_UNAVAILABLE`, `IMAGE_INACCESSIBLE` | A reference link could not be downloaded | Use a public https link that stays valid for at least 1 hour |
| `INVALID_IMAGE`, `UNSUPPORTED_IMAGE_FORMAT`, `UNSUPPORTED_FILE_TYPE` | The file is not a supported image | JPEG, PNG or WebP |
| `IMAGE_TOO_LARGE`, `FILE_TOO_LARGE` | File over the limit | Images up to 20 MB (Kling photo refs: 10 MB) |
| `INVALID_IMAGE_RATIO` | Reference aspect ratio not supported by the model | Crop the reference closer to the target ratio |
| `INVALID_VIDEO_DURATION` | Duration not allowed for this model | See `models.md` |
| `TIMEOUT`, `TASK_FAILED`, `API_ERROR`, `NO_IMAGE` | The generation did not complete | Retry (with a new idempotency key if the first task failed); if it repeats, try another model |

## Seedance and MAGI-2

HTTP errors come as `{"detail": {"code", "message"}}`; a failed task has `error.code`. `error.message` is a
fixed text for people, never a provider message.

| Code | Where | What to do |
|---|---|---|
| `MISSING_TOKEN`, `INVALID_TOKEN` | 401 | Send `Authorization: Bearer sk-...` with an active key |
| `INSUFFICIENT_CREDITS` | 402 | Top up the balance |
| `INVALID_REQUEST` | 400 / 422, or a failed task | Fix the parameters (model, resolution, duration, ratio, number of references) |
| `GENERATION_NOT_FOUND` | 404 | Wrong task id or another account's task |
| `CONTENT_REJECTED` | failed task | The prompt or a reference was declined; change them. Retrying the same input fails again |
| `INVALID_MEDIA` | failed task | A reference file could not be read: use JPEG/PNG/WebP images, MP4 videos, public https links |
| `RATE_LIMITED`, `SERVICE_UNAVAILABLE` | failed task | Temporary: retry later with a new `Idempotency-Key` |
| `GENERATION_TIMEOUT`, `GENERATION_FAILED`, `MEDIA_URL_UNREACHABLE`, `INTERNAL_ERROR` | failed task | Retry with a new `Idempotency-Key`; if it repeats, try another model |

Every failed task is refunded automatically.
