# Security Controls & Compliance

This guide details the security features, access control mechanisms, and static scanning tools configured across **CloudWise AI**.

## Access Control & Identity (Auth)

### 1. JWT Signature Verification
Authentication uses JSON Web Tokens (JWT) signed with a secure hashing algorithm (`HS256`). Tokens are encoded with a secure encryption key (`JWT_SECRET`) which must be supplied via server environment variables.
* Tokens are issued with a 24-hour expiration duration.
* Refresh tokens are supported with a 7-day expiration timeline to exchange for new access keys without requiring password prompts.

### 2. Role-Based Access Control (RBAC)
FastAPI middleware checks incoming authorization tokens and evaluates user roles. There are three roles defined:
1. **Viewer**: Permits read-only endpoints (dashboard overview, cost charts, query cost explorer, chat with copilot).
2. **Manager**: Permitted read-only endpoints, plus optimization scan triggers (`/scan`) and approving/dismissing savings recommendations.
3. **Admin**: Permitted manager actions, plus creating, deleting, and updating cost budgets (`/budgets`).

## Secrets & Configurations

* Credentials (e.g. JWT secret, DB passwords, OpenAI keys) are **never hardcoded** in source repositories.
* Configuration is managed via Pydantic Settings class `config.py` loaded from shell environment variables.
* Kubernetes Secrets are used to inject sensitive credentials into container runtimes.

## Vulnerability & Dependency Scans

We have integrated static analysis checks directly into our build pipelines:
* **Code Audits (Bandit)**: Bandit scans python code for common security bugs (SQL injections, default passwords).
* **Package Audits (Safety)**: Scans backend packages lists against python vulnerability databases to find compromised package versions.
* **Container Audits (Trivy)**: Trivy scans built Docker container filesystems to locate out-of-date OS binaries (e.g. libssl vulnerability alerts) prior to deployment updates.
