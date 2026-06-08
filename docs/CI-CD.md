# CI/CD Workflow Documentation

This document describes the continuous integration and deployment (CI/CD) pipelines implemented in CloudWise AI.

## GitHub Actions Pipeline Workflow

The CI/CD workflow is declared inside `.github/workflows/ci-cd.yml` and triggers on pushes or pull requests to the `main` branch.

```mermaid
graph TD
    A[Push to main] --> B[Lint & Format]
    B --> C[Unit Tests]
    C --> D[Security Scans]
    D --> E[Build Docker Images]
    E --> F[Vulnerability Container Scan]
    F --> G[Push to Registry]
    G --> H[Update Kubernetes Tags]
    H --> I[Sync GitOps / ArgoCD]
    I --> J[Run Smoke Tests]
```

## Pipeline Phases

### Phase 1: Quality Checks & Unit Testing (`lint-and-test` job)
* **Python Lint**: Runs `flake8` to parse code structure and syntax alerts.
* **Backend Tests**: Executes `pytest` against SQLite in-memory tables. Measures coverage logs (Coverage report is exported as XML).
* **React Lint**: Executes ESLint on TypeScript pages.

### Phase 2: Security & Static Auditing (SAST)
* **Bandit**: Scans python backend code for vulnerability alerts (e.g. unsafe eval statements, weak hashes).
* **Safety**: Audits Python dependencies against the latest vulnerability databases to flag outdated packages.

### Phase 3: Build & Image Scanning (`build-and-scan` job)
* **Docker Build**: Compiles Docker images for frontend and backend.
* **Trivy Scan**: Scans the compiled backend container layers for system libraries or binary packages vulnerabilities. Reports results directly inside the workflow outputs.

### Phase 4: Push & GitOps Deployment (`push-and-deploy` job)
* **ECR Registry Push**: Authenticates using GitHub secrets credentials and pushes tagged containers (`cloudwise-backend:${GITHUB_SHA}`) to Amazon ECR.
* **Tag Swap**: Updates the target YAML manifests inside `kubernetes/` to match the latest built container hash.
* **Smoke Testing**: Validates application accessibility using curl metrics before closing pipeline jobs.
