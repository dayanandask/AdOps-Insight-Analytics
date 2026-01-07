from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, Form
from sqlalchemy.orm import Session
from typing import List
import pandas as pd

import models, schemas
from database import get_db
from auth import role_required
from utils.csv_mapper import normalize_csv   # ✅ NEW import added

router = APIRouter(
    prefix="/ad_data",
    tags=["Ad Data"]
)

# -----------------------------
# Create ad_data entry
# -----------------------------
@router.post("/", response_model=schemas.AdDataRead)
def create_ad_data(
    ad_data: schemas.AdDataCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager", "Executive", "Analyst"))
):
    campaign = db.query(models.Campaign).filter(models.Campaign.id == ad_data.campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    db_ad_data = models.AdData(**ad_data.dict())
    db.add(db_ad_data)
    db.commit()
    db.refresh(db_ad_data)
    return db_ad_data


# -----------------------------
# Get all ad_data entries
# -----------------------------
@router.get("/", response_model=List[schemas.AdDataRead])
def get_all_ad_data(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager", "Analyst"))
):
    return db.query(models.AdData).all()


# -----------------------------
# Get ad_data by campaign_id
# -----------------------------
@router.get("/campaign/{campaign_id}", response_model=List[schemas.AdDataRead])
def get_ad_data_by_campaign(
    campaign_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager", "Analyst"))
):
    ad_entries = db.query(models.AdData).filter(models.AdData.campaign_id == campaign_id).all()
    if not ad_entries:
        raise HTTPException(status_code=404, detail="No ad data found for this campaign")
    return ad_entries


# -----------------------------
# Delete ad_data entry
# -----------------------------
@router.delete("/{ad_data_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ad_data(
    ad_data_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager"))
):
    ad_entry = db.query(models.AdData).filter(models.AdData.id == ad_data_id).first()
    if not ad_entry:
        raise HTTPException(status_code=404, detail="Ad data not found")

    db.delete(ad_entry)
    db.commit()
    return


# -----------------------------
# Upload CSV (Improved & Safe)
# -----------------------------
@router.post("/upload_csv/")
def upload_csv(
    file: UploadFile = File(...),
    platform: str = Form(...),
    campaign_id: int = Form(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager"))
):
    # 1️⃣ Validate campaign existence
    campaign = db.query(models.Campaign).filter(models.Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # 2️⃣ Read CSV safely
    try:
        df = pd.read_csv(file.file)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read CSV: {str(e)}")

    if df.empty:
        raise HTTPException(status_code=400, detail="Uploaded CSV is empty.")

    # 3️⃣ Normalize via helper (Google, Meta, TikTok, etc.)
    mapped_rows = normalize_csv(df, platform, campaign_id)

    # 4️⃣ Deduplicate: Avoid inserting same (campaign_id, date, platform)
    existing_records = db.query(models.AdData.date).filter(
        models.AdData.campaign_id == campaign_id,
        models.AdData.platform == platform
    ).all()
    existing_dates = {record.date for record in existing_records}
    new_rows = [r for r in mapped_rows if r["date"] not in existing_dates]

    if not new_rows:
        raise HTTPException(status_code=409, detail="All rows already exist in database (no new data).")

    # 5️⃣ Bulk insert
    db.bulk_insert_mappings(models.AdData, new_rows)
    db.commit()

    return {
        "message": f"✅ Uploaded {len(new_rows)} new rows (skipped {len(mapped_rows) - len(new_rows)} duplicates).",
        "platform": platform,
        "campaign_id": campaign_id
    }
