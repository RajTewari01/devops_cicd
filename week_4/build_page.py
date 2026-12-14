"""UptimeWatch (Week 4): generate a static Neo-Brutalist HTML status page."""
from __future__ import annotations

import argparse
import html
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from check import BASE_DIR, load_history, load_sites

STATUS_CSS = """\
/* UptimeWatch Status Page — Neo-Brutalist Theme (No Neon / No Blur) */

:root {
  --bg: #f4f0e6;
  --surface: #ffffff;
  --surface-alt: #eae3d2;
  --ink: #171715;
  --muted: #57544c;
  --up: #1f6f50;
  --up-bg: #d9ece1;
  --down: #a82820;
  --down-bg: #f7dedc;
  --warn-bg: #f6e7c1;
  --pending-bg: #eae3d2;
  --border: 2px solid var(--ink);
  --shadow: 4px 4px 0 var(--ink);
  --shadow-sm: 2px 2px 0 var(--ink);
  color-scheme: light;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

body {
  margin: 0;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: var(--bg);
  background-image:
    linear-gradient(to right, rgba(23, 23, 21, 0.045) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(23, 23, 21, 0.045) 1px, transparent 1px);
  background-size: 24px 24px;
  color: var(--ink);
  font: 16px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
}

.wrap {
  width: 100%;
  max-width: 1040px;
  margin: 0 auto;
  padding: 0 20px;
}

.site-header {
  background: var(--surface);
  border-bottom: var(--border);
  padding: 18px 0;
}

.header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  background: #e2b659;
  border: var(--border);
  box-shadow: var(--shadow-sm);
  font-weight: 800;
}

h1 {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.subtitle {
  margin: 2px 0 0;
  color: var(--muted);
  font-size: 0.9rem;
}

.updated-pill {
  background: var(--surface-alt);
  border: var(--border);
  box-shadow: var(--shadow-sm);
  padding: 6px 12px;
  font-size: 0.84rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

main.wrap {
  flex: 1;
  padding-top: 26px;
  padding-bottom: 44px;
}

.overall-banner {
  border: var(--border);
  box-shadow: var(--shadow);
  padding: 16px 20px;
  margin-bottom: 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  flex-wrap: wrap;
  font-weight: 800;
}

.overall-banner.up {
  background: var(--up-bg);
}

.overall-banner.partial {
  background: var(--warn-bg);
}

.overall-banner.down {
  background: var(--down-bg);
}

.overall-banner.pending {
  background: var(--pending-bg);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: var(--surface);
  border: var(--border);
  box-shadow: var(--shadow);
  padding: 14px 16px;
  border-top-width: 6px;
}

.stat-card.up { border-top-color: var(--up); }
.stat-card.down { border-top-color: var(--down); }
.stat-card.neutral { border-top-color: #5c839e; }
.stat-card.ochre { border-top-color: #e2b659; }

.stat-label {
  display: block;
  font-size: 0.76rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
}

.stat-value {
  display: block;
  font-size: 1.7rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  margin-top: 4px;
}

.sites-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 18px;
  margin-bottom: 26px;
}

.site-card {
  background: var(--surface);
  border: var(--border);
  box-shadow: var(--shadow);
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.site-card.status-up {
  border-left: 8px solid var(--up);
}

.site-card.status-down {
  border-left: 8px solid var(--down);
}

.site-card.status-pending {
  border-left: 8px solid var(--muted);
}

.site-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.site-url {
  font-weight: 800;
  font-size: 1rem;
  word-break: break-word;
  color: var(--ink);
  text-decoration: none;
}

.site-url:hover {
  text-decoration: underline;
}

.badge {
  display: inline-block;
  flex-shrink: 0;
  padding: 3px 10px;
  border: var(--border);
  font-size: 0.78rem;
  font-weight: 800;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.badge.up {
  background: var(--up-bg);
  color: var(--up);
}

.badge.down {
  background: var(--down-bg);
  color: var(--down);
}

.badge.pending {
  background: var(--pending-bg);
  color: var(--muted);
}

.metrics-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  border-top: 1.5px solid var(--ink);
  border-bottom: 1.5px solid var(--ink);
  padding: 10px 0;
}

.metric-label {
  display: block;
  font-size: 0.72rem;
  font-weight: 800;
  text-transform: uppercase;
  color: var(--muted);
}

.metric-value {
  display: block;
  font-size: 0.96rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.site-meta {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 0.82rem;
  color: var(--muted);
}

.chart-wrap {
  position: relative;
  height: 110px;
  width: 100%;
  background: #faf8f3;
  border: 1.5px solid var(--ink);
  padding: 6px;
}

.panel {
  background: var(--surface);
  border: var(--border);
  box-shadow: var(--shadow);
  padding: 18px;
}

.panel h2 {
  margin: 0 0 14px;
  font-size: 1rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.table-wrap {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
}

th,
td {
  padding: 9px 12px;
  text-align: left;
  border-bottom: 1.5px solid var(--ink);
}

thead th {
  background: var(--surface-alt);
  font-size: 0.76rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 2px solid var(--ink);
}

.num {
  text-align: right;
  white-space: nowrap;
}

.site-footer {
  background: var(--surface);
  border-top: var(--border);
  padding: 14px 0;
  font-size: 0.85rem;
  color: var(--muted);
}
"""


