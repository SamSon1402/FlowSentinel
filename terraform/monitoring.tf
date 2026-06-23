# FlowSentinel runs its own check/alert logic; Terraform provisions the schedule
# that invokes it and a backstop Cloud Monitoring channel for the case where the
# runner itself stops reporting.

resource "google_service_account" "scheduler" {
  account_id   = "flowsentinel-scheduler"
  display_name = "FlowSentinel scheduler invoker"
}

resource "google_cloud_scheduler_job" "run" {
  name      = "flowsentinel-run"
  schedule  = "*/5 * * * *" # every 5 minutes
  time_zone = "Europe/Paris"
  region    = var.region

  http_target {
    http_method = "POST"
    uri         = var.runner_url

    oidc_token {
      service_account_email = google_service_account.scheduler.email
      audience              = var.runner_url
    }
  }

  retry_config {
    retry_count = 1
  }
}

resource "google_monitoring_notification_channel" "oncall" {
  display_name = "RAT data on-call"
  type         = "email"
  labels = {
    email_address = var.oncall_email
  }
}

# Backstop: alert if the scheduler job stops succeeding (runner is down).
resource "google_monitoring_alert_policy" "runner_heartbeat" {
  display_name = "FlowSentinel runner not reporting"
  combiner     = "OR"

  conditions {
    display_name = "Scheduler job failing"
    condition_threshold {
      filter = join("", [
        "resource.type = \"cloud_scheduler_job\" AND ",
        "metric.type = \"cloudscheduler.googleapis.com/job/attempt_count\" AND ",
        "metric.label.response_code != \"200\""
      ])
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "600s"
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_COUNT"
      }
    }
  }

  notification_channels = [google_monitoring_notification_channel.oncall.id]
}
