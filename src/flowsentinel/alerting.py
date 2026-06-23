"""Alert routing with dedupe + throttle, so a stuck feed doesn't page every run.

The decision of *what to send* is a pure function (`alerts_to_send`) over the
current check results and the state from the previous run — easy to test. The
webhook POST is kept separate from that logic.

Rules:
  * a new WARN/FAIL pages immediately;
  * a still-firing alert re-pages only after the cooldown, *unless* it escalated
    (WARN -> FAIL), which always pages;
  * a source that was alerting and is now OK emits a one-off RESOLVED notice.
"""
from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass

from flowsentinel.checks import CheckResult, Severity

# state carried between runs: alert key -> (last_sent_epoch, last_severity)
AlertState = dict[str, tuple[float, Severity]]


@dataclass(frozen=True)
class Alert:
    key: str          # "source:check" — stable identity for dedupe
    severity: Severity
    text: str


def alerts_to_send(
    results: list[CheckResult],
    *,
    last_state: AlertState,
    now: float,
    cooldown_s: float,
) -> list[Alert]:
    out: list[Alert] = []
    current_bad: set[str] = set()

    for r in results:
        if r.severity == Severity.OK:
            continue
        key = f"{r.source}:{r.check}"
        current_bad.add(key)
        prev = last_state.get(key)
        if prev is None:
            send = True
        else:
            prev_ts, prev_sev = prev
            send = r.severity > prev_sev or (now - prev_ts) >= cooldown_s
        if send:
            out.append(Alert(key, r.severity, f"[{r.severity}] {r.source}/{r.check} — {r.message}"))

    # resolutions: anything that was alerting last run and is OK now
    for key, (_, prev_sev) in last_state.items():
        if prev_sev != Severity.OK and key not in current_bad:
            out.append(Alert(key, Severity.OK, f"[RESOLVED] {key}"))

    return out


def post_webhook(url: str, alert: Alert, *, opener=urllib.request.urlopen) -> int:
    """POST one alert to a Slack / GitLab incoming webhook. Returns HTTP status."""
    payload = json.dumps({"text": alert.text, "severity": str(alert.severity)}).encode()
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}
    )
    with opener(req, timeout=10) as resp:
        return getattr(resp, "status", 200)
