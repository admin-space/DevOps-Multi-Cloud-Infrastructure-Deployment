import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Depends, HTTPException, status, Response, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.config import settings
from app.database import get_db, Base, engine
from app.models import User, CostMetric, CloudResource, Recommendation, Budget, ChatHistory
from app.auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    get_current_user,
    require_admin,
    require_manager,
    require_viewer
)
from app.schemas import (
    UserRegister, UserLogin, TokenResponse, PasswordReset,
    KPIOverview, ChatQuery, ChatResponse,
    RecommendationResponse, RecommendationAction,
    BudgetCreate, BudgetResponse
)
from app.optimization_engine import OptimizationEngine
from app.ai_agent import AIAgent
from app.report_generator import ReportGenerator
from app.alerting import AlertingService
from app.collectors.seed_data import seed_db

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.PROJECT_NAME, version="1.0.0")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup Seeding and Schema Check
@app.on_event("startup")
def startup_event():
    try:
        logger.info("Initializing Database...")
        Base.metadata.create_all(bind=engine)
        # Check if database needs seeding (e.g. if User count is 0)
        db = engine.raw_connection()
        cursor = db.cursor()
        # Simple check depending on database
        cursor.execute("SELECT count(*) FROM users;")
        user_count = cursor.fetchone()[0]
        cursor.close()
        db.close()
        
        if user_count == 0:
            logger.info("Empty database detected. Running seeding scripts...")
            seed_db()
    except Exception as e:
        logger.warning(f"Startup check failed or seeding already completed: {e}")
        # Secondary fallback logic to initialize tables
        try:
            Base.metadata.create_all(bind=engine)
            seed_db()
        except Exception as ex:
            logger.error(f"Force db initialization failed: {ex}")

# Prometheus Instrumentation
try:
    from prometheus_fastapi_instrumentator import Instrumentator
    Instrumentator().instrument(app).expose(app)
except ImportError:
    @app.get("/metrics")
    def metrics():
        # Custom mock metrics if instrumentator is absent
        return Response(
            content="# HELP http_requests_total Total number of HTTP requests\n# TYPE http_requests_total counter\nhttp_requests_total{method=\"GET\",status=\"200\"} 10.0\n",
            media_type="text/plain"
        )

# ==========================================
# AUTH ENDPOINTS
# ==========================================
@app.post(f"{settings.API_V1_STR}/auth/register", response_model=Dict[str, str])
def register(user_in: UserRegister, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user_in.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_pwd = get_password_hash(user_in.password)
    user = User(
        email=user_in.email,
        hashed_password=hashed_pwd,
        role=user_in.role
    )
    db.add(user)
    db.commit()
    return {"message": "Registration successful"}

@app.post(f"{settings.API_V1_STR}/auth/login", response_model=TokenResponse)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": user.email})
    refresh_token = create_refresh_token(data={"sub": user.email})
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "role": user.role,
        "email": user.email
    }

