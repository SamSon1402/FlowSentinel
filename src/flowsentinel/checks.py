"""The check engine: turn raw pipeline state into pass / warn / fail signals.

Each check is a pure function from observed state to a CheckResult, so they are
trivial to unit-test and reason about. The runner evaluates them across every
monitored source and hands the results to the alert router.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class Severity(IntEnum):
    OK = 0
    WARN = 1
    FAIL = 2

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True)
class CheckResult:
    source: str
    check: str
    severity: Severity
    message: str


def freshness_check(
    source: str,
    age_minutes: float,
    *,
    warn_after: float,
    error_after: float,
) -> CheckResult:
    """Stale-data SLA: how long since this source last loaded a row."""
    if age_minutes >= error_after:
        return CheckResult(source, "freshness", Severity.FAIL,
                           f"stale {age_minutes:.0f}m (SLA {error_after:.0f}m)")
    if age_minutes >= warn_after:
        return CheckResult(source, "freshness", Severity.WARN,
                           f"ageing {age_minutes:.0f}m (warn {warn_after:.0f}m)")
    return CheckResult(source, "freshness", Severity.OK, f"fresh {age_minutes:.0f}m")


def volume_check(
    source: str,
    rows: int,
    *,
    baseline_mean: float,
    baseline_std: float,
    z_threshold: float = 3.0,
) -> CheckResult:
    """Catch a feed that is 'loading' but with anomalously few rows.

    One-sided z-score against the trailing baseline — only a *drop* signals data
    loss; a spike does not. The baseline std is floored so a very stable feed
    (std ~ 0) does not divide by ~0 and false-alarm on the slightest wobble.
    """
    std = max(baseline_std, 1.0)
    z = (rows - baseline_mean) / std
    if z <= -z_threshold:
        return CheckResult(source, "volume", Severity.FAIL,
                           f"{rows} rows, {abs(z):.1f}σ below baseline {baseline_mean:.0f}")
    if z <= -z_threshold / 1.5:
        return CheckResult(source, "volume", Severity.WARN,
                           f"{rows} rows, {abs(z):.1f}σ below baseline {baseline_mean:.0f}")
    return CheckResult(source, "volume", Severity.OK,
                       f"{rows} rows (~baseline {baseline_mean:.0f})")


def dbt_test_check(source: str, *, passed: int, failed: int) -> CheckResult:
    """Roll up the dbt test outcomes for a source's models."""
    total = passed + failed
    if failed > 0:
        return CheckResult(source, "dbt_tests", Severity.FAIL, f"{failed} failing / {total}")
    return CheckResult(source, "dbt_tests", Severity.OK, f"{passed}/{total} passing")


def worst(results: list[CheckResult]) -> Severity:
    """Highest severity across a set of results."""
    return max((r.severity for r in results), default=Severity.OK)
