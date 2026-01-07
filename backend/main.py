# main.py
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal
import models, schemas, auth

# Routers
from routes.brands import router as brands_router
from routes.users import router as users_router
from routes.campaigns import router as campaigns_router  # <- Added campaigns
from routes.ad_data import router as ad_data_router
from routes.dashboard import router as dashboard_router
from routes.reports import router as reports_router
from fastapi.staticfiles import StaticFiles




app = FastAPI(title="Ad Ops Dashboard")

# ------------------------------
# Include Routers
# ------------------------------
app.include_router(brands_router)   # Brands CRUD
app.include_router(users_router)    # Users CRUD
app.include_router(campaigns_router)  # Campaigns CRUD
app.include_router(ad_data_router)   # Ads CRUD
app.include_router(dashboard_router) # Dashborad
app.include_router(reports_router)   # Reports
app.mount("/frontend", StaticFiles(directory="../frontend"), name="frontend")  #frontend

# ------------------------------
# Dependency - DB session
# ------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ------------------------------
# Root Check
# ------------------------------
@app.get("/")
def root():
    return {"message": "Backend is running!"}

# ------------------------------
# Register User (Admin only)
# ------------------------------
# @app.post("/register", response_model=schemas.UserRead)
# def register_user(
#     user: schemas.UserCreate,
#     db: Session = Depends(get_db),
#     current_user=Depends(auth.get_current_user)
# ):
#     # Only Admin can create users
#     auth.require_role(current_user, ["Admin"])

#     db_user = db.query(models.User).filter(models.User.email == user.email).first()
#     if db_user:
#         raise HTTPException(status_code=400, detail="Email already registered")

#     hashed_password = auth.hash_password(user.password)
#     new_user = models.User(
#         username=user.username,
#         email=user.email,
#         password=hashed_password,
#         role_id=user.role_id
#     )
#     db.add(new_user)
#     db.commit()
#     db.refresh(new_user)
#     return new_user

# # ------------------------------
# # Login User
# # ------------------------------
# @app.post("/login", response_model=schemas.Token)
# def login(user: schemas.UserLogin, db: Session = Depends(get_db)):
#     db_user = db.query(models.User).filter(models.User.email == user.email).first()
#     if not db_user:
#         raise HTTPException(status_code=400, detail="Invalid credentials")

#     if not auth.verify_password(user.password, db_user.password):
#         raise HTTPException(status_code=400, detail="Invalid credentials")

#     # Use user_id as sub
#     access_token = auth.create_access_token(data={"sub": db_user.id})
#     return {"access_token": access_token, "token_type": "bearer"}
