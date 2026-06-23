output "scheduler_job" {
  description = "Cloud Scheduler job that triggers FlowSentinel."
  value       = google_cloud_scheduler_job.run.name
}

output "oncall_channel" {
  description = "Notification channel id for the backstop alert."
  value       = google_monitoring_notification_channel.oncall.id
}
