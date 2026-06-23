# FlowSentinel

DataOps monitoring and alerting for the RAT multi-cloud pipelines.

IoT device telemetry crosses from VusionGroup's Azure side into BigQuery, runs
through dbt, and feeds the campaign marts. When a feed goes stale or a load comes
in suspiciously light, the people delivering campaigns need to know **before** a
campaign reads bad data. FlowSentinel watches every source, raises an alert the
moment one breaches its SLA, and clears it on recovery.

## What it checks

Three pure checks per source (`src/flowsentinel/checks.py`):

- **Freshness** — minutes since the source last loaded, against a per-source SLA.
- **Volume** — latest load size vs a trailing 28-day baseline, via a one-sided
  z-score so only a *drop* (a data-loss symptom) alerts, not a spike. The
  baseline std is floored so very stable feeds don't false-alarm.
- **dbt tests** — rolls up the latest `dbt test` outcomes for the source's models.

## Alerting that doesn't cause fatigue

`src/flowsentinel/alerting.py` is a pure decision function over the current
results and the previous run's state:

- a new WARN/FAIL pages immediately;
- a still-firing alert re-pages only after a cooldown, **unless** it escalated
  (WARN → FAIL), which always pages;
- a source that was alerting and is now OK emits a one-off **RESOLVED** notice.

This is the part that separates a monitor people trust from one they mute.

## Flow

```
 load_audit (every ingest writes a heartbeat row) ─┐
 dbt_test_summary (from CI run_results.json)       ─┤ dbt → monitoring.source_health
 source_sla (per-source thresholds)                ─┘            │
                                                                 ▼
                          runner: freshness + volume + dbt checks → alert router
                                                                 │
                                              Slack / GitLab webhook   +   exit code
                                                                 │
                              (Cloud Scheduler every 5 min; backstop Cloud Monitoring)
```

## Layout

| Path | What it is |
|------|------------|
| `src/flowsentinel/checks.py`   | Freshness / volume / dbt checks → severity |
| `src/flowsentinel/alerting.py` | Dedupe + throttle + escalation + recovery |
| `src/flowsentinel/monitors.py` | Load `source_health` from BigQuery |
| `src/flowsentinel/state.py`    | Persist last-alert state between runs |
| `src/flowsentinel/runner.py`   | Entrypoint; non-zero exit on any FAIL |
| `dbt/models/monitoring/`       | `source_freshness`, `load_volume`, `source_health` |
| `terraform/`                   | Cloud Scheduler + on-call channel + backstop policy |
| `.gitlab-ci.yml`               | ruff → pytest → dbt build → scheduled `monitor` |

## Run locally

```bash
pip install -e ".[dev]"
pytest -q                  # 11 check + alerting tests
```

> Portfolio project. Schemas and identifiers are illustrative, not production data.
