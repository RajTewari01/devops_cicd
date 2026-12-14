"""Unit tests for UptimeWatch check.py."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest #type: ignore[import]
import requests

import check


def fake_response(status_code: int) -> Any:
    return SimpleNamespace(status_code=status_code)


def test_check_site_returns_up_for_200() -> None:
    result = check.check_site(
        "https://example.com",
        timeout=3.0,
        getter=lambda url, timeout: fake_response(200),
    )

    assert result["site"] == "https://example.com"
    assert result["status"] == "UP"
    assert result["status_code"] == 200
    assert result["error"] is None
    assert result["timestamp"].endswith("Z")


def test_check_site_returns_down_for_http_error() -> None:
    result = check.check_site(
        "https://example.com/missing",
        getter=lambda url, timeout: fake_response(503),
    )

    assert result["status"] == "DOWN"
    assert result["status_code"] == 503
    assert result["error"] == "HTTP 503"


def test_check_site_returns_down_on_request_exception() -> None:
    def failing_get(url: str, timeout: float) -> Any:
        raise requests.exceptions.Timeout("timed out")

    result = check.check_site("https://slow.invalid", timeout=2.0, getter=failing_get)

    assert result["status"] == "DOWN"
    assert result["status_code"] is None
    assert result["error"] == "Timeout"


def test_load_sites_skips_blank_lines_and_comments(tmp_path: Path) -> None:
    sites_file = tmp_path / "sites.txt"
    sites_file.write_text(
        "\n# Header comment\n  https://example.com  \n\n# another\nhttps://github.com\n",
        encoding="utf-8",
    )

    assert check.load_sites(sites_file) == ["https://example.com", "https://github.com"]


def test_append_history_preserves_entries_and_recovers_from_corrupt_json(tmp_path: Path) -> None:
    history_path = tmp_path / "results" / "history.json"
    history_path.parent.mkdir(parents=True)
    history_path.write_text("{corrupt json", encoding="utf-8")

    first = [{"site": "https://a.test", "status": "UP"}]
    second = [{"site": "https://b.test", "status": "DOWN"}]

    check.append_history(history_path, first)
    combined = check.append_history(history_path, second)

    assert combined == first + second
    assert json.loads(history_path.read_text(encoding="utf-8")) == first + second


def test_main_exit_codes_and_json_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    sites_file = tmp_path / "sites.txt"
    sites_file.write_text("https://up.test\nhttps://down.test\n", encoding="utf-8")
    history_file = tmp_path / "history.json"

    def fake_get(url: str, timeout: float) -> Any:
        return fake_response(200 if "up" in url else 500)

    monkeypatch.setattr(check.requests, "get", fake_get)
    monkeypatch.setenv("TIMEOUT", "2")

    exit_code = check.main(
        ["--sites", str(sites_file), "--results", str(history_file), "--json"]
    )
    captured = json.loads(capsys.readouterr().out)

    assert exit_code == 1
    assert [row["status"] for row in captured] == ["UP", "DOWN"]

    sites_file.write_text("https://up.test\n", encoding="utf-8")
    assert check.main(["--sites", str(sites_file), "--results", str(history_file)]) == 0
    assert len(json.loads(history_file.read_text(encoding="utf-8"))) == 3
