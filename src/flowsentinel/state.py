"""Persist alert state between runs (local JSON here; a GCS object in prod).

Stores, per alert key, when it last fired and at what severity — the inputs the
router needs to throttle repeats and detect escalations / recoveries.
"""
from __future__ import annotations

import json
import os

from flowsentinel.alerting import AlertState
from flowsentinel.checks import CheckResult, Severity
from flowsentinel.config import settings


def load_state() -> AlertState:
    if not os.path.exists(settings.state_path):
        return {}
    with open(settings.state_path) as fh:
        raw = json.load(fh)
    return {key: (ts, Severity(sev)) for key, (ts, sev) in raw.items()}


def save_state(results: list[CheckResult], now: float) -> None:
    state = {f"{r.source}:{r.check}": (now, int(r.severity)) for r in results}
    with open(settings.state_path, "w") as fh:
        json.dump(state, fh)
