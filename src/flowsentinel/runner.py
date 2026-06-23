"""FlowSentinel runner: evaluate every monitor, route alerts, fail on FAIL.

Runs every few minutes (GitLab scheduled pipeline or a Cloud Run job behind Cloud
Scheduler). Exits non-zero if any source is in FAIL, so the incident surfaces in
the scheduler even if the webhook itself is down.
"""
from __future__ import annotations

import logging
import sys
import time

from google.cloud import bigquery

from flowsentinel import alerting, monitors, state
from flowsentinel.checks import (
    CheckResult,
    Severity,
    dbt_test_check,
    freshness_check,
    volume_check,
    worst,
)
from flowsentinel.config import settings

log = logging.getLogger("flowsentinel")


def evaluate(states: list[monitors.SourceState]) -> list[CheckResult]:
    results: list[CheckResult] = []
    for s in states:
        results.append(
            freshness_check(s.source, s.age_minutes,
                            warn_after=s.warn_after, error_after=s.error_after)
        )
        results.append(
            volume_check(s.source, s.rows_last_load,
                         baseline_mean=s.baseline_mean, baseline_std=s.baseline_std)
        )
        results.append(dbt_test_check(s.source, passed=s.dbt_passed, failed=s.dbt_failed))
    return results


def run() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    client = bigquery.Client(project=settings.project_id, location=settings.location)

    states = monitors.load_source_state(client)
    results = evaluate(states)

    now = time.time()
    alerts = alerting.alerts_to_send(
        results, last_state=state.load_state(), now=now, cooldown_s=settings.cooldown_s
    )
    for alert in alerts:
        log.info("alert: %s", alert.text)
        if settings.webhook_url:
            alerting.post_webhook(settings.webhook_url, alert)

    state.save_state(results, now)

    overall = worst(results)
    log.info("overall severity %s across %d sources", overall, len(states))
    return 1 if overall == Severity.FAIL else 0


if __name__ == "__main__":
    sys.exit(run())
