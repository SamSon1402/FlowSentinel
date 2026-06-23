variable "project_id" {
  type        = string
  description = "GCP project hosting the RAT data platform."
  default     = "mediaperf-rat-prod"
}

variable "region" {
  type        = string
  description = "Region for Cloud Scheduler and the runner service."
  default     = "europe-west1"
}

variable "oncall_email" {
  type        = string
  description = "Address that receives the backstop Cloud Monitoring alert."
}

variable "runner_url" {
  type        = string
  description = "HTTPS endpoint of the Cloud Run service that runs FlowSentinel."
}