def parse_timestamp(raw: Optional[str]) -> Optional[datetime]:
    """Parse ISO-8601 UTC timestamp strings into timezone-aware datetimes."""
    if not raw or not isinstance(raw, str):
        return None
    normalized = raw.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_site_summaries(
    sites: List[str],
    history: List[Dict[str, Any]],
    now: Optional[datetime] = None,
) -> List[Dict[str, Any]]:
    """Aggregate current status, last check time, 24h uptime %, and latency series per site."""
    reference_now = now or datetime.now(timezone.utc)
    cutoff = reference_now - timedelta(hours=24)

    grouped: Dict[str, List[Dict[str, Any]]] = {site: [] for site in sites}
    for entry in history:
        site = entry.get("site")
        if isinstance(site, str) and site in grouped:
            grouped[site].append(entry)

    summaries: List[Dict[str, Any]] = []
    for site in sites:
        entries = grouped.get(site, [])
        if not entries:
            summaries.append(
                {
                    "site": site,
                    "status": "PENDING",
                    "status_code": None,
                    "response_ms": None,
                    "error": "No checks recorded yet",
                    "last_checked": "Never",
                    "uptime_24h": None,
                    "checks_24h": 0,
                    "chart_labels": [],
                    "chart_values": [],
                }
            )
            continue

        latest = entries[-1]
        recent_24h = []
        for entry in entries:
            ts = parse_timestamp(entry.get("timestamp"))
            if ts is not None and ts >= cutoff:
                recent_24h.append(entry)

        if recent_24h:
            up_24h = sum(1 for e in recent_24h if e.get("status") == "UP")
            uptime_pct: Optional[float] = round((up_24h / len(recent_24h)) * 100, 1)
        else:
            uptime_pct = None

        tail = entries[-20:]
        chart_labels = [
            str(e.get("timestamp", ""))[11:16] or str(idx + 1)
            for idx, e in enumerate(tail)
        ]
        chart_values = [float(e.get("response_ms") or 0.0) for e in tail]

        summaries.append(
            {
                "site": site,
                "status": str(latest.get("status", "DOWN")),
                "status_code": latest.get("status_code"),
                "response_ms": latest.get("response_ms"),
                "error": latest.get("error"),
                "last_checked": str(latest.get("timestamp") or "Unknown"),
                "uptime_24h": uptime_pct,
                "checks_24h": len(recent_24h),
                "chart_labels": chart_labels,
                "chart_values": chart_values,
            }
        )

    return summaries


