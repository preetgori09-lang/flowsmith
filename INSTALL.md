# flowsmith skill — install & usage

An AI-agent skill (OpenCode / Claude Code / any SKILL.md-compatible harness)
that builds n8n workflows from a plain-English request: it makes sure a local
n8n server is running, designs the workflow as JSON, saves it through n8n's
public API, and tells you exactly what to fill in afterwards (API keys,
tokens, chat IDs, credentials).

## What's inside

```
flowsmith/
  SKILL.md                 # the skill itself (agent instructions)
  scripts/create_workflow.py   # saves a workflow JSON via the API (stdlib only)
  examples/webhook_to_llm.json # reference workflow to copy patterns from
  config.json              # you create this: N8N_URL + N8N_API_KEY
  INSTALL.md               # this file
```

## Install (per machine)

1. **Node.js 18+** and **n8n** installed globally:
   ```
   npm install -g n8n
   ```
   (skip if `n8n --version` already works).
2. **Python 3** on PATH (only stdlib is used).
3. Copy this folder into your agent's skills directory:
   - OpenCode:  `%USERPROFILE%\.config\opencode\skill\flowsmith` (Windows)
     or `~/.config/opencode/skill/flowsmith` (Linux/macOS)
   - Claude Code: `~/.claude/skills/flowsmith`
   - Cursor / other: anywhere, as long as the harness reads that folder's
     `SKILL.md` files (some read a project-local `.agents/skills` too).
4. **One-time API token** (the script needs it to save workflows):
   - Start n8n once: `n8n start`, open `http://localhost:5678`, sign in.
   - Click your avatar (top right) → **n8n API** → **New API Token** → copy.
   - Create `config.json` inside the skill folder:
     ```json
     { "N8N_URL": "http://127.0.0.1:5678", "N8N_API_KEY": "your-token-here" }
     ```
   - Or export env vars `N8N_API_KEY` (and optionally `N8N_URL`) instead.

## Use it

Just ask your agent, in any project folder:

> "Make me an n8n workflow that hits OpenWeather on a cron, and if the temp
>  is above 35°C, tells me on Telegram."

The agent will:
1. Start n8n in the terminal if it's not running (background process).
2. Generate the workflow JSON from your description (secrets left as
   `YOUR_...` placeholders).
3. Save it via `scripts/create_workflow.py` → n8n public API.
4. Reply with the workflow link and a checklist of everything you still need
   to fill in (API keys, credentials, chat IDs, webhook URL to trigger).

## Run the saver directly (no agent needed)

```
python scripts/create_workflow.py <workflow.json> [--name "Nice Name"] [--active]
```

- Input: n8n export-format JSON (`{"name", "nodes", "connections"}`), or an
  import folder `{"workflows": [...]}`.
- Output (stdout): one JSON report — `status`, `workflow_id`, `name`,
  `active`, `inputs_needed` (things you must fill in), `errors`.
- Exit codes: `0` saved · `1` failed · `2` no API key.
- Env overrides: `N8N_URL`, `N8N_API_KEY` (override `config.json`).

## Notes & safety

- The skill never writes real secrets into workflows; anything external is a
  visible placeholder you replace in the n8n editor.
- Workflows are saved **inactive** unless you ask to activate them.
- The saved workflow is n8n-managed (in its database); the JSON file the
  agent wrote to temp is just staging and can be deleted.
- If you run n8n on a custom port, put it in `config.json` as
  `N8N_URL` (e.g. `http://127.0.0.1:5679`).
