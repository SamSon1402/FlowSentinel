from flowsentinel.checks import (
    Severity,
    dbt_test_check,
    freshness_check,
    volume_check,
    worst,
)


def test_freshness_levels():
    assert freshness_check("s", 3, warn_after=5, error_after=12).severity == Severity.OK
    assert freshness_check("s", 7, warn_after=5, error_after=12).severity == Severity.WARN
    assert freshness_check("s", 15, warn_after=5, error_after=12).severity == Severity.FAIL


def test_volume_drop_fails():
    assert volume_check("s", 100, baseline_mean=2000, baseline_std=150).severity == Severity.FAIL


def test_volume_normal_is_ok():
    assert volume_check("s", 1950, baseline_mean=2000, baseline_std=150).severity == Severity.OK


def test_volume_floors_std_to_avoid_div_zero():
    # a perfectly stable feed (std 0) must not explode; a big drop still fails
    assert volume_check("s", 0, baseline_mean=500, baseline_std=0).severity == Severity.FAIL


def test_dbt_failures_fail():
    assert dbt_test_check("s", passed=37, failed=1).severity == Severity.FAIL
    assert dbt_test_check("s", passed=38, failed=0).severity == Severity.OK


def test_worst_aggregates_severity():
    results = [
        freshness_check("s", 1, warn_after=5, error_after=12),
        dbt_test_check("s", passed=1, failed=1),
    ]
    assert worst(results) == Severity.FAIL
