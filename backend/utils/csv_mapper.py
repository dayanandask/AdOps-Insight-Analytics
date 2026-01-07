import pandas as pd
from fastapi import HTTPException

# -------------------------------
# Helper: Normalize CSV for any platform
# -------------------------------
def normalize_csv(df: pd.DataFrame, platform: str, campaign_id: int):
    """
    Converts any supported platform CSV into a common schema.
    Returns a list of mapped row dictionaries ready for DB insertion.
    """

    platform = platform.lower()
    mapped_rows = []

    if df.empty:
        raise HTTPException(status_code=400, detail="CSV file is empty.")

    # -------------------------------
    # GOOGLE ADS MAPPING
    # -------------------------------
    if platform == "google":
        required_cols = ["Date", "Impressions", "Clicks", "Conversions", "Cost"]
        _validate_columns(df, required_cols)

        for _, row in df.iterrows():
            mapped_rows.append({
                "campaign_id": campaign_id,
                "platform": platform,
                "date": _parse_date(row["Date"]),
                "impressions": int(row.get("Impressions", 0)),
                "clicks": int(row.get("Clicks", 0)),
                "conversions": int(row.get("Conversions", 0)),
                "spend": float(row.get("Cost", 0))
            })

    # -------------------------------
    # META ADS MAPPING
    # -------------------------------
    elif platform == "meta":
        required_cols = ["day", "impressions", "clicks", "actions", "amount_spent"]
        _validate_columns(df, required_cols)

        for _, row in df.iterrows():
            mapped_rows.append({
                "campaign_id": campaign_id,
                "platform": platform,
                "date": _parse_date(row["day"]),
                "impressions": int(row.get("impressions", 0)),
                "clicks": int(row.get("clicks", 0)),
                "conversions": int(row.get("actions", 0)),  # Simplified version
                "spend": float(row.get("amount_spent", 0))
            })

    # -------------------------------
    # TIKTOK / GENERIC MAPPING
    # -------------------------------
    elif platform in ("tiktok", "generic"):
        required_cols = ["date", "impressions", "clicks", "conversions", "spend"]
        _validate_columns(df, required_cols)

        for _, row in df.iterrows():
            mapped_rows.append({
                "campaign_id": campaign_id,
                "platform": platform,
                "date": _parse_date(row["date"]),
                "impressions": int(row.get("impressions", 0)),
                "clicks": int(row.get("clicks", 0)),
                "conversions": int(row.get("conversions", 0)),
                "spend": float(row.get("spend", 0))
            })

    else:
        raise HTTPException(status_code=400, detail=f"Unsupported platform: {platform}")

    return mapped_rows


# -------------------------------
# INTERNAL HELPERS
# -------------------------------
def _validate_columns(df, required_cols):
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing columns: {', '.join(missing)}")


def _parse_date(value):
    try:
        return pd.to_datetime(value).date()
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {value}")
