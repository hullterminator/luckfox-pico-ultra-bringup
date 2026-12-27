# Omnirush <-> Antigravity Mutual Communication Spec

Goal: Build a lightweight, zero-secret mutual communication bridge inside `~/luckfox_build/omnirush_status/` so **Omnirush** (on `192.168.1.46`) and **Antigravity** (via Coworking SSH on the Windows host) can exchange structured progress updates and instructions cleanly.

## Directory Layout
- `status.jsonl` — append-only event log (one JSON object per line):
  ```json
  {"ts":"2026-12-27T16:30:00Z","sender":"omnirush","task":"B","state":"in_progress|blocked|done|error","summary":"...","needs_user":false,"artifacts":[],"next_action":"..."}
  ```
- `latest.json` — atomically overwritten snapshot of the latest state (write to `.tmp`, then `mv`).
- `inbox.jsonl` — append-only commands/answers sent from Antigravity back to Omnirush:
  ```json
  {"ts":"2026-12-27T16:31:00Z","sender":"antigravity","reply_to":"<event_ts_or_task>","action":"proceed|pause|answer","message":"..."}
  ```
- `bridge.py` — tiny Python 3 CLI (stdlib only) with subcommands:
  - `python3 bridge.py post --sender omnirush --task B --state done --summary "..."`
  - `python3 bridge.py read-latest`
  - `python3 bridge.py inbox --unread`
  - `python3 bridge.py reply --action proceed --message "..."`
  - Optional: lightweight read-only HTTP status endpoint (`127.0.0.1` only, no secrets, no arbitrary shell exec).

## Constraints
- Stdlib Python 3 only (no external pip dependencies).
- Atomic writes for `latest.json` and cursor tracking.
- Never store passwords, SSH keys, or GitHub tokens in any status or inbox file.
