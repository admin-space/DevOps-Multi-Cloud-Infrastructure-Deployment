from pydantic import BaseModel, EmailStr, Field, model_validator
from typing import List, Dict, Any, Optional
from datetime import datetime

# Auth Schemas
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: Optional[str] = "viewer"  # admin, manager, viewer

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    role: str
    email: str

class PasswordReset(BaseModel):
    email: EmailStr
    new_password: str = Field(..., min_length=6)

# Cost Schemas
class KPIOverview(BaseModel):
    total_monthly_cost: float
    total_annual_cost: float
    potential_savings: float
    resource_count: int
    optimization_opportunities: int
    cost_trend: List[Dict[str, Any]]
    resource_distribution: List[Dict[str, Any]]
    savings_opportunities: List[Dict[str, Any]]

# Chat Schemas
class ChatQuery(BaseModel):
    prompt: str

class ChatResponse(BaseModel):
    response: str
    created_at: datetime

# Recommendation Schemas
class RecommendationResponse(BaseModel):
    id: int
    resource_id: int
    resource_name: str = ""
    resource_type: str = ""
    provider: str
    current_state: Dict[str, Any]
    recommended_state: Dict[str, Any]
    estimated_savings: float
    ai_explanation: Optional[str]
    risk_assessment: str
    confidence_score: float
    status: str
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def extract_resource_fields(cls, data: Any) -> Any:
        if hasattr(data, "resource") and data.resource is not None:
            if isinstance(data, dict):
                data["resource_name"] = data.get("resource_name") or ""
                data["resource_type"] = data.get("resource_type") or ""
            else:
                data_dict = {}
                for key in data.__dict__:
                    if not key.startswith("_"):
                        data_dict[key] = getattr(data, key)
                data_dict["resource_name"] = getattr(data.resource, "name", "")
                data_dict["resource_type"] = getattr(data.resource, "type", "")
                return data_dict
        return data

    class Config:
        from_attributes = True

class RecommendationAction(BaseModel):
    recommendation_id: int
    action: str  # apply, dismiss

# Budget Schemas
class BudgetCreate(BaseModel):
    provider: str
    amount: float
    threshold_percentage: float = 80.0
    alert_emails: Optional[str] = None
    slack_webhook: Optional[str] = None

class BudgetResponse(BaseModel):
    id: int
    provider: str
    amount: float
    threshold_percentage: float
    alert_emails: Optional[str]
    slack_webhook: Optional[str]

    class Config:
        from_attributes = True
