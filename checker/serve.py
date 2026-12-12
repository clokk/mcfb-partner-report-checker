"""Serve the checker page live: every load pulls the latest from Airtable.

    uv run python serve.py [--host 127.0.0.1] [--port 8767]

Opening or refreshing the page reads Airtable (read-only), reruns checks.sql
and shows the result. The page also refreshes itself every 30 seconds.
If Airtable can't be reached, it shows the last good pull and says so.
No login yet: keep it on 127.0.0.1 or a private network.
"""

import argparse
import csv
import io
import json
import re
import importlib
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pathlib import Path

import fetch
import page
import run

HERE_DIR = Path(__file__).parent
CACHE_SECONDS = 10
REFRESH_SECONDS = 30

lock = threading.Lock()
cache = {"at": 0.0, "page": None}
last_pull = {"at": None}


def banner(text, ok):
    cls = "live" if ok else "live err"
    return f'<div class="{cls}"><i></i>{text}</div>'


def current_page():
    with lock:
        if cache["page"] and time.time() - cache["at"] < CACHE_SECONDS:
            return cache["page"]
        now = datetime.now().strftime("%-I:%M:%S %p")
        try:
            counts = fetch.fetch_all()
            last_pull["at"] = now
            note = banner(f"<b>Live from Airtable</b><br>Pulled {now}<br>Updates when Airtable changes", ok=True)
        except Exception as e:  # network, auth or a changed field: show the last good pull
            when = last_pull["at"] or "an earlier run"
            note = banner(f"<b>Airtable unreachable</b><br>{now} · showing pull from {when}<br>{type(e).__name__}", ok=False)
        importlib.reload(page)  # pick up layout edits without a restart
        importlib.reload(run)
        stamp = {"input": ""}
        try:
            _, stamp, html_page = run.build_page(use_pack=False, label="Airtable (live, read-only)", banner=note)
        except SystemExit as e:
            html_page = f"<!DOCTYPE html><title>Checker</title><p>{e}</p>"
        cache.update(at=time.time(), page=html_page, stamp=stamp["input"])
        return html_page


ALLOWED = {"ok", "fixed", "fine", "cleared"}
LOG_FIELDS = ["at", "by", "report_id", "partner_id", "check_id", "decision", "evidence", "input_stamp"]


def record_decision(d):
    """Append one decision to the checker's own log. Never touches Airtable."""
    if d.get("decision") not in ALLOWED or not re.fullmatch(r"R\d{3,8}", str(d.get("report_id", ""))) \
            or not re.fullmatch(r"[a-z_]{3,40}", str(d.get("check_id", ""))):
        raise ValueError("bad decision")
    entry = {k: str(d.get(k, ""))[:200] for k in LOG_FIELDS}
    entry["at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with lock:
        with open(run.DECISIONS_LOG, "a") as f:
            f.write(json.dumps(entry) + "\n")
        cache["page"] = None  # the next load shows the decision


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/decide":
            self.send_error(404)
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            record_decision(json.loads(self.rfile.read(min(n, 4096))))
        except (ValueError, json.JSONDecodeError):
            self.send_error(400)
            return
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if self.path == "/stamp":  # cheap check the page polls; reloads only when the data changed
            current_page()
            body = cache.get("stamp", "").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.split("?")[0] in ("/deck", "/deck.html"):
            body = (HERE_DIR.parent / "presentation" / "deck.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/decisions.csv":
            buf = io.StringIO()
            w = csv.DictWriter(buf, fieldnames=LOG_FIELDS)
            w.writeheader()
            w.writerows(run.read_decisions())
            body = buf.getvalue().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="decisions.csv"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.split("?")[0] not in ("/", "/index.html", "/report-2026-11.html"):
            self.send_error(404)
            return
        body = current_page().encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} {fmt % args}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8767)
    a = ap.parse_args()
    print(f"Serving http://{a.host}:{a.port}/", flush=True)
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
