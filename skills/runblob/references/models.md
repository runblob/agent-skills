# runblob models and limits

Prices are per user: read them from `GET /v1/data/models/api` (API key) or the MCP tool `list_models`.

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
