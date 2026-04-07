from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime


class StolenVehicleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    plate:               str
    owner:               str
    phone:               Optional[str] = None
    address:             Optional[str] = None
    case_id:             str
    report_date:         Optional[str] = None
    police_station:      Optional[str] = None
    vehicle_description: Optional[str] = None
    reward_amount:       Optional[int] = 0
    country_code:        Optional[str] = None
    country_name:        Optional[str] = None
    continent:           Optional[str] = None


class ViolationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:          int
    type:        str
    section:     str
    fine_amount: int
    severity:    int
    description: Optional[str] = None
    points:      Optional[int] = 0
    repeat_fine: Optional[int] = None


class VehicleRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:          int
    plate:       str

    # Specs
    make:         Optional[str] = None
    model:        Optional[str] = None
    variant:      Optional[str] = None
    year:         Optional[int] = None
    color:        Optional[str] = None
    fuel_type:    Optional[str] = None
    engine_cc:    Optional[int] = None
    body_type:    Optional[str] = None
    transmission: Optional[str] = None

    # Registration
    registration_date:   Optional[str] = None
    registration_expiry: Optional[str] = None
    chassis_number:      Optional[str] = None
    engine_number:       Optional[str] = None

    # Ownership
    owner_name:    Optional[str] = None
    owner_phone:   Optional[str] = None
    owner_email:   Optional[str] = None
    owner_address: Optional[str] = None

    # Insurance
    insurance_company: Optional[str] = None
    insurance_policy:  Optional[str] = None
    insurance_expiry:  Optional[str] = None
    insurance_valid:   Optional[bool] = None

    # Roadworthiness
    mot_expiry:         Optional[str]  = None
    mot_valid:          Optional[bool] = None
    fitness_cert_expiry: Optional[str] = None

    # Compliance
    tax_due_date:   Optional[str]  = None
    tax_paid:       Optional[bool] = None
    emission_class: Optional[str]  = None

    # Flags
    is_registered:     Optional[bool] = None
    has_modifications: Optional[bool] = None
    notes:             Optional[str]  = None

    country_code: Optional[str] = None
    country_name: Optional[str] = None


class WatchlistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:       int
    plate:    str
    reason:   str
    category: Optional[str] = None
    added_by: Optional[str] = None
    added_at: Optional[datetime] = None
    priority: Optional[int] = 5
    notes:    Optional[str] = None


class CameraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:              int
    name:            str
    location:        str
    street_address:  Optional[str]   = None
    latitude:        Optional[float] = None
    longitude:       Optional[float] = None
    camera_type:     Optional[str]   = None
    status:          Optional[str]   = None
    direction:       Optional[str]   = None
    speed_limit:     Optional[int]   = None
    detections_today: Optional[int]  = 0
    last_heartbeat:  Optional[datetime] = None
    installed_at:    Optional[str]   = None
    notes:           Optional[str]   = None


class DetectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:             int
    plate:          str
    vehicle_type:   str
    detection_conf: float
    ocr_conf:       float
    is_stolen:      bool
    is_watchlisted: bool = False
    stolen:         Optional[StolenVehicleOut]  = None
    violation:      Optional[ViolationOut]      = None
    vehicle_record: Optional[VehicleRecordOut]  = None
    watchlist_entry: Optional[WatchlistOut]     = None
    priority:       int
    urgency:        str
    status:         str
    source:         str
    timestamp:      datetime
    plate_crop_b64: Optional[str]  = None
    hash_lookup_ns: int
    is_valid_plate: bool
    country_code:   Optional[str] = None
    country_name:   Optional[str] = None
    continent:      Optional[str] = None
    script:         Optional[str] = None

    # Location
    location_name: Optional[str]   = None
    latitude:      Optional[float] = None
    longitude:     Optional[float] = None
    speed_kph:     Optional[float] = None


class DetectResponse(BaseModel):
    results:            List[DetectionOut]
    vehicle_count:      int
    plate_count:        int
    processing_time_ms: float


class StatsResponse(BaseModel):
    total_detections:   int
    total_stolen:       int
    total_violations:   int
    total_cleared:      int
    total_fines:        int
    alert_queue_size:   int
    unique_plates:      int
    avg_ocr_confidence: float
    total_watchlisted:  int = 0
    cameras_online:     int = 0
