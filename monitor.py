#!/usr/bin/env python3
"""Simple Uptime Alert Bot (#30).

How it works (3 steps):
1. Check each website in sites.json using a plain HTTP GET request.
2. Track consecutive failures so one random blip doesn't trigger a false alarm.
3. Alert when a site goes DOWN (after N failures in a row) and when it RECOVERS.

Zero external dependencies: uses only the Python 3 standard library.
"""

from __future__ import annotations

import csv
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
HISTORY_FILE = DATA_DIR / "history.csv"
ALERTS_FILE = DATA_DIR / "alerts.log"
STATE_FILE = DATA_DIR / "state.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def log_history(name: str, url: str, ok: bool, status: str, latency_ms: int, error: str) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    write_header = not HISTORY_FILE.exists()
    with HISTORY_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(["timestamp", "name", "url", "ok", "status", "latency_ms", "error"])
        writer.writerow([now_iso(), name, url, ok, status, latency_ms, error])


def send_alert(message: str, webhook_url: str = "") -> None:
    """Print alert, append to data/alerts.log, and optionally POST to a webhook."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    line = f"[{now_iso()}] {message}"
    print(f"  ALERT -> {line}")
    with ALERTS_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")

    if webhook_url:
        # Works with Discord or any generic JSON webhook receiver.
        payload = json.dumps({"text": line, "content": line}).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5):
                pass
        except Exception as exc:
            print(f"  (webhook send failed: {exc})")


def check_site(url: str, timeout: int) -> tuple[bool, str, int, str]:
    """Return (ok, status_code, latency_ms, error_message)."""
    start = time.perf_counter()
    req = urllib.request.Request(url, headers={"User-Agent": "SimpleUptimeBot/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            latency_ms = int((time.perf_counter() - start) * 1000)
            ok = 200 <= resp.status < 400
            return ok, str(resp.status), latency_ms, "" if ok else f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return False, str(exc.code), latency_ms, f"HTTP {exc.code}"
    except Exception as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        return False, "ERR", latency_ms, str(exc)


def run_once(config_path: Path) -> list[dict]:
    """Run one check cycle across all configured sites."""
    config = load_json(config_path, {})
    timeout = int(config.get("timeout_seconds", 5))
    threshold = int(config.get("failures_before_alert", 3))
    webhook_url = config.get("webhook_url", "")
    sites = config.get("sites", [])

    state = load_json(STATE_FILE, {})
    results = []

    for site in sites:
        name = site["name"]
        url = site["url"]
        owner = site.get("owner", "Owner")

        ok, status, latency_ms, error = check_site(url, timeout)
        log_history(name, url, ok, status, latency_ms, error)

        prev = state.get(url, {"status": "UP", "consecutive_failures": 0})
        prev_status = prev["status"]
        failures = prev["consecutive_failures"]

        alert_sent = None
        if ok:
            failures = 0
            if prev_status == "DOWN":
                alert_sent = f"RECOVERED: {name} ({url}) is back UP (HTTP {status} in {latency_ms}ms) [owner: {owner}]"
                send_alert(alert_sent, webhook_url)
            new_status = "UP"
        else:
            failures += 1
            if prev_status != "DOWN" and failures >= threshold:
                alert_sent = f"DOWN: {name} ({url}) failed {failures} checks in a row ({error}) [owner: {owner}]"
                send_alert(alert_sent, webhook_url)
                new_status = "DOWN"
            else:
                new_status = prev_status

        state[url] = {
            "name": name,
            "status": new_status,
            "consecutive_failures": failures,
            "last_checked": now_iso(),
            "last_latency_ms": latency_ms,
            "last_http_status": status,
        }

        label = "OK  " if ok else "FAIL"
        print(f"[{label}] {name:<25} {status:<4} {latency_ms:>4}ms  state={new_status}  fails={failures}/{threshold}")
        results.append(
            {
                "name": name,
                "url": url,
                "ok": ok,
                "http_status": status,
                "latency_ms": latency_ms,
                "state": new_status,
                "consecutive_failures": failures,
                "alert_sent": alert_sent,
            }
        )

    save_json(STATE_FILE, state)
    return results


def main() -> None:
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else BASE_DIR / "sites.json"
    once = "--once" in sys.argv
    interval = int(load_json(config_path, {}).get("check_interval_seconds", 10))

    print(f"Simple Uptime Alert Bot | config: {config_path.name}")
    if once:
        run_once(config_path)
        return

    print(f"Monitoring every {interval}s. Press Ctrl+C to stop.\n")
    try:
        while True:
            run_once(config_path)
            print("-" * 72)
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
