import sys
import os
from datetime import datetime, timedelta
import random

# Add root folder to python path to import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import Base, engine, SessionLocal
from app.models import User, CostMetric, CloudResource, Budget
from app.auth import get_password_hash
from app.collectors.aws_collector import AWSCollector
from app.collectors.azure_collector import AzureCollector
from app.collectors.gcp_collector import GCPCollector
from app.optimization_engine import OptimizationEngine

def seed_db():
    print("Initializing database tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # 1. Seed Users if not present
        if db.query(User).count() == 0:
            print("Seeding users...")
            hashed_pwd = get_password_hash("Password123")
            users = [
                User(email="admin@cloudwise.ai", hashed_password=hashed_pwd, role="admin"),
                User(email="manager@cloudwise.ai", hashed_password=hashed_pwd, role="manager"),
                User(email="viewer@cloudwise.ai", hashed_password=hashed_pwd, role="viewer"),
            ]
            db.bulk_save_objects(users)
            db.commit()
            print("Users seeded successfully (Password: Password123).")

        # 2. Seed Budgets
        if db.query(Budget).count() == 0:
            print("Seeding budgets...")
            budgets = [
                Budget(provider="aws", amount=12000.0, threshold_percentage=85.0, alert_emails="admin@cloudwise.ai"),
                Budget(provider="azure", amount=8000.0, threshold_percentage=80.0, alert_emails="admin@cloudwise.ai"),
                Budget(provider="gcp", amount=5000.0, threshold_percentage=80.0, alert_emails="admin@cloudwise.ai"),
                Budget(provider="total", amount=25000.0, threshold_percentage=80.0, alert_emails="admin@cloudwise.ai"),
            ]
            db.bulk_save_objects(budgets)
            db.commit()
            print("Budgets seeded.")

        # 3. Seed Cost Metrics (90 days history)
        if db.query(CostMetric).count() == 0:
            print("Seeding 90 days of daily cost metrics...")
            cost_metrics = []
            start_date = datetime.utcnow() - timedelta(days=90)
            
            aws_services = ["ec2", "s3", "rds", "lambda", "ebs", "eks"]
            azure_services = ["vm", "storage", "sql"]
            gcp_services = ["compute", "storage", "sql"]
            
            # Seed daily data
            for i in range(91):
                current_day = start_date + timedelta(days=i)
                is_weekend = current_day.weekday() >= 5
                
                # AWS costs
                for service in aws_services:
                    # Baselines: ec2 is largest, lambda is smallest
                    base = 150.0 if service == "ec2" else 80.0 if service in ["rds", "eks"] else 40.0 if service in ["s3", "ebs"] else 5.0
                    multiplier = 0.8 if is_weekend else 1.0
                    noise = random.uniform(-10.0, 15.0) if service != "lambda" else random.uniform(-1.0, 2.0)
                    amount = max(1.0, base * multiplier + noise)
                    
                    # Add a cost spike in AWS EC2 about 15 days ago (simulates waste anomaly)
                    if service == "ec2" and 10 <= (90 - i) <= 15:
                        amount += 120.0  # launched an expensive box
                        
                    cost_metrics.append(CostMetric(
                        date=current_day,
                        provider="aws",
                        service=service,
                        amount=round(amount, 2),
                        region="us-east-1" if service != "rds" else "eu-west-1"
                    ))

                # Azure costs
                for service in azure_services:
                    base = 110.0 if service == "vm" else 70.0 if service == "sql" else 30.0
                    multiplier = 0.85 if is_weekend else 1.0
                    noise = random.uniform(-8.0, 10.0)
                    amount = max(1.0, base * multiplier + noise)
                    cost_metrics.append(CostMetric(
                        date=current_day,
                        provider="azure",
                        service=service,
                        amount=round(amount, 2),
                        region="eastus"
                    ))

                # GCP costs
                for service in gcp_services:
                    base = 70.0 if service == "compute" else 50.0 if service == "sql" else 20.0
                    multiplier = 0.90 if is_weekend else 1.0
                    noise = random.uniform(-5.0, 7.0)
                    amount = max(1.0, base * multiplier + noise)
                    cost_metrics.append(CostMetric(
                        date=current_day,
                        provider="gcp",
                        service=service,
                        amount=round(amount, 2),
                        region="us-central1"
                    ))

            db.bulk_save_objects(cost_metrics)
            db.commit()
            print(f"Cost metrics seeded. Total rows: {len(cost_metrics)}")

        # 4. Seed Cloud Resources
        if db.query(CloudResource).count() == 0:
            print("Collecting and seeding cloud resources...")
            
            aws_res = AWSCollector().collect_resources()
            azure_res = AzureCollector().collect_resources()
            gcp_res = GCPCollector().collect_resources()
            
            all_res = aws_res + azure_res + gcp_res
            for r in all_res:
                db_res = CloudResource(
                    provider=r["provider"],
                    resource_id=r["resource_id"],
                    name=r["name"],
                    type=r["type"],
                    region=r["region"],
                    monthly_cost=r["monthly_cost"],
                    details=r["details"]
                )
                db.add(db_res)
            db.commit()
            print(f"Inventory seeded. Total resources: {len(all_res)}")

        # 5. Run Optimization Engine to populate recommendations
        print("Running optimization engine to scan resources and generate recommendations...")
        recs_count = OptimizationEngine.run_optimization(db)
        print(f"Optimization run complete. Generated {recs_count} active recommendations.")

    except Exception as e:
        db.rollback()
        print(f"Error seeding DB: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
