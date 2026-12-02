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
| 500 / 502 / 504 or no answer on create | the task may or may not exist | Nano Banana: retry with the same `Idempotency-Key`. Kling / ChatGPT Image: check your recent tasks before creating again (clients raise `OutcomeUnknown`) |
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
