output "vpc_network_name" {
  description = "Name of the VPC network"
  value       = google_compute_network.vpc_network.name
}

output "frontend_subnet_name" {
  description = "Name of the frontend subnet"
  value       = google_compute_subnetwork.frontend_subnet.name
}

output "backend_subnet_name" {
  description = "Name of the backend subnet"
  value       = google_compute_subnetwork.backend_subnet.name
}

output "frontend_instance_ips" {
  description = "External IPs of frontend instances"
  value       = google_compute_instance.frontend[*].network_interface[0].access_config[0].nat_ip
}

output "backend_instance_ips" {
  description = "External IPs of backend instances"
  value       = google_compute_instance.backend[*].network_interface[0].access_config[0].nat_ip
}

output "cloudsql_connection_name" {
  description = "Cloud SQL connection name for proxy"
  value       = google_sql_database_instance.postgres.connection_name
  sensitive   = true
}

output "cloudsql_public_ip" {
  description = "Cloud SQL public IP (if enabled)"
  value       = google_sql_database_instance.postgres.public_ip_address
}

output "reports_bucket_name" {
  description = "GCS bucket name for reports"
  value       = google_storage_bucket.reports_bucket.name
}

output "load_balancer_ip" {
  description = "Global load balancer IP"
  value       = google_compute_global_forwarding_rule.https.ip_address
}
