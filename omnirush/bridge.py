#!/usr/bin/env python3
"""Lightweight stdlib-only mutual status/inbox bridge for Omnirush <-> Antigravity."""
import argparse
import json
import os
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATUS_LOG = os.path.join(BASE_DIR, "status.jsonl")
LATEST_FILE = os.path.join(BASE_DIR, "latest.json")
INBOX_LOG = os.path.join(BASE_DIR, "inbox.jsonl")
CURSOR_FILE = os.path.join(BASE_DIR, ".inbox_cursor")


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def atomic_write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def append_jsonl(path, obj):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj) + "\n")


def cmd_post(args):
    ev = {
        "ts": utc_now(),
        "sender": args.sender,
        "task": args.task,
        "state": args.state,
        "summary": args.summary,
        "needs_user": args.needs_user,
        "artifacts": args.artifact or [],
        "next_action": args.next_action or "",
    }
    append_jsonl(STATUS_LOG, ev)
    atomic_write_json(LATEST_FILE, ev)
    print(json.dumps(ev, indent=2))


def cmd_read_latest(_args):
    if not os.path.exists(LATEST_FILE):
        print("{}")
        return
    with open(LATEST_FILE, "r", encoding="utf-8") as fh:
        print(fh.read().strip())


def cmd_reply(args):
    msg = {
        "ts": utc_now(),
        "sender": args.sender,
        "reply_to": args.reply_to or "",
        "action": args.action,
        "message": args.message,
    }
    append_jsonl(INBOX_LOG, msg)
    print(json.dumps(msg, indent=2))


def cmd_inbox(args):
    if not os.path.exists(INBOX_LOG):
        print("[]")
        return
    with open(INBOX_LOG, "r", encoding="utf-8") as fh:
        lines = [ln.strip() for ln in fh if ln.strip()]
    start = 0
    if args.unread and os.path.exists(CURSOR_FILE):
        try:
            start = int(open(CURSOR_FILE, "r", encoding="utf-8").read().strip())
        except ValueError:
            start = 0
    items = [json.loads(ln) for ln in lines[start:]]
    if args.unread:
        with open(CURSOR_FILE, "w", encoding="utf-8") as fh:
            fh.write(str(len(lines)))
    print(json.dumps(items, indent=2))


def main():
    p = argparse.ArgumentParser(description="Omnirush <-> Antigravity status bridge")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("post")
    sp.add_argument("--sender", default="omnirush")
    sp.add_argument("--task", required=True)
    sp.add_argument("--state", required=True, choices=["in_progress", "blocked", "done", "error"])
    sp.add_argument("--summary", required=True)
    sp.add_argument("--needs-user", action="store_true")
    sp.add_argument("--artifact", action="append")
    sp.add_argument("--next-action", default="")
    sp.set_defaults(func=cmd_post)

    sl = sub.add_parser("read-latest")
    sl.set_defaults(func=cmd_read_latest)

    sr = sub.add_parser("reply")
    sr.add_argument("--sender", default="antigravity")
    sr.add_argument("--reply-to", default="")
    sr.add_argument("--action", default="proceed", choices=["proceed", "pause", "answer"])
    sr.add_argument("--message", required=True)
    sr.set_defaults(func=cmd_reply)

    si = sub.add_parser("inbox")
    si.add_argument("--unread", action="store_true")
    si.set_defaults(func=cmd_inbox)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
