import logging
import random
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

try:
    import boto3
    from botocore.exceptions import NoCredentialsError, ClientError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

class AWSCollector:
    def __init__(self, credentials: str = None):
        self.credentials = credentials
        self.session = None
        if BOTO3_AVAILABLE and credentials:
            # Setup real session from credentials if available
            try:
                # Assuming credentials holds a JSON or keys
                pass
            except Exception as e:
                logger.warning(f"Failed to initialize real AWS session, using mocks: {e}")

    def collect_resources(self) -> List[Dict[str, Any]]:
        if self.session:
            # Implementation of real boto3 resource listing would go here.
            # E.g., ec2_client = self.session.client('ec2')
            # For local verification and resume portfolio, we support mock fallback.
            pass
        return self._generate_mock_resources()

    def _generate_mock_resources(self) -> List[Dict[str, Any]]:
        resources = []
        
        # 1. Idle EC2 Instance
        resources.append({
            "provider": "aws",
            "resource_id": "i-0a1b2c3d4e5f6g7h8",
            "name": "prod-payment-worker-idle",
            "type": "ec2-instance",
            "region": "us-east-1",
            "monthly_cost": 292.0,  # roughly m5.xlarge
            "details": {
                "instance_type": "m5.xlarge",
                "avg_cpu": 3.2,
                "peak_cpu": 12.0,
                "memory_utilization": 15.0,
                "days_idle": 14,
                "status": "running"
            }
        })

        # 2. Overprovisioned EC2 Instance
        resources.append({
            "provider": "aws",
            "resource_id": "i-0987654321fedcba0",
            "name": "dev-sandbox-testing",
            "type": "ec2-instance",
            "region": "us-west-2",
            "monthly_cost": 584.0,  # roughly c5.2xlarge
            "details": {
                "instance_type": "c5.2xlarge",
                "avg_cpu": 4.5,
                "peak_cpu": 18.0,
                "memory_utilization": 8.0,
                "days_idle": 0,
                "status": "running"
            }
        })

        # 3. Unattached EBS Volume
        resources.append({
            "provider": "aws",
            "resource_id": "vol-0c1d2e3f4g5h6i7j8",
            "name": "backup-db-volume-unused",
            "type": "ebs-volume",
            "region": "us-east-1",
            "monthly_cost": 120.0,  # 1000 GB gp3
            "details": {
                "size_gb": 1000,
                "volume_type": "gp3",
                "attachment_state": "available",  # 'available' means unattached in AWS
                "days_unattached": 45
            }
        })

        # 4. Old EBS Snapshot
        resources.append({
            "provider": "aws",
            "resource_id": "snap-0123456789abcdef0",
            "name": "temp-migration-snap-2025",
            "type": "ebs-snapshot",
            "region": "us-east-1",
            "monthly_cost": 40.0,
            "details": {
                "volume_id": "vol-0a3b8c9d0e1f2g3h4",
                "size_gb": 800,
                "age_days": 120,
                "description": "Pre-migration temp snapshot"
            }
        })

        # 5. Unused Elastic IP
        resources.append({
            "provider": "aws",
            "resource_id": "eipalloc-0a1b2c3d4e5f6g7",
            "name": "legacy-app-ip",
            "type": "elastic-ip",
            "region": "us-east-1",
            "monthly_cost": 7.3,
            "details": {
                "public_ip": "54.210.12.34",
                "association_id": None,
                "days_unused": 35
            }
        })

        # 6. Underutilized RDS Instance
        resources.append({
            "provider": "aws",
            "resource_id": "db-prod-analytics-replica",
            "name": "prod-analytics-replica",
            "type": "rds-instance",
            "region": "eu-west-1",
            "monthly_cost": 360.0,
            "details": {
                "db_instance_class": "db.m5.2xlarge",
                "engine": "postgres",
                "avg_cpu": 1.8,
                "connections": 0,
                "days_underutilized": 10
            }
        })

        # 7. Underutilized EKS Node Group
        resources.append({
            "provider": "aws",
            "resource_id": "eks-node-group-1",
            "name": "eks-dev-node-pool",
            "type": "eks-nodes",
            "region": "us-east-1",
            "monthly_cost": 876.0,  # 3 x m5.xlarge
            "details": {
                "cluster_name": "dev-kubernetes-cluster",
                "node_count": 3,
                "instance_types": ["m5.xlarge"],
                "avg_cpu": 8.0,
                "avg_memory": 12.0,
                "days_underutilized": 15
            }
        })

        # 8. Optimized S3 Bucket (Active, not waste, to show full inventory)
        resources.append({
            "provider": "aws",
            "resource_id": "s3-prod-customer-assets",
            "name": "prod-customer-assets",
            "type": "s3-bucket",
            "region": "us-east-1",
            "monthly_cost": 450.0,
            "details": {
                "size_gb": 18000,
                "object_count": 1250000,
                "retrieval_activity": "high"
            }
        })

        return resources
