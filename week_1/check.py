"""UptimeWatch (Week 1): check websites listed in sites.txt and report status."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SITES_PATH = BASE_DIR / "sites.txt"
DEFAULT_TIMEOUT = 5.0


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


def check_site(url: str, timeout: float = DEFAULT_TIMEOUT) -> Dict[str, Any]:
    """Fetch a single URL and return its status, HTTP code, and latency in ms."""
    start = time.perf_counter()
    try:
        response = requests.get(url, timeout=timeout)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        is_up = response.status_code < 400
        return {
            "site": url,
            "status": "UP" if is_up else "DOWN",
            "status_code": response.status_code,
            "response_ms": elapsed_ms,
            "error": None if is_up else f"HTTP {response.status_code}",
        }
    except requests.exceptions.RequestException as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        return {
            "site": url,
            "status": "DOWN",
            "status_code": None,
            "response_ms": elapsed_ms,
            "error": type(exc).__name__,
        }


def format_table(results: List[Dict[str, Any]]) -> str:
    """Format check results as an aligned terminal table."""
    site_width = max([len("Site"), *(len(r["site"]) for r in results)])
    header = (
        f"{'Site':<{site_width}}  {'Status':<6}  {'Code':>4}  {'Time':>9}  Detail"
    )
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
    parser = argparse.ArgumentParser(description="Check website availability from sites.txt.")
    parser.add_argument(
        "--sites",
        type=Path,
        default=DEFAULT_SITES_PATH,
        help=f"Path to sites list (default: {DEFAULT_SITES_PATH.name})",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"Request timeout in seconds (default: {DEFAULT_TIMEOUT})",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print results as JSON instead of a formatted table",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        sites = load_sites(args.sites)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not sites:
        print("Error: no URLs found in sites file.", file=sys.stderr)
        return 1

    results = [check_site(url, timeout=args.timeout) for url in sites]

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(format_table(results))

    any_down = any(item["status"] != "UP" for item in results)
    return 1 if any_down else 0


if __name__ == "__main__":
    sys.exit(main())
