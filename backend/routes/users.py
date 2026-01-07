from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from database import get_db
import models, schemas, auth

router = APIRouter(prefix="/users", tags=["users"])


# ------------------------------
# Helper to check roles
# ------------------------------
def require_role(current_user: dict, allowed_roles: list[str], db: Session):
    user = db.query(models.User).filter(
        models.User.id == current_user.id,
        models.User.is_active == True
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found or inactive")

    role_name = user.role.name
    if role_name not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Operation not allowed for role: {role_name}"
        )
    return user


# ------------------------------
# Register User (Admin only)
# ------------------------------
@router.post("/register", response_model=schemas.UserRead)
def register_user(
    user: schemas.UserCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(auth.get_current_user)
):
    # 🔒 Admin only
    require_role(current_user, allowed_roles=["Admin"], db=db)

    # check if email already exists
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_password = auth.hash_password(user.password)

    new_user = models.User(
        username=user.username,
        email=user.email,
        password=hashed_password,
        role_id=user.role_id,
        is_active=True
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


# ------------------------------
# Login User
# ------------------------------
@router.post("/login", response_model=schemas.Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    db_user = db.query(models.User).filter(
        models.User.email == form_data.username,
        models.User.is_active == True
    ).first()

    if not db_user or not auth.verify_password(form_data.password, db_user.password):
        raise HTTPException(status_code=400, detail="Invalid credentials")

    access_token = auth.create_access_token(data={"sub": str(db_user.id)})

    role_name = db_user.role.name if db_user.role else "unknown"
    role_id = db_user.role_id if db_user.role_id else 0

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": role_name,
        "role_id": role_id
    }


# ------------------------------
# Get All Users (Admin & Manager)
# ------------------------------
@router.get("/", response_model=list[schemas.UserRead])
def get_users(
    db: Session = Depends(get_db),
    current_user: dict = Depends(auth.get_current_user)
):
    require_role(current_user, allowed_roles=["Admin", "Manager"], db=db)

    # ✅ hide inactive users
    return db.query(models.User).filter(models.User.is_active == True).all()


# ------------------------------
# Assign Role (Admin only)
# ------------------------------
@router.put("/{user_id}/role")
def assign_role(
    user_id: int,
    role_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(auth.get_current_user)
):
    require_role(current_user, allowed_roles=["Admin"], db=db)

    user = db.query(models.User).filter(
        models.User.id == user_id,
        models.User.is_active == True
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role = db.query(models.Role).filter(models.Role.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    user.role_id = role_id
    db.commit()
    db.refresh(user)

    return {"message": f"Role updated to {role.name} for user {user.username}"}


# ------------------------------
# Soft Delete User (Admin only)
# ------------------------------
@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(auth.get_current_user)
):
    require_role(current_user, allowed_roles=["Admin"], db=db)

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.is_active:
        raise HTTPException(status_code=400, detail="User already deactivated")

    user.is_active = False
    db.commit()

    return {"message": f"User {user.username} deactivated successfully"}