@app.post(f"{settings.API_V1_STR}/auth/reset-password", response_model=Dict[str, str])
def reset_password(req: PasswordReset, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.hashed_password = get_password_hash(req.new_password)
    db.commit()
    return {"message": "Password reset successful"}

# ==========================================
# DASHBOARD / COSTS ENDPOINTS
# ==========================================
@app.get(f"{settings.API_V1_STR}/costs/overview", response_model=KPIOverview)
def get_costs_overview(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    # 1. Total monthly costs (last 30 days of metrics)
    date_30_days_ago = datetime.utcnow() - timedelta(days=30)
    metrics = db.query(CostMetric).filter(CostMetric.date >= date_30_days_ago).all()
    monthly_cost = sum(m.amount for m in metrics)
    annual_cost = monthly_cost * 12

    # 2. Potential Savings
    active_recs = db.query(Recommendation).filter(Recommendation.status == "active").all()
    potential_savings = sum(r.estimated_savings for r in active_recs)

    # 3. Active Resources
    resources_count = db.query(CloudResource).filter(CloudResource.status == "active").count()

    # 4. Opportunities count
    opportunities_count = len(active_recs)

    # 5. Cost Trend (aggregated daily costs over last 30 days)
    # Return formatted list: [{"date": "YYYY-MM-DD", "aws": x, "azure": y, "gcp": z}]
    trend_query = db.query(
        func.date(CostMetric.date).label('day'),
        CostMetric.provider,
        func.sum(CostMetric.amount)
    ).filter(CostMetric.date >= date_30_days_ago)\
     .group_by(func.date(CostMetric.date), CostMetric.provider)\
     .order_by(func.date(CostMetric.date)).all()

    # Structure trends data
    trend_map = {}
    for day, provider, amount in trend_query:
        day_str = str(day)
        if day_str not in trend_map:
            trend_map[day_str] = {"date": day_str, "aws": 0.0, "azure": 0.0, "gcp": 0.0}
        trend_map[day_str][provider] = round(amount, 2)
    
    cost_trend = sorted(list(trend_map.values()), key=lambda x: x["date"])

    # 6. Resource distribution (by provider)
    distribution_query = db.query(
        CloudResource.provider,
        func.count(CloudResource.id),
        func.sum(CloudResource.monthly_cost)
    ).filter(CloudResource.status == "active").group_by(CloudResource.provider).all()

    resource_distribution = []
    for provider, count, cost in distribution_query:
        resource_distribution.append({
            "name": provider.upper(),
            "value": count,
            "cost": round(cost or 0.0, 2)
        })

    # 7. Savings Opportunities details
    savings_opportunities = []
    for r in active_recs:
        savings_opportunities.append({
            "resource_name": r.resource.name,
            "provider": r.provider.upper(),
            "type": r.resource.type,
            "savings": r.estimated_savings,
            "risk": r.risk_assessment
        })

    return {
        "total_monthly_cost": round(monthly_cost, 2),
        "total_annual_cost": round(annual_cost, 2),
        "potential_savings": round(potential_savings, 2),
        "resource_count": resources_count,
        "optimization_opportunities": opportunities_count,
        "cost_trend": cost_trend,
        "resource_distribution": resource_distribution,
        "savings_opportunities": savings_opportunities
    }

@app.get(f"{settings.API_V1_STR}/costs/explorer")
def get_cost_explorer(
    provider: Optional[str] = None,
    service: Optional[str] = None,
    days: int = 30,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer)
):
    """
    Exposes granular cost structures. Aggregates daily, weekly, or monthly spend by provider and service.
    """
    start_date = datetime.utcnow() - timedelta(days=days)
    query = db.query(CostMetric).filter(CostMetric.date >= start_date)
    
    if provider:
        query = query.filter(CostMetric.provider == provider.lower())
    if service:
        query = query.filter(CostMetric.service == service.lower())
        
    metrics = query.order_by(CostMetric.date.desc()).all()
    
    # Calculate service and provider breakdowns
    service_breakdown = {}
    provider_breakdown = {}
    
    for m in metrics:
        service_breakdown[m.service] = service_breakdown.get(m.service, 0.0) + m.amount
        provider_breakdown[m.provider] = provider_breakdown.get(m.provider, 0.0) + m.amount
        
    # Format breakdowns
    services_list = [{"name": k, "value": round(v, 2)} for k, v in service_breakdown.items()]
    providers_list = [{"name": k.upper(), "value": round(v, 2)} for k, v in provider_breakdown.items()]
    
    # Daily costs
    daily_map = {}
    for m in metrics:
        day_str = m.date.strftime("%Y-%m-%d")
        if day_str not in daily_map:
            daily_map[day_str] = 0.0
        daily_map[day_str] += m.amount
        
    daily_costs = [{"date": k, "cost": round(v, 2)} for k, v in sorted(daily_map.items())]
    
    return {
        "total": round(sum(m.amount for m in metrics), 2),
        "daily_costs": daily_costs,
        "service_breakdown": services_list,
        "provider_breakdown": providers_list
    }

# ==========================================
# OPTIMIZATION RECOMMENDATIONS ENDPOINTS
# ==========================================
@app.get(f"{settings.API_V1_STR}/optimizations/active", response_model=List[RecommendationResponse])
def get_active_recommendations(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    return db.query(Recommendation).filter(Recommendation.status == "active").all()

@app.post(f"{settings.API_V1_STR}/optimizations/action", response_model=Dict[str, str])
def act_on_recommendation(
    action_in: RecommendationAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager)
):
    rec = db.query(Recommendation).filter(Recommendation.id == action_in.recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
        
    if action_in.action == "apply":
        rec.status = "applied"
        # Simulate applying optimization - e.g., terminate or downsize underlying resource cost
        res = db.query(CloudResource).filter(CloudResource.id == rec.resource_id).first()
        if res:
            if rec.recommended_state.get("action") == "delete" or rec.recommended_state.get("action") == "release":
                res.status = "terminated"
                res.monthly_cost = 0.0
            elif rec.recommended_state.get("estimated_savings"):
                res.monthly_cost = max(0.0, res.monthly_cost - rec.estimated_savings)
    elif action_in.action == "dismiss":
        rec.status = "dismissed"
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Must be 'apply' or 'dismiss'")
        
    db.commit()
    return {"message": f"Recommendation successfully {rec.status}"}

@app.post(f"{settings.API_V1_STR}/optimizations/scan", response_model=Dict[str, str])
def trigger_optimization_scan(db: Session = Depends(get_db), current_user: User = Depends(require_manager)):
    logger.info("Executing custom manual cloud resource scan...")
    # Re-run seeder or resource collectors to update db
    # For local dev execution, running optimization scans resources and populates DB
    count = OptimizationEngine.run_optimization(db)
    return {"message": f"Scan finished successfully. Found {count} opportunities."}

# ==========================================
# FINOPS COPILOT CHAT ENDPOINT
# ==========================================
@app.post(f"{settings.API_V1_STR}/chat/ask", response_model=ChatResponse)
def ask_copilot(query_in: ChatQuery, db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    response_text = AIAgent.chat_copilot(db, query_in.prompt)
    
    # Log to ChatHistory
    history = ChatHistory(
        user_id=current_user.id,
        prompt=query_in.prompt,
        response=response_text
    )
    db.add(history)
    db.commit()
    
    return {
        "response": response_text,
        "created_at": datetime.utcnow()
    }

# ==========================================
# REPORT MODULE ENDPOINTS
# ==========================================
@app.get(f"{settings.API_V1_STR}/reports/pdf")
def download_pdf_report(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    pdf_buffer = ReportGenerator.generate_pdf_report(db)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=CloudWise_AI_FinOps_Report_{datetime.utcnow().strftime('%Y%m%d')}.pdf"}
    )

@app.get(f"{settings.API_V1_STR}/reports/csv")
def download_csv_report(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    csv_data = ReportGenerator.generate_csv_report(db)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=CloudWise_AI_FinOps_Report_{datetime.utcnow().strftime('%Y%m%d')}.csv"}
    )

# ==========================================
# BUDGETS & ALERTS ENDPOINTS
# ==========================================
@app.post(f"{settings.API_V1_STR}/alerts/trigger-check", response_model=List[str])
def trigger_alert_check(db: Session = Depends(get_db), current_user: User = Depends(require_manager)):
    budget_alerts = AlertingService.check_budgets_and_alert(db)
    resource_alerts = AlertingService.check_resource_alerts(db)
    return budget_alerts + resource_alerts

@app.get(f"{settings.API_V1_STR}/budgets", response_model=List[BudgetResponse])
def get_budgets(db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    return db.query(Budget).all()

@app.post(f"{settings.API_V1_STR}/budgets", response_model=BudgetResponse)
def create_or_update_budget(
    budget_in: BudgetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    budget = db.query(Budget).filter(Budget.provider == budget_in.provider).first()
    if budget:
        budget.amount = budget_in.amount
        budget.threshold_percentage = budget_in.threshold_percentage
        budget.alert_emails = budget_in.alert_emails
        budget.slack_webhook = budget_in.slack_webhook
    else:
        budget = Budget(
            provider=budget_in.provider,
            amount=budget_in.amount,
            threshold_percentage=budget_in.threshold_percentage,
            alert_emails=budget_in.alert_emails,
            slack_webhook=budget_in.slack_webhook
        )
        db.add(budget)
    db.commit()
    db.refresh(budget)
    return budget
