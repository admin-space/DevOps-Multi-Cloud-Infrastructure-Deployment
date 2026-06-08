# CloudWise AI Owl – AI Powered Multi-Cloud Cost Optimization & FinOps Platform

CloudWise AI is an enterprise-grade, portfolio-ready DevOps, Cloud, and AI project demonstrating advanced skills in FinOps Engineering, Site Reliability Engineering (SRE), Platform Engineering, and Cloud Architecture.

The platform provides multi-cloud cost visualization, automated waste detection rules, AI-driven savings recommendations, an AI FinOps chat copilot with RAG, Prometheus metrics, and automated deployment configurations.

---

## Technical Stack & Architecture

### Frontend
* **React 19 + TypeScript + Vite**
* **Tailwind CSS** (Custom glassmorphism theme, glowing borders, animations)
* **Recharts** (Visual cost timelines and allocation charts)
* **Lucide React** (Unified icon design system)

### Backend
* **FastAPI** (Python 3.12+, asynchronous request router)
* **SQLAlchemy** (Object-Relational Mapper; PostgreSQL & SQLite compatible)
* **JWT & RBAC** (Role-based access controls for Admin, Manager, and Viewer permissions)
* **ReportLab** (Automated PDF executive report generation engine)

### AI Agent & RAG
* **AI Explainer**: Dynamically calls OpenAI / Llama to outline cost justifications (with deterministic rule fallback).
* **FinOps Copilot**: Chatbot utilizing a term frequency (TF-IDF) Cosine Similarity vector search database (zero compilation dependencies).

### DevOps & Monitoring
* **Terraform**: Infrastructure-as-code scripts for AWS VPC, RDS Postgres, IAM, EKS, and S3.
* **Kubernetes**: StatefulSets, Deployments, Services, ConfigMaps, Secrets, and Ingress routing rules.
* **GitOps**: ArgoCD synchronization deployment templates.
* **CI/CD**: GitHub Actions pipeline covering python lint, Pytest checks, Bandit SAST security checks, Safety audits, Trivy container scans, and docker builds.
* **Monitoring**: Prometheus scraper configuration and Grafana dashboards for API latencies.

---

## Project Folder Structure

```
cloudwise-ai/
├── .github/workflows/      # Active GitHub Actions CI/CD workflows
├── backend/                # FastAPI application
│   ├── app/                # Application source code
│   │   ├── collectors/     # AWS, Azure, GCP resource collectors & seeder
│   │   ├── config.py       # Configuration settings
│   │   ├── auth.py         # JWT & RBAC Auth rules
│   │   ├── models.py       # SQLAlchemy Database models
│   │   ├── schemas.py      # Pydantic data schemas
│   │   ├── ai_agent.py     # AI Copilot & TF-IDF Cosine RAG Search
│   │   ├── report_generator.py # ReportLab PDF & CSV builder
│   │   ├── alerting.py     # Budget and waste notifications
│   │   └── main.py         # Application entry point
│   ├── tests/              # Pytest backend tests
│   └── Dockerfile          # Backend container builder
├── frontend/               # React + Tailwind SPA
│   ├── src/                # Frontend source code
│   │   ├── components/     # Reusable UI cards, charts, and drawers
│   │   ├── api.ts          # API fetch helper with JWT headers
│   │   ├── App.tsx         # Main entry point and views switcher
│   │   └── main.tsx        # Mounting config
│   ├── index.html          # HTML frame
│   ├── tailwind.config.js  # Tailwind compiler config
│   └── Dockerfile          # Multi-stage frontend container builder
├── terraform/              # Terraform infrastructure configuration
│   ├── aws/                # AWS landing zone (VPC, EKS, RDS, S3)
│   ├── azure/              # Azure mock resources
│   └── gcp/                # GCP mock resources
├── kubernetes/             # EKS/Minikube cluster resources
├── argocd/                 # ArgoCD Application declarations
├── monitoring/             # Observability configurations
│   ├── prometheus/         # Prometheus scraper rules
│   └── grafana/            # Grafana dashboard definitions
├── docs/                   # Full documentation directory
└── docker-compose.yml      # Workspace local startup orchestrator
```

---

## Local Setup Quickstart

To run the complete platform locally including Database, FastAPI Backend, React Frontend, Prometheus, and Grafana:

### 1. Prerequisite Checks
Ensure you have Docker and Docker Compose installed and running.

### 2. Boot Service Containers
In your terminal, navigate to the project directory root and execute:
```bash
docker-compose up --build -d
```

### 3. Service URLs & Ports
Access the services locally in your browser:
* **Frontend Web Dashboard**: [http://localhost:3000](http://localhost:3000)
* **Backend Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
* **Grafana Dashboards**: [http://localhost:3001](http://localhost:3001) (User: `admin` | Password: `admin`)
* **Prometheus Engine**: [http://localhost:9090](http://localhost:9090)

### 4. Authentication Login Credentials
The seeder automatically inserts test profiles. You can sign in with:
* **Admin Privilege (Budget edits)**: `admin@cloudwise.ai` | `Password123`
* **Manager Privilege (Apply waste actions)**: `manager@cloudwise.ai` | `Password123`
* **Viewer Privilege (Read-only)**: `viewer@cloudwise.ai` | `Password123`

---

## Future Roadmap

The platform can be enhanced with the following production features:
* **Karpenter Autoscaler**: Implement AWS Karpenter to automatically right-size Kubernetes clusters and pack nodes efficiently.
* **AWS Cost Categories**: Integrate AWS Organization tags to group resource billing by engineering divisions.
* **Anomalies Detection (Isolation Forests)**: Use machine learning models (scikit-learn) to detect micro-billing spikes or unexpected weekend cost surges dynamically.
* **ArgoCD Rollouts (Canary)**: Set up progressive canary deployments in Kubernetes with automated metric evaluation rollback.
