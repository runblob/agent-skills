<p align="center">
  <img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/banner-v5.svg" alt="runblob Agent Skills — teach your AI agent to generate images and video with runblob" width="100%">
</p>

<h1 align="center">runblob — Image &amp; Video Generation API for AI Agents</h1>

<p align="center">
  Teach Claude Code, Cursor, Codex, Gemini CLI and 15+ agents to generate images and video with runblob —<br>
  Nano Banana, ChatGPT Image, Kling, Seedance, MAGI-2 and Veo through one API — and to write integrations that never lose a result or pay twice.
</p>

<p align="center">
  <code>npx skills add https://github.com/runblob/agent-skills</code><br>
  <sub>then connect MCP to every agent: <code>npx runblob mcp install</code></sub>
</p>


<p align="center">
  <a href="#install"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/btn-start.svg" alt="Get started" height="36"></a>
  <a href="#models-one-endpoint"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/btn-models.svg" alt="All models" height="36"></a>
  <a href="#connect-the-mcp-server"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/btn-mcp.svg" alt="MCP server" height="36"></a>
  <a href="https://docs.runblob.io"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/btn-docs.svg" alt="API docs" height="36"></a>
  <a href="https://github.com/runblob/cli"><img src="https://raw.githubusercontent.com/runblob/.github/main/profile/assets/btn-cli.svg" alt="runblob CLI" height="36"></a>
  <a href="https://runblob.io/?utm_source=github&utm_medium=readme&utm_campaign=agent-skills&utm_content=site-button&utm_term=ai-agent-skills&rb_cl=gh-agent-skills"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/btn-site.svg" alt="runblob.io" height="36"></a>
</p>

