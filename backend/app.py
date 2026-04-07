"""
FastAPI backend for the ANPR Traffic Intelligence system.
Run: uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
"""
import csv
import io
import json
import time
from datetime import datetime, timedelta
from typing import List, Optional

import cv2
import numpy as np
from fastapi import (
    Depends, FastAPI, File, HTTPException, Query, UploadFile, WebSocket,
    WebSocketDisconnect, BackgroundTasks, Request, Response,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from loguru import logger

from .database import (
    Account, AuditLog, Camera, Challan, Detection, StolenVehicle,
    Violation, VehicleRecord, Watchlist,
    create_tables, get_db,
)
from .models import (
    CameraOut, DetectResponse, DetectionOut, StatsResponse,
    VehicleRecordOut, WatchlistOut,
)
from .pipeline import process_image
from .reports import generate_challan_number, generate_echallan_pdf
from .seed import seed
from .config import get_settings
from .auth import authenticate_user, create_access_token, get_current_user

settings = get_settings()
limiter  = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="ANPR Traffic Intelligence API v3",
    description="YOLOv8s + Ensemble OCR — Global Licence Plate Recognition & Traffic Enforcement",
    version="3.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── WebSocket manager ──────────────────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        self._connections: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self._connections:
            self._connections.remove(ws)

    async def broadcast(self, payload: dict):
        dead = []
        for ws in self._connections:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    @property
    def active_count(self):
        return len(self._connections)


manager = ConnectionManager()


# ── Lifecycle ──────────────────────────────────────────────────────────────────

@app.on_event("startup")
def on_startup():
    logger.info("ANPR API v3 starting up…")
    create_tables()
    seed()
    logger.info("Startup complete.")


# ── Auth ───────────────────────────────────────────────────────────────────────

@app.post("/api/token", tags=["Auth"])
def login(db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    user.last_login = datetime.utcnow()
    db.commit()
    return {"access_token": create_access_token(data={"sub": user.username}), "token_type": "bearer"}


@app.get("/api/me", tags=["Auth"])
def get_me(user: Account = Depends(get_current_user)):
    return {
        "username":     user.username,
        "role":         user.role,
        "full_name":    user.full_name,
        "email":        user.email,
        "badge_number": user.badge_number,
    }


# ── System ─────────────────────────────────────────────────────────────────────

@app.get("/api/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    cameras_online = db.query(Camera).filter_by(status="online").count()
    return {
        "status":          "healthy",
        "timestamp":       time.time(),
        "db_connected":    db is not None,
        "cameras_online":  cameras_online,
        "ws_connections":  manager.active_count,
        "version":         "3.0.0",
    }


# ── WebSocket ──────────────────────────────────────────────────────────────────

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)


# ── Detection ──────────────────────────────────────────────────────────────────

@app.post("/api/detect", response_model=DetectResponse, tags=["Detection"])
@limiter.limit(f"{settings.RATE_LIMIT_PER_MINUTE}/minute")
async def detect(
    request:  Request,
    image:    UploadFile = File(...),
    camera_id: Optional[int] = None,
    db:       Session   = Depends(get_db),
):
    logger.info(f"Detect request: {image.filename}")
    t0 = time.perf_counter()

    raw = await image.read()
    arr = np.frombuffer(raw, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid or unreadable image.")

    import asyncio
    # Push CPU-bound ML pipeline to a background thread to unblock the main server loop
    results, vcount, pcount = await asyncio.to_thread(
        process_image,
        img_bgr=img, 
        source=image.filename or "upload", 
        db_session=db
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000

    # Update camera detection count if supplied
    if camera_id:
        cam = db.query(Camera).filter_by(id=camera_id).first()
        if cam:
            cam.detections_today = (cam.detections_today or 0) + len(results)
            cam.last_heartbeat   = datetime.utcnow()
            db.commit()

    for det in results:
        await manager.broadcast({
            "type": "detection",
            "data": {
                "id":           det.id,
                "plate":        det.plate,
                "status":       det.status,
                "urgency":      det.urgency,
                "vehicle_type": det.vehicle_type,
                "is_stolen":    det.is_stolen,
                "is_watchlisted": det.is_watchlisted,
                "timestamp":    det.timestamp.isoformat(),
                "fine":         det.violation.fine_amount if det.violation else 0,
                "country":      det.country_name,
                "ocr_conf":     det.ocr_conf,
                "make":         det.vehicle_record.make  if det.vehicle_record else None,
                "model":        det.vehicle_record.model if det.vehicle_record else None,
            },
        })

    out = [DetectionOut.model_validate(d) for d in results]
    return DetectResponse(
        results=out,
        vehicle_count=vcount,
        plate_count=pcount,
        processing_time_ms=round(elapsed_ms, 2),
    )


# ── Detections list ────────────────────────────────────────────────────────────

@app.get("/api/detections", response_model=List[DetectionOut], tags=["Detection"])
@limiter.limit("120/minute")
def list_detections(
    request: Request,
    skip:    int           = 0,
    limit:   int           = 50,
    status:  Optional[str] = None,
    urgency: Optional[str] = None,
    search:  Optional[str] = None,
    db:      Session       = Depends(get_db),
):
    q = db.query(Detection).order_by(Detection.timestamp.desc())
    if status:
        q = q.filter(Detection.status == status)
    if urgency:
        q = q.filter(Detection.urgency == urgency.upper())
    if search:
        s = f"%{search.upper()}%"
        q = q.filter(or_(Detection.plate.like(s), Detection.vehicle_type.like(s)))
    rows = q.offset(skip).limit(limit).all()
    return [DetectionOut.model_validate(r) for r in rows]


@app.get("/api/detections/{detection_id}", response_model=DetectionOut, tags=["Detection"])
def get_detection(detection_id: int, db: Session = Depends(get_db)):
    det = db.query(Detection).filter_by(id=detection_id).first()
    if not det:
        raise HTTPException(status_code=404, detail="Detection not found.")
    return DetectionOut.model_validate(det)


@app.get("/api/plate-history/{plate}", tags=["Detection"])
def plate_history(plate: str, db: Session = Depends(get_db)):
    """All recorded sightings of a specific plate."""
    rows = (
        db.query(Detection)
        .filter(Detection.plate == plate.upper())
        .order_by(Detection.timestamp.desc())
        .all()
    )
    vehicle_rec = db.query(VehicleRecord).filter_by(plate=plate.upper()).first()
    stolen_rec  = db.query(StolenVehicle).filter_by(plate=plate.upper()).first()
    return {
        "plate":          plate.upper(),
        "total_sightings": len(rows),
        "vehicle_record": VehicleRecordOut.model_validate(vehicle_rec) if vehicle_rec else None,
        "stolen_record":  stolen_rec.case_id if stolen_rec else None,
        "sightings":      [DetectionOut.model_validate(r) for r in rows],
    }


# ── Stats ──────────────────────────────────────────────────────────────────────

@app.get("/api/stats", response_model=StatsResponse, tags=["Analytics"])
def get_stats(db: Session = Depends(get_db)):
    total          = db.query(Detection).count()
    stolen         = db.query(Detection).filter_by(is_stolen=True).count()
    watchlisted    = db.query(Detection).filter_by(is_watchlisted=True).count()
    violations     = (
        db.query(Detection)
        .filter(Detection.violation_id.isnot(None), Detection.is_stolen == False)
        .count()
    )
    cleared        = db.query(Detection).filter_by(status="clear").count()
    fines          = (
        db.query(func.sum(Violation.fine_amount))
        .join(Detection, Detection.violation_id == Violation.id)
        .filter(Detection.is_stolen == False)
        .scalar() or 0
    )
    queue_size     = (
        db.query(Detection)
        .filter(Detection.status.in_(["stolen", "major", "minor", "watchlist"]))
        .count()
    )
    unique_plates  = db.query(func.count(func.distinct(Detection.plate))).scalar() or 0
    avg_conf       = db.query(func.avg(Detection.ocr_conf)).scalar() or 0.0
    cameras_online = db.query(Camera).filter_by(status="online").count()

    return StatsResponse(
        total_detections=total,
        total_stolen=stolen,
        total_violations=violations,
        total_cleared=cleared,
        total_fines=int(fines),
        alert_queue_size=queue_size,
        unique_plates=unique_plates,
        avg_ocr_confidence=round(float(avg_conf), 4),
        total_watchlisted=watchlisted,
        cameras_online=cameras_online,
    )


@app.get("/api/stats/trends", tags=["Analytics"])
def get_trends(
    days: int = 7,
    db: Session = Depends(get_db),
):
    """Daily detection counts for the last N days."""
    cutoff = datetime.utcnow() - timedelta(days=days)
    rows   = (
        db.query(
            func.strftime("%Y-%m-%d", Detection.timestamp).label("date"),
            func.count(Detection.id).label("total"),
            func.sum(func.cast(Detection.is_stolen, Integer_type())).label("stolen"),
        )
        .filter(Detection.timestamp >= cutoff)
        .group_by("date")
        .order_by("date")
        .all()
    )
    return [
        {"date": r[0], "total": r[1], "stolen": int(r[2] or 0)}
        for r in rows
    ]


def Integer_type():
    """SQLite-compatible integer cast for boolean sum."""
    from sqlalchemy import Integer
    return Integer


# ── Alerts / priority queue ────────────────────────────────────────────────────

@app.get("/api/alerts", response_model=List[DetectionOut], tags=["Alerts"])
def get_alerts(db: Session = Depends(get_db)):
    rows = (
        db.query(Detection)
        .filter(Detection.status.in_(["stolen", "major", "minor", "watchlist"]))
        .order_by(Detection.priority.asc(), Detection.timestamp.desc())
        .all()
    )
    return [DetectionOut.model_validate(r) for r in rows]


@app.post("/api/alerts/{detection_id}/resolve", tags=["Alerts"])
def resolve_alert(detection_id: int, db: Session = Depends(get_db)):
    det = db.query(Detection).filter_by(id=detection_id).first()
    if not det:
        raise HTTPException(status_code=404, detail="Detection not found.")
    det.status = "resolved"
    db.commit()
    return {"ok": True, "id": detection_id}


@app.post("/api/alerts/resolve-all", tags=["Alerts"])
def resolve_all_alerts(db: Session = Depends(get_db)):
    updated = (
        db.query(Detection)
        .filter(Detection.status.in_(["major", "minor", "watchlist"]))
        .update({"status": "resolved"})
    )
    db.commit()
    return {"ok": True, "resolved_count": updated}


# ── e-Challan ──────────────────────────────────────────────────────────────────

@app.post("/api/challan/{detection_id}", tags=["Challan"])
def generate_challan(detection_id: int, db: Session = Depends(get_db)):
    det = db.query(Detection).filter_by(id=detection_id).first()
    if not det:
        raise HTTPException(status_code=404, detail="Detection not found.")

    existing = db.query(Challan).filter_by(detection_id=detection_id).first()
    if existing and existing.pdf_b64:
        return {"challan_number": existing.challan_number, "pdf_b64": existing.pdf_b64}

    pdf_b64    = generate_echallan_pdf(det, stolen_info=det.stolen, violation_info=det.violation)
    challan_no = generate_challan_number()
    challan    = Challan(
        challan_number=challan_no,
        detection_id=detection_id,
        due_date=(datetime.utcnow() + timedelta(days=30)).strftime("%Y-%m-%d"),
        pdf_b64=pdf_b64,
    )
    db.add(challan)
    db.commit()
    return {"challan_number": challan_no, "pdf_b64": pdf_b64}


# ── Analytics ──────────────────────────────────────────────────────────────────

@app.get("/api/analytics", tags=["Analytics"])
def get_analytics(db: Session = Depends(get_db)):
    viol_breakdown = (
        db.query(
            Violation.type,
            Violation.severity,
            func.count(Detection.id).label("count"),
            func.sum(Violation.fine_amount).label("total_fines"),
        )
        .join(Detection, Detection.violation_id == Violation.id)
        .group_by(Violation.type)
        .all()
    )
    status_breakdown = (
        db.query(Detection.status, func.count(Detection.id))
        .group_by(Detection.status).all()
    )
    vehicle_breakdown = (
        db.query(Detection.vehicle_type, func.count(Detection.id))
        .group_by(Detection.vehicle_type).all()
    )
    timeline = (
        db.query(
            func.strftime("%H", Detection.timestamp).label("hour"),
            func.count(Detection.id).label("count"),
        )
        .group_by("hour").order_by("hour").all()
    )
    country_breakdown = (
        db.query(Detection.country_name, func.count(Detection.id))
        .filter(Detection.country_name.isnot(None))
        .group_by(Detection.country_name).all()
    )
    urgency_breakdown = (
        db.query(Detection.urgency, func.count(Detection.id))
        .group_by(Detection.urgency).all()
    )
    top_stolen = db.query(StolenVehicle).limit(5).all()
    camera_stats = db.query(Camera).all()

    return {
        "violation_breakdown": [
            {"type": r[0], "severity": r[1], "count": r[2], "total_fines": int(r[3] or 0)}
            for r in viol_breakdown
        ],
        "status_breakdown": [{"status": r[0], "count": r[1]} for r in status_breakdown],
        "country_breakdown": [{"country": r[0], "count": r[1]} for r in country_breakdown],
        "vehicle_breakdown": [{"type": r[0] or "Unknown", "count": r[1]} for r in vehicle_breakdown],
        "urgency_breakdown": [{"urgency": r[0], "count": r[1]} for r in urgency_breakdown],
        "timeline": [{"hour": f"{int(r[0]):02d}:00", "count": r[1]} for r in timeline],
        "top_stolen": [
            {"plate": sv.plate, "owner": sv.owner, "case_id": sv.case_id,
             "station": sv.police_station, "description": sv.vehicle_description}
            for sv in top_stolen
        ],
        "camera_stats": [
            {"id": c.id, "name": c.name, "status": c.status,
             "detections_today": c.detections_today or 0, "location": c.location}
            for c in camera_stats
        ],
    }


# ── Vehicle Registry ───────────────────────────────────────────────────────────

@app.get("/api/vehicles/{plate}", tags=["Vehicle Registry"])
def lookup_vehicle(plate: str, db: Session = Depends(get_db)):
    """Full vehicle record lookup by plate number."""
    vr = db.query(VehicleRecord).filter_by(plate=plate.upper()).first()
    if not vr:
        raise HTTPException(status_code=404, detail=f"No vehicle record found for plate: {plate.upper()}")
    return VehicleRecordOut.model_validate(vr)


@app.get("/api/vehicles", tags=["Vehicle Registry"])
def list_vehicles(
    skip:   int           = 0,
    limit:  int           = 50,
    search: Optional[str] = None,
    db:     Session       = Depends(get_db),
):
    q = db.query(VehicleRecord).order_by(VehicleRecord.id)
    if search:
        s = f"%{search.upper()}%"
        q = q.filter(
            or_(VehicleRecord.plate.like(s),
                VehicleRecord.owner_name.ilike(f"%{search}%"),
                VehicleRecord.make.ilike(f"%{search}%"),
                VehicleRecord.model.ilike(f"%{search}%"))
        )
    rows = q.offset(skip).limit(limit).all()
    return [VehicleRecordOut.model_validate(r) for r in rows]


# ── Cameras ────────────────────────────────────────────────────────────────────

@app.get("/api/cameras", response_model=List[CameraOut], tags=["Cameras"])
def list_cameras(db: Session = Depends(get_db)):
    return [CameraOut.model_validate(c) for c in db.query(Camera).all()]


@app.get("/api/cameras/{camera_id}", response_model=CameraOut, tags=["Cameras"])
def get_camera(camera_id: int, db: Session = Depends(get_db)):
    cam = db.query(Camera).filter_by(id=camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found.")
    return CameraOut.model_validate(cam)


@app.post("/api/cameras", response_model=CameraOut, tags=["Cameras"])
def create_camera(
    name:          str,
    location:      str,
    street_address: Optional[str] = None,
    latitude:      Optional[float] = None,
    longitude:     Optional[float] = None,
    camera_type:   str = "fixed",
    speed_limit:   Optional[int] = None,
    direction:     Optional[str] = None,
    db:            Session = Depends(get_db),
):
    cam = Camera(
        name=name, location=location, street_address=street_address,
        latitude=latitude, longitude=longitude, camera_type=camera_type,
        speed_limit=speed_limit, direction=direction,
        status="online", last_heartbeat=datetime.utcnow(),
        installed_at=datetime.utcnow().strftime("%Y-%m-%d"),
    )
    db.add(cam)
    db.commit()
    db.refresh(cam)
    return CameraOut.model_validate(cam)


@app.patch("/api/cameras/{camera_id}/status", tags=["Cameras"])
def update_camera_status(camera_id: int, status: str, db: Session = Depends(get_db)):
    cam = db.query(Camera).filter_by(id=camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found.")
    cam.status = status
    cam.last_heartbeat = datetime.utcnow()
    db.commit()
    return {"ok": True, "camera_id": camera_id, "status": status}


# ── Watchlist ──────────────────────────────────────────────────────────────────

@app.get("/api/watchlist", response_model=List[WatchlistOut], tags=["Watchlist"])
def list_watchlist(db: Session = Depends(get_db)):
    rows = db.query(Watchlist).filter_by(is_active=True).order_by(Watchlist.priority).all()
    return [WatchlistOut.model_validate(r) for r in rows]


@app.post("/api/watchlist", response_model=WatchlistOut, tags=["Watchlist"])
def add_to_watchlist(
    plate:    str,
    reason:   str,
    category: str = "suspicious",
    priority: int = 5,
    notes:    Optional[str] = None,
    db:       Session = Depends(get_db),
):
    existing = db.query(Watchlist).filter_by(plate=plate.upper(), is_active=True).first()
    if existing:
        raise HTTPException(status_code=409, detail="Plate already on watchlist.")
    w = Watchlist(
        plate=plate.upper(), reason=reason, category=category,
        priority=priority, notes=notes, added_by="admin",
    )
    db.add(w)
    db.commit()
    db.refresh(w)
    return WatchlistOut.model_validate(w)


@app.delete("/api/watchlist/{watchlist_id}", tags=["Watchlist"])
def remove_from_watchlist(watchlist_id: int, db: Session = Depends(get_db)):
    w = db.query(Watchlist).filter_by(id=watchlist_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Watchlist entry not found.")
    w.is_active = False
    db.commit()
    return {"ok": True, "id": watchlist_id}


# ── Users ──────────────────────────────────────────────────────────────────────

@app.get("/api/users", tags=["Users"])
def list_users(db: Session = Depends(get_db)):
    users = db.query(Account).all()
    return [
        {
            "id":           u.id,
            "username":     u.username,
            "role":         u.role,
            "full_name":    u.full_name,
            "email":        u.email,
            "badge_number": u.badge_number,
            "is_active":    u.is_active,
            "last_login":   u.last_login.isoformat() if u.last_login else None,
            "created_at":   u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]


# ── Export ─────────────────────────────────────────────────────────────────────

@app.get("/api/export/csv", tags=["Export"])
def export_csv(
    status:  Optional[str] = None,
    limit:   int           = 1000,
    db:      Session       = Depends(get_db),
):
    """Export detections as CSV."""
    q = db.query(Detection).order_by(Detection.timestamp.desc())
    if status:
        q = q.filter(Detection.status == status)
    rows = q.limit(limit).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID", "Plate", "Vehicle Type", "Detection Conf %", "OCR Conf %",
        "Status", "Urgency", "Priority", "Is Stolen", "Is Watchlisted",
        "Country", "Violation Type", "Fine Amount",
        "Vehicle Make", "Vehicle Model", "Vehicle Year", "Vehicle Color",
        "Owner Name", "Owner Phone", "Insurance Valid", "MOT Valid",
        "Source", "Timestamp",
    ])
    for d in rows:
        writer.writerow([
            d.id, d.plate, d.vehicle_type,
            f"{d.detection_conf * 100:.1f}", f"{d.ocr_conf * 100:.1f}",
            d.status, d.urgency, d.priority,
            "YES" if d.is_stolen else "NO",
            "YES" if d.is_watchlisted else "NO",
            d.country_name or "",
            d.violation.type if d.violation else "",
            d.violation.fine_amount if d.violation else 0,
            d.vehicle_record.make    if d.vehicle_record else "",
            d.vehicle_record.model   if d.vehicle_record else "",
            d.vehicle_record.year    if d.vehicle_record else "",
            d.vehicle_record.color   if d.vehicle_record else "",
            d.vehicle_record.owner_name  if d.vehicle_record else "",
            d.vehicle_record.owner_phone if d.vehicle_record else "",
            "YES" if (d.vehicle_record and d.vehicle_record.insurance_valid) else "NO",
            "YES" if (d.vehicle_record and d.vehicle_record.mot_valid) else "NO",
            d.source,
            d.timestamp.isoformat(),
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=anpr_detections.csv"},
    )


@app.get("/api/export/json", tags=["Export"])
def export_json(
    status: Optional[str] = None,
    limit:  int           = 1000,
    db:     Session       = Depends(get_db),
):
    """Export detections as JSON."""
    q = db.query(Detection).order_by(Detection.timestamp.desc())
    if status:
        q = q.filter(Detection.status == status)
    rows = q.limit(limit).all()
    out  = [DetectionOut.model_validate(r).model_dump(mode="json") for r in rows]
    return Response(
        content=json.dumps(out, default=str, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=anpr_detections.json"},
    )


# ── Reference data ─────────────────────────────────────────────────────────────

@app.get("/api/stolen", tags=["Database"])
def list_stolen(db: Session = Depends(get_db)):
    return [
        {
            "plate":               sv.plate,
            "owner":               sv.owner,
            "phone":               sv.phone,
            "address":             sv.address,
            "case_id":             sv.case_id,
            "report_date":         sv.report_date,
            "police_station":      sv.police_station,
            "vehicle_description": sv.vehicle_description,
            "reward_amount":       sv.reward_amount,
            "country_name":        sv.country_name,
        }
        for sv in db.query(StolenVehicle).all()
    ]


@app.get("/api/violations-catalog", tags=["Database"])
def violations_catalog(db: Session = Depends(get_db)):
    return [
        {
            "id":          v.id,
            "type":        v.type,
            "section":     v.section,
            "fine_amount": v.fine_amount,
            "severity":    v.severity,
            "description": v.description,
            "points":      v.points,
            "repeat_fine": v.repeat_fine,
        }
        for v in db.query(Violation).order_by(Violation.severity.desc()).all()
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app:app", host="0.0.0.0", port=8000, reload=True)
