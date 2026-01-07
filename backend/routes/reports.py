from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
import matplotlib.pyplot as plt
import io
import tempfile
from reportlab.lib.utils import ImageReader


import models
from database import get_db
from auth import role_required

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)

# -----------------------------
# Generate Brand Report (PDF or Excel)
# -----------------------------
@router.get("/brand/{brand_id}")
def generate_brand_report(
    brand_id: int,
    format: str = "pdf",
    from_date: str = None,  # ← new
    to_date: str = None,    # ← new
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager", "Analyst"))
):
    from datetime import datetime

    # Validate brand
    brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    # Build base query
    query = (
        db.query(
            func.sum(models.AdData.impressions).label("total_impressions"),
            func.sum(models.AdData.clicks).label("total_clicks"),
            func.sum(models.AdData.conversions).label("total_conversions"),
            func.sum(models.AdData.spend).label("total_spend")
        )
        .join(models.Campaign, models.Campaign.id == models.AdData.campaign_id)
        .filter(models.Campaign.brand_id == brand_id)
    )

    # Optional date filters
    if from_date:
        try:
            from_date_obj = datetime.strptime(from_date, "%Y-%m-%d").date()
            query = query.filter(models.AdData.date >= from_date_obj)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid from_date format. Use YYYY-MM-DD")

    if to_date:
        try:
            to_date_obj = date.strptime(to_date, "%Y-%m-%d").date()
            query = query.filter(models.AdData.date <= to_date_obj)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid to_date format. Use YYYY-MM-DD")

    data = query.first()


    if not data or not data.total_impressions:
        raise HTTPException(status_code=404, detail="No ad data found for this brand")

    total_impressions = float(data.total_impressions or 0)
    total_clicks = float(data.total_clicks or 0)
    total_conversions = float(data.total_conversions or 0)
    total_spend = float(data.total_spend or 0)

    ctr = round((total_clicks / total_impressions) * 100, 2) if total_impressions else 0
    cpc = round(total_spend / total_clicks, 2) if total_clicks else 0
    roi = round((total_conversions * 100) / total_spend, 2) if total_spend else 0

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    reports_dir = "generated_reports"
    os.makedirs(reports_dir, exist_ok=True)

    # --------------------------
    # 1️⃣ PDF REPORT
    # --------------------------
    if format.lower() == "pdf":
        pdf_path = os.path.join(reports_dir, f"brand_{brand_id}_report_{timestamp}.pdf")

        c = canvas.Canvas(pdf_path, pagesize=A4)
        width, height = A4

        c.setFont("Helvetica-Bold", 16)
        c.drawString(200, 800, f"Brand Report: {brand.name}")

        c.setFont("Helvetica", 12)
        c.drawString(50, 770, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        c.setStrokeColor(colors.darkblue)
        c.line(50, 760, 550, 760)

        
        y = 730
        c.drawString(50, y, f"Total Impressions: {total_impressions:,.0f}")
        c.drawString(300, y, f"Total Clicks: {total_clicks:,.0f}")
        y -= 20
        c.drawString(50, y, f"Total Conversions: {total_conversions:,.0f}")
        c.drawString(300, y, f"Total Spend: ₹{total_spend:,.2f}")
        y -= 20
        c.drawString(50, y, f"CTR (%): {ctr}")
        c.drawString(300, y, f"CPC: ₹{cpc}")
        y -= 20
        c.drawString(50, y, f"ROI (%): {roi}")

        y -= 50
        c.setFont("Helvetica-Bold", 13)
        c.drawString(50, y, "Campaign Summary:")
        c.setFont("Helvetica", 11)
        y -= 25

        
        campaigns = db.query(models.Campaign).filter(models.Campaign.brand_id == brand_id).all()
        for campaign in campaigns:
            c.drawString(50, y, f"- {campaign.name} ({campaign.platform}) | Budget: ₹{campaign.budget or 0}")
            y -= 18
            if y < 100:
                c.showPage()
                y = 800

        
        # If 'y' isn't defined already (for layout), define a safe default
        try:
            y
        except NameError:
            y = 700  # roughly mid-page safe height
        

        chart_y = max(150, y - 250)  # ensures at least 150px margin from bottom
        if chart_y < 100:
            c.showPage()
            chart_y = 700  # reset for new page


        chart_y = max(150, y - 250)  # ensures at least 150px margin from bottom

        # 📊 Add Performance Chart for Brand
        try:
            # Aggregate ad data by platform for this brand
            platform_stats = (
                db.query(
                    models.AdData.platform,
                    func.sum(models.AdData.impressions).label("total_impressions"),
                    func.sum(models.AdData.clicks).label("total_clicks"),
                    func.sum(models.AdData.conversions).label("total_conversions"),
                    func.sum(models.AdData.spend).label("total_spend")
                )
                .join(models.Campaign, models.Campaign.id == models.AdData.campaign_id)
                .filter(models.Campaign.brand_id == brand_id)
                .group_by(models.AdData.platform)
                .all()
            )

            if platform_stats:
                platforms = [p.platform.capitalize() for p in platform_stats]
                spends = [float(p.total_spend or 0) for p in platform_stats]
                clicks = [float(p.total_clicks or 0) for p in platform_stats]
                conversions = [float(p.total_conversions or 0) for p in platform_stats]

                # Create a Matplotlib bar chart
                fig, ax = plt.subplots(figsize=(6, 3))
                x = range(len(platforms))
                bar_width = 0.25

                ax.bar([i - bar_width for i in x], spends, bar_width, label="Spend (₹)")
                ax.bar(x, clicks, bar_width, label="Clicks")
                ax.bar([i + bar_width for i in x], conversions, bar_width, label="Conversions")

                ax.set_xlabel("Platform")
                ax.set_ylabel("Values")
                ax.set_title("Brand Performance Overview")
                ax.set_xticks(list(x))
                ax.set_xticklabels(platforms)
                ax.legend()

                # Save chart to memory
                buf = io.BytesIO()
                plt.tight_layout()
                plt.savefig(buf, format="png")
                plt.close(fig)
                buf.seek(0)

                # Embed chart in PDF
                image = ImageReader(buf)
                c.drawImage(image, 50, chart_y, width=500, height=200)

            else:
                print("No platform data to plot for brand", brand.name)

        except Exception as e:
            print("Chart generation failed for brand report:", e)
        
        c.showPage()
        c.save()

        return FileResponse(pdf_path, filename=os.path.basename(pdf_path), media_type="application/pdf")


# --------------------------
# 2️⃣ EXCEL REPORT
# --------------------------
    elif format.lower() == "xlsx":
        xlsx_path = os.path.join(reports_dir, f"brand_{brand_id}_report_{timestamp}.xlsx")
        wb = Workbook()
        ws = wb.active
        ws.title = f"{brand.name} Report"

        # Header
        ws.merge_cells("A1:E1")
        ws["A1"] = f"Brand Report: {brand.name}"
        ws["A1"].font = Font(bold=True, size=16)
        ws["A1"].alignment = Alignment(horizontal="center")

        ws.append([])
        ws.append(["Metric", "Value"])
        ws.append(["Total Impressions", total_impressions])
        ws.append(["Total Clicks", total_clicks])
        ws.append(["Total Conversions", total_conversions])
        ws.append(["Total Spend (₹)", total_spend])
        ws.append(["CTR (%)", ctr])
        ws.append(["CPC (₹)", cpc])
        ws.append(["ROI (%)", roi])
        ws.append([])

        ws.append(["Campaigns Summary"])
        ws.append(["Campaign Name", "Platform", "Budget (₹)", "Start Date", "End Date"])

        campaigns = db.query(models.Campaign).filter(models.Campaign.brand_id == brand_id).all()
        for c in campaigns:
            ws.append([c.name, c.platform, c.budget or 0, c.start_date, c.end_date])

        # Auto column width (handles merged cells)
        for i, column_cells in enumerate(ws.columns, start=1):
            max_length = 0
            for cell in column_cells:
                try:
                    value_len = len(str(cell.value)) if cell.value is not None else 0
                    if value_len > max_length:
                        max_length = value_len
                except Exception:
                    pass
            ws.column_dimensions[get_column_letter(i)].width = max_length + 2

        wb.save(xlsx_path)

        return FileResponse(
            xlsx_path,
            filename=os.path.basename(xlsx_path),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )



# -----------------------------
# Generate Campaign Report (PDF or Excel)
# -----------------------------
@router.get("/campaign/{campaign_id}")
def generate_campaign_report(
    campaign_id: int,
    format: str = "pdf",  # supports for both pdf and excel
    from_date: str = None,  # ← new
    to_date: str = None,    # ← new
    db: Session = Depends(get_db),
    current_user: models.User = Depends(role_required("Admin", "Manager", "Analyst"))
):
    from datetime import datetime

    campaign = db.query(models.Campaign).filter(models.Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Base query
    query = (
        db.query(
            models.AdData.platform,
            func.sum(models.AdData.impressions).label("total_impressions"),
            func.sum(models.AdData.clicks).label("total_clicks"),
            func.sum(models.AdData.conversions).label("total_conversions"),
            func.sum(models.AdData.spend).label("total_spend")
        )
        .filter(models.AdData.campaign_id == campaign_id)
    )

    # Optional date filtering
    if from_date:
        try:
            from_date_obj = datetime.strptime(from_date, "%Y-%m-%d").date()
            query = query.filter(models.AdData.date >= from_date_obj)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid from_date format. Use YYYY-MM-DD")

    if to_date:
        try:
            to_date_obj = datetime.strptime(to_date, "%Y-%m-%d").date()
            query = query.filter(models.AdData.date <= to_date_obj)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid to_date format. Use YYYY-MM-DD")

    ad_stats = query.group_by(models.AdData.platform).all()


    if not ad_stats:
        raise HTTPException(status_code=404, detail="No ad data found for this campaign")

    # Overall totals
    total_impressions = sum(float(r.total_impressions or 0) for r in ad_stats)
    total_clicks = sum(float(r.total_clicks or 0) for r in ad_stats)
    total_conversions = sum(float(r.total_conversions or 0) for r in ad_stats)
    total_spend = sum(float(r.total_spend or 0) for r in ad_stats)

    ctr = round((total_clicks / total_impressions) * 100, 2) if total_impressions else 0
    cpc = round(total_spend / total_clicks, 2) if total_clicks else 0
    roi = round((total_conversions * 100) / total_spend, 2) if total_spend else 0

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    reports_dir = "generated_reports"
    os.makedirs(reports_dir, exist_ok=True)



    # --------------------------
    # 1️⃣ PDF REPORT
    # --------------------------
    if format.lower() == "pdf":
        pdf_path = os.path.join(reports_dir, f"campaign_{campaign_id}_report_{timestamp}.pdf")

        c = canvas.Canvas(pdf_path, pagesize=A4)
        width, height = A4

        # ---------------------------
        # HEADER
        # ---------------------------
        c.setFont("Helvetica-Bold", 16)
        c.drawString(180, 800, f"Campaign Report: {campaign.name}")

        c.setFont("Helvetica", 12)
        c.drawString(50, 770, f"Brand: {campaign.brand.name if campaign.brand else 'N/A'}")
        c.drawString(50, 755, f"Platform: {campaign.platform}")
        c.drawString(50, 740, f"Date Range: {campaign.start_date} → {campaign.end_date}")
        c.drawString(50, 725, f"Budget: ₹{campaign.budget or 0:,.2f}")

        c.setStrokeColor(colors.darkblue)
        c.line(50, 715, 550, 715)

        # ---------------------------
        # SUMMARY METRICS
        # ---------------------------
        y = 690
        c.drawString(50, y, f"Total Impressions: {total_impressions:,.0f}")
        c.drawString(300, y, f"Total Clicks: {total_clicks:,.0f}")
        y -= 20
        c.drawString(50, y, f"Total Conversions: {total_conversions:,.0f}")
        c.drawString(300, y, f"Total Spend: ₹{total_spend:,.2f}")
        y -= 20
        c.drawString(50, y, f"CTR (%): {ctr}")
        c.drawString(300, y, f"CPC (₹): {cpc}")
        y -= 20
        c.drawString(50, y, f"ROI (%): {roi}")

        # ---------------------------
        # PLATFORM BREAKDOWN
        # ---------------------------
        y -= 40
        c.setFont("Helvetica-Bold", 13)
        c.drawString(50, y, "Platform Breakdown:")
        y -= 25
        c.setFont("Helvetica", 11)

        for r in ad_stats:
            c.drawString(
                50, y,
                f"- {r.platform.capitalize()}: "
                f"{int(r.total_impressions or 0)} impressions, "
                f"{int(r.total_clicks or 0)} clicks, "
                f"{int(r.total_conversions or 0)} conversions, "
                f"₹{float(r.total_spend or 0):.2f} spend"
            )
            y -= 18
            if y < 100:
                c.showPage()
                y = 800

        
        # ---------------------------
        # 🥧 PIE CHART (absolute final fix)
        # ---------------------------

        # ---------------------------
        # 📊 BAR CHART (Fixed: collects spends, clicks, conversions)
        # ---------------------------
    
        try:
            # ✅ Collect campaign data from DB (ad_data)
            ad_entries = db.query(models.AdData).filter(models.AdData.campaign_id == campaign_id).all()

            if not ad_entries:
                raise ValueError("No ad data available for chart generation.")

            # Build arrays for plotting
            spends = [float(entry.spend or 0) for entry in ad_entries]
            clicks = [int(entry.clicks or 0) for entry in ad_entries]
            conversions = [int(entry.conversions or 0) for entry in ad_entries]
            dates = [entry.date.strftime("%Y-%m-%d") for entry in ad_entries]

            # Aggregate totals
            total_spend = sum(spends)
            total_clicks = sum(clicks)
            total_conversions = sum(conversions)

            labels = ["Spend (₹)", "Clicks", "Conversions"]
            values = [total_spend, total_clicks, total_conversions]
            colors_for_bars = ["#4e79a7", "#f28e2b", "#76b7b2"]

            if sum(values) == 0:
                values = [1, 1, 1]
                labels = ["No Data", "", ""]

            # ✅ Create chart
            fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
            bars = ax.bar(labels, values, color=colors_for_bars)
            ax.bar_label(bars, fmt="%.1f", padding=3)
            ax.set_title("Campaign Performance Summary", fontsize=14, fontweight="bold", pad=10)
            ax.set_ylabel("Values")
            ax.grid(axis="y", linestyle="--", alpha=0.6)
            plt.tight_layout()

            # ✅ Save chart to a guaranteed temp file
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            tmp_path = tmp.name
            tmp.close()
            fig.savefig(tmp_path, format="png", bbox_inches="tight", dpi=100)
            plt.close(fig)

            # Debugging info
            exists = os.path.exists(tmp_path)
            size = os.path.getsize(tmp_path) if exists else 0
            print(f"DEBUG: Chart tmp path = {tmp_path}")
            print(f"DEBUG: Chart file exists = {exists}, size = {size} bytes")

            if not exists or size == 0:
                raise RuntimeError(f"Chart file missing or empty: {tmp_path}")

            # ✅ Draw on a new PDF page
            c.showPage()
            image = ImageReader(os.path.abspath(tmp_path))
            c.drawImage(image, 80, 200, width=420, height=300, mask="auto")
            print("✅ Bar chart successfully embedded in PDF")

            # Cleanup
            os.remove(tmp_path)
            print(f"DEBUG: Removed temp chart file: {tmp_path}")

        except Exception as e:
            import traceback
            traceback.print_exc()
            print("⚠️ Bar chart generation failed:", e)



        # ---------------------------
        # FINISH REPORT
        # ---------------------------
        c.showPage()
        c.save()
        return FileResponse(pdf_path, filename=os.path.basename(pdf_path), media_type="application/pdf")


    # --------------------------
    # 2️⃣ EXCEL REPORT
    # --------------------------
    elif format.lower() == "xlsx":
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment
        from openpyxl.utils import get_column_letter

        xlsx_path = os.path.join(reports_dir, f"campaign_{campaign_id}_report_{timestamp}.xlsx")
        wb = Workbook()
        ws = wb.active
        ws.title = f"{campaign.name} Report"

        ws.merge_cells("A1:E1")
        ws["A1"] = f"Campaign Report: {campaign.name}"
        ws["A1"].font = Font(bold=True, size=16)
        ws["A1"].alignment = Alignment(horizontal="center")

        ws.append([])
        ws.append(["Brand", campaign.brand.name if campaign.brand else "N/A"])
        ws.append(["Platform", campaign.platform])
        ws.append(["Date Range", f"{campaign.start_date} → {campaign.end_date}"])
        ws.append(["Budget (₹)", campaign.budget or 0])
        ws.append([])
        ws.append(["Metric", "Value"])
        ws.append(["Total Impressions", total_impressions])
        ws.append(["Total Clicks", total_clicks])
        ws.append(["Total Conversions", total_conversions])
        ws.append(["Total Spend (₹)", total_spend])
        ws.append(["CTR (%)", ctr])
        ws.append(["CPC (₹)", cpc])
        ws.append(["ROI (%)", roi])
        ws.append([])
        ws.append(["Platform", "Impressions", "Clicks", "Conversions", "Spend (₹)"])

        for r in ad_stats:
            ws.append([
                r.platform.capitalize(),
                int(r.total_impressions or 0),
                int(r.total_clicks or 0),
                int(r.total_conversions or 0),
                float(r.total_spend or 0)
            ])

        # Auto column width fix
        for i, column_cells in enumerate(ws.columns, start=1):
            max_length = max(len(str(cell.value or "")) for cell in column_cells)
            ws.column_dimensions[get_column_letter(i)].width = max_length + 2

        wb.save(xlsx_path)

        return FileResponse(
            xlsx_path,
            filename=os.path.basename(xlsx_path),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    else:
        raise HTTPException(status_code=400, detail="Invalid format. Use 'pdf' or 'xlsx'.")
