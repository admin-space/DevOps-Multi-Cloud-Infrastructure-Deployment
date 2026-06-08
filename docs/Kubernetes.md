# Kubernetes Deployment & Manifest Details

This document covers the Kubernetes deployment resources defined in the `kubernetes/` folder.

## Pod Sizing & Resources

To guarantee performance and resource constraints, memory and CPU limits are explicitly configured on all workloads:

| Microservice | Replicas | CPU Requests | CPU Limits | Memory Requests | Memory Limits |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **PostgreSQL** | 1 | - | - | - | - |
| **FastAPI Backend** | 2 | `100m` | `500m` | `256Mi` | `512Mi` |
| **React Frontend** | 2 | `50m` | `200m` | `128Mi` | `256Mi` |

## Manifest Design Details

### 1. Persistent Storage (StatefulSet)
The PostgreSQL engine is configured using a **StatefulSet** (`db`) to guarantee a stable network identity. Volume storage is managed using a `volumeClaimTemplate` allocating 5GB of storage using `ReadWriteOnce` access rules.

### 2. Readiness & Liveness Probes
The backend deployment uses Kubernetes health checks:
* **Readiness Probe**: Queries `/api/v1/costs/overview` on port 8000. Ensures the app doesn't receive network requests until the database connections are initialised.
* **Liveness Probe**: Scrapes `/metrics` on port 8000. Restarts the pod if internal server loops crash.

### 3. Ingress Controller Routing
The `ingress.yaml` file exposes the services to external networks under a single load-balancer port:
* Routes paths starting with `/api` to the backend cluster service on port `8000`.
* Routes `/metrics` to the backend cluster service on port `8000`.
* Routes all other root paths `/` to the frontend static Nginx deployment on port `80`.
