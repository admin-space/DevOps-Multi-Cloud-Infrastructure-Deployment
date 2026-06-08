import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

try:
    # GCP SDK imports
    from google.cloud import compute_v1
    GCP_AVAILABLE = True
except ImportError:
    GCP_AVAILABLE = False

class GCPCollector:
    def __init__(self, credentials: str = None):
        self.credentials = credentials
        if GCP_AVAILABLE and credentials:
            try:
                # Setup real GCP client here
                pass
            except Exception as e:
                logger.warning(f"Failed to initialize real GCP client, using mocks: {e}")

    def collect_resources(self) -> List[Dict[str, Any]]:
        return self._generate_mock_resources()

    def _generate_mock_resources(self) -> List[Dict[str, Any]]:
        resources = []

        # 1. Idle VM (GCP Compute Engine)
        resources.append({
            "provider": "gcp",
            "resource_id": "projects/cloudwise-prod/zones/us-central1-a/instances/gce-jenkins-agent-idle",
            "name": "gce-jenkins-agent-idle",
            "type": "compute-instance",
            "region": "us-central1",
            "monthly_cost": 150.0,  # roughly n2-standard-4
            "details": {
                "machine_type": "n2-standard-4",
                "avg_cpu": 0.8,
                "peak_cpu": 4.2,
                "memory_utilization": 5.0,
                "days_idle": 30,
                "status": "RUNNING"
            }
        })

        # 2. Unused Disk
        resources.append({
            "provider": "gcp",
            "resource_id": "projects/cloudwise-prod/zones/us-central1-a/disks/disk-temp-dump-unused",
            "name": "disk-temp-dump-unused",
            "type": "compute-disk",
            "region": "us-central1",
            "monthly_cost": 48.0,  # 400 GB standard persistent disk
            "details": {
                "size_gb": 400,
                "disk_type": "pd-standard",
                "users": [],  # empty users means unattached
                "days_unused": 50
            }
        })

        # 3. Unused external IP address
        resources.append({
            "provider": "gcp",
            "resource_id": "projects/cloudwise-prod/regions/us-central1/addresses/ip-unused-legacy",
            "name": "ip-unused-legacy",
            "type": "external-address",
            "region": "us-central1",
            "monthly_cost": 7.3,
            "details": {
                "address": "35.210.15.22",
                "status": "RESERVED",  # RESERVED means unassigned in GCP, and GCE charges for this
                "days_unused": 25
            }
        })

        # 4. GCP Cloud Storage (Active, not waste)
        resources.append({
            "provider": "gcp",
            "resource_id": "projects/cloudwise-prod/buckets/cloudwise-archived-data",
            "name": "cloudwise-archived-data",
            "type": "gcs-bucket",
            "region": "us",
            "monthly_cost": 300.0,
            "details": {
                "storage_class": "STANDARD",
                "size_gb": 15000,
                "days_inactive": 5
            }
        })

        return resources
