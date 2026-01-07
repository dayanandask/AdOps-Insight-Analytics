from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from auth import role_required
import models

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)

# -----------------------------
# Brand-level Dashboard Summary
# -----------------------------
@router.get("/brand/{brand_id}")
def brand_dashboard(
    brand_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager", "Analyst"))
):
    # Check if brand exists
    brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    # Aggregate data from all campaigns under this brand
    data = (
        db.query(
            func.sum(models.AdData.impressions).label("total_impressions"),
            func.sum(models.AdData.clicks).label("total_clicks"),
            func.sum(models.AdData.conversions).label("total_conversions"),
            func.sum(models.AdData.spend).label("total_spend")
        )
        .join(models.Campaign, models.Campaign.id == models.AdData.campaign_id)
        .filter(models.Campaign.brand_id == brand_id)
        .first()
    )

    # Handle case where no ad data is available
    if not data or not data.total_impressions:
        raise HTTPException(status_code=404, detail="No ad data found for this brand")

    # Safely cast Decimal → float
    total_impressions = float(data.total_impressions or 0)
    total_clicks = float(data.total_clicks or 0)
    total_conversions = float(data.total_conversions or 0)
    total_spend = float(data.total_spend or 0)

    # Derived metrics
    ctr = round((total_clicks / total_impressions) * 100, 2) if total_impressions else 0
    cpc = round(total_spend / total_clicks, 2) if total_clicks else 0
    roi = round((total_conversions * 100) / total_spend, 2) if total_spend else 0

    # Return clean JSON response
    return {
        "brand_id": brand_id,
        "brand_name": brand.name,
        "total_impressions": total_impressions,
        "total_clicks": total_clicks,
        "total_conversions": total_conversions,
        "total_spend": total_spend,
        "ctr_percent": ctr,
        "cpc": cpc,
        "roi_percent": roi
    }


# -----------------------------
# Campaign-level Dashboard (with Platform Breakdown)
# -----------------------------
@router.get("/campaign/{campaign_id}")
def campaign_dashboard(
    campaign_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager", "Analyst"))
):
    # Check if campaign exists
    campaign = db.query(models.Campaign).filter(models.Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Group ad_data by platform
    results = (
        db.query(
            models.AdData.platform,
            func.sum(models.AdData.impressions).label("total_impressions"),
            func.sum(models.AdData.clicks).label("total_clicks"),
            func.sum(models.AdData.conversions).label("total_conversions"),
            func.sum(models.AdData.spend).label("total_spend")
        )
        .filter(models.AdData.campaign_id == campaign_id)
        .group_by(models.AdData.platform)
        .all()
    )

    if not results:
        raise HTTPException(status_code=404, detail="No ad data found for this campaign")

    # Prepare structured response
    platform_stats = []
    for row in results:
        total_impressions = float(row.total_impressions or 0)
        total_clicks = float(row.total_clicks or 0)
        total_conversions = float(row.total_conversions or 0)
        total_spend = float(row.total_spend or 0)

        ctr = round((total_clicks / total_impressions) * 100, 2) if total_impressions else 0
        cpc = round(total_spend / total_clicks, 2) if total_clicks else 0
        roi = round((total_conversions * 100) / total_spend, 2) if total_spend else 0

        platform_stats.append({
            "platform": row.platform,
            "total_impressions": total_impressions,
            "total_clicks": total_clicks,
            "total_conversions": total_conversions,
            "total_spend": total_spend,
            "ctr_percent": ctr,
            "cpc": cpc,
            "roi_percent": roi
        })

    # Return campaign info + breakdown
    return {
        "campaign_id": campaign.id,
        "campaign_name": campaign.name,
        "brand_id": campaign.brand_id,
        "brand_name": campaign.brand.name if campaign.brand else None,
        "platform_breakdown": platform_stats
    }



# -----------------------------
# Global Dashboard Summary
# -----------------------------
@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager", "Analyst"))
):
    # 1️⃣ Get overall performance stats
    totals = (
        db.query(
            func.sum(models.AdData.impressions).label("total_impressions"),
            func.sum(models.AdData.clicks).label("total_clicks"),
            func.sum(models.AdData.conversions).label("total_conversions"),
            func.sum(models.AdData.spend).label("total_spend")
        )
        .first()
    )

    # Handle empty DB case
    if not totals or not totals.total_impressions:
        raise HTTPException(status_code=404, detail="No ad data found in the system")

    total_impressions = float(totals.total_impressions or 0)
    total_clicks = float(totals.total_clicks or 0)
    total_conversions = float(totals.total_conversions or 0)
    total_spend = float(totals.total_spend or 0)

    # Derived metrics
    ctr = round((total_clicks / total_impressions) * 100, 2) if total_impressions else 0
    cpc = round(total_spend / total_clicks, 2) if total_clicks else 0
    roi = round((total_conversions * 100) / total_spend, 2) if total_spend else 0

    # 2️⃣ Budget vs Spend check
    campaigns = db.query(models.Campaign).all()
    budget_summary = []
    overspend_alerts = []

    for c in campaigns:
        campaign_spend = (
            db.query(func.sum(models.AdData.spend))
            .filter(models.AdData.campaign_id == c.id)
            .scalar() or 0
        )
        campaign_spend = float(campaign_spend)
        campaign_budget = float(c.budget or 0)
        progress = (campaign_spend / campaign_budget * 100) if campaign_budget else 0

        budget_summary.append({
            "campaign_id": c.id,
            "campaign_name": c.name,
            "brand_id": c.brand_id,
            "platform": c.platform,
            "budget": campaign_budget,
            "spend": campaign_spend,
            "progress_percent": round(progress, 2),
        })

        if campaign_budget and campaign_spend > campaign_budget:
            overspend_alerts.append({
                "campaign_id": c.id,
                "campaign_name": c.name,
                "brand_id": c.brand_id,
                "message": f"⚠️ Campaign overspent! Spent {campaign_spend} / Budget {campaign_budget}"
            })

    # 3️⃣ Final response
    return {
        "system_totals": {
            "total_impressions": total_impressions,
            "total_clicks": total_clicks,
            "total_conversions": total_conversions,
            "total_spend": total_spend,
            "ctr_percent": ctr,
            "cpc": cpc,
            "roi_percent": roi
        },
        "budget_summary": budget_summary,
        "overspend_alerts": overspend_alerts,
        "alert_count": len(overspend_alerts)
    }
