# Infrastructure as Code (Terraform)

This guide documents the Terraform infrastructure definitions for **CloudWise AI**.

## Terraform Architecture

```
                    +------------------------------------+
                    |           AWS Provider             |
                    +------------------------------------+
                                      |
                                      v
                    +------------------------------------+
                    |       VPC (10.0.0.0/16 Network)    |
                    +------------------------------------+
                      |                                |
                      v (Public Subnet)                v (Private Subnet)
            +--------------------+           +--------------------+
            |  Internet Gateway  |           |     NAT Gateway    |
            |   (Public Elbs)    |           |    (EKS Nodes)     |
            +--------------------+           +--------------------+
                      |                                |
                      v                                v
            +--------------------+           +--------------------+
            | EKS Control Plane  |           |   RDS PostgreSQL   |
            |    (Kubernetes)    |           |   (db.t3.medium)   |
            +--------------------+           +--------------------+
```

## Provisioned AWS Resources

The Terraform files in `terraform/aws/` provision the following cloud architecture:

### 1. Networking (VPC)
* **VPC**: 10.0.0.0/16 virtual network space.
* **Public Subnet**: Subnet `10.0.1.0/24` hosting internet-facing Application Load Balancers (ALBs) mapped to ingress.
* **Private Subnet**: Subnet `10.0.2.0/24` hosting Kubernetes worker nodes and database subnet targets.
* **Internet Gateway**: Routes outbound public egress traffic.

### 2. Databases (RDS PostgreSQL)
* **RDS Instance**: PostgreSQL v15.4 deployed on a `db.t3.medium` database size with 20GB of storage.
* **Subnet Group**: Configured across public/private subnets to comply with AWS multi-Availability Zone constraints.
* **Security Group**: Permits database traffic on port `5432` only from targets within the VPC cidr block.

### 3. Compute (EKS Control Plane)
* **Control Plane**: Amazon EKS Kubernetes Cluster coordinating worker nodes.
* **IAM Role**: Setup role with `AmazonEKSClusterPolicy` policy permissions enabling cluster creation.

### 4. Storage (S3 Bucket)
* **Reports Bucket**: Simple Storage Service (S3) bucket called `cloudwise-finops-reports-bucket-2026` configured to hold generated PDF reports and compliance benchmarks.

## Setup & Deployment Instructions

1. **Initialize Terraform**:
   ```bash
   cd terraform/aws
   terraform init
   ```

2. **Verify Plan**:
   ```bash
   terraform plan -var="db_password=SecretPass123"
   ```

3. **Apply Infrastructure**:
   ```bash
   terraform apply -var="db_password=SecretPass123" -auto-approve
   ```