<p align="center">
  <a href="#install"><img src="https://img.shields.io/badge/Claude_Code-ready-7C3AED?style=flat-square&labelColor=1E1B2E&logo=claude&logoColor=white" alt="Claude Code"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Cursor-ready-7C3AED?style=flat-square&labelColor=1E1B2E&logo=cursor&logoColor=white" alt="Cursor"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Codex-ready-7C3AED?style=flat-square&labelColor=1E1B2E&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyBmaWxsPSJ3aGl0ZSIgcm9sZT0iaW1nIiB2aWV3Qm94PSIwIDAgMjQgMjQiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI%2BPHRpdGxlPk9wZW5BSTwvdGl0bGU%2BPHBhdGggZD0iTTIyLjI4MTkgOS44MjExYTUuOTg0NyA1Ljk4NDcgMCAwIDAtLjUxNTctNC45MTA4IDYuMDQ2MiA2LjA0NjIgMCAwIDAtNi41MDk4LTIuOUE2LjA2NTEgNi4wNjUxIDAgMCAwIDQuOTgwNyA0LjE4MThhNS45ODQ3IDUuOTg0NyAwIDAgMC0zLjk5NzcgMi45IDYuMDQ2MiA2LjA0NjIgMCAwIDAgLjc0MjcgNy4wOTY2IDUuOTggNS45OCAwIDAgMCAuNTExIDQuOTEwNyA2LjA1MSA2LjA1MSAwIDAgMCA2LjUxNDYgMi45MDAxQTUuOTg0NyA1Ljk4NDcgMCAwIDAgMTMuMjU5OSAyNGE2LjA1NTcgNi4wNTU3IDAgMCAwIDUuNzcxOC00LjIwNTggNS45ODk0IDUuOTg5NCAwIDAgMCAzLjk5NzctMi45MDAxIDYuMDU1NyA2LjA1NTcgMCAwIDAtLjc0NzUtNy4wNzI5em0tOS4wMjIgMTIuNjA4MWE0LjQ3NTUgNC40NzU1IDAgMCAxLTIuODc2NC0xLjA0MDhsLjE0MTktLjA4MDQgNC43NzgzLTIuNzU4MmEuNzk0OC43OTQ4IDAgMCAwIC4zOTI3LS42ODEzdi02LjczNjlsMi4wMiAxLjE2ODZhLjA3MS4wNzEgMCAwIDEgLjAzOC4wNTJ2NS41ODI2YTQuNTA0IDQuNTA0IDAgMCAxLTQuNDk0NSA0LjQ5NDR6bS05LjY2MDctNC4xMjU0YTQuNDcwOCA0LjQ3MDggMCAwIDEtLjUzNDYtMy4wMTM3bC4xNDIuMDg1MiA0Ljc4MyAyLjc1ODJhLjc3MTIuNzcxMiAwIDAgMCAuNzgwNiAwbDUuODQyOC0zLjM2ODV2Mi4zMzI0YS4wODA0LjA4MDQgMCAwIDEtLjAzMzIuMDYxNUw5Ljc0IDE5Ljk1MDJhNC40OTkyIDQuNDk5MiAwIDAgMS02LjE0MDgtMS42NDY0ek0yLjM0MDggNy44OTU2YTQuNDg1IDQuNDg1IDAgMCAxIDIuMzY1NS0xLjk3MjhWMTEuNmEuNzY2NC43NjY0IDAgMCAwIC4zODc5LjY3NjVsNS44MTQ0IDMuMzU0My0yLjAyMDEgMS4xNjg1YS4wNzU3LjA3NTcgMCAwIDEtLjA3MSAwbC00LjgzMDMtMi43ODY1QTQuNTA0IDQuNTA0IDAgMCAxIDIuMzQwOCA3Ljg3MnptMTYuNTk2MyAzLjg1NThMMTMuMTAzOCA4LjM2NCAxNS4xMTkyIDcuMmEuMDc1Ny4wNzU3IDAgMCAxIC4wNzEgMGw0LjgzMDMgMi43OTEzYTQuNDk0NCA0LjQ5NDQgMCAwIDEtLjY3NjUgOC4xMDQydi01LjY3NzJhLjc5Ljc5IDAgMCAwLS40MDctLjY2N3ptMi4wMTA3LTMuMDIzMWwtLjE0Mi0uMDg1Mi00Ljc3MzUtMi43ODE4YS43NzU5Ljc3NTkgMCAwIDAtLjc4NTQgMEw5LjQwOSA5LjIyOTdWNi44OTc0YS4wNjYyLjA2NjIgMCAwIDEgLjAyODQtLjA2MTVsNC44MzAzLTIuNzg2NmE0LjQ5OTIgNC40OTkyIDAgMCAxIDYuNjgwMiA0LjY2ek04LjMwNjUgMTIuODYzbC0yLjAyLTEuMTYzOGEuMDgwNC4wODA0IDAgMCAxLS4wMzgtLjA1NjdWNi4wNzQyYTQuNDk5MiA0LjQ5OTIgMCAwIDEgNy4zNzU3LTMuNDUzN2wtLjE0Mi4wODA1TDguNzA0IDUuNDU5YS43OTQ4Ljc5NDggMCAwIDAtLjM5MjcuNjgxM3ptMS4wOTc2LTIuMzY1NGwyLjYwMi0xLjQ5OTggMi42MDY5IDEuNDk5OHYyLjk5OTRsLTIuNTk3NCAxLjQ5OTctMi42MDY3LTEuNDk5N1oiLz48L3N2Zz4%3D&logoColor=white" alt="Codex"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Gemini_CLI-ready-7C3AED?style=flat-square&labelColor=1E1B2E&logo=googlegemini&logoColor=white" alt="Gemini CLI"></a>
  <a href="#install"><img src="https://img.shields.io/badge/%2B15_agents-ready-7C3AED?style=flat-square&labelColor=1E1B2E" alt="15 more agents"></a>
  <a href="https://github.com/runblob/agent-skills/actions/workflows/tests.yml"><img src="https://github.com/runblob/agent-skills/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <a href="https://github.com/runblob/agent-skills/stargazers"><img src="https://img.shields.io/github/stars/runblob/agent-skills?style=flat-square&color=8B5CF6&labelColor=1E1B2E" alt="GitHub stars"></a>
</p>

---

## Made with runblob

Real results from the runblob MCP server, one prompt each — no editing.

<table>
  <tr>
    <td width="50%"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/examples/sneaker.jpg" alt="Nano Banana Pro product shot"><br><sub><b>Nano Banana Pro</b> · 2K · product photo</sub></td>
    <td width="50%"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/examples/city.jpg" alt="ChatGPT Image 2.6 concept art"><br><sub><b>ChatGPT Image 2.6</b> · Sunburst · concept art</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/examples/tokyo-kling.gif" alt="Kling 4.0 video from an image"><br><sub><b>Kling 4.0</b> · 5 s video from the Nano Banana 2.1 still</sub></td>
    <td width="50%"><img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/examples/fashion.jpg" alt="Kling Image 4 fashion portrait"><br><sub><b>Kling Image 4</b> · 2K · editorial portrait</sub></td>
  </tr>
</table>

<details>
<summary>Prompts</summary>

