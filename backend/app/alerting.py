import logging
import smtplib
from email.mime.text import MIMEText
from typing import List, Optional
from datetime import datetime
import urllib.request
import json
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Budget, CostMetric, CloudResource

logger = logging.getLogger(__name__)

class AlertingService:
    @staticmethod
    def send_slack_alert(webhook_url: str, message: str) -> bool:
        if not webhook_url:
            logger.info(f"[Slack Alert Simulated] {message}")
            return True
        try:
            req = urllib.request.Request(
                webhook_url,
                data=json.dumps({"text": message}).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )
            with urllib.request.urlopen(req) as response:
                return response.status == 200
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False

    @staticmethod
    def send_teams_alert(webhook_url: str, message: str) -> bool:
        if not webhook_url:
            logger.info(f"[Teams Alert Simulated] {message}")
            return True
        try:
            payload = {
                "@type": "MessageCard",
                "@context": "http://schema.org/extensions",
                "themeColor": "0076D7",
                "summary": "CloudWise AI Alert",
                "sections": [{
                    "activityTitle": "CloudWise AI Notification",
                    "text": message
                }]
            }
            req = urllib.request.Request(
                webhook_url,
                data=json.dumps(payload).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )
            with urllib.request.urlopen(req) as response:
                return response.status == 200
        except Exception as e:
            logger.error(f"Failed to send Teams alert: {e}")
            return False

    @staticmethod
    def send_email_alert(to_emails: List[str], subject: str, body: str) -> bool:
        if not settings.SMTP_HOST or not settings.SMTP_USER:
            logger.info(f"[Email Alert Simulated] To: {to_emails} | Subject: {subject} | Body: {body}")
            return True
        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = settings.ALERT_EMAIL_FROM
            msg['To'] = ", ".join(to_emails)

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                if settings.SMTP_PASSWORD:
                    server.starttls()
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.ALERT_EMAIL_FROM, to_emails, msg.as_string())
            return True
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False

    @staticmethod
    def check_budgets_and_alert(db: Session) -> List[str]:
        """
        Calculates spending for current month, compares with budgets, and dispatches alerts.
        """
        triggered_alerts = []
        budgets = db.query(Budget).all()
        
        # Approximate current month spend
        first_day_of_month = datetime_now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        for budget in budgets:
            if budget.provider == "total":
                metrics = db.query(CostMetric).filter(CostMetric.date >= first_day_of_month).all()
            else:
                metrics = db.query(CostMetric).filter(
                    CostMetric.date >= first_day_of_month,
                    CostMetric.provider == budget.provider
                ).all()
                
            spend = sum(m.amount for m in metrics)
            threshold_amount = (budget.amount * budget.threshold_percentage) / 100.0
            
            if spend >= budget.amount:
                msg = f"⚠️ [CRITICAL] CloudWise AI: Budget for '{budget.provider}' has been EXCEEDED! Limit: ${budget.amount:.2f}, Current Spend: ${spend:.2f}"
                triggered_alerts.append(msg)
                AlertingService._dispatch(budget, msg)
            elif spend >= threshold_amount:
                msg = f"⚠️ [WARNING] CloudWise AI: Budget for '{budget.provider}' has reached {budget.threshold_percentage}% threshold! Limit: ${budget.amount:.2f}, Current Spend: ${spend:.2f}"
                triggered_alerts.append(msg)
                AlertingService._dispatch(budget, msg)
                
        return triggered_alerts

    @staticmethod
    def check_resource_alerts(db: Session) -> List[str]:
        """
        Scans active resources for:
        - Resource idle for >= 30 days
        - CPU / Memory utilization extremely high (> 90%)
        """
        triggered_alerts = []
        resources = db.query(CloudResource).filter(CloudResource.status == "active").all()
        
        for res in resources:
            details = res.details or {}
            
            # 1. Idle >= 30 days
            days_idle = details.get("days_idle", 0) or details.get("days_unused", 0) or details.get("days_unattached", 0) or 0
            if days_idle >= 30:
                msg = f"🚨 [Waste Alert] Resource '{res.name}' ({res.provider.upper()} {res.type}) has been idle/unused for {days_idle} days! Monthly leak: ${res.monthly_cost:.2f}"
                triggered_alerts.append(msg)
                # Dispatch alert to global channels
                AlertingService._dispatch_global(msg)

            # 2. Over-utilization (SRE metric monitoring)
            cpu = details.get("avg_cpu", 0) or details.get("avg_dtu_utilization", 0) or 0
            if cpu > 90.0:
                msg = f"🔥 [High Utilization] Resource '{res.name}' ({res.provider.upper()} {res.type}) is operating at {cpu}% utilization! SRE team check required."
                triggered_alerts.append(msg)
                AlertingService._dispatch_global(msg)
                
        return triggered_alerts

    @staticmethod
    def _dispatch(budget: Budget, msg: str):
        # Dispatch to Slack
        if budget.slack_webhook or settings.SLACK_WEBHOOK_URL:
            webhook = budget.slack_webhook or settings.SLACK_WEBHOOK_URL
            AlertingService.send_slack_alert(webhook, msg)
            
        # Dispatch to Teams
        if settings.TEAMS_WEBHOOK_URL:
            AlertingService.send_teams_alert(settings.TEAMS_WEBHOOK_URL, msg)
            
        # Dispatch to Emails
        if budget.alert_emails:
            emails = [e.strip() for e in budget.alert_emails.split(",")]
            AlertingService.send_email_alert(emails, "CloudWise AI Cost Alert", msg)

    @staticmethod
    def _dispatch_global(msg: str):
        if settings.SLACK_WEBHOOK_URL:
            AlertingService.send_slack_alert(settings.SLACK_WEBHOOK_URL, msg)
        if settings.TEAMS_WEBHOOK_URL:
            AlertingService.send_teams_alert(settings.TEAMS_WEBHOOK_URL, msg)
        if settings.SMTP_HOST:
            # Send to admin email
            AlertingService.send_email_alert([settings.ALERT_EMAIL_FROM], "CloudWise AI SRE Alert", msg)

def datetime_now() -> datetime:
    return datetime.utcnow()
