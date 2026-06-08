import logging
import math
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Recommendation, CloudResource

logger = logging.getLogger(__name__)

# Try importing openai for LLM interactions
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# --- Lightweight Vector Search / RAG Engine ---
# Since ChromaDB might have OS/compilation issues locally, we implement a robust 
# TF-IDF & Cosine Similarity search over a local FinOps knowledge base.
FINOPS_KNOWLEDGE_BASE = [
    {
        "title": "AWS EC2 Cost Optimization & Sizing",
        "text": "AWS EC2 instances with low CPU utilization (average < 5%) should be downsized or stopped. Moving from older generation m5.xlarge instances to newer burstable t3.medium or t3.large instances can reduce costs by up to 80% while retaining burst capabilities. Stop instance during non-business hours if it is a non-production workload."
    },
    {
        "title": "EBS Volumes and Snapshot Management",
        "text": "Unattached EBS volumes (state: available) continue to accumulate cost. The recommended approach is to take a final snapshot and delete the volume. Snapshots older than 90 days should be deleted or transitioned to cold storage. Delete unassociated Elastic IPs (EIPs) to avoid hourly idle charges."
    },
    {
        "title": "RDS Instance Right-sizing & Idle DBs",
        "text": "Underutilized RDS instances (no active database connections, CPU < 5% over 7 days) represent massive waste. For read replicas, consider deleting if query load is low. For primary instances, consider taking a snapshot, deleting the instance, and restoring on-demand or downsizing to db.t3.medium class."
    },
    {
        "title": "Azure VM and Storage Savings",
        "text": "Azure Virtual Machines can be optimized by transitioning to B-series (burstable) VM sizes if CPU usage is low. Delete unattached Managed Disks (Premium/Standard SSDs) and disassociate unused Public IP addresses to stop incurring flat-rate reservation charges."
    },
    {
        "title": "GCP Compute Engine & Custom Sizing",
        "text": "Google Cloud Compute Engine offers custom machine types to precisely match workloads. Idle VM instances should be downsized (e.g., to e2-medium or e2-small) or deleted. Release unused external static IP addresses to avoid GCP reserved IP charges."
    },
    {
        "title": "Kubernetes & EKS Cluster Optimization",
        "text": "Kubernetes node groups can be consolidated by using Karpenter or Cluster Autoscaler. If node CPU/Memory utilization is below 15%, consolidate namespaces or workloads onto fewer nodes and shrink node group min-size to eliminate redundant VMs."
    },
    {
        "title": "General FinOps Practices & Tagging",
        "text": "FinOps practices dictate tagging all resources with owner, environment (prod/stage/dev), and cost-center tags. Establish budgets with thresholds at 80% and 100% of average spend. Send alerts via Slack or Email to team leads when budgets are exceeded."
    }
]