- **Nano Banana Pro:** Studio product photo of a futuristic black running sneaker floating above a glossy black floor, violet and electric-blue rim light, thin glowing mist under the sole, crisp reflections, high-end commercial photography, 85mm, shallow depth of field
- **ChatGPT Image 2.6:** Cinematic illustration of a floating glass city above a calm turquoise lake at golden hour, organic white towers with hanging gardens, light trails between buildings, soft volumetric light, ultra detailed concept art
- **Nano Banana 2.1 → Kling 4.0:** Neon-lit Tokyo side street at night in the rain, a vintage black sports car parked under glowing signs… → Slow cinematic dolly-in toward the parked black sports car in the rain; raindrops falling, neon signs flickering, reflections rippling on the wet street
- **Kling Image 4:** Editorial fashion portrait of a woman in an iridescent violet coat against a deep indigo backdrop, soft beauty lighting, sharp detail on fabric texture, magazine cover quality
</details>

## Install

```bash
npx skills add https://github.com/runblob/agent-skills
```

Works with Claude Code, Cursor, Codex, Gemini CLI, Cline, Amp and 15+ other agents. Add `-g` to install it
for all your projects.

<details>
<summary>Manual install for Claude Code</summary>

```bash
git clone https://github.com/runblob/agent-skills /tmp/runblob-skills
cp -r /tmp/runblob-skills/skills/runblob ~/.claude/skills/
```
</details>

## Connect the MCP server

