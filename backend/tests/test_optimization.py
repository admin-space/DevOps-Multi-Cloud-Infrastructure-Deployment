from sqlalchemy.orm import Session
from app.models import CloudResource, Recommendation
from app.optimization_engine import OptimizationEngine

def test_optimization_detection_rules(db_session: Session):
    # 1. Seed idle AWS EC2
    aws_idle_ec2 = CloudResource(
        provider="aws",
        resource_id="i-test-idle-ec2-1",
        name="test-idle-box",
        type="ec2-instance",
        region="us-east-1",
        monthly_cost=200.0,
        details={"instance_type": "m5.large", "avg_cpu": 2.1, "days_idle": 10, "status": "running"}
    )
    db_session.add(aws_idle_ec2)
    
    # 2. Seed unattached EBS volume
    aws_unattached_ebs = CloudResource(
        provider="aws",
        resource_id="vol-test-unused-1",
        name="test-volume-unused",
        type="ebs-volume",
        region="us-east-1",
        monthly_cost=80.0,
        details={"size_gb": 500, "attachment_state": "available", "days_unattached": 15}
    )
    db_session.add(aws_unattached_ebs)
    
    # 3. Seed active (non-waste) resource
    active_resource = CloudResource(
        provider="aws",
        resource_id="s3-active-bucket-1",
        name="active-customer-data",
        type="s3-bucket",
        region="us-east-1",
        monthly_cost=150.0,
        details={"size_gb": 5000, "retrieval_activity": "high"}
    )
    db_session.add(active_resource)
    db_session.commit()
    
    # Run optimization scan
    count = OptimizationEngine.run_optimization(db_session)
    
    # We expect 2 recommendations (1 for idle EC2, 1 for unattached EBS, none for the active bucket)
    assert count == 2
    
    # Verify recommendations generated in DB
    recs = db_session.query(Recommendation).all()
    assert len(recs) == 2
    
    # Verify EC2 recommendation
    ec2_rec = db_session.query(Recommendation).filter(Recommendation.provider == "aws", Recommendation.estimated_savings > 100.0).first()
    assert ec2_rec is not None
    assert ec2_rec.risk_assessment == "Low"
    assert "t3.medium" in ec2_rec.recommended_state["recommended_type"]
    
    # Verify EBS recommendation
    ebs_rec = db_session.query(Recommendation).filter(Recommendation.provider == "aws", Recommendation.estimated_savings == 80.0).first()
    assert ebs_rec is not None
    assert ebs_rec.recommended_state["action"] == "delete"
