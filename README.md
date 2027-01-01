<div align="center">

<img src="assets/banner.svg" alt="FlowSmith — plain English in, automations out" width="100%" />

# ⚒️ FlowSmith

### Turn "make me an n8n workflow that…" into a **saved, working workflow** — from any AI agent.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/agent-skill-7c5cff?logo=openai&logoColor=white)](#-install-in-your-agent)
[![n8n 1.123 tested](https://img.shields.io/badge/n8n-1.123%20tested-EA4B71?logo=n8n&logoColor=white)](https://n8n.io)
[![Python stdlib only](https://img.shields.io/badge/python-stdlib%20only-3776ab?logo=python&logoColor=white)](scripts/create_workflow.py)
[![No pip installs](https://img.shields.io/badge/pip%20requires-none-2ea44f)](#-how-it-works)

**OpenCode · Claude Code · Codex CLI · Cursor · Gemini CLI · any agent that reads `SKILL.md`**

</div>

---

## 🤔 What is this?

FlowSmith is a **skill** (a folder of agent instructions + one tiny script) you drop into any
AI coding agent. After that, whenever you say something like:

> 💬 *"Build me an n8n workflow that checks Hacker News every morning and emails me the top AI stories"*

…the agent will:

1. 🖥️ **Start your local n8n server** from the terminal if it isn't already running
2. 🧩 **Design the workflow** you described as valid n8n JSON
3. 📮 **Save it into n8n** through the public API — it shows up in your instance, ready to open
4. 🧾 **Tell you exactly what to fill in** — which node needs which API key, token, chat ID or
   credential. It *never* invents secrets; every unknown value is a visible `YOUR_API_KEY` placeholder.

No MCP server, no browser automation, no cloud service. 🙌

## 🗺️ How it works

```mermaid
flowchart LR
    U["💬 Your prompt"] --> A["🤖 Agent reads SKILL.md"]
    A --> S{"n8n running?"}
    S -- "no" --> B["▶️ n8n start (background)"]
    B --> H["🩺 poll /healthz"]
    S -- "yes" --> H
    H --> J["🧩 Agent writes workflow JSON<br/>(secrets = placeholders)"]
    J --> API["📮 scripts/create_workflow.py<br/>PUT /api/v1/workflows"]
    API --> R["🧾 Report: workflow id<br/>+ inputs you still need"]
    R --> YOU["🙋 You paste API keys<br/>in the n8n editor"]
```

The heavy lifting is a [SKILL.md](SKILL.md) prompt-playbook (node cheat-sheet, JSON rules,
report format) plus [scripts/create_workflow.py](scripts/create_workflow.py) — a ~200-line,
**stdlib-only** Python script that saves JSON via the n8n API and scans it to build your
fill-in checklist.

## 📦 Install in your agent

```bash
# clone the repo where your agent looks for skills
git clone https://github.com/preetgori09-lang/flowsmith.git
```

| Agent | Copy `flowsmith/` to |
|---|---|
| 🦙 **OpenCode** | `~/.config/opencode/skill/flowsmith` |
| 🟣 **Claude Code** | `~/.claude/skills/flowsmith` |
| ✨ **Codex CLI / Cursor / other** | any folder whose `SKILL.md` files the harness loads |

**One-time setup** (2 minutes, [details](INSTALL.md)):

1. `npm install -g n8n` (if you don't run n8n yet) and Python 3 on PATH
2. In the n8n editor: **avatar → n8n API → New API Token**
3. Create `flowsmith/config.json`:
   ```json
   { "N8N_URL": "http://127.0.0.1:5678", "N8N_API_KEY": "your-token" }
   ```
   *(env vars `N8N_API_KEY` / `N8N_URL` work too — and `config.json` is gitignored 🙲)*

## 🎬 Try it

Ask your agent anything like:

| You say | You get |
|---|---|
| *"n8n workflow: when a Stripe payment succeeds, post to Slack"* | Webhook → IF → Slack workflow, saved + a list: *"create a Slack credential on node 'Post to Slack'"* |
| *"Scrape prices daily and sheet them"* | Cron → HTTP Request → Code → Google Sheets, saved inactive |
| *"AI agent behind a webhook that answers questions"* | Webhook → LangChain Agent → Respond (see [examples/webhook_to_llm.json](examples/webhook_to_llm.json)) |

The agent finishes with a link like `http://localhost:5678/workflow/<id>` and a checklist of
every key/credential to paste. Open, paste, activate. 🚀

## 🧰 Run the saver directly

```bash
python scripts/create_workflow.py my_workflow.json --name "Morning digest"   # save
python scripts/create_workflow.py my_workflow.json --active                  # save + activate
```

Prints one JSON report (`status`, `workflow_id`, `inputs_needed`, `errors`).
Exit codes: `0` saved · `1` failed · `2` no API key. Works on Windows, macOS, Linux.

## 🔐 Safety by design

- 🚫 Never writes real secrets — unknown inputs become obvious `YOUR_...` placeholders
- 💤 Saves workflows **inactive** unless you explicitly ask to activate
- 🗝️ Your n8n API token stays local (`config.json`, gitignored) — nothing phones home
- 🧯 Placeholder + credential scanning means nothing is silently broken: you get told what's missing

## 🗂️ Repo layout

```
flowsmith/
├── SKILL.md                      # ⭐ the skill: full agent playbook
├── INSTALL.md                    # per-machine setup + usage
├── scripts/create_workflow.py    # 📮 n8n API saver + input scanner
└── examples/webhook_to_llm.json  # 🧩 reference workflow
```

## 🙏 Credits & links

Built as a portable [Agent Skill](https://github.com/anthropics/skills) · [n8n docs](https://docs.n8n.io) ·
[MIT licensed](LICENSE) · ⭐ if it saved you a click in the n8n editor

## 📜 License

MIT — do whatever, attribution appreciated.
