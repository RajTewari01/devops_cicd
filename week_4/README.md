# UptimeWatch (Week 4)

![Tests](https://github.com/RajTewari01/devops_cicd/actions/workflows/test.yml/badge.svg)

Automated website availability monitor with Docker packaging, scheduled GitHub Actions checks, status-change alerts to Discord or Slack, and a public static status page deployed on GitHub Pages.

**Live Status Page:** <https://RajTewari01.github.io/devops_cicd/>

## Architecture

```mermaid
flowchart LR
  Sched["GitHub Actions Schedule (*/30 * * * *)"] --> Check["check.py (HTTP + timeout)"]
  Sites["sites.txt"] --> Check
  Check --> Hist["results/history.json"]
  Hist --> Alerts["alerts.py"]
  State["results/state.json"] <--> Alerts
  Alerts -->|"Status change only"| Hook["Discord / Slack Webhook (Secret)"]
  Hist --> Build["build_page.py"]
  Build --> Site["site/index.html + style.css"]
  Site --> Pages["GitHub Pages"]
```

## Features

- **Resilient checker (`check.py`):** Handles timeouts, HTTP 4xx/5xx errors, and missing/corrupted history JSON without crashing.
- **Zero-spam alerts (`alerts.py`):** Tracks last known state in `results/state.json` and sends Discord or Slack webhooks only when a site changes between `UP` and `DOWN`.
- **Static status page (`build_page.py`):** Generates `site/index.html` and `site/style.css` displaying current status, 24-hour uptime percentage, last check timestamp, recent check log, and per-site Chart.js latency graphs.
- **Automated CI/CD:** `test.yml` runs `ruff` and `pytest` on every push/PR; `monitor.yml` checks sites every 30 minutes, sends alerts, commits updated history/site files, and deploys to GitHub Pages.

## Local Usage

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt

python check.py
python alerts.py
python build_page.py
```

Open `site/index.html` in a browser to preview the generated status page locally.

## Testing & Linting

```bash
ruff check .
pytest -v
```

## GitHub Pages & Alert Setup

1. Push the repository to GitHub.
2. In **Settings -> Pages**, set **Source** to **GitHub Actions**.
3. In **Settings -> Secrets and variables -> Actions**, add `WEBHOOK_URL` with your Discord or Slack incoming webhook URL.
4. Trigger **Monitor & Deploy Status Page** manually via **Actions -> workflow_dispatch** (or wait for the 30-minute cron schedule).

## Docker Usage

```bash
docker build -t uptimewatch .
docker run --rm -e TIMEOUT=2 -v ${PWD}/results:/app/results uptimewatch
```
