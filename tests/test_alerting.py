from flowsentinel.alerting import alerts_to_send
from flowsentinel.checks import CheckResult, Severity


def cr(source, check, sev, msg="m"):
    return CheckResult(source, check, sev, msg)


def test_new_failure_pages():
    out = alerts_to_send(
        [cr("azure_iot", "freshness", Severity.FAIL)],
        last_state={}, now=1000, cooldown_s=1800,
    )
    assert len(out) == 1 and out[0].severity == Severity.FAIL


def test_repeat_within_cooldown_is_suppressed():
    out = alerts_to_send(
        [cr("azure_iot", "freshness", Severity.WARN)],
        last_state={"azure_iot:freshness": (1000.0, Severity.WARN)},
        now=1500, cooldown_s=1800,
    )
    assert out == []


def test_escalation_breaks_cooldown():
    out = alerts_to_send(
        [cr("azure_iot", "freshness", Severity.FAIL)],
        last_state={"azure_iot:freshness": (1000.0, Severity.WARN)},
        now=1100, cooldown_s=1800,
    )
    assert len(out) == 1 and out[0].severity == Severity.FAIL


def test_recovery_emits_resolved():
    out = alerts_to_send(
        [cr("azure_iot", "freshness", Severity.OK)],
        last_state={"azure_iot:freshness": (1000.0, Severity.FAIL)},
        now=1100, cooldown_s=1800,
    )
    assert len(out) == 1 and out[0].severity == Severity.OK and "RESOLVED" in out[0].text


def test_ok_without_history_is_silent():
    out = alerts_to_send(
        [cr("azure_iot", "freshness", Severity.OK)],
        last_state={}, now=1000, cooldown_s=1800,
    )
    assert out == []
