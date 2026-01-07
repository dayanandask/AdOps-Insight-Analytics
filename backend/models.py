from sqlalchemy import Column, Integer, String, ForeignKey, Date, Float, DateTime, func
from sqlalchemy.orm import relationship
from database import Base, engine

# Role table
class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, index=True)

    users = relationship("User", back_populates="role")


# User table
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password = Column(String(200), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"))
    
    # ✅ Soft delete flag
    is_active = Column(Integer, default=1)  # 1 = active, 0 = deactivated

    role = relationship("Role", back_populates="users")


# Brand table
class Brand(Base):
    __tablename__ = "brands"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    campaigns = relationship("Campaign", back_populates="brand", cascade="all, delete-orphan")


# Campaign table
class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    platform = Column(String(50), nullable=False)
    budget = Column(Float)
    start_date = Column(Date)
    end_date = Column(Date)
    brand_id = Column(Integer, ForeignKey("brands.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    brand = relationship("Brand", back_populates="campaigns")
    ad_data = relationship("AdData", back_populates="campaign", cascade="all, delete-orphan")
    # ad_data relationship will be added later when we define AdData


# AddData table
class AdData(Base):
    __tablename__ = "ad_data"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    platform = Column(String(50), nullable=False)
    date = Column(Date, nullable=False)
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    spend = Column(Float, default=0.0)
    conversions = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    campaign = relationship("Campaign", back_populates="ad_data")


# Create tables in the database
Base.metadata.create_all(bind=engine)