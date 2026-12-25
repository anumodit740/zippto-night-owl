"""Capture a PNG of every dashboard page from a running Streamlit server (Chrome DevTools Protocol).

    streamlit run dashboard/app.py --server.port 8599 --server.headless true
    python scripts/capture_screenshots.py docs/screenshots

Needs Chrome or Edge (set CHROME=<path to the browser executable> if it is not in the default place) and
the `websockets` package. The browser profile is a temporary folder, deleted afterwards.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

import websockets

DEFAULTS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "/usr/bin/google-chrome", "/usr/bin/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
CHROME = os.environ.get("CHROME") or next((p for p in DEFAULTS if os.path.exists(p)), None)
BASE = os.environ.get("DASHBOARD_URL", "http://localhost:8599") + "/?page="
PAGES = [("01_cfo_control_tower", "cfo"), ("02_executive_overview", "executive"), ("03_night_vs_day", "night vs"),
         ("04_city_profitability", "city"), ("05_profitability_intelligence", "profitability"),
         ("06_hourly_unit_economics", "hourly"), ("07_customer_retention", "customer behaviour"),
         ("08_customer_intelligence", "customer intelligence"), ("09_delivery", "delivery"), ("10_experiment", "experiment"),
         ("11_whatif", "what if"), ("12_forecast", "demand"), ("13_data_quality", "data quality"),
         ("14_metric_definitions", "metric"), ("15_ask_the_data", "ask")]
ASK = "Why are night orders unprofitable?"


async def shoot(out: str, port: int = 9333) -> None:
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json").read())
    ws = await websockets.connect(next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"], max_size=200_000_000)
    mid = 0

    async def cmd(method, **params):
        nonlocal mid
        mid += 1
        await ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == mid:
                return m.get("result", {})

    await cmd("Emulation.setDeviceMetricsOverride", width=1600, height=1800, deviceScaleFactor=1, mobile=False)
    for i, (name, q) in enumerate(PAGES):
        await cmd("Page.navigate", url=BASE + q.replace(" ", "%20"))
        await asyncio.sleep(14 if i == 0 else 9)
        if name.endswith("ask_the_data"):
            await cmd("Runtime.evaluate", expression=f"[...document.querySelectorAll('button')].find(b=>b.innerText.includes({json.dumps(ASK)}))?.click()")
            await asyncio.sleep(7)
        r = await cmd("Page.captureScreenshot", format="png")
        with open(os.path.join(out, name + ".png"), "wb") as fh:
            fh.write(base64.b64decode(r["data"]))
        print("saved", name)


if __name__ == "__main__":
    if not CHROME:
        sys.exit("Chrome/Edge not found: set CHROME to the browser executable")
    out = sys.argv[1] if len(sys.argv) > 1 else "docs/screenshots"
    os.makedirs(out, exist_ok=True)
    prof = tempfile.mkdtemp(prefix="zno_chrome_")
    p = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=9333", "--disable-gpu", "--hide-scrollbars",
                          f"--user-data-dir={prof}", "--window-size=1600,1800", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(3)
        asyncio.run(shoot(out))
    finally:
        p.terminate()
        time.sleep(1)
        shutil.rmtree(prof, ignore_errors=True)
