from sqlalchemy import (
    create_engine, Column, Integer, String, Float,
    Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
from backend.config import get_settings

settings = get_settings()
DATABASE_URL = settings.DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Account(Base):
    __tablename__ = "accounts"

    id           = Column(Integer, primary_key=True, index=True)
    username     = Column(String, unique=True, index=True, nullable=False)
    pwd_hash     = Column(String, nullable=False)
    role         = Column(String, default="officer")
    full_name    = Column(String, nullable=True)
    email        = Column(String, nullable=True)
    phone        = Column(String, nullable=True)
    badge_number = Column(String, nullable=True)
    last_login   = Column(DateTime, nullable=True)
    is_active    = Column(Boolean, default=True)
    created_at   = Column(DateTime, default=datetime.utcnow)


class VehicleRecord(Base):
    """Comprehensive registered vehicle database."""
    __tablename__ = "vehicle_records"

    id          = Column(Integer, primary_key=True, index=True)
    plate       = Column(String, unique=True, index=True, nullable=False)

    # Vehicle specs
    make         = Column(String)
    model        = Column(String)
    variant      = Column(String)
    year         = Column(Integer)
    color        = Column(String)
    fuel_type    = Column(String)   # Petrol | Diesel | Electric | Hybrid | CNG
    engine_cc    = Column(Integer)
    body_type    = Column(String)   # Sedan | SUV | Hatchback | MPV | Truck | Coupe
    transmission = Column(String)   # Manual | Automatic | CVT | DCT

    # Registration
    registration_date   = Column(String)
    registration_expiry = Column(String)
    chassis_number      = Column(String)
    engine_number       = Column(String)

    # Ownership
    owner_name    = Column(String)
    owner_phone   = Column(String)
    owner_email   = Column(String)
    owner_address = Column(String)
    owner_nid     = Column(String)  # National ID / DL Number

    # Insurance
    insurance_company = Column(String)
    insurance_policy  = Column(String)
    insurance_expiry  = Column(String)
    insurance_valid   = Column(Boolean, default=True)

    # Roadworthiness
    mot_expiry          = Column(String)
    mot_valid           = Column(Boolean, default=True)
    fitness_cert_expiry = Column(String)

    # Compliance
    tax_due_date   = Column(String)
    tax_paid       = Column(Boolean, default=True)
    emission_class = Column(String)   # Euro 6 | BS6 | BS4 | Euro 5

    # Flags
    is_registered     = Column(Boolean, default=True)
    has_modifications = Column(Boolean, default=False)
    notes             = Column(Text, nullable=True)

    country_code = Column(String)
    country_name = Column(String)
    created_at   = Column(DateTime, default=datetime.utcnow)


class StolenVehicle(Base):
    __tablename__ = "stolen_vehicles"

    id                  = Column(Integer, primary_key=True, index=True)
    plate               = Column(String, unique=True, index=True, nullable=False)
    owner               = Column(String, nullable=False)
    phone               = Column(String)
    address             = Column(String)
    case_id             = Column(String, unique=True, nullable=False)
    report_date         = Column(String)
    police_station      = Column(String)
    vehicle_description = Column(String)
    reward_amount       = Column(Integer, default=0)
    country_code        = Column(String, index=True)
    country_name        = Column(String, index=True)
    continent           = Column(String, index=True)


class Violation(Base):
    __tablename__ = "violations"

    id          = Column(Integer, primary_key=True, index=True)
    type        = Column(String, unique=True, nullable=False)
    section     = Column(String, nullable=False)
    fine_amount = Column(Integer, nullable=False)
    severity    = Column(Integer, nullable=False)   # 1–10
    description = Column(String)
    points      = Column(Integer, default=0)         # License demerit points
    repeat_fine = Column(Integer, nullable=True)     # Fine for repeat offense


class Camera(Base):
    __tablename__ = "cameras"

    id              = Column(Integer, primary_key=True, index=True)
    name            = Column(String, nullable=False)
    location        = Column(String, nullable=False)
    street_address  = Column(String)
    latitude        = Column(Float)
    longitude       = Column(Float)
    stream_url      = Column(String)
    camera_type     = Column(String, default="fixed")   # fixed | mobile | bodycam | drone
    status          = Column(String, default="online")  # online | offline | maintenance
    direction       = Column(String)                    # N | S | E | W | NE | NW | SE | SW
    speed_limit     = Column(Integer)
    detections_today = Column(Integer, default=0)
    last_heartbeat  = Column(DateTime)
    installed_at    = Column(String)
    notes           = Column(String)


class Watchlist(Base):
    __tablename__ = "watchlist"

    id         = Column(Integer, primary_key=True, index=True)
    plate      = Column(String, index=True, nullable=False)
    reason     = Column(String, nullable=False)
    category   = Column(String, default="suspicious")  # suspicious | wanted | VIP | diplomatic
    added_by   = Column(String)
    added_at   = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    is_active  = Column(Boolean, default=True)
    notes      = Column(Text)
    priority   = Column(Integer, default=5)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id          = Column(Integer, primary_key=True, index=True)
    action      = Column(String, nullable=False)
    entity_type = Column(String)
    entity_id   = Column(Integer)
    user        = Column(String)
    details     = Column(Text)
    ip_address  = Column(String)
    timestamp   = Column(DateTime, default=datetime.utcnow)


class Detection(Base):
    __tablename__ = "detections"

    id               = Column(Integer, primary_key=True, index=True)
    plate            = Column(String, index=True, nullable=False)
    vehicle_type     = Column(String, default="Unknown")
    detection_conf   = Column(Float, default=0.0)
    ocr_conf         = Column(Float, default=0.0)
    is_stolen        = Column(Boolean, default=False)
    is_watchlisted   = Column(Boolean, default=False)
    stolen_id        = Column(Integer, ForeignKey("stolen_vehicles.id"), nullable=True)
    violation_id     = Column(Integer, ForeignKey("violations.id"),       nullable=True)
    vehicle_record_id = Column(Integer, ForeignKey("vehicle_records.id"), nullable=True)
    watchlist_id     = Column(Integer, ForeignKey("watchlist.id"),        nullable=True)
    camera_id        = Column(Integer, ForeignKey("cameras.id"),          nullable=True)
    priority         = Column(Integer, default=10)
    urgency          = Column(String, default="CLEAR")
    status           = Column(String, default="clear")
    source           = Column(String, default="upload")
    timestamp        = Column(DateTime, default=datetime.utcnow)
    plate_crop_b64   = Column(Text, nullable=True)
    hash_lookup_ns   = Column(Integer, default=0)
    is_valid_plate   = Column(Boolean, default=False)

    # Location / speed
    location_name = Column(String)
    latitude      = Column(Float)
    longitude     = Column(Float)
    speed_kph     = Column(Float)

    country_code  = Column(String, index=True)
    country_name  = Column(String, index=True)
    continent     = Column(String, index=True)
    script        = Column(String, default="unknown")

    stolen         = relationship("StolenVehicle", foreign_keys=[stolen_id])
    violation      = relationship("Violation",     foreign_keys=[violation_id])
    vehicle_record = relationship("VehicleRecord", foreign_keys=[vehicle_record_id])
    camera         = relationship("Camera",        foreign_keys=[camera_id])
    watchlist_entry = relationship("Watchlist",    foreign_keys=[watchlist_id])


class Challan(Base):
    __tablename__ = "challans"

    id             = Column(Integer, primary_key=True, index=True)
    challan_number = Column(String, unique=True, index=True, nullable=False)
    detection_id   = Column(Integer, ForeignKey("detections.id"), nullable=False)
    issued_at      = Column(DateTime, default=datetime.utcnow)
    due_date       = Column(String)
    paid           = Column(Boolean, default=False)
    paid_at        = Column(DateTime, nullable=True)
    pdf_b64        = Column(Text, nullable=True)

    detection = relationship("Detection")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    Base.metadata.create_all(bind=engine)
