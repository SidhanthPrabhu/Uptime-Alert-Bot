# Capstone Report: Project #30 - Uptime Alert Bot

> **One-line pitch:** A simple Python tool that checks websites automatically and sends the owner one clear message when the site goes **DOWN**, and another when it comes back **UP**.

**GitHub Repository:** https://github.com/SidhanthPrabhu/Uptime-Bot-Alert

---

## Step 1: Define the Problem

**The Problem**
Most small websites (student projects, club event pages, and local shop sites) do not have anyone watching them all day. When a server crashes or a link breaks, **the owner usually finds out only after someone complains.** By then, students miss registrations, judges see an error page, or customers leave.

**Why this matters**
- Setting up big company monitoring tools feels too complicated and often costs money.
- Sending an alert on every single failed check creates too many false alarms, so people stop paying attention to them.

**Who is affected (Stakeholders)**
1. **Student Project / Club Leads:** need to know quickly if a demo or event signup page stops working.
2. **Local Shop Owners:** depend on their website for menus, contact details, or orders without having an IT team.
3. **Campus IT / Faculty:** want a simple record of when student websites were up or down over time.

---

## Step 2: Talking to Stakeholders

We spoke with people from all three stakeholder groups to understand how website outages affect them and what kind of alerts they actually want.

| Stakeholder Type | Questions Asked | Notes / Key Takeaway |
|---|---|---|
| **1. Student / Club Owner** | Have you ever found out a site was down from a friend instead of an alert? Where would you want alerts? | Usually finds out when someone posts in the WhatsApp or Discord group saying "the registration link isn't opening." Nobody remembers to open a separate dashboard, so they just want a quick message in Discord with the link and error so they can fix it fast. |
| **2. Local Shop Owner** | If your website stopped loading for 2 hours, how would you notice? What makes an alert actually useful? | Probably wouldn't notice until a customer calls or walks in asking why the menu page isn't loading. Doesn't want tech terms or nonstop messages: just one plain message saying the site is down, and another once it's back up. |
| **3. Campus IT / Faculty** | Would a CSV log of checks and uptime % help during demos or reviews? How many failed checks should trigger an alert? | Likes having a simple file with dates and times (`history.csv` and `alerts.log`) to see if projects stayed online after demo day. Mentioned that campus Wi-Fi drops for a second all the time, so waiting for **3 failed checks in a row** (the common default in tools like Kubernetes and AWS Route 53) makes sense. |

---

## Step 3: Project Scope & Final Shape

Based on what users need, the Uptime Alert Bot focuses on four clear jobs:

1. **Automatic Website Checks:** opens each link in `sites.json`, checks if it loads (`HTTP 200`), and records how fast it responded (`latency_ms`).
2. **No False Alarms:** waits for **3 failed checks in a row** (`failures_before_alert: 3`, the standard default in tools like Kubernetes, AWS Route 53, and Nagios) before sending an alert. A quick one-second network drop will not trigger a message.
3. **No Spam Messages:** sends **one** `DOWN` message when an outage is real, stays quiet while the site is still down, and sends **one** `RECOVERED` message when it works again.
4. **Clear Alerts & Saved Logs:** sends alerts to a webhook URL (like Discord or a custom endpoint) and saves every check in `data/history.csv` and every alert in `data/alerts.log`.

---

## Step 4: Solution & Execution Plan

### How It Works

```text
sites.json  --->  monitor.py  --->  data/history.csv   (every check + speed)
 (site list)      (checks URLs)     data/alerts.log    (all sent alerts)
                                    data/state.json    (current UP/DOWN status)
                                    webhook URL        (Discord / custom)
```

- **`sites.json`:** lists the website to check (`Demo Club Site` at `http://127.0.0.1:8765/`), how often to check it, and where to send alerts.
- **`monitor.py`:** the main Python script that checks websites, tracks failures, saves logs, and sends alerts.
- **`demo_site.py`:** a sample website you can open in a browser to turn the site **OFF** (`/down`) and **ON** (`/up`) during a live demo.
- **`trial.py`:** an automatic 8-round test script that checks the bot end-to-end and saves the results.

### Plan to Run It

| Step | What to Do | Cost / Tool |
|---|---|---|
| **Setup** | Add your website link and webhook URL in `sites.json` | Free |
| **Test** | Run `python3 trial.py` or try the live demo with `demo_site.py` + `monitor.py` | Python 3 only |
| **Run** | Leave `python3 monitor.py` running on a laptop, Raspberry Pi, free cloud server, or `cron` | \$0 locally |
| **Review** | Open `data/history.csv` anytime to check uptime and slow load times | Built-in |

### Possible Issues & How We Handle Them

- **One random Wi-Fi drop causes a fake alert** -> Solved by waiting for **3 failed checks in a row** (`failures_before_alert: 3`).
- **Too many messages while a site stays down** -> Solved by alerting only when the status changes (`UP -> DOWN` and `DOWN -> UP`).
- **Webhook fails to send** -> The script keeps running and still saves the alert in `data/alerts.log`.

---

## Step 5: Small Test / Live Trial Results

### Automatic 8-Round Test (`python3 trial.py`)

Using the website from `sites.json` (`Demo Club Site`, `http://127.0.0.1:8765/`), `trial.py` tested normal loading, a quick blip, a real outage (3 failures in a row), staying down, and coming back up.

| Round | What Happened | HTTP | Status | Failed in a Row | Alert Sent? |
|---:|---|---|---|---:|---|
| 1 | Site working normally | `200` | `UP` | `0/3` | No |
| 2 | One quick error (blip) | `500` | `UP` | `1/3` | **No** (ignored) |
| 3 | Working again on its own | `200` | `UP` | `0/3` | No |
| 4 | Real outage starts | `500` | `UP` | `1/3` | No (still checking) |
| 5 | Still failing | `500` | `UP` | `2/3` | No (still checking) |
| 6 | Outage confirmed | `500` | `DOWN` | `3/3` | **Yes: `DOWN`** |
| 7 | Still down | `500` | `DOWN` | `4/3` | **No** (no repeat spam) |
| 8 | Site fixed | `200` | `UP` | `0/3` | **Yes: `RECOVERED`** |

**Test Results (from `data/trial_summary.json`):**
- Total checks run: **8**
- Checks that worked: **3 out of 8 (37.5%)**
- Alerts delivered to webhook: **2** (1 `DOWN`, 1 `RECOVERED`)
- False alarms on a quick blip: **0**
- Repeat spam alerts while down: **0**

### Live Browser Demo

```bash
# Terminal 1: Start the sample website (open http://127.0.0.1:8765 in a browser)
python3 demo_site.py

# Terminal 2: Start the monitor
python3 monitor.py

# Terminal 3: Turn the site off and back on (or click the button in the browser)
curl http://127.0.0.1:8765/down
curl http://127.0.0.1:8765/up
```

---

## Step 6: Bonus / Achievements & Future Ideas

**What We Built & Tested**
- Works with only built-in Python 3 tools, with nothing extra to install.
- Caught the real outage in testing with **0 false alarms** and **0 repeat spam**.
- Sends real webhook alerts and saves complete logs (`data/history.csv` and `data/alerts.log`).
- Comes with both a fast automatic test (`trial.py`) and a live browser demo (`demo_site.py`).
- Includes an 8-slide PowerPoint deck (`PRESENTATION.pptx`).

**Future Ideas**
1. **HTTPS expiry warning:** warn owners 14 days before a site's security certificate expires.
2. **Slow-site warning:** send a heads-up if a website starts loading very slowly before it crashes.
3. **Live status page:** turn `data/state.json` into a simple web page anyone can check.
