"""UptimeWatch (Week 4): status-change detection and Discord/Slack webhook alerts."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import requests

from check import BASE_DIR, DEFAULT_TIMEOUT, load_history, parse_timeout


def load_state(path: Path) -> Dict[str, str]:
    """Read last known {site: status} mapping, recovering cleanly if missing or invalid."""
    if not path.exists():
        return {}
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return {}
        data = json.loads(raw)
        if not isinstance(data, dict):
            print(f"Warning: {path} does not contain a JSON object; resetting state.", file=sys.stderr)
            return {}
        return {str(k): str(v) for k, v in data.items()}
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Warning: could not read state {path} ({exc}); resetting state.", file=sys.stderr)
        return {}


def save_state(path: Path, state: Dict[str, str]) -> None:
    """Persist current {site: status} mapping."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def latest_results_by_site(history: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Return the most recent history entry for each site."""
    latest: Dict[str, Dict[str, Any]] = {}
    for entry in history:
        site = entry.get("site")
        if isinstance(site, str) and site:
            latest[site] = entry
    return latest


def detect_changes(
    latest: Dict[str, Dict[str, Any]], previous_state: Dict[str, str]
) -> List[Dict[str, Any]]:
    """Return alerts only when a site changes status (or starts DOWN).

    Avoids repeat notifications when a site stays DOWN or stays UP across runs.
    """
    changes: List[Dict[str, Any]] = []
    for site, entry in latest.items():
        current = str(entry.get("status", "DOWN"))
        previous = previous_state.get(site)

        if previous is None:
            if current == "DOWN":
                changes.append({"previous": "UNKNOWN", "current": current, **entry})
        elif previous != current:
            changes.append({"previous": previous, "current": current, **entry})

    return changes


def is_slack_webhook(webhook_url: str) -> bool:
    return "hooks.slack.com/" in webhook_url


def format_webhook_payload(
    changes: List[Dict[str, Any]], webhook_url: str
) -> Dict[str, Any]:
    """Build a Discord or Slack JSON payload describing status transitions."""
    lines = ["**UptimeWatch Status Alert**" if not is_slack_webhook(webhook_url) else "*UptimeWatch Status Alert*"]
    for item in changes:
        site = item["site"]
        prev_status = item["previous"]
        curr_status = item["current"]
        detail = item.get("error") or f"HTTP {item.get('status_code', '-')}"
        marker = "[DOWN]" if curr_status == "DOWN" else "[RECOVERED]"
        lines.append(f"{marker} {site}: {prev_status} -> {curr_status} ({detail})")

    message = "\n".join(lines)
    if is_slack_webhook(webhook_url):
        return {"text": message}
    return {"content": message}


def send_alerts(
    changes: List[Dict[str, Any]],
    webhook_url: Optional[str],
    timeout: float = DEFAULT_TIMEOUT,
    poster: Optional[Callable[..., requests.Response]] = None,
) -> bool:
    """Send webhook notification for status changes. Returns True if delivered."""
    if not changes:
        return False
    if not webhook_url or not webhook_url.strip():
        print("Info: status changes detected, but WEBHOOK_URL is not set; skipping webhook.")
        return False

    post = poster or requests.post
    payload = format_webhook_payload(changes, webhook_url.strip())
    try:
        response = post(webhook_url.strip(), json=payload, timeout=timeout)
        if response.status_code >= 400:
            print(
                f"Warning: webhook returned HTTP {response.status_code}",
                file=sys.stderr,
            )
            return False
        return True
    except requests.exceptions.RequestException as exc:
        print(f"Warning: failed to send webhook alert ({type(exc).__name__})", file=sys.stderr)
        return False


def build_parser() -> argparse.ArgumentParser:
    default_results = Path(os.environ.get("RESULTS_FILE") or (BASE_DIR / "results" / "history.json"))
    default_state = Path(os.environ.get("STATE_FILE") or (BASE_DIR / "results" / "state.json"))
    default_timeout = parse_timeout(os.environ.get("TIMEOUT"), DEFAULT_TIMEOUT)

    parser = argparse.ArgumentParser(description="Send alerts on website status transitions.")
    parser.add_argument("--results", type=Path, default=default_results)
    parser.add_argument("--state", type=Path, default=default_state)
    parser.add_argument(
        "--webhook",
        default=os.environ.get("WEBHOOK_URL")
        or os.environ.get("DISCORD_WEBHOOK_URL")
        or os.environ.get("SLACK_WEBHOOK_URL")
        or "",
    )
    parser.add_argument("--timeout", type=float, default=default_timeout)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    history = load_history(args.results)
    if not history:
        print("No check history found; nothing to evaluate.")
        return 0

    latest = latest_results_by_site(history)
    previous_state = load_state(args.state)
    changes = detect_changes(latest, previous_state)

    if not changes:
        print("No status transitions detected.")
        save_state(args.state, {site: str(entry["status"]) for site, entry in latest.items()})
        return 0

    for item in changes:
        print(f"Transition: {item['site']} {item['previous']} -> {item['current']}")

    delivered = send_alerts(changes, args.webhook, timeout=args.timeout)
    next_state = dict(previous_state)

    if args.webhook.strip() and not delivered:
        # Keep previous state for changed sites so the next run retries alerting.
        for site, entry in latest.items():
            if site not in {c["site"] for c in changes}:
                next_state[site] = str(entry["status"])
    else:
        for site, entry in latest.items():
            next_state[site] = str(entry["status"])

    save_state(args.state, next_state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
