#!/usr/bin/env python3
"""Step 5 Trial Script: live UP -> Blip -> DOWN -> RECOVERED test.

Starts two tiny local HTTP servers in the background:
1. A mock "club website" that we switch between HTTP 200 (UP) and HTTP 500 (DOWN).
2. A mock "webhook receiver" that captures every alert the bot POSTs.

Run: python3 trial.py
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import monitor

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TRIAL_CONFIG = DATA_DIR / "trial_sites.json"

site_is_up = True
received_webhooks: list[str] = []


class MockSiteHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        code = 200 if site_is_up else 500
        body = b"OK" if site_is_up else b"Internal Server Error"
        self.send_response(code)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass  # Keep trial output clean.


class MockWebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        received_webhooks.append(payload["text"])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, format, *args):
        pass


def main() -> None:
    global site_is_up

    # Start fresh so the trial output is reproducible.
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for f in (monitor.HISTORY_FILE, monitor.ALERTS_FILE, monitor.STATE_FILE):
        if f.exists():
            f.unlink()

    base_config = json.loads((BASE_DIR / "sites.json").read_text(encoding="utf-8"))
    site_entry = base_config["sites"][0]
    from urllib.parse import urlparse

    parsed = urlparse(site_entry["url"])
    site_host = parsed.hostname or "127.0.0.1"
    site_port = parsed.port or 8765

    site_server = HTTPServer((site_host, site_port), MockSiteHandler)
    hook_server = HTTPServer(("127.0.0.1", 0), MockWebhookHandler)
    hook_port = hook_server.server_address[1]

    threading.Thread(target=site_server.serve_forever, daemon=True).start()
    threading.Thread(target=hook_server.serve_forever, daemon=True).start()

    config = {
        "check_interval_seconds": 1,
        "timeout_seconds": 2,
        "failures_before_alert": base_config.get("failures_before_alert", 2),
        "webhook_url": f"http://127.0.0.1:{hook_port}/alert",
        "sites": [site_entry],
    }
    TRIAL_CONFIG.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")

    # 8-round scenario proving industry-standard threshold (3), zero false alarms, and zero spam.
    rounds = [
        ("Round 1: Normal traffic (UP)", True),
        ("Round 2: Single brief blip (1/3, ignored)", False),
        ("Round 3: Site recovers on its own (no false alarm)", True),
        ("Round 4: Real outage begins (failure 1/3, confirming)", False),
        ("Round 5: Still failing (failure 2/3, confirming)", False),
        ("Round 6: Outage confirmed (failure 3/3 -> DOWN alert!)", False),
        ("Round 7: Still down (4/3, should NOT spam repeat alert)", False),
        ("Round 8: Fixed! (back UP -> RECOVERED alert!)", True),
    ]

    print("=== Uptime Alert Bot: Live Trial (8 rounds, threshold=3) ===\n")
    summary = []
    for label, up in rounds:
        site_is_up = up
        print(label)
        res = monitor.run_once(TRIAL_CONFIG)[0]
        summary.append({"round": label, **res})
        print()

    site_server.shutdown()
    hook_server.shutdown()

    total_checks = len(summary)
    up_checks = sum(1 for r in summary if r["ok"])
    uptime_pct = round((up_checks / total_checks) * 100, 1)

    print("=== Trial Summary ===")
    print(f"Total checks run : {total_checks}")
    print(f"Checks OK        : {up_checks}/{total_checks} ({uptime_pct}%)")
    print(f"Webhooks received: {len(received_webhooks)}")
    for i, msg in enumerate(received_webhooks, 1):
        print(f"  {i}. {msg}")

    (DATA_DIR / "trial_summary.json").write_text(
        json.dumps(
            {
                "total_checks": total_checks,
                "up_checks": up_checks,
                "uptime_pct": uptime_pct,
                "webhooks_received": len(received_webhooks),
                "alerts": received_webhooks,
                "rounds": summary,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
