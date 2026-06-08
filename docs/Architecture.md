# CloudWise AI Architecture

This document describes the high-level architecture of the **CloudWise AI** Multi-Cloud Cost Optimization & FinOps Platform.

## System Topography

```
                    +------------------------------------+
                    |        React SPA Frontend          |
                    |   (React 19 + Tailwind + Recharts) |
                    +------------------------------------+
                                      |
                                      | (JSON HTTPS / downloads)
                                      v
                    +------------------------------------+
                    |          FastAPI Backend           |
                    |   (Auth, DB Models, PDF Engine)    |
                    +------------------------------------+
                      |               |                |
                      v               v                v
            +----------------+ +---------------+ +---------------+
            | Cloud SDK Mock | | Vector Search | | PostgreSQL /  |
            |   Collector    | | (Cosine RAG)  | |  SQLite DB    |
            +----------------+ +---------------+ +---------------+
```

## Component Architecture

### 1. Frontend Client (`frontend/`)
* **Framework**: React 19 with TypeScript, compiled using Vite.
* **Styling**: Tailwind CSS with custom glassmorphism components (`glass-card`, scrollbars, and pulse borders) mimicking commercial SaaS platforms.
* **Visuals**: `recharts` for multi-series area metrics mapping cost trends and spend allocations per provider.
* **Session Management**: Lightweight state router. Keeps access tokens securely in `localStorage` and intercepting 401s for automated redirects.

### 2. FastAPI Backend Engine (`backend/`)
* **Framework**: FastAPI (Python 3.12+).
* **Database**: SQLAlchemy models supporting dual-mode (local SQLite for developer velocity, PostgreSQL for container environments).
* **Security & Auth**: OAuth2 schema with JWT Bearer validation. Role-Based Access Control (RBAC) middleware verifying Admin, Manager, and Viewer permissions.

### 3. Cost Optimization Engine (`app/optimization_engine.py`)
Runs heuristics and rules on cloud resource logs to flag:
* **AWS**: Idle EC2 VMs, overprovisioned instance sizes, unattached EBS storage, old backup snapshots, unassociated Elastic IPs, empty RDS database connections, under-utilized EKS Kubernetes node pools.
* **Azure**: Idle virtual machines, unattached storage disks, unassociated public IPs.
* **GCP**: Low CPU compute nodes, unattached persistent storage disks, reserved external IPs.

### 4. AI Explanation & RAG Chat Copilot (`app/ai_agent.py`)
* **AI Explainer**: Triggers calls to OpenAI/Llama endpoints to output risk profiles, confidence ratings, and justifications for each cost leak. Falls back to rule-based simulations when keys are absent.
* **FinOps RAG Chat**: Matches user inquiries against a built-in markdown knowledge base using a term frequency (TF-IDF) cosine similarity index. Combines matching rules with active database savings targets to form a prompt payload sent to the LLM (or mock simulator).

### 5. Report Generator (`app/report_generator.py`)
Uses the `ReportLab` platypus story flow to assemble page structures, tables with alternate row colors, SRE cost graphs, and AI executive briefs into downloadable PDF pages. Supports raw CSV output streaming.

### 6. Alerting and Metrics Monitoring (`app/alerting.py` & `/metrics`)
* **Alerting**: Dispatches warnings when monthly costs exceed thresholds, or alerts SRE teams on high utilization peaks. Dispatches to Slack webhooks, Teams card endpoints, or standard email messages.
* **Metrics**: Exposes internal route performance and database operations to Prometheus via a `/metrics` scrape endpoint.
