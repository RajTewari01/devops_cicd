"""Unit tests for static status page generation."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import build_page


def test_compute_site_summaries_calculates_24h_uptime() -> None:
    now = datetime(2026, 12, 14, 12, 0, 0, tzinfo=timezone.utc)
    old_ts = (now - timedelta(hours=30)).isoformat().replace("+00:00", "Z")
    recent_1 = (now - timedelta(hours=2)).isoformat().replace("+00:00", "Z")
    recent_2 = (now - timedelta(hours=1)).isoformat().replace("+00:00", "Z")

    sites = ["https://api.example.com", "https://pending.example.com"]
    history = [
        # Outside 24h window -> excluded from 24h uptime %
        {"timestamp": old_ts, "site": "https://api.example.com", "status": "DOWN", "response_ms": 0.0},
        # Inside 24h window -> 1 UP, 1 DOWN = 50.0%
        {"timestamp": recent_1, "site": "https://api.example.com", "status": "UP", "status_code": 200, "response_ms": 120.0},
        {"timestamp": recent_2, "site": "https://api.example.com", "status": "DOWN", "status_code": 503, "response_ms": 210.0, "error": "HTTP 503"},
    ]

    summaries = build_page.compute_site_summaries(sites, history, now=now)

    assert summaries[0]["status"] == "DOWN"
    assert summaries[0]["uptime_24h"] == 50.0
    assert summaries[0]["checks_24h"] == 2
    assert summaries[0]["chart_values"] == [0.0, 120.0, 210.0]

    assert summaries[1]["status"] == "PENDING"
    assert summaries[1]["uptime_24h"] is None


def test_build_page_writes_escaped_html_and_css(tmp_path: Path) -> None:
    now = datetime(2026, 12, 14, 12, 0, 0, tzinfo=timezone.utc)
    sites_file = tmp_path / "sites.txt"
    sites_file.write_text("https://good.test\nhttps://bad.test\n", encoding="utf-8")

    results_file = tmp_path / "results" / "history.json"
    results_file.parent.mkdir(parents=True)
    results_file.write_text(
        json.dumps(
            [
                {
                    "timestamp": "2026-12-14T11:30:00Z",
                    "site": "https://good.test",
                    "status": "UP",
                    "status_code": 200,
                    "response_ms": 85.4,
                    "error": None,
                },
                {
                    "timestamp": "2026-12-14T11:30:01Z",
                    "site": "https://bad.test",
                    "status": "DOWN",
                    "status_code": None,
                    "response_ms": 14.2,
                    "error": "<script>alert(1)</script>",
                },
            ]
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "site"
    index_path = build_page.build_page(sites_file, results_file, out_dir, now=now)

    assert index_path.exists()
    assert (out_dir / "style.css").exists()

    html_text = index_path.read_text(encoding="utf-8")
    assert "UptimeWatch Status" in html_text
    assert "Partial Outage: 1 site(s) down" in html_text
    assert "100.0%" in html_text
    assert "0.0%" in html_text
    assert "<script>alert(1)</script>" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text
    assert 'id="site-charts-data"' in html_text
