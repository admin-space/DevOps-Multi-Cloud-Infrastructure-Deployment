import io
import csv
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models import Recommendation, CostMetric, CloudResource

# ReportLab imports for generating professional PDFs
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

class ReportGenerator:
    @staticmethod
    def generate_pdf_report(db: Session) -> io.BytesIO:
        """
        Generates a professional FinOps PDF report.
        """
        buffer = io.BytesIO()
        
        # Load data from DB
        recs = db.query(Recommendation).filter(Recommendation.status == "active").all()
        total_savings = sum(r.estimated_savings for r in recs)
        
        # Calculate provider cost totals for last 30 days
        date_30_days_ago = datetime.utcnow() - list_delta(days=30)
        metrics = db.query(CostMetric).filter(CostMetric.date >= date_30_days_ago).all()
        aws_cost = sum(m.amount for m in metrics if m.provider == "aws")
        azure_cost = sum(m.amount for m in metrics if m.provider == "azure")
        gcp_cost = sum(m.amount for m in metrics if m.provider == "gcp")
        total_cost = aws_cost + azure_cost + gcp_cost

        if not REPORTLAB_AVAILABLE:
            # Simple fallback if ReportLab is not installed
            buffer.write(b"ReportLab library not available. Report Summary:\n")
            buffer.write(f"Total Monthly Spend: ${total_cost:,.2f}\n".encode())
            buffer.write(f"Total Potential Savings: ${total_savings:,.2f}\n".encode())
            buffer.write(f"Active Recommendations: {len(recs)}\n".encode())
            buffer.seek(0)
            return buffer

        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=54,
            leftMargin=54,
            topMargin=54,
            bottomMargin=54
        )

        styles = getSampleStyleSheet()
        
        # Custom Styles for Sleek FinOps Aesthetics
        title_style = ParagraphStyle(
            'CoverTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=24,
            leading=28,
            textColor=colors.HexColor('#0F172A'),  # slate-900
            spaceAfter=15
        )
        
        subtitle_style = ParagraphStyle(
            'CoverSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=12,
            leading=16,
            textColor=colors.HexColor('#475569'),  # slate-600
            spaceAfter=30
        )

        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=16,
            leading=20,
            textColor=colors.HexColor('#1E3A8A'),  # dark blue
            spaceBefore=15,
            spaceAfter=10,
            keepWithNext=True
        )

        body_style = ParagraphStyle(
            'ReportBody',
            parent=styles['BodyText'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#334155'),
            spaceAfter=8
        )

        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9,
            textColor=colors.white
        )

        table_cell_style = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=11,
            textColor=colors.HexColor('#1E293B')
        )

        story = []

        # --- TITLE PAGE / HEADER ---
        story.append(Paragraph("CloudWise AI", ParagraphStyle('CWBrand', parent=title_style, fontSize=28, textColor=colors.HexColor('#2563EB'))))
        story.append(Paragraph("Enterprise FinOps Cost Optimization & Waste Analysis Report", title_style))
        story.append(Paragraph(f"Generated on: {datetime.utcnow().strftime('%B %d, %Y')} | Scope: Multi-Cloud Environment", subtitle_style))
        story.append(Spacer(1, 15))

        # --- EXECUTIVE SUMMARY ---
        story.append(Paragraph("1. Executive Summary", heading_style))
        exec_summary_text = (
            f"This executive report details the financial health and cost optimization options identified "
            f"across AWS, Azure, and Google Cloud infrastructure. Over the past 30 days, your aggregate cloud "
            f"spend reached <b>${total_cost:,.2f}</b>. "
            f"CloudWise AI has scanned your configurations and identified <b>{len(recs)} active waste opportunities</b>. "
            f"Implementing these recommendations will yield a projected monthly savings of <b>${total_savings:,.2f}</b>, "
            f"representing a <b>{total_savings/max(1.0, total_cost)*100:.1f}%</b> reduction in your monthly bill."
        )
        story.append(Paragraph(exec_summary_text, body_style))
        story.append(Spacer(1, 10))

        # Summary KPIs table
        summary_data = [
            [Paragraph("Key Performance Indicator", table_header_style), Paragraph("Current Value", table_header_style), Paragraph("Optimized Value", table_header_style), Paragraph("Net Savings (Monthly)", table_header_style)],
            [Paragraph("Total Cost (Last 30 Days)", table_cell_style), Paragraph(f"${total_cost:,.2f}", table_cell_style), Paragraph(f"${total_cost - total_savings:,.2f}", table_cell_style), Paragraph(f"${total_savings:,.2f}", table_cell_style)],
            [Paragraph("AWS Spend", table_cell_style), Paragraph(f"${aws_cost:,.2f}", table_cell_style), Paragraph("-", table_cell_style), Paragraph("-", table_cell_style)],
            [Paragraph("Azure Spend", table_cell_style), Paragraph(f"${azure_cost:,.2f}", table_cell_style), Paragraph("-", table_cell_style), Paragraph("-", table_cell_style)],
            [Paragraph("GCP Spend", table_cell_style), Paragraph(f"${gcp_cost:,.2f}", table_cell_style), Paragraph("-", table_cell_style), Paragraph("-", table_cell_style)]
        ]
        
        kpi_table = Table(summary_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        kpi_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1E293B')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('BOTTOMPADDING', (0,0), (-1,0), 8),
            ('TOPPADDING', (0,0), (-1,0), 8),
            ('BACKGROUND', (0,1), (-1,1), colors.HexColor('#F1F5F9')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('ROWBACKGROUNDS', (0,2), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
            ('BOTTOMPADDING', (0,1), (-1,-1), 6),
            ('TOPPADDING', (0,1), (-1,-1), 6),
        ]))
        story.append(kpi_table)
        story.append(Spacer(1, 20))

        # --- DETAILED RECOMMENDATIONS ---
        story.append(Paragraph("2. Active Optimization Opportunities", heading_style))
        story.append(Paragraph("The following table lists active resources identified as underutilized or orphaned, sorted by potential savings:", body_style))
        story.append(Spacer(1, 8))

        rec_table_data = [
            [
                Paragraph("Provider / Resource", table_header_style),
                Paragraph("Type", table_header_style),
                Paragraph("Est. Savings", table_header_style),
                Paragraph("Risk", table_header_style),
                Paragraph("AI Recommendation", table_header_style)
            ]
        ]

        for r in recs:
            rec_table_data.append([
                Paragraph(f"<b>{r.provider.upper()}</b><br/>{r.resource.name}", table_cell_style),
                Paragraph(r.resource.type, table_cell_style),
                Paragraph(f"${r.estimated_savings:,.2f}", table_cell_style),
                Paragraph(r.risk_assessment, ParagraphStyle('Risk', parent=table_cell_style, textColor=colors.HexColor('#B91C1C') if r.risk_assessment == "High" else colors.HexColor('#D97706') if r.risk_assessment == "Medium" else colors.HexColor('#15803D'))),
                Paragraph(r.ai_explanation or "Scale down compute size.", table_cell_style)
            ])

        rec_table = Table(rec_table_data, colWidths=[1.8*inch, 1.0*inch, 1.0*inch, 0.8*inch, 2.4*inch])
        rec_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1E3A8A')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(rec_table)
        
        # Build document
        doc.build(story)
        buffer.seek(0)
        return buffer

    @staticmethod
    def generate_csv_report(db: Session) -> str:
        """
        Generates a tabular CSV summary of recommendations.
        """
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow(["Recommendation ID", "Cloud Provider", "Resource ID", "Resource Name", "Resource Type", "Monthly Savings", "Risk", "Confidence Score", "AI Recommendation"])
        
        recs = db.query(Recommendation).filter(Recommendation.status == "active").all()
        for r in recs:
            writer.writerow([
                r.id,
                r.provider,
                r.resource.resource_id,
                r.resource.name,
                r.resource.type,
                r.estimated_savings,
                r.risk_assessment,
                r.confidence_score,
                r.ai_explanation
            ])
            
        return output.getvalue()

def list_delta(days: int) -> timedelta:
    return timedelta(days=days)
