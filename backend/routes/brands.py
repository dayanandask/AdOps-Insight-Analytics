from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import text
from database import get_db
from auth import get_current_user, role_required  # ✅ import RBAC helpers
import models

router = APIRouter(prefix="/brands", tags=["brands"])

# Pydantic model
class Brand(BaseModel):
    name: str
    description: str | None = None

# ✅ Create Brand (Admin + Executive)
@router.post("/")
def create_brand(
    brand: Brand, 
    db=Depends(get_db), 
    current_user: models.User = Depends(role_required("Admin", "Executive"))
):
    query = text("INSERT INTO brands (name, description) VALUES (:name, :description)")
    db.execute(query, {"name": brand.name, "description": brand.description})
    db.commit()
    return {"message": "Brand created successfully"}

# ✅ Get All Brands (any logged-in user)
@router.get("/")
def get_brands(
    db=Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    result = db.execute(text("SELECT * FROM brands")).mappings().all()
    return {"brands": [dict(row) for row in result]}

# ✅ Get Single Brand by ID (any logged-in user)
@router.get("/{brand_id}")
def get_brand(
    brand_id: int, 
    db=Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    result = db.execute(
        text("SELECT * FROM brands WHERE id = :id"), 
        {"id": brand_id}
    ).mappings().first()
    if not result:
        raise HTTPException(status_code=404, detail="Brand not found")
    return dict(result)

# ✅ Update Brand (Admin + Manager)
@router.put("/{brand_id}")
def update_brand(
    brand_id: int, 
    brand: Brand, 
    db=Depends(get_db), 
    current_user: models.User = Depends(role_required("Admin", "Manager"))
):
    query = text("UPDATE brands SET name = :name, description = :description WHERE id = :id")
    result = db.execute(query, {"id": brand_id, "name": brand.name, "description": brand.description})
    db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Brand not found")
    return {"message": "Brand updated successfully"}

# ✅ Delete Brand (Admin only)
@router.delete("/{brand_id}")
def delete_brand(
    brand_id: int, 
    db=Depends(get_db), 
    current_user: models.User = Depends(role_required("Admin"))
):
    query = text("DELETE FROM brands WHERE id = :id")
    result = db.execute(query, {"id": brand_id})
    db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Brand not found")
    return {"message": "Brand deleted successfully"}
