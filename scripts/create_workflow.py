#!/usr/bin/env python3
"""n8n-workflow skill: save a workflow JSON file via the n8n public API.

Usage: python create_workflow.py <workflow.json> [--name N] [--active]

Base URL: N8N_URL env, else config.json in the skill dir, else
http://127.0.0.1:5678.
API key:  N8N_API_KEY env, else config.json.
Stdout: JSON report with status, workflow_id, inputs_needed, errors.
Exit codes: 0 saved, 1 failed/unreachable, 2 no API key. Stdlib only.
"""
import json
import os
import socket
import sys
import urllib.error
import urllib.request

DEFAULT_BASE = "http://127.0.0.1:5678"
PLACEHOLDERS = (
    "your_", "yourapi", "your api", "your-api", "fill_me", "fillme",
    "xxxx", "xxx", "your token", "yourtoken", "your-key", "youtoken",
    "<your", "{your", "paste your",
)
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_config():
    try:
        with open(os.path.join(SKILL_DIR, "config.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


CONFIG = load_config()
API_KEY = os.environ.get("N8N_API_KEY") or CONFIG.get("N8N_API_KEY") or ""


def http_json(url, data=None, method=None, timeout=15):
    headers = {
        "X-N8N-API-KEY": API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "n8n-workflow-skill/1.0",
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8") if data is not None else None,
        headers=headers,
        method=method or ("POST" if data is not None else "GET"),
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            return exc.code, (json.loads(raw) if raw else {"raw": raw})
        except json.JSONDecodeError:
            return exc.code, {"raw": raw}
    except Exception as exc:
        return 0, {"error": str(exc)}


def probe(host, port, timeout=1.2):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect((host, port))
        return True
    except Exception:
        return False


def resolve_base():
    explicit = (os.environ.get("N8N_URL") or CONFIG.get("N8N_URL") or DEFAULT_BASE).rstrip("/")
    host_port = explicit.split("://", 1)[-1].split("/", 1)[0]
    host, _, port_str = host_port.partition(":")
    try:
        port = int(port_str)
    except ValueError:
        port = 443 if explicit.startswith("https") else 80
    if probe(host, port):
        return explicit
    if explicit != DEFAULT_BASE:
        print("[n8n-workflow-skill] %s unreachable, trying %s" % (explicit, DEFAULT_BASE), file=sys.stderr)
    return DEFAULT_BASE.rstrip("/")


BASE_URL = resolve_base()


def scan_inputs(nodes):
    needs = []
    for node in nodes:
        node_name = node.get("name", "?")
        if node.get("credentials"):
            needs.append({
                "node": node_name,
                "field": "credentials",
                "action": "Create the missing credential and attach it to this node "
                          "(double-click the node, open the Credentials tab).",
            })

        def walk(value, trail=""):
            if isinstance(value, str):
                low = value.lower()
                if 0 < len(value) < 300 and any(tok in low for tok in PLACEHOLDERS):
                    needs.append({
                        "node": node_name,
                        "field": trail or "(node params)",
                        "action": "Replace placeholder %r with the real value." % value,
                    })
            elif isinstance(value, dict):
                for key, item in value.items():
                    walk(item, (trail + key) if not trail else trail + "." + key)
            elif isinstance(value, list):
                for idx, item in enumerate(value):
                    walk(item, ("%s[%d]" % (trail, idx)) if trail else str(idx))

        walk(node.get("parameters") or node.get("params") or {})
    seen = set()
    deduped = []
    for item in needs:
        key = (item["node"], item["field"], item["action"])
        if key not in seen:
            seen.add(key)
            deduped.append(item)
    return deduped


def emit(report, code=None):
    print(json.dumps(report))
    if code is None:
        code = 0 if report.get("status") in ("ok", "partial") else 1
    sys.exit(code)


def main():
    args = sys.argv[1:]
    path = None
    override_name = None
    active = False
    while args:
        arg = args.pop(0)
        if arg == "--name" and args:
            override_name = args.pop(0)
        elif arg == "--active":
            active = True
        elif path is None:
            path = arg
        else:
            emit({"status": "error", "error": "Unexpected argument: %s" % arg})
    if not path:
        emit({"status": "error", "error": "Usage: create_workflow.py <workflow.json> [--name N] [--active]"})
    if not os.path.exists(path):
        emit({"status": "error", "error": "File not found: %s" % path})
    try:
        with open(path, encoding="utf-8") as fh:
            wf = json.load(fh)
    except json.JSONDecodeError as exc:
        emit({"status": "error", "error": "Invalid JSON in %s: %s" % (path, exc)})

    if not API_KEY:
        emit({
            "status": "error",
            "error": "NO_API_KEY",
            "hint": "Open n8n editor, click your avatar (top right) > n8n API > "
                    "New API Token, copy it, then either set env var N8N_API_KEY or "
                    'put {"N8N_API_KEY": "<token>"} in config.json inside the skill '
                    "folder, and re-run this command.",
        }, code=2)

    payloads = [wf] if "nodes" in wf else (wf.get("workflows") or [wf])
    all_nodes = wf.get("nodes") or [n for p in payloads for n in p.get("nodes", [])]
    created = []
    errors = []
    for payload in payloads:
        payload = json.loads(json.dumps(payload))
        for stale in ("id", "createdAt", "updatedAt", "versionId", "active"):
            payload.pop(stale, None)
        if "settings" not in payload:
            payload["settings"] = {}
        if override_name and len(payloads) == 1:
            payload["name"] = override_name
        status, body = http_json(BASE_URL + "/api/v1/workflows", data=payload, method="POST")
        if status in (200, 201):
            created.append({"workflow_id": body.get("id"), "name": body.get("name"),
                            "active": bool(body.get("active"))})
        elif status == 401:
            emit({"status": "error",
                  "error": "n8n rejected the API key (HTTP 401). Generate a fresh "
                           "token in the editor (avatar > n8n API) and re-run.",
                  "created": created, "errors": errors})
        else:
            errors.append({"http": status, "response": body})

    report = {
        "status": "ok" if created and not errors else ("partial" if created else "error"),
        "workflow_id": created[0]["workflow_id"] if created else None,
        "name": created[0]["name"] if created else None,
        "active": created[0]["active"] if created else False,
        "created": created,
        "errors": errors,
        "inputs_needed": scan_inputs(all_nodes),
        "n8n_url": BASE_URL,
    }
    emit(report)


if __name__ == "__main__":
    main()