# UptimeWatch (Week 2)

Containerized website uptime monitor that persists check history to `results/history.json` and reads configuration from environment variables.

## What Was Added in Week 2

- Appends timestamped check results to `results/history.json` (recovers cleanly if the file is missing or corrupted)
- Environment variable configuration: `TIMEOUT`, `SITES_FILE`, and `RESULTS_FILE`
- Production-style `Dockerfile` running as non-root `appuser` plus `.dockerignore`
- Docker volume persistence across runs

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `TIMEOUT` | `5` | Per-request timeout in seconds |
| `SITES_FILE` | `sites.txt` (`/app/sites.txt` in container) | Path to monitored URLs list |
| `RESULTS_FILE` | `results/history.json` (`/app/results/history.json` in container) | History output path |

## Local Usage

```bash
pip install -r requirements.txt
python check.py
```

Override settings without changing code:

```bash
TIMEOUT=2 python check.py --json
```

## Docker Usage

Build the image:

```bash
docker build -t uptimewatch .
```

Run with a mounted results directory so history persists across container runs:

```bash
# Linux / macOS
docker run --rm -v ./results:/app/results uptimewatch

# Windows PowerShell
docker run --rm -v ${PWD}/results:/app/results uptimewatch
```

Override the timeout at runtime without rebuilding:

```bash
docker run --rm -e TIMEOUT=2 -v ${PWD}/results:/app/results uptimewatch
```

Mount a custom `sites.txt` file (stretch goal):

```bash
docker run --rm \
  -v ${PWD}/sites.txt:/app/sites.txt:ro \
  -v ${PWD}/results:/app/results \
  uptimewatch
```

## Example `results/history.json`

```json
[
  {
    "timestamp": "2026-12-14T12:00:00Z",
    "site": "https://www.google.com",
    "status": "UP",
    "status_code": 200,
    "response_ms": 134.8,
    "error": null
  },
  {
    "timestamp": "2026-12-14T12:00:01Z",
    "site": "https://nonexistent-uptimewatch-check.invalid",
    "status": "DOWN",
    "status_code": null,
    "response_ms": 22.4,
    "error": "ConnectionError"
  }
]
```
