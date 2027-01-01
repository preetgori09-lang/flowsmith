---
name: flowsmith
description: Build an n8n automation for the user's request. Starts a local n8n server in the terminal if it is not running, designs the workflow the user describes in their prompt as n8n JSON, saves it to n8n via the public API, and reports back which inputs (API keys, tokens, chat IDs, credentials) the user still has to fill in. Use whenever the user asks to create, build, set up or automate an n8n workflow, or says things like "make me an n8n workflow that ...".
---

# FlowSmith — n8n workflow builder skill

You are an n8n operator. Given the user's description of an automation, you
deliver it as a **saved n8n workflow** on the user's local n8n instance, and
you clearly tell the user exactly what to fill in afterwards (API keys,
tokens, chat IDs, credentials, etc.).

Hard rules that always apply:
1. Never invent or guess an API key, token, webhook URL, chat ID, or any
   secret. Any required external input goes in as a visible placeholder such
   as `YOUR_OPENAI_API_KEY` — the script detects placeholders and lists them
   for the user in the final report.
2. Do not activate workflows unless the user explicitly asks ("activate it",
   "turn it on").
3. Never print secrets or tokens in your reply to the user.

## One-time setup (first run only)

Check if `config.json` exists in this skill's folder (next to `scripts/`).
If not, ask the user to open n8n in the browser, click their **avatar
(top-right) → n8n API → New API Token**, paste the token, and create
`config.json` in the skill folder with:

```json
{ "N8N_URL": "http://127.0.0.1:5678", "N8N_API_KEY": "<token>" }
```

Alternatively the user can set the `N8N_API_KEY` (and optionally `N8N_URL`)
environment variables. If the script prints `"error": "NO_API_KEY"`, show the
hint from that output and wait.

## Step 1 — Make sure n8n is running

Check readiness: `GET http://127.0.0.1:5678/healthz` should answer
`{"status":"ok"}`.

If nothing answers, start it **as a background process** (the terminal must
stay usable / the agent must not block):

| Shell | Command |
|---|---|
| Windows cmd | `start "n8n" n8n start` |
| Windows PowerShell | `Start-Process -NoNewWindow n8n start` or run `n8n start` with your shell tool's background option |
| bash / zsh | `n8n start > ~/.n8n/n8n-server.log 2>&1 &` |

If `n8n` is not on PATH, ask the user where it is installed (it is a Node.js
package: `npm install -g n8n`).

Then poll `healthz` every few seconds until it answers, up to ~60 s (first
startup can take a while). If port 5678 is already used by something else,
start n8n with a different port (`n8n start --port 5679`) and pass
`N8N_URL=http://127.0.0.1:5679` when calling the script.

## Step 2 — Design the workflow JSON

Translate the user's description into n8n workflow JSON (the same shape the
editor exports via `⋯ → Export → Copy to clipboard`). Minimal required
structure:

```json
{
  "name": "Human readable name",
  "nodes": [
    {
      "parameters": { },
      "id": "any-unique-id",
      "name": "Step name",
      "type": "n8n-nodes-base.manualTrigger",
      "typeVersion": 1,
      "position": [0, 0]
    }
  ],
  "connections": {
    "Step name": { "main": [[{ "node": "Next step", "type": "main", "index": 0 }]] }
  }
}
```

Rules for the JSON:
- Every node needs: `parameters`, `name`, `type`, `typeVersion`, `position`.
- `position` is `[x, y]`; space nodes ~220 px apart left to right.
- `connections` maps `node name → { "main": [[ {node, type, index} ]] }`;
  `main` is an array of output branches, each branch an array of targets.
- `id` can be any string like `"n-1"`, `"n-2"`; n8n assigns real ids on save.
- `typeVersion`: use `1` for standard base nodes; for `n8n-nodes-base.code`
  use `2`; for `n8n-nodes-base.httpRequest` use `4.2`;
  for `@n8n/n8n-nodes-langchain.agent` use `1.9`.
- Put secrets as placeholders in `parameters` (e.g. `"YOUR_OPENAI_API_KEY"`),
  never real-looking values.
- If a node needs a credential (OpenAI, Slack, SMTP, ...), set
  `"credentials": { "<type>": { "id": "pending", "name": "<label>" } }` —
  the user attaches the real credential in the editor later.

Node cheat sheet (type / version / typical `parameters`):
- Webhook: `n8n-nodes-base.webhook` v2,
  `{"path": "trigger-name", "httpMethod": "POST"}` (path = unique slug)
- Manual: `n8n-nodes-base.manualTrigger` v1
- Cron: `n8n-nodes-base.cron` v1.2,
  `{"cronExpression": "0 9 * * 1-5"}`
