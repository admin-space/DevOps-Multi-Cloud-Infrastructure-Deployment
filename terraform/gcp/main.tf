# GCP Terraform Provisioning Module - CloudWise AI

provider "google" {
  project = var.gcp_project_id
  region  = var.gcp_region
}

# --- VPC NETWORK ---
resource "google_compute_network" "vpc_network" {
  name                    = "vpc-cloudwise"
  auto_create_subnetworks = false
  routing_mode            = "REGIONAL"
}

# --- SUBNETS ---
resource "google_compute_subnetwork" "frontend_subnet" {
  name          = "subnet-frontend"
  ip_cidr_range = var.frontend_subnet_cidr
  region        = var.gcp_region
  network       = google_compute_network.vpc_network.id

  secondary_ip_range {
    range_name    = "gke-pods"
    ip_cidr_range = "10.2.10.0/24"
  }

  secondary_ip_range {
    range_name    = "gke-services"
    ip_cidr_range = "10.2.11.0/24"
  }
}

resource "google_compute_subnetwork" "backend_subnet" {
  name          = "subnet-backend"
  ip_cidr_range = var.backend_subnet_cidr
  region        = var.gcp_region
  network       = google_compute_network.vpc_network.id
}

resource "google_compute_subnetwork" "database_subnet" {
  name          = "subnet-database"
  ip_cidr_range = var.database_subnet_cidr
  region        = var.gcp_region
  network       = google_compute_network.vpc_network.id

  private_ip_google_access = true
}

# --- CLOUD NAT (for private instances to access internet) ---
resource "google_compute_router" "router" {
  name    = "router-cloudwise"
  region  = var.gcp_region
  network = google_compute_network.vpc_network.id
}

resource "google_compute_router_nat" "nat" {
  name                               = "nat-cloudwise"
  router                             = google_compute_router.router.name
  region                             = var.gcp_region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"

  log_config {
    enable = true
    filter = "ERRORS_ONLY"
  }
}

# --- FIREWALL RULES ---
resource "google_compute_firewall" "allow_http" {
  name    = "allow-http"
  network = google_compute_network.vpc_network.name

  allow {
    protocol = "tcp"
    ports    = ["80", "443"]
  }

  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["web-server"]
}

resource "google_compute_firewall" "allow_backend" {
  name    = "allow-backend"
  network = google_compute_network.vpc_network.name

  allow {
    protocol = "tcp"
    ports    = ["8000", "9090"]
  }

  source_tags = ["web-server"]
  target_tags = ["backend"]
}

resource "google_compute_firewall" "allow_database" {
  name    = "allow-database"
  network = google_compute_network.vpc_network.name

  allow {
    protocol = "tcp"
    ports    = ["5432"]
  }

  source_tags = ["backend"]
  target_tags = ["database"]
}

resource "google_compute_firewall" "allow_iap" {
  name    = "allow-iap-ssh"
  network = google_compute_network.vpc_network.name

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }

  source_ranges = ["35.235.240.0/20"]
  target_tags   = ["allow-iap"]
}

# --- COMPUTE - FRONTEND INSTANCES ---
resource "google_compute_instance" "frontend" {
  count        = 2
  name         = "vm-cloudwise-frontend-${count.index + 1}"
  machine_type = "e2-medium"
  zone         = var.gcp_zone
  tags         = ["web-server", "allow-iap"]

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-12"
      size  = 20
      type  = "pd-balanced"
    }
  }

  network_interface {
    subnetwork = google_compute_subnetwork.frontend_subnet.id
    access_config {}
  }

  metadata_startup_script = <<-EOF
    #!/bin/bash
    apt-get update -y
    apt-get install -y docker.io docker-compose
    systemctl enable docker
    systemctl start docker
  EOF

  service_account {
    scopes = ["cloud-platform"]
  }

  labels = {
    environment = var.environment
    role        = "frontend"
  }
}

