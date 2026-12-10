import os
import random
import socket
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

app = FastAPI(title="ClockOps")

TZ = os.getenv("APP_TZ", "Europe/Madrid")
CLOUD = os.getenv("CLOUD_PROVIDER", "local").lower()
CLUSTER = os.getenv("CLUSTER_NAME", "wsl-local")
VERSION = os.getenv("APP_VERSION", "0.1.0")
POD_NAME = os.getenv("POD_NAME", socket.gethostname())
ERROR_RATE = float(os.getenv("ERROR_RATE", "0.0"))

CLOUD_COLORS = {
    "aws": "#FF9900",
    "azure": "#0078D4",
    "openshift": "#EE0000",
    "local": "#4A5568",
}


def chaos() -> bool:
    """Returns True when this request should fail on purpose (chaos toggle)."""
    return ERROR_RATE > 0 and random.random() < ERROR_RATE


def metadata() -> dict:
    return {
        "timezone": TZ,
        "cloud": CLOUD,
        "cluster": CLUSTER,
        "pod": POD_NAME,
        "version": VERSION,
        "color": CLOUD_COLORS.get(CLOUD, CLOUD_COLORS["local"]),
    }


# Health probes never fail by chaos: chaos simulates a bad release, not a dead pod.
@app.get("/healthz")
def healthz():
    return {"status": "alive"}


@app.get("/readyz")
def readyz():
    return {"status": "ready"}


@app.get("/api/time")
def api_time():
    if chaos():
        return JSONResponse(
            status_code=500,
            content={"error": "simulated chaos failure", **metadata()},
        )
    return {"time": datetime.now(ZoneInfo(TZ)).isoformat(), **metadata()}


# The page itself is static and always loads; JavaScript polls /api/time,
# so a 500 becomes a counter on screen instead of stopping the refresh.
PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>ClockOps</title>
  <style>
    body { font-family: system-ui, sans-serif; display: grid; place-items: center;
           height: 100vh; margin: 0; background: #111827; color: #F9FAFB; }
    .card { border-top: 8px solid #4A5568; background: #1F2937; padding: 2.5rem 3.5rem;
            border-radius: 12px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,.4);
            min-width: 26rem; transition: border-color .3s; }
    h1 { font-size: 4rem; margin: 0 0 1rem; font-variant-numeric: tabular-nums; }
    .badge { display: inline-block; background: #4A5568; color: #fff; padding: .25rem .75rem;
             border-radius: 999px; font-weight: bold; text-transform: uppercase;
             font-size: .85rem; transition: background .3s; }
    .meta { margin-top: 1.25rem; color: #9CA3AF; font-size: .95rem; }
    .stats { margin-top: 1.25rem; font-size: .85rem; color: #D1D5DB; text-align: left; }
    .err { color: #F87171; }
  </style>
</head>
<body>
  <div class="card" id="card">
    <span class="badge" id="badge">connecting…</span>
    <h1 id="time">--:--:--</h1>
    <div class="meta" id="meta"></div>
    <div class="stats" id="stats"></div>
  </div>
<script>
  const stats = { total: 0, errors: 0, versions: {} };
  const $ = (id) => document.getElementById(id);

  function render(d, ok) {
    $("card").style.borderTopColor = d.color;
    $("badge").style.background = d.color;
    $("badge").textContent = d.cloud + " · v" + d.version;
    $("meta").textContent = d.timezone + " · cluster " + d.cluster + " · pod " + d.pod;
    $("time").textContent = ok ? d.time.slice(11, 19) : "500";
    $("time").className = ok ? "" : "err";
  }

  function renderStats() {
    const box = $("stats");
    box.replaceChildren();
    for (const [v, c] of Object.entries(stats.versions)) {
      const n = c.ok + c.err;
      const line = document.createElement("div");
      line.textContent = "v" + v + ": " + Math.round(100 * n / stats.total) +
        "% of traffic · errors " + Math.round(100 * c.err / n) + "%";
      box.appendChild(line);
    }
    const total = document.createElement("div");
    total.textContent = "requests " + stats.total + " · failed " + stats.errors;
    if (stats.errors) total.className = "err";
    box.appendChild(total);
  }

  async function tick() {
    stats.total++;
    try {
      const r = await fetch("/api/time", { cache: "no-store" });
      const d = await r.json();
      const v = (stats.versions[d.version] ??= { ok: 0, err: 0 });
      if (r.ok) { v.ok++; } else { v.err++; stats.errors++; }
      render(d, r.ok);
    } catch (e) {
      stats.errors++;
      $("badge").textContent = "unreachable";
    }
    renderStats();
  }

  tick();
  setInterval(tick, 1000);
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index():
    return PAGE