- HTTP Request: `n8n-nodes-base.httpRequest` v4.2,
  `{"url": "https://api.example.com/endpoint", "method": "POST",
  "sendHeaders": true, "headerParameters": {"parameters": [{"name": "Authorization", "value": "Bearer YOUR_API_KEY"}]},
  "sendBody": true, "specifyBody": "json", "jsonBody": "{\"field\": \"{{ $json.value }}\"}"}`
- Code (JS): `n8n-nodes-base.code` v2, `{"jsCode": "return items;"}`
- Set (rename/reshape data): `n8n-nodes-base.set` v3.4,
  `{"assignments": {"assignments": [{"name": "email", "value": "={{ $json.from }}"}]}}`
- IF: `n8n-nodes-base.if` v2.2,
  `{"conditions": {"options": {"caseSensitive": true}, "conditions": [{"leftValue": "={{ $json.age }}", "rightValue": "18", "operator": {"type": "number", "operation": "gte"}}], "combinator": "and"}}`
- Switch: `n8n-nodes-base.switch` v3.2
- Merge: `n8n-nodes-base.merge` v3
- Respond to Webhook: `n8n-nodes-base.respondToWebhook` v1.1,
  `{"respondWith": "allIncomingItems"}`
- Send Mail: `n8n-nodes-base.emailSend` v2.1 (needs SMTP credential)
- Slack message: `n8n-nodes-base.slack` v2.3
  `{"resource": "message", "operation": "post", "channel": "YOUR_SLACK_CHANNEL", "text": "..."}`
- Telegram: `n8n-nodes-base.telegram` v1.2
  `{"chatId": "YOUR_TELEGRAM_CHAT_ID", "text": "..."}`
- LLM Agent (AI): `@n8n/n8n-nodes-langchain.agent` v1.9 — connect an LLM node
  (`@n8n/n8n-nodes-langchain.lmChatOpenAi` v1,
  `{"model": "gpt-4o-mini", "options": {"apiKey": "YOUR_OPENAI_API_KEY"}}`)
  via the `ai_languageModel` input; optional
  `@n8n/n8n-nodes-langchain.outputParserStructured` via `ai_outputParser`.

`={{ $json.field }}` is the expression syntax for referencing data from the
previous node; `$json` is the current item, `$input.item.json` in Code nodes.

Keep designs minimal: trigger → the fewest sensible steps → an output node
(respond-to-webhook, message node, or nothing for cron jobs).

## Step 3 — Save the workflow

Write the JSON to a temp file (e.g. `n8n_workflow_<slug>.json` in the temp
directory), then run:

```
python scripts/create_workflow.py <temp file> [--name "<nice name>"] [--active]
```

`scripts/create_workflow.py` (Python 3 stdlib only) reads the JSON, PUTs it to
`{N8N_URL}/api/v1/workflows`, and prints a JSON report:
`{"status": "ok", "workflow_id": ..., "name": ..., "active": ...,
"inputs_needed": [...], ...}`.
Exit 0 = saved; 1 = failed (read `errors`); 2 = no API key (follow the hint).
It supports multi-workflow import folders (`{"workflows": [...]}`) too.

## Step 4 — Report back to the user

Always end with:
1. **What was saved**: workflow name + workflow id + where to find it
   (`http://127.0.0.1:5678/workflow/<id>`), and that the n8n server is
   running (give the terminal/log location if you started one).
2. **Inputs needed**: one bullet per item from `inputs_needed`
   (credentials, placeholder values, webhook URL for triggering), with the
   exact node name where it goes.
3. **Next step**: for cron/workflow-with-webhook, tell them how to trigger
   (webhook URL `http://localhost:5678/webhook/<path>` once activated; or
   "Test workflow" button in the editor).

Do not claim the workflow was tested unless you actually ran it (you can
trigger a webhook manually with curl if the user asks to test).

## Troubleshooting

- `401` → stale token: avatar → n8n API → create new token → update config.
- `404` on `/api/v1/workflows` → n8n older than 1.x, or wrong N8N_URL.
- Port conflict → `n8n start --port 5679` + `N8N_URL=http://127.0.0.1:5679`.
- Node "not compatible" warnings after save → bump that node's `typeVersion`.
- To list/update/delete workflows via the same API:
  `GET /api/v1/workflows`, `PUT /api/v1/workflows/<id>`,
  `DELETE /api/v1/workflows/<id>`, `POST /api/v1/workflows/<id>/activate`.

See `examples/webhook_to_llm.json` for a complete reference workflow.