# --- COMPUTE - BACKEND INSTANCES ---
resource "google_compute_instance" "backend" {
  count        = 2
  name         = "vm-cloudwise-backend-${count.index + 1}"
  machine_type = "e2-standard-2"
  zone         = var.gcp_zone
  tags         = ["backend", "allow-iap"]

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-12"
      size  = 20
      type  = "pd-balanced"
    }
  }

  network_interface {
    subnetwork = google_compute_subnetwork.backend_subnet.id
    access_config {}
  }

  metadata_startup_script = <<-EOF
    #!/bin/bash
    apt-get update -y
    apt-get install -y docker.io docker-compose
    systemctl enable docker
    systemctl start docker
  EOF

  service_account {
    scopes = ["cloud-platform"]
  }

  labels = {
    environment = var.environment
    role        = "backend"
  }
}

# --- DATABASE - CLOUD SQL (PostgreSQL) ---
resource "google_sql_database_instance" "postgres" {
  name             = "psql-cloudwise-prod"
  database_version = "POSTGRES_15"
  region           = var.gcp_region

  settings {
    tier              = "db-custom-2-4096"
    availability_type = "ZONAL"
    disk_size         = 30
    disk_type         = "PD_SSD"

    backup_configuration {
      enabled          = true
      start_time       = "03:00"
      point_in_time_recovery_enabled = true
    }

    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.vpc_network.id
    }

    maintenance_window {
      day  = 7
      hour = 4
    }
  }

  deletion_protection = false
}

resource "google_sql_database" "cloudwise_db" {
  name     = "cloudwise_finops"
  instance = google_sql_database_instance.postgres.name
}

resource "google_sql_user" "db_user" {
  name     = var.db_username
  instance = google_sql_database_instance.postgres.name
  password = var.db_password
}

# --- STORAGE - CLOUD STORAGE BUCKET ---
resource "google_storage_bucket" "reports_bucket" {
  name          = "cloudwise-finops-reports-${var.gcp_project_id}"
  location      = "US"
  force_destroy = true
  storage_class = "STANDARD"

  versioning {
    enabled = true
  }

  uniform_bucket_level_access = true

  labels = {
    environment = var.environment
  }
}

# --- LOAD BALANCER - HTTP(S) ---
resource "google_compute_global_forwarding_rule" "https" {
  name       = "fw-cloudwise-https"
  target     = google_compute_target_https_proxy.https_proxy.id
  port_range = "443"
}

resource "google_compute_target_https_proxy" "https_proxy" {
  name             = "proxy-cloudwise-https"
  url_map          = google_compute_url_map.url_map.id
  ssl_certificates = [google_compute_ssl_certificate.self_signed.id]
}

resource "google_compute_ssl_certificate" "self_signed" {
  name        = "ssl-cloudwise-self-signed"
  private_key = tls_private_key.private_key.private_key_pem
  certificate = tls_self_signed_cert.cert.cert_pem
}

resource "tls_private_key" "private_key" {
  algorithm = "RSA"
  rsa_bits  = 2048
}

resource "tls_self_signed_cert" "cert" {
  private_key_pem = tls_private_key.private_key.private_key_pem

  subject {
    common_name  = "cloudwise.local"
    organization = "CloudWise AI"
  }

  validity_period_hours = 8760

  allowed_uses = [
    "key_encipherment",
    "digital_signature",
    "server_auth",
  ]
}

resource "google_compute_url_map" "url_map" {
  name            = "urlmap-cloudwise"
  default_service = google_compute_backend_service.backend.id
}

resource "google_compute_backend_service" "backend" {
  name                  = "backend-service-cloudwise"
  protocol              = "HTTP"
  port_name             = "http"
  timeout_sec           = 30
  load_balancing_scheme = "EXTERNAL_MANAGED"

  backend {
    group = google_compute_instance_group.frontend_group.id
  }
}

resource "google_compute_instance_group" "frontend_group" {
  name    = "ig-cloudwise-frontend"
  zone    = var.gcp_zone
  network = google_compute_network.vpc_network.id

  instances = google_compute_instance.frontend[*].id

  named_port {
    name = "http"
    port = 80
  }
}

# --- HEALTH CHECK ---
resource "google_compute_health_check" "http" {
  name               = "hc-cloudwise-http"
  check_interval_sec = 10
  timeout_sec        = 5

  http_health_check {
    port = 80
  }
}
