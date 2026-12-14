# UptimeWatch (Week 1)

A command-line website uptime checker in Python. Reads URLs from `sites.txt`, checks each endpoint with a 5-second timeout, reports status codes and response times in milliseconds, and exits with code `1` when any site is down.

## Features

- Configurable target list via `sites.txt` (blank lines and `#` comments are ignored)
- Timeout guard (`timeout=5`) and `RequestException` handling so one unreachable URL never crashes the run
- Treats HTTP status codes `>= 400` as `DOWN`
- Returns exit code `0` when all sites are `UP` and `1` when any site is `DOWN`
- Optional `--json` flag for machine-readable output

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

Run the table report:

```bash
python check.py
```

Check the exit code after running:

```bash
echo $?          # macOS / Linux
echo $LASTEXITCODE  # Windows PowerShell
```

Print JSON output instead of a table:

```bash
python check.py --json
```

## Example Output

```text
Site                                          Status  Code       Time  Detail
-----------------------------------------------------------------------------
https://www.google.com                        UP       200   142.3 ms  OK
https://github.com                            UP       200   198.6 ms  OK
https://httpbin.org/status/200                UP       200   315.4 ms  OK
https://example.com                           UP       200   118.9 ms  OK
https://httpbin.org/status/503                DOWN     503   290.1 ms  HTTP 503
https://nonexistent-uptimewatch-check.invalid DOWN       -    41.2 ms  ConnectionError
-----------------------------------------------------------------------------
Summary: 4/6 sites UP
```

## Configuration (`sites.txt`)

Add one URL per line. Lines starting with `#` are ignored:

```text
https://www.google.com
https://github.com
https://nonexistent-uptimewatch-check.invalid
```
