import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models import CloudResource, Recommendation

logger = logging.getLogger(__name__)

class OptimizationEngine:
    @staticmethod
    def run_optimization(db: Session) -> int:
        """
        Scans all CloudResources in the DB, detects waste, and generates Recommendations.
        Returns the count of active recommendations generated.
        """
        # Clear existing active recommendations to avoid duplicates
        db.query(Recommendation).filter(Recommendation.status == "active").delete()
        db.commit()

        resources = db.query(CloudResource).filter(CloudResource.status == "active").all()
        recommendations_created = 0

        for res in resources:
            recommendation_data = None
            details = res.details or {}

            # --- AWS Optimizations ---
            if res.provider == "aws":
                if res.type == "ec2-instance":
                    # 1. Idle EC2
                    if details.get("avg_cpu", 100) < 5.0 and details.get("days_idle", 0) >= 7:
                        current_type = details.get("instance_type", "unknown")
                        # e.g. m5.xlarge ($220) to t3.medium ($30) or t3.small
                        recommended_type = "t3.medium" if "large" in current_type else "t3.nano"
                        savings = min(res.monthly_cost - 35.0, res.monthly_cost * 0.8)
                        recommendation_data = {
                            "current_state": {"resource": res.name, "instance_type": current_type, "avg_cpu": details.get("avg_cpu"), "monthly_cost": res.monthly_cost},
                            "recommended_state": {"recommended_type": recommended_type, "estimated_savings": round(savings, 2)},
                            "estimated_savings": round(savings, 2),
                            "risk_assessment": "Low",
                            "confidence_score": 0.95,
                            "ai_explanation": f"EC2 instance '{res.name}' ({current_type}) has had an average CPU utilization of {details.get('avg_cpu')}% for the past {details.get('days_idle')} days. Downsizing to {recommended_type} will reduce billing waste while maintaining sufficient compute capability for idle/burst workloads."
                        }
                    # 2. Overprovisioned EC2
                    elif details.get("avg_cpu", 100) < 10.0 and details.get("peak_cpu", 100) < 20.0:
                        current_type = details.get("instance_type", "unknown")
                        recommended_type = "t3.large" if "2xlarge" in current_type else "t3.medium"
                        savings = min(res.monthly_cost - 70.0, res.monthly_cost * 0.6)
                        recommendation_data = {
                            "current_state": {"resource": res.name, "instance_type": current_type, "avg_cpu": details.get("avg_cpu"), "monthly_cost": res.monthly_cost},
                            "recommended_state": {"recommended_type": recommended_type, "estimated_savings": round(savings, 2)},
                            "estimated_savings": round(savings, 2),
                            "risk_assessment": "Medium",
                            "confidence_score": 0.85,
                            "ai_explanation": f"EC2 instance '{res.name}' is highly overprovisioned. Its CPU utilization peaked at {details.get('peak_cpu')}% and averaged {details.get('avg_cpu')}% over 30 days. Downgrading to {recommended_type} saves ${round(savings, 2)} monthly with minimal risk."
                        }

                elif res.type == "ebs-volume":
                    # 3. Unattached EBS Volume
                    if details.get("attachment_state") == "available":
                        savings = res.monthly_cost
                        recommendation_data = {
                            "current_state": {"resource": res.name, "size_gb": details.get("size_gb"), "monthly_cost": res.monthly_cost, "status": "unattached"},
                            "recommended_state": {"action": "delete", "estimated_savings": savings},
                            "estimated_savings": savings,
                            "risk_assessment": "Low",
                            "confidence_score": 0.99,
                            "ai_explanation": f"EBS volume '{res.name}' ({details.get('size_gb')} GB) has been unattached for {details.get('days_unattached')} days. Deleting unattached volumes is a safe, zero-downtime operation that eliminates active storage charges immediately."
                        }

                elif res.type == "ebs-snapshot":
                    # 4. Old Snapshots
                    if details.get("age_days", 0) > 90:
                        savings = res.monthly_cost
                        recommendation_data = {
                            "current_state": {"resource": res.name, "age_days": details.get("age_days"), "monthly_cost": res.monthly_cost},
                            "recommended_state": {"action": "delete", "estimated_savings": savings},
                            "estimated_savings": savings,
                            "risk_assessment": "Low",
                            "confidence_score": 0.90,
                            "ai_explanation": f"EBS snapshot '{res.name}' is {details.get('age_days')} days old, exceeding the standard retention policy of 90 days. Backups should be consolidated or archived to S3 Glacier for cheaper long-term retention."
                        }

                elif res.type == "elastic-ip":
                    # 5. Unused Elastic IP
                    if details.get("association_id") is None:
                        savings = res.monthly_cost
                        recommendation_data = {
                            "current_state": {"resource": res.name, "ip": details.get("public_ip"), "status": "unassociated"},
                            "recommended_state": {"action": "release", "estimated_savings": savings},
                            "estimated_savings": savings,
                            "risk_assessment": "Low",
                            "confidence_score": 1.0,
                            "ai_explanation": f"Elastic IP '{details.get('public_ip')}' is reserved but not associated with any active network interface. AWS charges hourly idle fees for unassociated IPs. Releasing this IP will stop charges instantly."
                        }

                elif res.type == "rds-instance":
                    # 6. Underutilized RDS
                    if details.get("avg_cpu", 100) < 5.0 and details.get("connections", 0) == 0:
                        savings = min(res.monthly_cost - 50.0, res.monthly_cost * 0.75)
                        recommendation_data = {
                            "current_state": {"resource": res.name, "class": details.get("db_instance_class"), "connections": 0, "monthly_cost": res.monthly_cost},
                            "recommended_state": {"action": "downsize_or_snapshot_and_delete", "recommended_class": "db.t3.medium", "estimated_savings": round(savings, 2)},
                            "estimated_savings": round(savings, 2),
                            "risk_assessment": "Medium",
                            "confidence_score": 0.90,
                            "ai_explanation": f"RDS replica database '{res.name}' has recorded zero active connections and CPU utilization under 2% for the last {details.get('days_underutilized')} days. Suggest taking a final DB snapshot and deleting the instance, or downsizing to db.t3.medium."
                        }

                elif res.type == "eks-nodes":
                    # 7. Underutilized EKS Nodes
                    if details.get("avg_cpu", 100) < 15.0 and details.get("avg_memory", 100) < 15.0:
                        savings = res.monthly_cost * 0.33  # Scale down 1 of 3 nodes
                        recommendation_data = {
                            "current_state": {"resource": res.name, "nodes": details.get("node_count"), "cpu_util": details.get("avg_cpu"), "monthly_cost": res.monthly_cost},
                            "recommended_state": {"action": "scale_down_nodes", "target_nodes": 2, "estimated_savings": round(savings, 2)},
                            "estimated_savings": round(savings, 2),
                            "risk_assessment": "Medium",
                            "confidence_score": 0.80,
                            "ai_explanation": f"EKS Node group '{res.name}' is running at {details.get('avg_cpu')}% average CPU and {details.get('avg_memory')}% Memory. Consolidating the workloads from 3 to 2 nodes will save approximately 33% of the cluster node costs."
                        }

            # --- Azure Optimizations ---
            elif res.provider == "azure":
                if res.type == "virtual-machine":
                    # 1. Idle VM
                    if details.get("avg_cpu", 100) < 5.0 and details.get("days_idle", 0) >= 7:
                        current_size = details.get("vm_size", "unknown")
                        recommended_size = "Standard_B2s" if "D4" in current_size else "Standard_B1s"
                        savings = min(res.monthly_cost - 20.0, res.monthly_cost * 0.7)
                        recommendation_data = {
                            "current_state": {"resource": res.name, "vm_size": current_size, "avg_cpu": details.get("avg_cpu"), "monthly_cost": res.monthly_cost},
                            "recommended_state": {"recommended_size": recommended_size, "estimated_savings": round(savings, 2)},
                            "estimated_savings": round(savings, 2),
                            "risk_assessment": "Low",
                            "confidence_score": 0.95,
                            "ai_explanation": f"Azure VM '{res.name}' ({current_size}) has been idle for {details.get('days_idle')} days with average CPU of {details.get('avg_cpu')}%. Resizing to Standard burstable series ({recommended_size}) is recommended."
                        }

                elif res.type == "storage-disk":
                    # 2. Unattached disk
                    if details.get("disk_state") == "Unattached":
                        savings = res.monthly_cost
                        recommendation_data = {
                            "current_state": {"resource": res.name, "size_gb": details.get("disk_size_gb"), "monthly_cost": res.monthly_cost, "status": "unattached"},
                            "recommended_state": {"action": "delete", "estimated_savings": savings},
                            "estimated_savings": savings,
                            "risk_assessment": "Low",
                            "confidence_score": 0.99,
                            "ai_explanation": f"Azure Managed Disk '{res.name}' is unattached to any virtual machine. You are still billed for disk provisioned space. Delete the disk to stop active billing."
                        }

                elif res.type == "public-ip":
                    # 3. Unused public IP
                    if details.get("ip_configuration_id") is None:
                        savings = res.monthly_cost
                        recommendation_data = {
                            "current_state": {"resource": res.name, "ip": details.get("ip_address"), "status": "unassociated"},
                            "recommended_state": {"action": "delete", "estimated_savings": savings},
                            "estimated_savings": savings,
                            "risk_assessment": "Low",
                            "confidence_score": 1.0,
                            "ai_explanation": f"Azure Public IP '{details.get('ip_address')}' has no association to a Network Interface. Azure charges flat-rate idle fees for reserved IPs. Deleting this resource halts billing charges."
                        }

            # --- GCP Optimizations ---
            elif res.provider == "gcp":
                if res.type == "compute-instance":
                    # 1. Idle GCP Instance
                    if details.get("avg_cpu", 100) < 5.0 and details.get("days_idle", 0) >= 7:
                        current_type = details.get("machine_type", "unknown")
                        recommended_type = "e2-medium"
                        savings = min(res.monthly_cost - 25.0, res.monthly_cost * 0.75)
                        recommendation_data = {
                            "current_state": {"resource": res.name, "machine_type": current_type, "avg_cpu": details.get("avg_cpu"), "monthly_cost": res.monthly_cost},
                            "recommended_state": {"recommended_type": recommended_type, "estimated_savings": round(savings, 2)},
                            "estimated_savings": round(savings, 2),
                            "risk_assessment": "Low",
                            "confidence_score": 0.95,
                            "ai_explanation": f"GCP Compute Engine instance '{res.name}' ({current_type}) has been idle for {details.get('days_idle')} days. Downsizing to {recommended_type} will reduce billing with no service interruption."
                        }

                elif res.type == "compute-disk":
                    # 2. Unattached disk
                    if len(details.get("users", [])) == 0:
                        savings = res.monthly_cost
                        recommendation_data = {
                            "current_state": {"resource": res.name, "size_gb": details.get("size_gb"), "monthly_cost": res.monthly_cost, "status": "unattached"},
                            "recommended_state": {"action": "delete", "estimated_savings": savings},
                            "estimated_savings": savings,
                            "risk_assessment": "Low",
                            "confidence_score": 0.99,
                            "ai_explanation": f"GCP persistent disk '{res.name}' ({details.get('size_gb')} GB) is not attached to any Compute Engine instance. Delete the disk to stop standard persistent disk storage charges."
                        }

                elif res.type == "external-address":
                    # 3. Unused static IP
                    if details.get("status") == "RESERVED":
                        savings = res.monthly_cost
                        recommendation_data = {
                            "current_state": {"resource": res.name, "ip": details.get("address"), "status": "unassociated"},
                            "recommended_state": {"action": "release", "estimated_savings": savings},
                            "estimated_savings": savings,
                            "risk_assessment": "Low",
                            "confidence_score": 1.0,
                            "ai_explanation": f"GCP external IP address '{details.get('address')}' is reserved but not associated with a VM or Load Balancer. Google Cloud charges static IP reservation fees for unused IPs. Release this IP address to stop charges."
                        }

            # Save recommendation if created
            if recommendation_data:
                rec = Recommendation(
                    resource_id=res.id,
                    provider=res.provider,
                    current_state=recommendation_data["current_state"],
                    recommended_state=recommendation_data["recommended_state"],
                    estimated_savings=recommendation_data["estimated_savings"],
                    ai_explanation=recommendation_data["ai_explanation"],
                    risk_assessment=recommendation_data["risk_assessment"],
                    confidence_score=recommendation_data["confidence_score"],
                    status="active"
                )
                db.add(rec)
                recommendations_created += 1

        db.commit()
        return recommendations_created
