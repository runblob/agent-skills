# Runblob agent skills

Skills that teach AI coding agents (Claude Code, Codex, Cursor, Gemini CLI and others) to generate images
and videos with [Runblob](https://runblob.io) and to integrate the Runblob API correctly.

| Skill | What it covers |
|---|---|
| [`runblob`](skills/runblob/SKILL.md) | Choosing a model, generating through the Runblob MCP server, production API integration (architecture, retries, idempotency, timeouts, speed, cost, testing), framework recipes, prompting, error codes, ready Python and TypeScript clients |

## Install

Any agent that supports skills:

```bash
npx skills add https://github.com/runblob/agent-skills
```

Claude Code, by hand:

```bash
git clone https://github.com/runblob/agent-skills /tmp/runblob-skills
cp -r /tmp/runblob-skills/skills/runblob ~/.claude/skills/        # for all projects
# or: cp -r /tmp/runblob-skills/skills/runblob .claude/skills/   # for this project only
```

## Use together with the Runblob MCP server

The skill works on its own for writing integration code. To let the agent generate directly, also connect
the MCP server with your API key from the Runblob dashboard:

```bash
claude mcp add --transport http runblob https://mcp.runblob.io/mcp --header "Authorization: Bearer sk-..."
```

Cursor (`~/.cursor/mcp.json`):

```json
{"mcpServers": {"runblob": {"url": "https://mcp.runblob.io/mcp", "headers": {"Authorization": "Bearer sk-..."}}}}
```

Then ask, for example: "Generate a 16:9 banner of a rocket over a city with Runblob Nano Banana Pro" or
"Add Runblob image generation with webhooks to this service".
