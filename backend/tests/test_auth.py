from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models import User
from app.auth import get_password_hash

def test_user_registration(client: TestClient, db_session: Session):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "newuser@cloudwise.ai", "password": "TestPassword123", "role": "viewer"}
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Registration successful"
    
    # Check database
    user = db_session.query(User).filter(User.email == "newuser@cloudwise.ai").first()
    assert user is not None
    assert user.role == "viewer"

def test_user_login(client: TestClient, db_session: Session):
    # Insert test user
    hashed = get_password_hash("TestPassword123")
    user = User(email="testlogin@cloudwise.ai", hashed_password=hashed, role="admin")
    db_session.add(user)
    db_session.commit()
    
    # Login attempt
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "testlogin@cloudwise.ai", "password": "TestPassword123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "admin"
    assert data["email"] == "testlogin@cloudwise.ai"

def test_invalid_login(client: TestClient):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "nonexistent@cloudwise.ai", "password": "WrongPassword"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"

def test_password_reset(client: TestClient, db_session: Session):
    # Setup user
    hashed = get_password_hash("OldPassword123")
    user = User(email="reset@cloudwise.ai", hashed_password=hashed, role="viewer")
    db_session.add(user)
    db_session.commit()
    
    # Reset
    response = client.post(
        "/api/v1/auth/reset-password",
        json={"email": "reset@cloudwise.ai", "new_password": "NewSecurePassword123"}
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Password reset successful"
