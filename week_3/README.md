# UptimeWatch (Week 3)

![Tests](https://github.com/RajTewari01/devops_cicd/actions/workflows/test.yml/badge.svg)

Automated website uptime monitor with unit tests, linting, and scheduled GitHub Actions workflows that commit results back to the repository every 30 minutes.

## What Was Added in Week 3

- Refactored `check.py` into testable functions (`load_sites`, `check_site`, `load_history`, `append_history`)
- Added `pytest` suite (`tests/test_check.py`) covering UP/DOWN responses, timeouts/exceptions, config parsing, and corrupt history recovery
- Added `.github/workflows/test.yml` to run `ruff` and `pytest` on every push and pull request
- Added `.github/workflows/monitor.yml` running every 30 minutes (`*/30 * * * *`) plus manual `workflow_dispatch`
- Used `if: always()` on the commit step so `results/history.json` is saved even when a monitored site is `DOWN` (exit code `1`)

## Local Testing & Linting

```bash
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
pytest -v
```

## GitHub Actions Workflows

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| `test.yml` | `push`, `pull_request` | Runs `ruff check .` and `pytest` |
| `monitor.yml` | `schedule` (`*/30 * * * *`), `workflow_dispatch` | Runs `check.py` and commits `results/history.json` with `GITHUB_TOKEN` (`contents: write`) |

> **Docker stretch goal tip:** To run the checker inside the Docker container in `monitor.yml`, build with `docker build -t uptimewatch .` and run `docker run --rm -v "${{ github.workspace }}/results:/app/results" uptimewatch` instead of installing Python directly.
