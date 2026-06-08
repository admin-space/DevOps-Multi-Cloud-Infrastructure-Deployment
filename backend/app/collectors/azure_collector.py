import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

try:
    # Azure SDK imports
    from azure.identity import DefaultAzureCredential
    from azure.mgmt.compute import ComputeManagementClient
    from azure.mgmt.network import NetworkManagementClient
    AZURE_AVAILABLE = True
except ImportError:
    AZURE_AVAILABLE = False

class AzureCollector:
    def __init__(self, credentials: str = None):
        self.credentials = credentials
        self.client = None
        if AZURE_AVAILABLE and credentials:
            try:
                # Setup real client here
                pass
            except Exception as e:
                logger.warning(f"Failed to initialize real Azure client, using mocks: {e}")

    def collect_resources(self) -> List[Dict[str, Any]]:
        return self._generate_mock_resources()

    def _generate_mock_resources(self) -> List[Dict[str, Any]]:
        resources = []

        # 1. Idle VM
        resources.append({
            "provider": "azure",
            "resource_id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/vm-reporting-idle",
            "name": "vm-reporting-idle",
            "type": "virtual-machine",
            "region": "eastus",
            "monthly_cost": 185.0,  # roughly Standard_D4s_v5
            "details": {
                "vm_size": "Standard_D4s_v5",
                "avg_cpu": 1.5,
                "peak_cpu": 5.0,
                "memory_utilization": 10.0,
                "days_idle": 21,
                "status": "running"
            }
        })

        # 2. Overprovisioned Storage (Unused Disk)
        resources.append({
            "provider": "azure",
            "resource_id": "/subscriptions/sub-123/resourceGroups/rg-dev/providers/Microsoft.Compute/disks/disk-scratch-temp-unused",
            "name": "disk-scratch-temp-unused",
            "type": "storage-disk",
            "region": "westeurope",
            "monthly_cost": 80.0,  # 512GB Premium SSD
            "details": {
                "disk_size_gb": 512,
                "disk_state": "Unattached",  # 'Unattached' means unused
                "sku": "Premium_LRS",
                "days_unused": 60
            }
        })

        # 3. Unused Public IP
        resources.append({
            "provider": "azure",
            "resource_id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Network/publicIPAddresses/pip-legacy-ingress",
            "name": "pip-legacy-ingress",
            "type": "public-ip",
            "region": "eastus",
            "monthly_cost": 6.0,
            "details": {
                "ip_address": "40.121.34.56",
                "ip_configuration_id": None,  # None means unassociated
                "days_unused": 40
            }
        })

        # 4. Azure SQL Database (Active, not waste)
        resources.append({
            "provider": "azure",
            "resource_id": "/subscriptions/sub-123/resourceGroups/rg-prod/providers/Microsoft.Sql/servers/sql-prod-db/databases/customer-db",
            "name": "customer-db",
            "type": "sql-database",
            "region": "eastus",
            "monthly_cost": 250.0,
            "details": {
                "sku": "GP_Gen5_4",
                "avg_dtu_utilization": 62.0,
                "storage_used_gb": 120
            }
        })

        return resources
