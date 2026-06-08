provider "aws" {
  region = var.aws_region
}

# --- NETWORK / VPC LAYER ---
resource "aws_vpc" "cloudwise_vpc" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name        = "cloudwise-vpc"
    Environment = var.environment
    Project     = "CloudWiseAI"
  }
}

resource "aws_internet_gateway" "gw" {
  vpc_id = aws_vpc.cloudwise_vpc.id

  tags = {
    Name = "cloudwise-igw"
  }
}

# Subnets
resource "aws_subnet" "public_subnet_a" {
  vpc_id            = aws_vpc.cloudwise_vpc.id
  cidr_block        = var.public_subnet_a_cidr
  availability_zone = "${var.aws_region}a"
  map_public_ip_on_launch = true

  tags = {
    Name                     = "cloudwise-public-a"
    "kubernetes.io/role/elb" = "1"
  }
}

resource "aws_subnet" "private_subnet_a" {
  vpc_id            = aws_vpc.cloudwise_vpc.id
  cidr_block        = var.private_subnet_a_cidr
  availability_zone = "${var.aws_region}a"

  tags = {
    Name                              = "cloudwise-private-a"
    "kubernetes.io/role/internal-elb" = "1"
  }
}

# Route Tables
resource "aws_route_table" "public_rt" {
  vpc_id = aws_vpc.cloudwise_vpc.id

  route {
    cidr_block = "0.0.0.0/max"
    gateway_id = aws_internet_gateway.gw.id
  }

  tags = {
    Name = "cloudwise-public-rt"
  }
}

resource "aws_route_table_association" "public_assoc" {
  subnet_id      = aws_subnet.public_subnet_a.id
  route_table_id = aws_route_table.public_rt.id
}

# --- SECURITY GROUPS ---
resource "aws_security_group" "db_sg" {
  name        = "cloudwise-db-sg"
  description = "Allow postgres traffic from backend"
  vpc_id      = aws_vpc.cloudwise_vpc.id

  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/max"]
  }
}

# --- DATABASE LAYER (RDS) ---
resource "aws_db_instance" "postgres" {
  allocated_storage      = 20
  db_name                = "cloudwise_prod"
  engine                 = "postgres"
  engine_version         = "15.4"
  instance_class         = "db.t3.medium"
  username               = var.db_username
  password               = var.db_password
  db_subnet_group_name   = aws_db_subnet_group.db_sub_group.name
  vpc_security_group_ids = [aws_security_group.db_sg.id]
  skip_final_snapshot    = true

  tags = {
    Name = "cloudwise-rds-postgres"
  }
}

resource "aws_db_subnet_group" "db_sub_group" {
  name       = "cloudwise-db-subnet-group"
  subnet_ids = [aws_subnet.public_subnet_a.id, aws_subnet.private_subnet_a.id] # RDS requires at least 2 AZs

  tags = {
    Name = "cloudwise-db-subnet-group"
  }
}

# --- STORAGE LAYER (S3) ---
resource "aws_s3_bucket" "reports_bucket" {
  bucket        = "cloudwise-finops-reports-bucket-2026"
  force_destroy = true

  tags = {
    Name = "cloudwise-reports"
  }
}

# --- COMPUTE / EKS CLUSTER LAYER ---
resource "aws_iam_role" "eks_role" {
  name = "cloudwise-eks-cluster-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "eks.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "eks_policy" {
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKSClusterPolicy"
  role       = aws_iam_role.eks_role.name
}

resource "aws_eks_cluster" "eks" {
  name     = "cloudwise-eks-cluster"
  role_arn = aws_iam_role.eks_role.arn

  vpc_config {
    subnet_ids = [aws_subnet.public_subnet_a.id, aws_subnet.private_subnet_a.id]
  }

  depends_on = [
    aws_iam_role_policy_attachment.eks_policy
  ]
}

# --- VARIABLES & OUTPUTS ---
variable "aws_region" { default = "us-east-1" }
variable "environment" { default = "production" }
variable "vpc_cidr" { default = "10.0.0.0/16" }
variable "public_subnet_a_cidr" { default = "10.0.1.0/24" }
variable "private_subnet_a_cidr" { default = "10.0.2.0/24" }
variable "db_username" { default = "cloudwise" }
variable "db_password" { default = "SuperSecureFinOpsPassword2026" }

output "vpc_id" { value = aws_vpc.cloudwise_vpc.id }
output "rds_endpoint" { value = aws_db_instance.postgres.endpoint }
output "s3_bucket_name" { value = aws_s3_bucket.reports_bucket.id }
output "eks_cluster_name" { value = aws_eks_cluster.eks.name }
