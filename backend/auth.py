# backend/auth.py
import os
from datetime import datetime, timedelta
from typing import Optional, Callable

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload

from database import get_db
import models

# Use env vars in production; fallback dev value for local runs
SECRET_KEY = os.getenv("SECRET_KEY", "your_secret_key_here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/users/login")

# ----------------------------
# Password utils
# ----------------------------
def hash_password(password: str) -> str:
    return pwd_context.hash(password[:72])  # bcrypt limit

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

# ----------------------------
# JWT utils
# ----------------------------
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    data should include 'sub' (string user id) e.g. {"sub": str(user.id)}
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta if expires_delta else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# ----------------------------
# Dependency: Get current user
# ----------------------------
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.User:
    """
    Decodes JWT where `sub` is the user's id (string). Returns the SQLAlchemy User object.
    Raises 401 on any problem.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        sub = payload.get("sub")
        if sub is None:
            raise credentials_exception
        user_id = int(sub)
    except (JWTError, ValueError):
        raise credentials_exception

    # Try to eager-load role if relationship exists to avoid extra queries later
    try:
        user = db.query(models.User).options(joinedload(models.User.role)).filter(models.User.id == user_id).first()
    except Exception:
        # If joinedload fails (e.g., relationship not defined), fallback to simple query
        user = db.query(models.User).filter(models.User.id == user_id).first()

    if user is None:
        raise credentials_exception
    return user

# ----------------------------
# RBAC helper: dependency factory
# ----------------------------
def role_required(*allowed_roles: str):
    """
    Usage:
    current_user: models.User = Depends(role_required("Admin", "Manager"))

    Returns a dependency that verifies current_user.role is one of allowed_roles.
    """
    def dependency(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
        role_name = None

        # Prefer the relationship if present
        if hasattr(current_user, "role") and current_user.role:
            role_name = getattr(current_user.role, "name", None)

        # Fallback: use role_id to query Role table
        if role_name is None and getattr(current_user, "role_id", None):
            role = db.query(models.Role).filter(models.Role.id == current_user.role_id).first()
            if role:
                role_name = role.name

        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not allowed for role: {role_name or 'Unknown'}"
            )
        return current_user

    return dependency


def require_role(user: models.User, allowed_roles: list):
    """
    Raises 403 if user's role is not in allowed_roles
    Usage: require_role(current_user, ["Admin", "Manager"])
    """
    role_name = None

    # Prefer the relationship if present
    if hasattr(user, "role") and user.role:
        role_name = getattr(user.role, "name", None)

    # Fallback: query Role table using role_id
    if role_name is None and getattr(user, "role_id", None):
        from database import SessionLocal
        db = SessionLocal()
        try:
            role = db.query(models.Role).filter(models.Role.id == user.role_id).first()
            if role:
                role_name = role.name
        finally:
            db.close()

    if role_name not in allowed_roles:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Operation not allowed for role: {role_name or 'Unknown'}"
        )
