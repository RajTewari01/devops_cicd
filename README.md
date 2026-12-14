# UptimeWatch — DevOps & CI/CD Track

![Tests](https://github.com/RajTewari01/devops_cicd/actions/workflows/test.yml/badge.svg)

Week-by-week implementation of **UptimeWatch: Website Uptime Monitor & Status Page**.

**Live Status Page (Week 4):** <https://RajTewari01.github.io/devops_cicd/>

## Weeks

| Week | Focus | Directory |
| --- | --- | --- |
| Week 1 | CLI uptime checker, `sites.txt`, timeouts, exit codes, `--json` | [week_1](./week_1) |
| Week 2 | Environment config, `results/history.json`, `Dockerfile`, `.dockerignore` | [week_2](./week_2) |
| Week 3 | Modular refactoring, `pytest` unit tests, `ruff`, GitHub Actions CI & cron | [week_3](./week_3) |
| Week 4 | Discord/Slack status-change alerts, static status page + Chart.js, GitHub Pages deploy | [week_4](./week_4) |

## Quick Verification

```bash
ruff check week_1 week_2 week_3 week_4
pytest week_3
pytest week_4
```