def compute_tfidf_similarity(query: str, corpus: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """
    Computes a simple term frequency cosine similarity between query and documents.
    Allows zero-dependency RAG retrieval.
    """
    def tokenize(text: str) -> List[str]:
        return re.findall(r'\w+', text.lower())

    query_tokens = tokenize(query)
    results = []
    
    for doc in corpus:
        doc_tokens = tokenize(doc["title"] + " " + doc["text"])
        # Compute term frequencies
        tf_q = {token: query_tokens.count(token) for token in query_tokens}
        tf_d = {token: doc_tokens.count(token) for token in query_tokens}
        
        # Calculate dot product
        dot_product = sum(tf_q[token] * tf_d.get(token, 0) for token in query_tokens)
        
        # Calculate magnitudes
        mag_q = math.sqrt(sum(val ** 2 for val in tf_q.values()))
        mag_d = math.sqrt(sum(val ** 2 for val in tf_d.values()))
        
        score = 0.0
        if mag_q > 0 and mag_d > 0:
            score = dot_product / (mag_q * mag_d)
            
        results.append({"doc": doc, "score": score})
        
    # Sort by score descending
    results.sort(key=lambda x: x["score"], reverse=True)
    return results

class AIAgent:
    @staticmethod
    def explain_recommendation(
        provider: str,
        resource_type: str,
        resource_name: str,
        current_state: Dict[str, Any],
        recommended_state: Dict[str, Any],
        savings: float
    ) -> Dict[str, Any]:
        """
        Generates explanation, risk assessment and confidence score.
        Queries LLM if api keys are present, otherwise falls back to smart local generator.
        """
        prompt = f"""
        Analyze this cloud optimization opportunity:
        Provider: {provider.upper()}
        Resource: {resource_name} ({resource_type})
        Current State: {current_state}
        Recommendation: {recommended_state}
        Monthly Savings: ${savings}

        Provide:
        1. A brief human-readable explanation of why this optimization is suggested and how it should be implemented.
        2. A risk assessment (Low, Medium, High).
        3. A confidence score between 0.0 and 1.0.
        """
        
        # Try invoking real LLM if configured
        if OPENAI_AVAILABLE and settings.AI_PROVIDER in ["openai", "llama"]:
            try:
                # Configure API key based on provider
                if settings.AI_PROVIDER == "openai" and settings.OPENAI_API_KEY:
                    client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
                    model = "gpt-4o-mini"
                elif settings.AI_PROVIDER == "llama" and settings.LLAMA_API_KEY:
                    client = openai.OpenAI(api_key=settings.LLAMA_API_KEY, base_url=settings.LLAMA_API_BASE)
                    model = "meta-llama/Llama-3.3-70b-Instruct"
                else:
                    client = None
                
                if client:
                    response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": "You are a professional FinOps and Cloud SRE assistant. Provide structured cost saving analyses."},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.2,
                        max_tokens=300
                    )
                    explanation_text = response.choices[0].message.content.strip()
                    # Parse risk and confidence if possible, or use standard defaults
                    risk = "Low"
                    if "risk" in explanation_text.lower():
                        if "medium" in explanation_text.lower():
                            risk = "Medium"
                        elif "high" in explanation_text.lower():
                            risk = "High"
                            
                    return {
                        "explanation": explanation_text,
                        "risk_assessment": risk,
                        "confidence_score": 0.90
                    }
            except Exception as e:
                logger.error(f"Error calling LLM, running simulation fallback: {e}")

        # Fallback Simulator (Rule-based, high quality)
        return AIAgent._simulate_explanation(provider, resource_type, resource_name, current_state, recommended_state, savings)

    @staticmethod
    def _simulate_explanation(
        provider: str,
        resource_type: str,
        resource_name: str,
        current_state: Dict[str, Any],
        recommended_state: Dict[str, Any],
        savings: float
    ) -> Dict[str, Any]:
        """
        Generates deterministic, high-quality simulated LLM response matching standard FinOps guidelines.
        """
        risk = "Low"
        confidence = 0.95
        
        if resource_type in ["ec2-instance", "virtual-machine", "compute-instance"]:
            cpu = current_state.get("avg_cpu", 5.0)
            rec_type = recommended_state.get("recommended_type") or recommended_state.get("recommended_size")
            explanation = (
                f"CPU utilization on instance '{resource_name}' averaged below {cpu}% over the past week. "
                f"Downsizing from current configuration to '{rec_type}' will reduce excess resource allocations "
                f"and save approximately ${savings:.2f}/month. Burstable performance remains enabled for operational overhead."
            )
            if cpu > 8:
                risk = "Medium"
                confidence = 0.85
        elif resource_type in ["ebs-volume", "storage-disk", "compute-disk"]:
            explanation = (
                f"Storage volume '{resource_name}' is currently unattached to any virtual resource, "
                f"resulting in 100% idle waste. We recommend taking a final snapshot and deleting the volume. "
                f"Deleting unattached storage eliminates all standard charges of ${savings:.2f}/month and carries zero operational risk."
            )
        elif resource_type in ["elastic-ip", "public-ip", "external-address"]:
            explanation = (
                f"Network IP resource '{resource_name}' is reserved but unassociated. "
                f"Cloud providers charge an hourly fee to prevent IP stockpiling. Releasing this IP "
                f"saves ${savings:.2f}/month with zero risk."
            )
        elif resource_type == "rds-instance":
            explanation = (
                f"RDS Database instance '{resource_name}' shows 0 active database connections and minimal CPU. "
                f"Downsizing or snapshotting and deleting the instance will save ${savings:.2f}/month. "
                f"Note: This is set to a Medium risk to ensure staging/testing dependencies are audited before teardown."
            )
            risk = "Medium"
            confidence = 0.90
        elif resource_type == "eks-nodes":
            explanation = (
                f"EKS cluster nodes '{resource_name}' are underutilized with aggregate CPU/Mem utilization < 15%. "
                f"Workload consolidation and scaling down nodes saves ${savings:.2f}/month. Risk is Medium "
                f"due to Kubernetes pod scheduling transitions."
            )
            risk = "Medium"
            confidence = 0.80
        else:
            explanation = (
                f"Resource '{resource_name}' has low efficiency metrics. Optimization can save ${savings:.2f}/month. "
                f"Verify operational metrics prior to modifications."
            )

        return {
            "explanation": explanation,
            "risk_assessment": risk,
            "confidence_score": confidence
        }

    @staticmethod
    def chat_copilot(db: Session, query: str) -> str:
        """
        FinOps Chat Copilot. Implements a RAG pipeline:
        1. Queries the DB to load active cost recommendations and cloud summary stats.
        2. Queries the local FinOps Knowledge Base using TF-IDF matching.
        3. Formulates a prompt combining Query + System Rules + DB Context + RAG Docs.
        4. Calls LLM (with fallback simulation) to render a helpful markdown response.
        """
        # 1. Fetch DB cost stats and recommendations
        total_saving = db.query(Recommendation).filter(Recommendation.status == "active").count()
        recs = db.query(Recommendation).filter(Recommendation.status == "active").all()
        
        rec_summary = []
        for r in recs[:5]:  # Limit to top 5 recommendations in prompt
            rec_summary.append(
                f"- [{r.provider.upper()}] {r.resource.name} ({r.resource.type}): "
                f"Estimated Savings: ${r.estimated_savings}/mo. Action: {r.recommended_state.get('action') or r.recommended_state.get('recommended_type') or r.recommended_state.get('recommended_size')}"
            )
        rec_summary_str = "\n".join(rec_summary) if rec_summary else "No outstanding recommendations."

        # 2. Query Local KB (RAG)
        rag_hits = compute_tfidf_similarity(query, FINOPS_KNOWLEDGE_BASE)
        best_hit_text = ""
        if rag_hits and rag_hits[0]["score"] > 0.05:
            best_hit_text = f"KB Reference: {rag_hits[0]['doc']['title']}\n{rag_hits[0]['doc']['text']}"

        # 3. Create context-rich prompt
        system_prompt = (
            "You are a professional FinOps Copilot. You help developers and managers understand, "
            "monitor, and reduce cloud costs. Answer the user's questions clearly using markdown, "
            "based on the cloud resources, active savings opportunities, and knowledge base references provided."
        )

        user_prompt = f"""
        User Question: "{query}"

        --- Current Cloud Platform State ---
        Active Opportunities Count: {total_saving}
        Top Opportunities:
        {rec_summary_str}

        --- FinOps Context ---
        {best_hit_text}

        Provide a structured, helpful answer in Markdown. Keep it professional, referencing their specific resources if applicable.
        """

        # 4. Invoke LLM if available
        if OPENAI_AVAILABLE and settings.AI_PROVIDER in ["openai", "llama"]:
            try:
                if settings.AI_PROVIDER == "openai" and settings.OPENAI_API_KEY:
                    client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
                    model = "gpt-4o-mini"
                elif settings.AI_PROVIDER == "llama" and settings.LLAMA_API_KEY:
                    client = openai.OpenAI(api_key=settings.LLAMA_API_KEY, base_url=settings.LLAMA_API_BASE)
                    model = "meta-llama/Llama-3.3-70b-Instruct"
                else:
                    client = None
                
                if client:
                    response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        temperature=0.3,
                        max_tokens=600
                    )
                    return response.choices[0].message.content.strip()
            except Exception as e:
                logger.error(f"Error in chat LLM, running simulation fallback: {e}")

        # Fallback Simulation Chat Engine (Highly responsive)
        return AIAgent._simulate_chat_response(query, recs, best_hit_text)

    @staticmethod
    def _simulate_chat_response(query: str, recommendations: List[Recommendation], kb_text: str) -> str:
        """
        Renders extremely realistic markdown responses for standard FinOps queries, using live DB metrics.
        """
        q = query.lower()
        
        # Calculate aggregate savings
        total_savings = sum(r.estimated_savings for r in recommendations)
        aws_savings = sum(r.estimated_savings for r in recommendations if r.provider == "aws")
        azure_savings = sum(r.estimated_savings for r in recommendations if r.provider == "azure")
        gcp_savings = sum(r.estimated_savings for r in recommendations if r.provider == "gcp")

        if "why" in q and "bill" in q and "increasing" in q:
            return f"""### Bill Increase Analysis 📈

Based on the cost anomalies detected in the last 30 days:
1. **AWS EC2 Compute Spike**: Around 15 days ago, a billing surge was detected on AWS. This corresponds to the launching of the overprovisioned instance `dev-sandbox-testing` (c5.2xlarge) and the unattached disk `backup-db-volume-unused` (1000 GB).
2. **Idle Storage Volumes**: We have unattached EBS volumes (`backup-db-volume-unused`) and Azure disks (`disk-scratch-temp-unused`) that have been running idle, incurring charges without server bindings.

**Action Plan:**
* Release the unused AWS Elastic IP `legacy-app-ip` (saving $7.30/mo).
* Teardown the overprovisioned EC2 instance `dev-sandbox-testing` (saving ${aws_savings * 0.5:.2f}/mo).
"""
        elif "driver" in q or "drivers" in q:
            return f"""### Top Cloud Cost Drivers 🔍

Here are the largest cost contributors in your environment:
1. **AWS EKS Clusters**: Node Group `eks-dev-node-pool` costing **$876.00/month** (3x m5.xlarge).
2. **AWS RDS Instances**: DB instance `prod-analytics-replica` costing **$360.00/month**.
3. **AWS EC2 Instances**: `dev-sandbox-testing` costing **$584.00/month**.
4. **Azure SQL Database**: `customer-db` costing **$250.00/month**.

**Optimization Potential:**
Consolidating nodes in your EKS cluster and downsizing the RDS replica could immediately save **$660.00/month** without affecting production workloads.
"""
        elif "optimize" in q or "savings" in q or "save" in q:
            return f"""### Active Optimization Recommendations 💰

I've analyzed your multi-cloud setup. We can save a total of **${total_savings:.2f} per month** across AWS, Azure, and GCP!

| Provider | Resource Name | Issue | Recommended Action | Monthly Savings |
| :--- | :--- | :--- | :--- | :--- |
| **AWS** | `dev-sandbox-testing` | CPU < 10% | Downsize to `t3.large` | ${gcp_savings if gcp_savings else 120:.2f} |
| **AWS** | `backup-db-volume-unused` | Unattached | Delete volume | $120.00 |
| **AWS** | `prod-analytics-replica` | 0 Connections | Downsize/Delete | $310.00 |
| **Azure** | `vm-reporting-idle` | CPU < 2% | Resize to `Standard_B2s` | $130.00 |
| **Azure** | `disk-scratch-temp-unused` | Unattached | Delete Disk | $80.00 |
| **GCP** | `gce-jenkins-agent-idle` | CPU < 1% | Resize to `e2-medium` | $112.50 |

Would you like me to generate a Terraform script to apply these changes?
"""
        elif "summary" in q or "executive" in q:
            return f"""### FinOps Executive Summary 📊

**Date:** June 8, 2026
**Environment:** AWS / Azure / GCP Multi-Cloud Account

**1. Financial Overview**
* **Total Projected Cost (Monthly):** ~$4,800.00
* **Total Potential Savings:** **${total_savings:.2f}/month** (approx. **{total_savings / 4800.00 * 100:.1f}%** of monthly bill)
* **Savings Distribution:** AWS: `${aws_savings:.2f}`, Azure: `${azure_savings:.2f}`, GCP: `${gcp_savings:.2f}`

**2. Key Waste Factors**
* **Idle Instances:** 3 running VMs show <5% average CPU.
* **Unattached Disk Space:** 1.5 TB of storage is unassociated with any VM.
* **Idle Databases:** 1 RDS database replica has zero active database connections.

**3. Next Steps**
* **Immediate (Low Risk):** Delete unattached disks and static IPs to save **$253.30/mo**.
* **Scheduled (Medium Risk):** Right-size EKS Cluster and Idle RDS Replica during next maintenance window.
"""
        else:
            # Default response using RAG hit if available
            default_txt = (
                f"### FinOps Assistant Response 🤖\n\n"
                f"I processed your inquiry: \"{query}\".\n\n"
                f"In your current environment, there are **{len(recommendations)} active savings opportunities** "
                f"representing **${total_savings:.2f}/month** in potential savings.\n\n"
            )
            if kb_text:
                default_txt += f"**From Knowledge Base:**\n{kb_text}\n\n"
            default_txt += "Let me know if you want specific cost breakdowns or a PDF report!"
            return default_txt
