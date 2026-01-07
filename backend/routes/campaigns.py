from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models import Campaign
from schemas import CampaignCreate, CampaignUpdate, CampaignRead
from auth import get_current_user, require_role

router = APIRouter(prefix="/campaigns", tags=["Campaigns"])

# ------------------------------
# CREATE CAMPAIGN
# ------------------------------
@router.post("/", response_model=CampaignRead)
def create_campaign(
    campaign: CampaignCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    require_role(current_user, ["Admin", "Manager", "Executive"])
    new_campaign = Campaign(**campaign.dict())
    db.add(new_campaign)
    db.commit()
    db.refresh(new_campaign)
    return new_campaign


# ------------------------------
# READ ALL CAMPAIGNS (with optional filters)
# ------------------------------
@router.get("/", response_model=List[CampaignRead])
def get_campaigns(
    db: Session = Depends(get_db),
    brand_id: Optional[int] = Query(None),
    platform: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    current_user=Depends(get_current_user)
):
    query = db.query(Campaign)
    if brand_id:
        query = query.filter(Campaign.brand_id == brand_id)
    if platform:
        query = query.filter(Campaign.platform == platform)
    if start_date and end_date:
        query = query.filter(Campaign.start_date >= start_date, Campaign.end_date <= end_date)
    return query.all()


# ------------------------------
# READ SINGLE CAMPAIGN
# ------------------------------
@router.get("/{campaign_id}", response_model=CampaignRead)
def get_campaign(
    campaign_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


# ------------------------------
# UPDATE CAMPAIGN
# ------------------------------
@router.put("/{campaign_id}", response_model=CampaignRead)
def update_campaign(
    campaign_id: int,
    updated: CampaignUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    require_role(current_user, ["Admin", "Manager"])
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    for key, value in updated.dict(exclude_unset=True).items():
        setattr(campaign, key, value)
    
    db.commit()
    db.refresh(campaign)
    return campaign


# ------------------------------
# DELETE CAMPAIGN
# ------------------------------
@router.delete("/{campaign_id}")
def delete_campaign(
    campaign_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    require_role(current_user, ["Admin"])
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    db.delete(campaign)
    db.commit()
    return {"message": "Campaign deleted successfully"}
