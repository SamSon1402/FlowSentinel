"""Read current pipeline state from the dbt monitoring models in BigQuery."""
from __future__ import annotations

from dataclasses import dataclass

from google.cloud import bigquery

from flowsentinel.config import settings


@dataclass(frozen=True)
class SourceState:
    source: str
    age_minutes: float
    rows_last_load: int
    baseline_mean: float
    baseline_std: float
    warn_after: float
    error_after: float
    dbt_passed: int
    dbt_failed: int


def load_source_state(client: bigquery.Client) -> list[SourceState]:
    """One row per monitored source, assembled by the `source_health` model."""
    query = f"""
        SELECT
            source,
            age_minutes,
            rows_last_load,
            baseline_mean,
            baseline_std,
            warn_after_min  AS warn_after,
            error_after_min AS error_after,
            dbt_passed,
            dbt_failed
        FROM `{settings.project_id}.{settings.monitoring_dataset}.source_health`
    """
    return [SourceState(**dict(row)) for row in client.query(query).result()]
