# runblob models and limits

## The live catalog is the source of truth

New models and changed limits appear in the catalog first; the tables below are a snapshot. Before writing a
request for a model, read its entry:

- `python3 scripts/models.py` — every model in one line each (id, endpoint, price);
  `python3 scripts/models.py magi-2` — one model with all limits, a valid request body and a curl.
  With `RUNBLOB_API_KEY` set, prices are the key owner's own. `--json` for scripts, `--type video|image`.
- MCP: `list_models` / `get_model`.
- HTTP: `GET https://platform.runblob.io/v1/data/models` (public) or `/v1/data/models/api` (with the API key:
  the key owner's prices).

The catalog lists families (`slug`, `name`, `provider`, `category`) with `variants`. A variant maps to the
request like this:

| Catalog field | Request |
|---|---|
| `endpoint` / `pollEndpoint` | `POST` here to create / `GET` the status; the `{…}` placeholder names the task id field |
| `apiModel` | `"model"` (Veo: `"model": "<apiModel>_<resolution>"` unless the resolution is `standard`) |
| `body` | fixed fields to send as they are (e.g. `quality` for ChatGPT Image) |
| `resolutionField` + `resolutions` | the field that takes one of the resolutions (`quality`, `resolution`, `img_resolution`) |
| `ratios` | allowed `aspect_ratio` values |
| `durations` | allowed `duration` values; a string (`"5"`) when `durationAsString` is true |
| `imageField`, `imageArray`, `maxImages` | reference images: field name, list or single URL, maximum count |
| `videoField`, `maxVideos` | reference videos (charged at a separate per-second rate, see `prices[].videoReference`) |
| `firstFrameField`, `lastFrameField` | start / end frame images |
| `maxPrompt` | prompt length limit |
| `idempotency` | `true`: send an `Idempotency-Key` header, a retry returns the same task |
| `prices[]` | `amount` in USD per `unit` (`generation` or `second`) for a `resolution` / `duration` |

The clients route a family they do not know yet from this catalog (`Runblob().route("<slug>")`), so a new
product works without updating them.

## Images

### Nano Banana — `POST /v1/gemini/generate`

| `model` | `quality` | Max refs (`images`) | Aspect ratios |
|---|---|---|---|
| `standard` | `standard` | 4 | auto, 1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3, 21:9, 4:5, 5:4 |
| `v2_lite` | `standard` | 10 | same as standard |
| `v2` | `standard`, `2k`, `4k` | 10 | same + 1:4, 1:8, 4:1, 8:1 |
| `v2_1` | `standard`, `2k`, `4k` | 10 | same + 1:4, 1:8, 4:1, 8:1 |
| `pro` | `standard`, `2k`, `4k` | 10 | auto, 1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3, 21:9, 4:5, 5:4 |

Prompt: 1–4000 characters. `aspect_ratio` defaults to `auto`.

### ChatGPT Image — `POST /v1/chatgpt-images/generate`

| `model` | `quality` | Notes |
|---|---|---|
| `chatgpt-2.6` | `flare` (cheaper) or `sunburst` (higher quality) | Default choice |
| `chatgpt-2.5` | `flare` or `sunburst` | Previous version |
| `chatgpt-2.6-gif` | `flare` or `sunburst` | Animated GIF, takes several minutes |

Up to 8 reference images (`images`). `background` (`auto` default, `transparent`, `opaque`) works with
`chatgpt-2.5` only; other models ignore it.
`aspect_ratio`: 1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3, 21:9, 4:5 — omit the field to let the model choose
(do not send `auto`). Prompt up to 4000 characters.

### Kling Image

| Endpoint | `model` | `img_resolution` | Max refs (`images_url`) |
|---|---|---|---|
| `POST /v1/kling/image/generate` | `kling-image-4` | `2k`, `4k`, `8k` | 10 |
| `POST /v1/kling/o1-photo/generate` | — | `1k`, `2k` | 10 |
| `POST /v1/kling/o3-photo/generate` | — | `1k`, `2k`, `4k` | 10 |

Aspect ratios: auto (not for O1), 9:16, 2:3, 3:4, 1:1, 4:3, 3:2, 16:9, 21:9. Prompt up to 8000 characters.

## Videos

### Kling video — `POST /v1/kling/generate`

| `model` | `duration` (s) | `quality` | Start image | Aspect ratios |
|---|---|---|---|---|
| `kling_4` | 3–30 (integer) | `720`, `1080` | `image_url` | 16:9, 9:16, 1:1, 21:9 |
| `kling_4_omni` | 3–30 (integer) | `720`, `1080` | `image_urls` (up to 10), `video_urls` | auto, 16:9, 9:16, 1:1, 21:9 |
| `kling_3`, `kling_3_pro` | 3–15 (integer) | — | `image_url` | 16:9, 9:16, 1:1 |
| `kling_2.6`, `kling_2.5_turbo`, `kling_2.5_turbo_pro`, `kling_2.1`, `kling_2.1_pro`, `kling_2.1_master`, `kling_1.6`, `kling_1.6_pro` | `"5"` or `"10"` (string) | — | `image_url` | 16:9, 9:16, 1:1 |

Prompt up to 8000 characters for every Kling model (negative prompt: 2500). `kling_2.1` and
`kling_2.1_pro` need a start image.

### Kling O1 video — `POST /v1/kling/o1-video/generate`

- References: `images_urls` (up to 5).
- Or first + end frame: `first_frame_image_url`, `end_frame_image_url`.
- `duration`: `"5"` or `"10"`. Aspect ratios 16:9, 9:16, 1:1. Prompt up to 8000 characters.

### Kling O3 video — `POST /v1/kling/o3-video/generate`

- `model`: `kling_o3` or `kling_o3_pro`. References: `images_url` (up to 5).
- `duration`: `"5"`, `"10"` or `"15"`. Aspect ratios 16:9, 9:16, 1:1. Prompt up to 8000 characters.

### Seedance (ByteDance) — `POST /v1/seedance/generate`

Status `GET /v1/seedance/generations/{task_uuid}`. Supports `Idempotency-Key`.

| `model` | `resolution` | `duration` (s) | Reference images | Reference videos |
|---|---|---|---|---|
| `seedance-2.0-mini` | `480p`, `720p` | 4–15 | `reference_image_urls` (up to 9) | `reference_video_urls` (up to 3) |
| `doubao-seedance-2.0-face`, `doubao-seedance-2.0-official` | `480p`, `720p`, `1080p`, `4k` | 4–15 | `image_urls` (up to 9) | `video_urls` (up to 3) |
| `doubao-seedance-2.0-fast-face`, `doubao-seedance-2.0-fast-official` | `480p`, `720p` | 4–15 | `image_urls` (up to 9) | `video_urls` (up to 3) |
| `doubao-seedance-2.5-face` | `480p`, `720p`, `1080p`, `4k` | 4–30 | `image_urls` (up to 30) | `video_urls` (up to 10) |
| `seedance-2.5-flash` | `480p`, `720p` | 4–30 | `image_urls` (up to 10) | `video_urls` (up to 5) |

- `aspect_ratio`: 16:9, 9:16, 1:1, 4:3, 3:4, 21:9, `adaptive` (follow the reference). `duration` is an integer.
- Mini also takes `first_frame_url` / `last_frame_url` and `reference_audio_urls`; the other models take
  `audio_urls` and `return_last_frame` (the last frame comes back in `output.last_frame_url`).
- `generate_audio`: on by default, except Mini (off).
- Reference videos are billed at their own per-second rate in addition to the output; check `prices` first.
- Prompt up to 20 000 characters.

```json
{"model": "seedance-2.5-flash", "prompt": "The dancer from image 1 spins in the rain", "resolution": "720p",
 "aspect_ratio": "9:16", "duration": 8, "image_urls": ["https://example.com/dancer.jpg"],
 "callback_url": "https://your-app.com/webhooks/runblob"}
```

### MAGI-2 (Sand AI) — `POST /v1/magi/generate`

Status `GET /v1/magi/generations/{task_uuid}`. Supports `Idempotency-Key`.

- `model`: `magi-2`. `resolution`: `1080p`. `duration`: 4–30 (integer). Billed per second.
- `aspect_ratio`: 16:9, 9:16, 1:1, 4:3, 3:4, 21:9.
- `image_urls`: up to 10 reference images. `generate_audio`: `true` by default (the video comes with sound).
- Advanced: `elements` (up to 5 characters/objects: `{"name", "frontal_image_url", "reference_image_urls"}`),
  `video_urls` and `audio_urls` (up to 5 each, 2–30 s long). References are not charged extra.
- Prompt up to 20 000 characters.

```json
{"model": "magi-2", "prompt": "A fox runs through a snowy forest at dawn, the camera follows", "resolution": "1080p",
 "aspect_ratio": "16:9", "duration": 10, "callback_url": "https://your-app.com/webhooks/runblob"}
```

### Veo (Google) — `POST /v1/veo/generate`

Status `GET /v1/veo/generations/{generation_id}`. Text to video.

- `model`: `veo_3_fast` or `veo_3_quality`; for HD or 4K add the suffix: `veo_3_fast_hd`, `veo_3_quality_4k`.
- `aspect_ratio`: 16:9 or 9:16. Priced per generation. Prompt 10–4000 characters.
- Result: `video_url`. A failed task has `error.message` with the public error code.
