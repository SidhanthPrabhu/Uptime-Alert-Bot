# Uptime Alert Bot

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies: None](https://img.shields.io/badge/dependencies-zero-4ADE80)](#architecture)
[![Threshold: 3](https://img.shields.io/badge/failure%20threshold-3%20(industry%20standard)-38BDF8)](#configuration)
[![Capstone: #30](https://img.shields.io/badge/capstone-project%20%2330-818CF8)](./REPORT.pdf)

A lightweight, zero-dependency Python uptime monitor that detects silent website outages and sends owners one clear **DOWN** alert when a site fails, followed by one **RECOVERED** alert when it comes back up. No false alarms. No repeat spam.

---

## Why This Matters

Most small websites (student projects, club event pages, and local shop sites) have no active monitoring. When a server crashes or a link breaks, owners usually find out only after a user or customer complains.

Uptime Alert Bot closes that gap with:
- **Industry-standard threshold (`3` consecutive failures):** matches the default in Kubernetes, AWS Route 53, and Nagios to ignore brief network drops.
- **Zero repeat spam:** sends exactly one `DOWN` alert on a confirmed outage, stays quiet while down, and sends one `RECOVERED` alert once the site is back.
- **Real-time webhook alerts:** delivers JSON notifications to Discord or any custom webhook endpoint while keeping local logs in `data/`.
- **Zero external dependencies:** runs purely on the Python 3 standard library.

---

## Architecture

```text
sites.json  --->  monitor.py  --->  data/history.csv   (every check + latency)
 (site list)      (checks URLs)     data/alerts.log    (all sent alerts)
                                    data/state.json    (current UP/DOWN status)
                                    webhook URL        (Discord / custom)
```

---

## Quick Start

### 1. Run the automated 8-round trial
Starts a local test site and a local webhook receiver, then runs normal checks, a brief blip, a real outage (3 failures in a row), ongoing downtime, and recovery:

```bash
python3 trial.py
```

### 2. Run the live interactive browser demo
Open `http://127.0.0.1:8765` in your browser and watch the page switch between green **ONLINE (200)** and red **OUTAGE (500)** while the monitor detects it live:

```bash
# Terminal 1: Start the sample website
python3 demo_site.py

# Terminal 2: Start live monitoring (reads sites.json)
python3 monitor.py

# Terminal 3: Toggle outage and recovery (or click the button in the browser)
curl http://127.0.0.1:8765/down
curl http://127.0.0.1:8765/up
```

*(Stop `demo_site.py` before running `python3 trial.py`, since both use port `8765`.)*

### 3. Monitor your own websites
Add any number of sites to `sites.json`:

```json
{
  "check_interval_seconds": 30,
  "timeout_seconds": 5,
  "failures_before_alert": 3,
  "webhook_url": "https://your-discord-or-custom-webhook-url",
  "sites": [
    {
      "name": "My Website",
      "url": "https://example.com",
      "owner": "Site Owner"
    }
  ]
}
```

Then run a single check or start continuous monitoring:

```bash
python3 monitor.py --once   # single pass
python3 monitor.py          # continuous loop
```

---

## Configuration

| Key | Default | Description |
|---|---:|---|
| `check_interval_seconds` | `5` | Seconds between check rounds |
| `timeout_seconds` | `5` | HTTP request timeout per site |
| `failures_before_alert` | `3` | Consecutive failed checks before sending a `DOWN` alert |
| `webhook_url` | `""` | Optional Discord or custom JSON webhook URL |
| `sites` | `[...]` | List of targets (`name`, `url`, `owner`) |

---

## Verified Trial Results (`python3 trial.py`)

| Round | Event | HTTP | State | Fails | Alert Sent? |
|---:|---|---|---|---:|---|
| 1 | Normal traffic | `200` | `UP` | `0/3` | No |
| 2 | One brief blip | `500` | `UP` | `1/3` | No (ignored) |
| 3 | Recovers on its own | `200` | `UP` | `0/3` | No |
| 4 | Real outage starts | `500` | `UP` | `1/3` | No (still checking) |
| 5 | Still failing | `500` | `UP` | `2/3` | No (still checking) |
| 6 | Outage confirmed | `500` | `DOWN` | `3/3` | **Yes: `DOWN`** |
| 7 | Still down | `500` | `DOWN` | `4/3` | No (no repeat spam) |
| 8 | Site fixed | `200` | `UP` | `0/3` | **Yes: `RECOVERED`** |

- **Total checks:** 8 (`3/8` OK, `37.5%`)
- **Webhooks delivered:** 2 (1 `DOWN`, 1 `RECOVERED`)
- **False alarms:** 0
- **Repeat spam alerts:** 0

---

## Project Structure

```text
.
├── monitor.py                  # Core uptime monitoring engine
├── demo_site.py                # Interactive browser demo website (/down, /up)
├── trial.py                    # Automated 8-round verification harness
├── sites.json                  # Target websites and alert configuration
├── REPORT.md                   # Plain-English 6-step capstone report (Markdown)
├── REPORT.pdf                  # Printable capstone report (PDF)
├── PRESENTATION.pptx           # 8-slide impact presentation (PowerPoint)
└── data/
    ├── trial_summary.json      # Saved output from the latest trial run
    ├── history.csv             # Check history and response times
    ├── alerts.log              # Sent alert history
    └── state.json              # Latest UP/DOWN status
```

*(The reference brief `capstone-projects-ideas.pdf` is listed in `.gitignore`.)*

---

## Capstone Framework Coverage

1. **Define the problem:** Silent outages on student, club, and local shop websites.
2. **Stakeholder notes:** Verified takeaways from 3 stakeholder groups in [`REPORT.md`](./REPORT.md) / [`REPORT.pdf`](./REPORT.pdf).
3. **Final shape:** Automatic checks, 3-failure threshold, spam-free alerts, saved logs.
4. **Execution plan:** Zero-dependency Python setup, run anywhere for `$0`.
5. **Small trial:** Automated 8-round test (`trial.py`) + live browser demo (`demo_site.py`).
6. **Bonus & presentation:** Impact-focused 8-slide PowerPoint (`PRESENTATION.pptx`) and PDF report (`REPORT.pdf`).

---

## Roadmap

- **HTTPS expiry warning:** alert owners 14 days before a security certificate expires.
- **Slow-site warning:** alert when response times climb sharply before full downtime.
- **Live status page:** generate a simple HTML status page from `data/state.json`.
