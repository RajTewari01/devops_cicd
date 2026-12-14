"""UptimeWatch (Week 3): modular website uptime checker with history persistence."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import requests

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_TIMEOUT = 5.0


def parse_timeout(raw: Optional[str], fallback: float = DEFAULT_TIMEOUT) -> float:
    """Parse TIMEOUT env/flag safely, falling back on invalid or non-positive values."""
    if not raw:
        return fallback
    try:
        value = float(raw)
    except ValueError:
        print(f"Warning: invalid TIMEOUT {raw!r}; using {fallback}s", file=sys.stderr)
        return fallback
    if value <= 0:
        print(f"Warning: TIMEOUT must be > 0 (got {raw!r}); using {fallback}s", file=sys.stderr)
        return fallback
    return value


def load_sites(path: Path) -> List[str]:
    """Read URLs from a config file, ignoring blank lines and # comments."""
    if not path.exists():
        raise FileNotFoundError(f"Sites file not found: {path}")

    sites: List[str] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        sites.append(line)
    return sites


def check_site(
    url: str,
    timeout: float = DEFAULT_TIMEOUT,
    getter: Optional[Callable[..., requests.Response]] = None,
) -> Dict[str, Any]:
    """Fetch a single URL and return its structured status dictionary."""
    fetch = getter or requests.get
    checked_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    start = time.perf_counter()
    try:
        response = fetch(url, timeout=timeout)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        is_up = response.status_code < 400
        return {
            "timestamp": checked_at,
            "site": url,
            "status": "UP" if is_up else "DOWN",
            "status_code": response.status_code,
            "response_ms": elapsed_ms,
            "error": None if is_up else f"HTTP {response.status_code}",
        }
    except requests.exceptions.RequestException as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        return {
            "timestamp": checked_at,
            "site": url,
            "status": "DOWN",
            "status_code": None,
            "response_ms": elapsed_ms,
            "error": type(exc).__name__,
        }


def load_history(path: Path) -> List[Dict[str, Any]]:
    """Load existing check history, recovering cleanly if missing or corrupted."""
    if not path.exists():
        return []
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        data = json.loads(raw)
        if not isinstance(data, list):
            print(f"Warning: {path} does not contain a JSON list; resetting history.", file=sys.stderr)
            return []
        return [item for item in data if isinstance(item, dict)]
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Warning: could not read {path} ({exc}); starting fresh history.", file=sys.stderr)
        return []


def append_history(path: Path, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Append new check entries to history.json and return the full history."""
    path.parent.mkdir(parents=True, exist_ok=True)
    history = load_history(path)
    history.extend(results)
    path.write_text(json.dumps(history, indent=2) + "\n", encoding="utf-8")
    return history


def run_checks(sites: List[str], timeout: float = DEFAULT_TIMEOUT) -> List[Dict[str, Any]]:
    """Run check_site across every configured URL."""
    return [check_site(url, timeout=timeout) for url in sites]


def format_table(results: List[Dict[str, Any]]) -> str:
    """Format check results as an aligned terminal table."""
    site_width = max([len("Site"), *(len(r["site"]) for r in results)])
    header = f"{'Site':<{site_width}}  {'Status':<6}  {'Code':>4}  {'Time':>9}  Detail"
    divider = "-" * len(header)
    lines = [header, divider]

    for item in results:
        code_text = str(item["status_code"]) if item["status_code"] is not None else "-"
        time_text = f"{item['response_ms']:.1f} ms"
        detail = item["error"] or "OK"
        lines.append(
            f"{item['site']:<{site_width}}  {item['status']:<6}  "
            f"{code_text:>4}  {time_text:>9}  {detail}"
        )

    up_count = sum(1 for r in results if r["status"] == "UP")
    lines.append(divider)
    lines.append(f"Summary: {up_count}/{len(results)} sites UP")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    default_sites = Path(os.environ.get("SITES_FILE") or (BASE_DIR / "sites.txt"))
    default_results = Path(os.environ.get("RESULTS_FILE") or (BASE_DIR / "results" / "history.json"))
    default_timeout = parse_timeout(os.environ.get("TIMEOUT"), DEFAULT_TIMEOUT)

    parser = argparse.ArgumentParser(description="Check website availability and save history.")
    parser.add_argument(
        "--sites",
        type=Path,
        default=default_sites,
        help="Path to sites list (env: SITES_FILE)",
    )
    parser.add_argument(
        "--results",
        type=Path,
        default=default_results,
        help="Path to history JSON file (env: RESULTS_FILE)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=default_timeout,
        help="Request timeout in seconds (env: TIMEOUT)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print current check results as JSON instead of a table",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    timeout = args.timeout if args.timeout > 0 else DEFAULT_TIMEOUT

    try:
        sites = load_sites(args.sites)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not sites:
        print("Error: no URLs found in sites file.", file=sys.stderr)
        return 1

    results = run_checks(sites, timeout=timeout)
    append_history(args.results, results)

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(format_table(results))

    any_down = any(item["status"] != "UP" for item in results)
    return 1 if any_down else 0


if __name__ == "__main__":
    sys.exit(main())
