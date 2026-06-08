from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models import User, CostMetric, CloudResource, Recommendation
from app.auth import get_password_hash, create_access_token
from datetime import datetime, timedelta

def test_overview_requires_auth(client: TestClient):
    response = client.get("/api/v1/costs/overview")
    assert response.status_code == 401

def test_overview_endpoints(client: TestClient, db_session: Session):
    # Setup user and auth token
    hashed = get_password_hash("TestPassword123")
    user = User(email="api_user@cloudwise.ai", hashed_password=hashed, role="admin")
    db_session.add(user)
    db_session.commit()
    
    token = create_access_token(data={"sub": user.email})
    headers = {"Authorization": f"Bearer {token}"}
    
    # Setup some dummy cost metrics for last 30 days
    today = datetime.utcnow()
    m1 = CostMetric(date=today, provider="aws", service="ec2", amount=150.0, region="us-east-1")
    m2 = CostMetric(date=today - timedelta(days=5), provider="azure", service="vm", amount=100.0, region="eastus")
    db_session.add_all([m1, m2])
    
    # Setup resource and optimization
    res = CloudResource(
        provider="aws", resource_id="i-test-1", name="box", type="ec2", region="us", monthly_cost=100.0, details={}
    )
    db_session.add(res)
    db_session.commit()
    
    rec = Recommendation(
        resource_id=res.id, provider="aws", current_state={}, recommended_state={}, estimated_savings=45.0,
        risk_assessment="Low", confidence_score=0.9, status="active"
    )
    db_session.add(rec)
    db_session.commit()
    
    # Fetch overview
    response = client.get("/api/v1/costs/overview", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_monthly_cost"] == 250.0
    assert data["potential_savings"] == 45.0
    assert data["resource_count"] == 1
    assert data["optimization_opportunities"] == 1

def test_chat_copilot_endpoint(client: TestClient, db_session: Session):
    # Setup user and auth token
    hashed = get_password_hash("TestPassword123")
    user = User(email="chat_user@cloudwise.ai", hashed_password=hashed, role="viewer")
    db_session.add(user)
    db_session.commit()
    
    token = create_access_token(data={"sub": user.email})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.post(
        "/api/v1/chat/ask",
        json={"prompt": "How much can I save this month?"},
        headers=headers
    )
    assert response.status_code == 200
    assert "response" in response.json()
    assert "savings" in response.json()["response"].lower() or "finops" in response.json()["response"].lower()

def test_download_report_endpoints(client: TestClient, db_session: Session):
    # Setup user and auth token
    hashed = get_password_hash("TestPassword123")
    user = User(email="reporter@cloudwise.ai", hashed_password=hashed, role="viewer")
    db_session.add(user)
    db_session.commit()
    
    token = create_access_token(data={"sub": user.email})
    headers = {"Authorization": f"Bearer {token}"}
    
    # PDF download
    pdf_resp = client.get("/api/v1/reports/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    
    # CSV download
    csv_resp = client.get("/api/v1/reports/csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