def render_html(
    summaries: List[Dict[str, Any]],
    history: List[Dict[str, Any]],
    generated_at: datetime,
) -> str:
    """Render the static status page HTML from aggregated summaries and history."""
    total_sites = len(summaries)
    up_count = sum(1 for s in summaries if s["status"] == "UP")
    down_count = sum(1 for s in summaries if s["status"] == "DOWN")

    if total_sites == 0 or (up_count == 0 and down_count == 0):
        banner_cls, banner_text = "pending", "Waiting for initial health check"
    elif down_count == 0:
        banner_cls, banner_text = "up", "All Systems Operational"
    elif up_count == 0:
        banner_cls, banner_text = "down", "Major Outage Detected"
    else:
        banner_cls, banner_text = "partial", f"Partial Outage: {down_count} site(s) down"

    uptimes = [s["uptime_24h"] for s in summaries if s["uptime_24h"] is not None]
    overall_uptime = f"{sum(uptimes) / len(uptimes):.1f}%" if uptimes else "N/A"
    updated_str = generated_at.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    cards_html: List[str] = []
    charts_payload: List[Dict[str, Any]] = []
    for idx, item in enumerate(summaries):
        status = item["status"]
        status_lower = status.lower()
        safe_url = html.escape(item["site"], quote=True)
        uptime_display = f"{item['uptime_24h']:.1f}%" if item["uptime_24h"] is not None else "N/A"
        latency_display = (
            f"{float(item['response_ms']):.1f} ms" if item["response_ms"] is not None else "-"
        )
        code_display = str(item["status_code"]) if item["status_code"] is not None else "-"
        detail_display = html.escape(str(item["error"] or "Healthy"), quote=True)
        last_checked = html.escape(item["last_checked"], quote=True)

        canvas_id = f"chart-{idx}"
        charts_payload.append(
            {
                "id": canvas_id,
                "labels": item["chart_labels"],
                "values": item["chart_values"],
                "status": status,
            }
        )

        cards_html.append(
            f"""
      <article class="site-card status-{status_lower}">
        <div class="site-top">
          <a class="site-url" href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_url}</a>
          <span class="badge {status_lower}">{html.escape(status)}</span>
        </div>
        <div class="metrics-row">
          <div>
            <span class="metric-label">24h Uptime</span>
            <span class="metric-value">{uptime_display}</span>
          </div>
          <div>
            <span class="metric-label">Latency</span>
            <span class="metric-value">{latency_display}</span>
          </div>
          <div>
            <span class="metric-label">HTTP Code</span>
            <span class="metric-value">{html.escape(code_display)}</span>
          </div>
        </div>
        <div class="chart-wrap">
          <canvas id="{canvas_id}" aria-label="Response time chart for {safe_url}"></canvas>
        </div>
        <div class="site-meta">
          <span>Detail: {detail_display}</span>
          <span>Last check: {last_checked}</span>
        </div>
      </article>"""
        )

    recent_rows_html: List[str] = []
    for entry in reversed(history[-15:]):
        entry_status = str(entry.get("status", "DOWN"))
        entry_cls = "up" if entry_status == "UP" else "down"
        entry_site = html.escape(str(entry.get("site", "")))
        entry_time = html.escape(str(entry.get("timestamp", "")))
        entry_code = html.escape(str(entry.get("status_code") or "-"))
        entry_ms = f"{float(entry.get('response_ms') or 0.0):.1f} ms"
        entry_detail = html.escape(str(entry.get("error") or "OK"))
        recent_rows_html.append(
            f"""
            <tr>
              <td>{entry_time}</td>
              <td>{entry_site}</td>
              <td><span class="badge {entry_cls}">{html.escape(entry_status)}</span></td>
              <td class="num">{entry_code}</td>
              <td class="num">{entry_ms}</td>
              <td>{entry_detail}</td>
            </tr>"""
        )

    safe_chart_json = json.dumps(charts_payload).replace("</", "<\\/")
    recent_table_body = (
        "".join(recent_rows_html)
        if recent_rows_html
        else '<tr><td colspan="6">No check history recorded yet.</td></tr>'
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>UptimeWatch Status</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <header class="site-header">
    <div class="wrap header-bar">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">UW</span>
        <div>
          <h1>UptimeWatch Status</h1>
          <p class="subtitle">Automated website availability &amp; latency monitor</p>
        </div>
      </div>
      <span class="updated-pill">Updated: {html.escape(updated_str)}</span>
    </div>
  </header>

  <main class="wrap">
    <section class="overall-banner {banner_cls}" role="status">
      <span>{html.escape(banner_text)}</span>
      <span>{up_count}/{total_sites} Operational</span>
    </section>

    <section class="stats-grid" aria-label="Status overview">
      <article class="stat-card neutral">
        <span class="stat-label">Monitored Sites</span>
        <span class="stat-value">{total_sites}</span>
      </article>
      <article class="stat-card up">
        <span class="stat-label">Sites Up</span>
        <span class="stat-value">{up_count}</span>
      </article>
      <article class="stat-card down">
        <span class="stat-label">Sites Down</span>
        <span class="stat-value">{down_count}</span>
      </article>
      <article class="stat-card ochre">
        <span class="stat-label">Avg 24h Uptime</span>
        <span class="stat-value">{overall_uptime}</span>
      </article>
    </section>

    <section class="sites-grid" aria-label="Monitored endpoints">
      {"".join(cards_html)}
    </section>

    <section class="panel">
      <h2>Recent Checks</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Timestamp (UTC)</th>
              <th>Site</th>
              <th>Status</th>
              <th class="num">Code</th>
              <th class="num">Response</th>
              <th>Detail</th>
            </tr>
          </thead>
          <tbody>
            {recent_table_body}
          </tbody>
        </table>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="wrap">
      Powered by UptimeWatch · Scheduled GitHub Actions Monitor
    </div>
  </footer>

  <script type="application/json" id="site-charts-data">{safe_chart_json}</script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.6.2/dist/chart.umd.min.js"></script>
  <script>
    (function () {{
      var rawEl = document.getElementById("site-charts-data");
      if (!rawEl) return;
      var items = JSON.parse(rawEl.textContent);
      items.forEach(function (item) {{
        var canvas = document.getElementById(item.id);
        if (!canvas) return;
        if (!window.Chart || !item.values.length) {{
          var note = document.createElement("p");
          note.style.margin = "32px 0 0";
          note.style.textAlign = "center";
          note.style.fontSize = "12px";
          note.style.color = "#57544c";
          note.textContent = item.values.length
            ? "Chart unavailable offline"
            : "No latency history yet";
          canvas.replaceWith(note);
          return;
        }}
        var color = item.status === "DOWN" ? "#a82820" : "#1f6f50";
        new Chart(canvas, {{
          type: "line",
          data: {{
            labels: item.labels,
            datasets: [{{
              label: "ms",
              data: item.values,
              borderColor: color,
              backgroundColor: "rgba(23, 23, 21, 0.08)",
              borderWidth: 2,
              pointRadius: 2,
              tension: 0
            }}]
          }},
          options: {{
            responsive: true,
            maintainAspectRatio: false,
            plugins: {{ legend: {{ display: false }} }},
            scales: {{
              x: {{ ticks: {{ maxTicksLimit: 5, font: {{ size: 10 }} }}, grid: {{ display: false }} }},
              y: {{ beginAtZero: true, ticks: {{ maxTicksLimit: 3, font: {{ size: 10 }} }} }}
            }}
          }}
        }});
      }});
    }})();
  </script>
</body>
</html>
"""


def build_page(
    sites_path: Path,
    results_path: Path,
    output_dir: Path,
    now: Optional[datetime] = None,
) -> Path:
    """Read sites and history, then write site/index.html and site/style.css."""
    sites = load_sites(sites_path) if sites_path.exists() else []
    history = load_history(results_path)
    if not sites and history:
        sites = list(dict.fromkeys(str(e["site"]) for e in history if e.get("site")))

    generated_at = now or datetime.now(timezone.utc)
    summaries = compute_site_summaries(sites, history, now=generated_at)

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "style.css").write_text(STATUS_CSS, encoding="utf-8")
    index_path = output_dir / "index.html"
    index_path.write_text(render_html(summaries, history, generated_at), encoding="utf-8")
    return index_path


def build_parser() -> argparse.ArgumentParser:
    default_sites = Path(os.environ.get("SITES_FILE") or (BASE_DIR / "sites.txt"))
    default_results = Path(os.environ.get("RESULTS_FILE") or (BASE_DIR / "results" / "history.json"))
    default_out = Path(os.environ.get("SITE_DIR") or (BASE_DIR / "site"))

    parser = argparse.ArgumentParser(description="Build static HTML status page from uptime history.")
    parser.add_argument("--sites", type=Path, default=default_sites)
    parser.add_argument("--results", type=Path, default=default_results)
    parser.add_argument("--out", type=Path, default=default_out)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    out_file = build_page(args.sites, args.results, args.out)
    print(f"Status page generated: {out_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
