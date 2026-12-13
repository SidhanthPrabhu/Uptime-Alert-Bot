#!/usr/bin/env python3
"""Interactive demo website for the live presentation.

Serves http://127.0.0.1:8765/ with a clean status page you can open in a browser.
Control it from the browser buttons or from a terminal:
  curl http://127.0.0.1:8765/down   -> simulate outage (returns HTTP 500)
  curl http://127.0.0.1:8765/up     -> restore site (returns HTTP 200)
  curl http://127.0.0.1:8765/status -> check current state
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
PORT = 8765
state = {"up": True}


def render_page(is_up: bool) -> bytes:
    if is_up:
        status_label = "ONLINE"
        color = "#16a34a"
        bg = "#f0fdf4"
        msg = "Registration and club event details are loading normally (HTTP 200)."
        action = "/down"
        btn_label = "Simulate Outage (500)"
    else:
        status_label = "OUTAGE (HTTP 500)"
        color = "#dc2626"
        bg = "#fef2f2"
        msg = "Server error simulated! Visitors cannot access this site right now."
        action = "/up"
        btn_label = "Restore Site (200)"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Demo Club Site - {status_label}</title>
  <style>
    body {{
      font-family: system-ui, -apple-system, sans-serif;
      background: {bg};
      color: #0f172a;
      display: grid;
      place-items: center;
      min-height: 100vh;
      margin: 0;
    }}
    .card {{
      background: white;
      border: 2px solid {color};
      border-radius: 16px;
      padding: 40px 48px;
      max-width: 480px;
      text-align: center;
      box-shadow: 0 10px 30px rgba(0,0,0,0.08);
    }}
    .badge {{
      display: inline-block;
      background: {color};
      color: white;
      font-weight: 700;
      font-size: 0.9rem;
      padding: 6px 14px;
      border-radius: 999px;
      margin-bottom: 16px;
      letter-spacing: 0.05em;
    }}
    h1 {{ margin: 0 0 12px; font-size: 1.9rem; }}
    p {{ color: #475569; line-height: 1.5; margin: 0 0 24px; }}
    a.btn {{
      display: inline-block;
      background: #0f172a;
      color: white;
      text-decoration: none;
      padding: 12px 20px;
      border-radius: 10px;
      font-weight: 600;
    }}
    a.btn:hover {{ opacity: 0.9; }}
    .hint {{ font-size: 0.85rem; color: #64748b; margin-top: 20px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">{status_label}</div>
    <h1>Tech Club Portal</h1>
    <p>{msg}</p>
    <a class="btn" href="{action}">{btn_label}</a>
    <p class="hint">CLI: <code>curl http://127.0.0.1:{PORT}/down</code> · <code>curl http://127.0.0.1:{PORT}/up</code></p>
  </div>
</body>
</html>"""
    return html.encode("utf-8")


class DemoHandler(BaseHTTPRequestHandler):
    def _redirect_home(self) -> None:
        self.send_response(302)
        self.send_header("Location", "/")
        self.end_headers()

    def do_GET(self) -> None:
        if self.path == "/down":
            state["up"] = False
            if "Mozilla" in self.headers.get("User-Agent", ""):
                self._redirect_home()
            else:
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"Demo site set to DOWN (HTTP 500)\n")
            print("[DEMO] Site switched to DOWN (HTTP 500)")
            return

        if self.path == "/up":
            state["up"] = True
            if "Mozilla" in self.headers.get("User-Agent", ""):
                self._redirect_home()
            else:
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"Demo site set to UP (HTTP 200)\n")
            print("[DEMO] Site switched to UP (HTTP 200)")
            return

        if self.path == "/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(state).encode("utf-8"))
            return

        code = 200 if state["up"] else 500
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(render_page(state["up"]))

    def log_message(self, format, *args) -> None:
        pass


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = HTTPServer((HOST, port), DemoHandler)
    print(f"Demo Club Site running at http://{HOST}:{port}/")
    print(f"  Simulate outage : curl http://{HOST}:{port}/down")
    print(f"  Restore site    : curl http://{HOST}:{port}/up")
    print("  Or open the URL in your browser and click the button.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDemo site stopped.")


if __name__ == "__main__":
    main()