One command for every agent on your computer — Claude Code, Claude Desktop, Cursor, VS Code, Codex, Gemini CLI,
opencode, Windsurf ([runblob CLI](https://github.com/runblob/cli)):

```bash
npx runblob mcp install
```

Or add it to one agent by hand:

The skill writes code on its own. Connect the MCP server too, and your agent can generate directly on your
runblob balance. Sign in with your runblob account, no key to copy:

```bash
claude mcp add --transport http -s user runblob https://mcp.runblob.io
# then in Claude Code: /mcp → runblob → Authenticate
```

Prefer an API key ([dashboard](https://runblob.io/?utm_source=github&utm_medium=readme&utm_campaign=agent-skills&utm_content=dashboard&utm_term=ai-agent-skills&rb_cl=gh-agent-skills))? Add `--header "Authorization: Bearer sk-..."`.

**Claude.ai, ChatGPT, Cursor, VS Code** — add `https://mcp.runblob.io` as a custom connector and sign in.
Apps that only take a URL and cannot sign in: `https://mcp.runblob.io/?key=sk-...` (use a separate key).

<details>
<summary>Cursor, VS Code, Windsurf, Gemini CLI</summary>

**Cursor** — `~/.cursor/mcp.json`
```json
{"mcpServers": {"runblob": {"url": "https://mcp.runblob.io", "headers": {"Authorization": "Bearer sk-..."}}}}
```

**VS Code** — `.vscode/mcp.json`
```json
{"servers": {"runblob": {"type": "http", "url": "https://mcp.runblob.io", "headers": {"Authorization": "Bearer sk-..."}}}}
```

**Windsurf** — `mcp_config.json`
```json
{"mcpServers": {"runblob": {"serverUrl": "https://mcp.runblob.io", "headers": {"Authorization": "Bearer sk-..."}}}}
```

**Gemini CLI** — `settings.json`
```json
{"mcpServers": {"runblob": {"httpUrl": "https://mcp.runblob.io", "headers": {"Authorization": "Bearer sk-..."}}}}
```
</details>

MCP tools: `list_models` · `get_model` · `estimate_cost` · `get_balance` · `check_prompt` · `generate_image` ·
`generate_video` · `get_job` · `diagnose_integration`

## Ask your agent

> Generate a 16:9 hero banner of a glass rocket over a night city with runblob Nano Banana Pro in 2K.

> Add runblob image generation to this FastAPI service: webhooks, idempotent retries, store results in S3.

> Make a 10-second Kling video from this product photo, then tell me when it is ready.

> Check why my runblob integration had failed tasks today and fix the code.

## Quick start without an agent

```python
from runblob import Runblob          # skills/runblob/clients/python/runblob.py

rb = Runblob()                       # reads RUNBLOB_API_KEY
img = rb.generate_image("A red fox in snow, watercolor", model="pro", quality="2k", aspect_ratio="1:1")
print(img.url)
```

```ts
import { Runblob } from "./runblob"; // skills/runblob/clients/typescript/runblob.ts

const rb = new Runblob();
const results = await rb.generateImages(["a cat astronaut", "a dog chef"], { model: "v2_lite", concurrency: 8 });
```

## What's inside

| Part | What it gives you |
|---|---|
| 🧠 **[`runblob` skill](skills/runblob/SKILL.md)** | How your agent picks a model, generates through the runblob MCP server, and writes integrations that never lose a result or pay twice |
| 🐍 **[Python client](skills/runblob/clients/python/runblob.py)** | Sync + async, retries with backoff and jitter, idempotency, waiting, parallel batches, typed errors, webhook parsing — one file, `httpx` only |
| 🟦 **[TypeScript client](skills/runblob/clients/typescript/runblob.ts)** | The same in zero-dependency TypeScript for Node, Bun, Deno and edge runtimes |
| 🏗️ **[Integration patterns](skills/runblob/references/integration-patterns.md)** | Architecture, webhooks vs polling, timeouts, throughput, cost control, observability, testing |
| 🧩 **[Framework recipes](skills/runblob/references/frameworks.md)** | FastAPI, Express, Next.js, Celery / BullMQ workers, S3 / R2 storage, Telegram bots |
| ✍️ **[Prompting guide](skills/runblob/references/prompting.md)** | Better images and videos, editing with references, avoiding content refusals |
| 📋 **[Live model catalog](skills/runblob/scripts/models.py)** | Every model from the runblob catalog: endpoint, fields, limits, your price, a ready request body and curl |
| 📚 **References** | [API](skills/runblob/references/api.md) · [Models](skills/runblob/references/models.md) · [Errors](skills/runblob/references/errors.md) · [Examples](skills/runblob/examples) |

## Models, one endpoint

| Family | Models |
|---|---|
| 🍌 **Nano Banana** | [![Nano Banana Standard](https://img.shields.io/badge/Nano_Banana_Standard-7C3AED?style=flat-square)](skills/runblob/references/models.md#nano-banana--post-v1geminigenerate) [![Nano Banana 2](https://img.shields.io/badge/Nano_Banana_2-7C3AED?style=flat-square)](skills/runblob/references/models.md#nano-banana--post-v1geminigenerate) [![Nano Banana 2.1](https://img.shields.io/badge/Nano_Banana_2.1-7C3AED?style=flat-square)](skills/runblob/references/models.md#nano-banana--post-v1geminigenerate) [![Nano Banana 2 Lite](https://img.shields.io/badge/Nano_Banana_2_Lite-7C3AED?style=flat-square)](skills/runblob/references/models.md#nano-banana--post-v1geminigenerate) [![Nano Banana Pro](https://img.shields.io/badge/Nano_Banana_Pro-7C3AED?style=flat-square)](skills/runblob/references/models.md#nano-banana--post-v1geminigenerate) |
| 🎨 **ChatGPT Image** | [![2.5 Flare](https://img.shields.io/badge/2.5_Flare-0E7A5F?style=flat-square)](skills/runblob/references/models.md#chatgpt-image--post-v1chatgpt-imagesgenerate) [![2.5 Sunburst](https://img.shields.io/badge/2.5_Sunburst-0E7A5F?style=flat-square)](skills/runblob/references/models.md#chatgpt-image--post-v1chatgpt-imagesgenerate) [![2.6 Flare](https://img.shields.io/badge/2.6_Flare-0E7A5F?style=flat-square)](skills/runblob/references/models.md#chatgpt-image--post-v1chatgpt-imagesgenerate) [![2.6 Sunburst](https://img.shields.io/badge/2.6_Sunburst-0E7A5F?style=flat-square)](skills/runblob/references/models.md#chatgpt-image--post-v1chatgpt-imagesgenerate) [![2.6 GIF Flare](https://img.shields.io/badge/2.6_GIF_Flare-0E7A5F?style=flat-square)](skills/runblob/references/models.md#chatgpt-image--post-v1chatgpt-imagesgenerate) [![2.6 GIF Sunburst](https://img.shields.io/badge/2.6_GIF_Sunburst-0E7A5F?style=flat-square)](skills/runblob/references/models.md#chatgpt-image--post-v1chatgpt-imagesgenerate) |
| 🖼️ **Kling Image** | [![Kling Image 4 up to 8K](https://img.shields.io/badge/Kling_Image_4_·_up_to_8K-1D4ED8?style=flat-square)](skills/runblob/references/models.md#kling-image) [![Kling O1 Image](https://img.shields.io/badge/Kling_O1_Image-1D4ED8?style=flat-square)](skills/runblob/references/models.md#kling-image) [![Kling O3 Image](https://img.shields.io/badge/Kling_O3_Image-1D4ED8?style=flat-square)](skills/runblob/references/models.md#kling-image) |
| 🎬 **Kling Video** | [![Kling 4.0](https://img.shields.io/badge/Kling_4.0-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 4.0 Omni](https://img.shields.io/badge/Kling_4.0_Omni-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 3.0](https://img.shields.io/badge/Kling_3.0-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 3.0 Pro](https://img.shields.io/badge/Kling_3.0_Pro-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 2.6](https://img.shields.io/badge/Kling_2.6-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 2.5 Turbo](https://img.shields.io/badge/Kling_2.5_Turbo-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 2.5 Turbo Pro](https://img.shields.io/badge/Kling_2.5_Turbo_Pro-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 2.1](https://img.shields.io/badge/Kling_2.1-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 2.1 Pro](https://img.shields.io/badge/Kling_2.1_Pro-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 2.1 Master](https://img.shields.io/badge/Kling_2.1_Master-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 1.6](https://img.shields.io/badge/Kling_1.6-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) [![Kling 1.6 Pro](https://img.shields.io/badge/Kling_1.6_Pro-0E7490?style=flat-square)](skills/runblob/references/models.md#kling-video--post-v1klinggenerate) |
| 🎞️ **Kling O-series** | [![Kling O1](https://img.shields.io/badge/Kling_O1-4338CA?style=flat-square)](skills/runblob/references/models.md#kling-o1-video--post-v1klingo1-videogenerate) [![Kling O1 First + End frame](https://img.shields.io/badge/Kling_O1_First_%2B_End_frame-4338CA?style=flat-square)](skills/runblob/references/models.md#kling-o1-video--post-v1klingo1-videogenerate) [![Kling O3](https://img.shields.io/badge/Kling_O3-4338CA?style=flat-square)](skills/runblob/references/models.md#kling-o3-video--post-v1klingo3-videogenerate) [![Kling O3 Pro](https://img.shields.io/badge/Kling_O3_Pro-4338CA?style=flat-square)](skills/runblob/references/models.md#kling-o3-video--post-v1klingo3-videogenerate) |
| 💃 **Seedance** | [![Seedance 2.0 Mini](https://img.shields.io/badge/Seedance_2.0_Mini-BE185D?style=flat-square)](skills/runblob/references/models.md#seedance-bytedance--post-v1seedancegenerate) [![Seedance 2.0](https://img.shields.io/badge/Seedance_2.0-BE185D?style=flat-square)](skills/runblob/references/models.md#seedance-bytedance--post-v1seedancegenerate) [![Seedance 2.0 Fast](https://img.shields.io/badge/Seedance_2.0_Fast-BE185D?style=flat-square)](skills/runblob/references/models.md#seedance-bytedance--post-v1seedancegenerate) [![Seedance 2.5](https://img.shields.io/badge/Seedance_2.5-BE185D?style=flat-square)](skills/runblob/references/models.md#seedance-bytedance--post-v1seedancegenerate) [![Seedance 2.5 Flash](https://img.shields.io/badge/Seedance_2.5_Flash-BE185D?style=flat-square)](skills/runblob/references/models.md#seedance-bytedance--post-v1seedancegenerate) |
| 🏜️ **MAGI** | [![MAGI-2 · 1080p with sound](https://img.shields.io/badge/MAGI--2_·_1080p_with_sound-B45309?style=flat-square)](skills/runblob/references/models.md#magi-2-sand-ai--post-v1magigenerate) |
| 🎥 **Veo** | [![Veo 3 Fast](https://img.shields.io/badge/Veo_3_Fast-15803D?style=flat-square)](skills/runblob/references/models.md#veo-google--post-v1veogenerate) [![Veo 3 Quality](https://img.shields.io/badge/Veo_3_Quality-15803D?style=flat-square)](skills/runblob/references/models.md#veo-google--post-v1veogenerate) |

The list grows: `python3 skills/runblob/scripts/models.py` prints every model from the live catalog with its fields,
limits and price, and your agent reads it before using a model it does not know.

One API key, your own prices, failed generations refunded automatically.

---

<p align="center">
  <img src="https://raw.githubusercontent.com/runblob/agent-skills/main/assets/logo-3d-small.png" width="48" alt="runblob"><br>
  <sub><a href="https://runblob.io/?utm_source=github&utm_medium=readme&utm_campaign=agent-skills&utm_content=footer&utm_term=ai-agent-skills&rb_cl=gh-agent-skills">runblob.io</a> · <a href="https://docs.runblob.io">docs</a> · MCP: <code>https://mcp.runblob.io</code></sub>
</p>
