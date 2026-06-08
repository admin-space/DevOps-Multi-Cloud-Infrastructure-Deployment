# CloudWise AI Deployment Guide

This document covers local setup instructions using Docker Compose, as well as deployment steps for cloud environments using Kubernetes and GitOps.

## 1. Local Deployment (Docker Compose)

The easiest way to spin up the entire stack (Database, API Backend, React Frontend, Prometheus, and Grafana) is by utilizing Docker Compose.

### Requirements
* Docker and Docker Compose installed.

### Spin-up Commands
Execute the following at the root of the workspace:

```bash
docker-compose up --build -d
```

### Port Allocations
Once all containers boot, you can access the components at the following local ports:
* **Frontend Web Dashboard**: `http://localhost:3000`
* **FastAPI Backend Swagger Docs**: `http://localhost:8000/docs`
* **Prometheus Metrics Engine**: `http://localhost:9090`
* **Grafana Dashboards Console**: `http://localhost:3001` (Credentials: `admin` / `admin`)
* **PostgreSQL Database**: `localhost:5432` (User: `cloudwise` / Password: `cloudwise_secure_pass_2026`)

### Default Seed Logins
Once the app boots, the database seeder automatically populates test users:
* **Admin Role**: User: `admin@cloudwise.ai` | Password: `Password123`
* **Manager Role**: User: `manager@cloudwise.ai` | Password: `Password123`
* **Viewer Role**: User: `viewer@cloudwise.ai` | Password: `Password123`

---

## 2. Production Kubernetes Deployment

The platform is designed to be cloud-native and deployable to EKS or Minikube using the manifests stored in the `kubernetes/` folder.

### Deployment Commands

1. **Create the DB, configurations, and secrets**:
   ```bash
   kubectl apply -f kubernetes/postgres.yaml
   kubectl apply -f kubernetes/backend.yaml
   ```

2. **Deploy the frontend web layer and routing ingress**:
   ```bash
   kubectl apply -f kubernetes/frontend.yaml
   kubectl apply -f kubernetes/ingress.yaml
   ```

3. **Verify running pods**:
   ```bash
   kubectl get pods -n default
   ```

---

## 3. GitOps Integration (ArgoCD)

To configure GitOps automated deployments:

1. Install ArgoCD on your EKS cluster:
   ```bash
   kubectl create namespace argocd
   kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
   ```

2. Apply the CloudWise Application manifest:
   ```bash
   kubectl apply -f argocd/application.yaml
   ```

3. ArgoCD will automatically read the `kubernetes/` folder structure from your repo, synchronize resources, and trigger rolling updates whenever changes are pushed to `main`.
