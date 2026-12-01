<p align="center">
  <img src="assets/banner.svg" alt="Runblob Agent Skills — teach your AI agent to generate images and video with Runblob" width="100%">
</p>

<p align="center">
  <a href="#install"><img src="https://img.shields.io/badge/GET-STARTED-7C3AED?style=for-the-badge&labelColor=1E1B2E" alt="Get started"></a>
  <a href="#models-one-endpoint"><img src="https://img.shields.io/badge/ALL-MODELS-4C1D95?style=for-the-badge&labelColor=1E1B2E" alt="All models"></a>
  <a href="#connect-the-mcp-server"><img src="https://img.shields.io/badge/MCP-SERVER-22D3EE?style=for-the-badge&labelColor=1E1B2E" alt="MCP server"></a>
  <a href="https://docs.runblob.io"><img src="https://img.shields.io/badge/API-DOCS-8B5CF6?style=for-the-badge&labelColor=1E1B2E" alt="API docs"></a>
  <a href="https://runblob.io"><img src="https://img.shields.io/badge/RUNBLOB-.IO-7C3AED?style=for-the-badge&labelColor=080B14" alt="runblob.io"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Claude_Code-ready-7C3AED?style=flat-square&labelColor=1E1B2E" alt="Claude Code">
  <img src="https://img.shields.io/badge/Cursor-ready-7C3AED?style=flat-square&labelColor=1E1B2E" alt="Cursor">
  <img src="https://img.shields.io/badge/Codex-ready-7C3AED?style=flat-square&labelColor=1E1B2E" alt="Codex">
  <img src="https://img.shields.io/badge/Gemini_CLI-ready-7C3AED?style=flat-square&labelColor=1E1B2E" alt="Gemini CLI">
  <img src="https://img.shields.io/badge/+15_agents-ready-22D3EE?style=flat-square&labelColor=1E1B2E" alt="15 more agents">
  <a href="https://github.com/runblob/agent-skills/stargazers"><img src="https://img.shields.io/github/stars/runblob/agent-skills?style=flat-square&color=8B5CF6&labelColor=1E1B2E" alt="GitHub stars"></a>
</p>

---

## Models, one endpoint

| Category | Models |
|---|---|
| 🖼️ **Image** | ![Nano Banana](https://img.shields.io/badge/Nano_Banana-7C3AED?style=flat-square) ![Nano Banana Pro](https://img.shields.io/badge/Nano_Banana_Pro-4C1D95?style=flat-square) ![ChatGPT Image](https://img.shields.io/badge/ChatGPT_Image-10A37F?style=flat-square) ![Kling Image](https://img.shields.io/badge/Kling_Image_(up_to_8K)-1F6FEB?style=flat-square) |
| 🎬 **Video** | ![Kling 4.0](https://img.shields.io/badge/Kling_4.0-1F6FEB?style=flat-square) ![Kling 4.0 Omni](https://img.shields.io/badge/Kling_4.0_Omni-0E7490?style=flat-square) ![Kling O1](https://img.shields.io/badge/Kling_O1-22D3EE?style=flat-square) ![Kling O3](https://img.shields.io/badge/Kling_O3-0891B2?style=flat-square) |

One API key, your own prices, failed generations refunded automatically.

## What's inside

| Part | What it gives you |
|---|---|
| 🧠 **[`runblob` skill](skills/runblob/SKILL.md)** | How your agent picks a model, generates through the Runblob MCP server, and writes integrations that never lose a result or pay twice |
| 🐍 **[Python client](skills/runblob/clients/python/runblob.py)** | Sync + async, retries with backoff and jitter, idempotency, waiting, parallel batches, typed errors, webhook parsing — one file, `httpx` only |
| 🟦 **[TypeScript client](skills/runblob/clients/typescript/runblob.ts)** | The same in zero-dependency TypeScript for Node, Bun, Deno and edge runtimes |
| 🏗️ **[Integration patterns](skills/runblob/references/integration-patterns.md)** | Architecture, webhooks vs polling, timeouts, throughput, cost control, observability, testing |
| 🧩 **[Framework recipes](skills/runblob/references/frameworks.md)** | FastAPI, Express, Next.js, Celery / BullMQ workers, S3 / R2 storage, Telegram bots |
| ✍️ **[Prompting guide](skills/runblob/references/prompting.md)** | Better images and videos, editing with references, avoiding content refusals |
| 📚 **References** | [API](skills/runblob/references/api.md) · [Models](skills/runblob/references/models.md) · [Errors](skills/runblob/references/errors.md) · [Examples](skills/runblob/examples) |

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

The skill writes code on its own. Connect the MCP server too, and your agent can generate directly with your
Runblob API key ([get one in the dashboard](https://runblob.io)):

```bash
claude mcp add --transport http runblob https://mcp.runblob.io/mcp --header "Authorization: Bearer sk-..."
```

<details>
<summary>Cursor, VS Code, Windsurf, Gemini CLI</summary>

**Cursor** — `~/.cursor/mcp.json`
```json
{"mcpServers": {"runblob": {"url": "https://mcp.runblob.io/mcp", "headers": {"Authorization": "Bearer sk-..."}}}}
```

**VS Code** — `.vscode/mcp.json`
```json
{"servers": {"runblob": {"type": "http", "url": "https://mcp.runblob.io/mcp", "headers": {"Authorization": "Bearer sk-..."}}}}
```

**Windsurf** — `mcp_config.json`
```json
{"mcpServers": {"runblob": {"serverUrl": "https://mcp.runblob.io/mcp", "headers": {"Authorization": "Bearer sk-..."}}}}
```

**Gemini CLI** — `settings.json`
```json
{"mcpServers": {"runblob": {"httpUrl": "https://mcp.runblob.io/mcp", "headers": {"Authorization": "Bearer sk-..."}}}}
```
</details>

MCP tools: `list_models` · `get_model` · `estimate_cost` · `get_balance` · `check_prompt` · `generate_image` ·
`generate_video` · `get_job` · `diagnose_integration`

## Ask your agent

> Generate a 16:9 hero banner of a glass rocket over a night city with Runblob Nano Banana Pro in 2K.

> Add Runblob image generation to this FastAPI service: webhooks, idempotent retries, store results in S3.

> Make a 10-second Kling video from this product photo, then tell me when it is ready.

> Check why my Runblob integration had failed tasks today and fix the code.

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

---

<p align="center">
  <img src="assets/logo.svg" width="40" alt="Runblob"><br>
  <sub><a href="https://runblob.io">runblob.io</a> · <a href="https://docs.runblob.io">docs</a> · MCP: <code>https://mcp.runblob.io/mcp</code></sub>
</p>
