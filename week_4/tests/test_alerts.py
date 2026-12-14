"""Unit tests for status transition detection and webhook alerting."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List, Tuple

import pytest
import requests

import alerts


def test_detect_changes_only_alerts_on_transitions() -> None:
    latest = {
        "https://a.test": {"site": "https://a.test", "status": "DOWN", "error": "HTTP 500"},
        "https://b.test": {"site": "https://b.test", "status": "DOWN", "error": "Timeout"},
        "https://c.test": {"site": "https://c.test", "status": "UP", "status_code": 200},
        "https://d.test": {"site": "https://d.test", "status": "UP", "status_code": 200},
        "https://new-down.test": {
            "site": "https://new-down.test",
            "status": "DOWN",
            "error": "ConnectionError",
        },
        "https://new-up.test": {"site": "https://new-up.test", "status": "UP", "status_code": 200},
    }
    previous = {
        "https://a.test": "UP",      # UP -> DOWN (alert)
        "https://b.test": "DOWN",    # DOWN -> DOWN (suppress repeat spam)
        "https://c.test": "DOWN",    # DOWN -> UP (recovery alert)
        "https://d.test": "UP",      # UP -> UP (no alert)
    }

    changes = alerts.detect_changes(latest, previous)
    by_site = {c["site"]: (c["previous"], c["current"]) for c in changes}

    assert by_site == {
        "https://a.test": ("UP", "DOWN"),
        "https://c.test": ("DOWN", "UP"),
        "https://new-down.test": ("UNKNOWN", "DOWN"),
    }


def test_load_state_recovers_from_corrupt_json(tmp_path: Path) -> None:
    state_file = tmp_path / "state.json"
    state_file.write_text("not json!", encoding="utf-8")

    assert alerts.load_state(state_file) == {}


def test_send_alerts_formats_discord_and_slack_payloads() -> None:
    posted: List[Tuple[str, Any]] = []

    def fake_post(url: str, json: Any, timeout: float) -> Any:
        posted.append((url, json))
        return SimpleNamespace(status_code=204)

    changes = [
        {
            "site": "https://broken.test",
            "previous": "UP",
            "current": "DOWN",
            "error": "HTTP 503",
        }
    ]

    assert alerts.send_alerts(
        changes,
        "https://discord.com/api/webhooks/123/abc",
        poster=fake_post,
    ) is True
    assert "content" in posted[0][1]
    assert "UP -> DOWN" in posted[0][1]["content"]

    assert alerts.send_alerts(
        changes,
        "https://hooks.slack.com/services/T00/B00/XXX",
        poster=fake_post,
    ) is True
    assert "text" in posted[1][1]
    assert "https://broken.test" in posted[1][1]["text"]


def test_send_alerts_handles_missing_webhook_and_network_errors() -> None:
    assert alerts.send_alerts([{"site": "https://a.test"}], "") is False

    def failing_post(url: str, json: Any, timeout: float) -> Any:
        raise requests.exceptions.ConnectionError("unreachable")

    assert (
        alerts.send_alerts(
            [{"site": "https://a.test", "previous": "UP", "current": "DOWN"}],
            "https://discord.com/api/webhooks/1/2",
            poster=failing_post,
        )
        is False
    )


def test_alerts_main_updates_state_and_avoids_duplicate_alerts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    results_file = tmp_path / "history.json"
    state_file = tmp_path / "state.json"

    results_file.write_text(
        json.dumps(
            [
                {"timestamp": "2026-12-14T10:00:00Z", "site": "https://a.test", "status": "UP", "status_code": 200},
                {"timestamp": "2026-12-14T10:30:00Z", "site": "https://a.test", "status": "DOWN", "error": "HTTP 500"},
            ]
        ),
        encoding="utf-8",
    )
    state_file.write_text(json.dumps({"https://a.test": "UP"}), encoding="utf-8")

    calls: List[Any] = []

    def fake_post(url: str, json: Any, timeout: float) -> Any:
        calls.append(json)
        return SimpleNamespace(status_code=204)

    monkeypatch.setattr(alerts.requests, "post", fake_post)

    assert alerts.main(
        [
            "--results",
            str(results_file),
            "--state",
            str(state_file),
            "--webhook",
            "https://discord.com/api/webhooks/1/2",
        ]
    ) == 0
    assert len(calls) == 1
    assert json.loads(state_file.read_text(encoding="utf-8")) == {"https://a.test": "DOWN"}

    # Re-running with the same DOWN status must not alert again
    assert alerts.main(
        [
            "--results",
            str(results_file),
            "--state",
            str(state_file),
            "--webhook",
            "https://discord.com/api/webhooks/1/2",
        ]
    ) == 0
    assert len(calls) == 1
