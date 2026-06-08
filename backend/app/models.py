from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="viewer")  # admin, manager, viewer
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class CostMetric(Base):
    __tablename__ = "cost_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, nullable=False, index=True)
    provider = Column(String, nullable=False, index=True)  # aws, azure, gcp
    service = Column(String, nullable=False, index=True)   # ec2, s3, vm, sql, etc.
    amount = Column(Float, nullable=False)
    region = Column(String, nullable=False)

class CloudResource(Base):
    __tablename__ = "cloud_resources"
    
    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String, nullable=False, index=True)  # aws, azure, gcp
    resource_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False, index=True)      # ec2-instance, s3-bucket, vm, etc.
    region = Column(String, nullable=False)
    monthly_cost = Column(Float, nullable=False)
    details = Column(JSON, nullable=False)                 # CPU, Memory, Disk, association status
    status = Column(String, default="active")              # active, terminated
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    recommendations = relationship("Recommendation", back_populates="resource", cascade="all, delete-orphan")

class Recommendation(Base):
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(Integer, ForeignKey("cloud_resources.id", ondelete="CASCADE"), nullable=False)
    provider = Column(String, nullable=False, index=True)
    current_state = Column(JSON, nullable=False)           # details of instance type, utilization
    recommended_state = Column(JSON, nullable=False)       # recommended size/type, estimated cost
    estimated_savings = Column(Float, nullable=False)
    ai_explanation = Column(String, nullable=True)
    risk_assessment = Column(String, nullable=False)       # Low, Medium, High
    confidence_score = Column(Float, nullable=False)       # 0.0 to 1.0
    status = Column(String, default="active")              # active, dismissed, applied
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    resource = relationship("CloudResource", back_populates="recommendations")

class Budget(Base):
    __tablename__ = "budgets"
    
    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String, nullable=False, index=True)  # aws, azure, gcp, total
    amount = Column(Float, nullable=False)
    threshold_percentage = Column(Float, default=80.0)      # notify when cost reaches x% of budget
    alert_emails = Column(String, nullable=True)           # comma separated email list
    slack_webhook = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class ChatHistory(Base):
    __tablename__ = "chat_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    prompt = Column(String, nullable=False)
    response = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
