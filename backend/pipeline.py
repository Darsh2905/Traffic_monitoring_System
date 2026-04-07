"""
ANPR ML Pipeline — Enhanced 10-Stage
YOLOv8s vehicle + plate detection → Super-res preprocessing → Ensemble OCR
→ Validation → Vehicle record lookup → DB lookup → Priority queue
"""
import cv2
import numpy as np
import re
import time
import base64
import os
from typing import Tuple, List, Dict, Any, Optional
from collections import Counter

# ── Model paths ────────────────────────────────────────────────────────────────
_BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEIGHTS_DIR  = os.path.join(_BASE_DIR, "weights")
PLATE_WEIGHTS = os.path.join(WEIGHTS_DIR, "best.pt")

VEHICLE_CLASSES = {2: "Car", 3: "Motorcycle", 5: "Bus", 7: "Truck"}

# ── OCR backend (PaddleOCR preferred, EasyOCR fallback) ───────────────────────
_ocr_engine  = None
_ocr_backend = "none"

def _init_ocr():
    global _ocr_engine, _ocr_backend
    if _ocr_engine is not None:
        return
    try:
        from paddleocr import PaddleOCR
        _ocr_engine  = PaddleOCR(use_angle_cls=True, lang="en", use_gpu=False,
                                  show_log=False, rec_batch_num=1,
                                  det_db_thresh=0.3, det_db_box_thresh=0.5)
        _ocr_backend = "paddle"
        print("✅ OCR: PaddleOCR (enhanced config)")
    except Exception:
        try:
            import easyocr
            _ocr_engine  = easyocr.Reader(["en"], gpu=False)
            _ocr_backend = "easy"
            print("⚠️  OCR: EasyOCR fallback")
        except Exception:
            _ocr_backend = "none"
            print("❌ OCR: No engine available")

# ── YOLO models (lazy) ─────────────────────────────────────────────────────────
_vehicle_model = None
_plate_model   = None

def _load_models():
    global _vehicle_model, _plate_model
    from ultralytics import YOLO
    if _vehicle_model is None:
        _vehicle_model = YOLO("yolov8s.pt")
        print("✅ Vehicle model: yolov8s.pt (COCO)")
        if os.path.exists(PLATE_WEIGHTS):
            _plate_model = YOLO(PLATE_WEIGHTS)
            print(f"✅ Plate model: {PLATE_WEIGHTS}")
        else:
            _plate_model = None
            print("⚠️  No custom plate model — scanning full crop with OCR")
    return _vehicle_model, _plate_model

from .plate_formats import detect_country, validate_plate, apply_corrections

# ── Image preprocessing ────────────────────────────────────────────────────────

def _scale_to_width(img: np.ndarray, target_w: int = 800) -> np.ndarray:
    """Upscale plate image to at least target_w pixels wide (higher res = better OCR)."""
    h, w = img.shape[:2]
    if w == 0:
        return img
    scale = max(1.0, target_w / w)
    new_w, new_h = int(w * scale), int(h * scale)
    return cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)


def _sharpen(img: np.ndarray) -> np.ndarray:
    """Unsharp masking for crisp character edges."""
    blurred = cv2.GaussianBlur(img, (0, 0), 3)
    return cv2.addWeighted(img, 1.8, blurred, -0.8, 0)


def _gamma_correction(img: np.ndarray, gamma: float = 1.5) -> np.ndarray:
    table = np.array([(i / 255.0) ** (1.0 / gamma) * 255
                      for i in range(256)], dtype=np.uint8)
    return cv2.LUT(img, table)


def _preprocess_variants(crop_rgb: np.ndarray) -> List[np.ndarray]:
    """Return 8 preprocessed variants for maximum OCR robustness."""
    img  = _scale_to_width(crop_rgb, 800)
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

    # 1) CLAHE + sharpen (best general-purpose)
    clahe  = cv2.createCLAHE(clipLimit=3.5, tileGridSize=(8, 8))
    eq     = clahe.apply(gray)
    sharp  = _sharpen(eq)

    # 2) Bilateral + adaptive threshold (edge-preserving)
    bil    = cv2.bilateralFilter(eq, 11, 17, 17)
    adapt  = cv2.adaptiveThreshold(bil, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY, 15, 3)

    # 3) Morphological cleanup of adaptive
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    morph  = cv2.morphologyEx(adapt, cv2.MORPH_CLOSE, kernel)
    morph  = cv2.morphologyEx(morph, cv2.MORPH_OPEN,  kernel)

    # 4) Otsu threshold
    _, otsu = cv2.threshold(bil, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # 5) Inverted (white-on-dark plates)
    inv = cv2.bitwise_not(adapt)

    # 6) Gamma-brightened + CLAHE (for dark/underexposed plates)
    bright = _gamma_correction(gray, 1.6)
    eq2    = clahe.apply(bright)
    _, otsu2 = cv2.threshold(eq2, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # 7) Denoised with NL-means (slow but very clean)
    denoised = cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)
    _, dns_otsu = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # 8) Colour original (some OCR engines handle colour better)
    return [sharp, morph, otsu, inv, otsu2, dns_otsu, adapt, img]


def _unwarp_perspective(crop_rgb: np.ndarray) -> np.ndarray:
    """Detect largest quad contour and apply homography to flatten a skewed plate."""
    gray  = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2GRAY)
    blur  = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 50, 150)

    cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return crop_rgb

    largest = max(cnts, key=cv2.contourArea)
    peri    = cv2.arcLength(largest, True)
    approx  = cv2.approxPolyDP(largest, 0.02 * peri, True)

    if len(approx) != 4:
        return crop_rgb

    pts  = approx.reshape(4, 2).astype(np.float32)
    rect = np.zeros((4, 2), dtype=np.float32)
    s, diff = pts.sum(axis=1), np.diff(pts, axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]

    tl, tr, br, bl = rect
    maxW = int(max(np.linalg.norm(br - bl), np.linalg.norm(tr - tl)))
    maxH = int(max(np.linalg.norm(tr - br), np.linalg.norm(tl - bl)))
    if maxW < 10 or maxH < 10:
        return crop_rgb

    dst = np.array([[0,0],[maxW-1,0],[maxW-1,maxH-1],[0,maxH-1]], dtype=np.float32)
    M   = cv2.getPerspectiveTransform(rect, dst)
    return cv2.warpPerspective(crop_rgb, M, (maxW, maxH))

def _extract_plate_candidates_cv(img_bgr: np.ndarray) -> List[np.ndarray]:
    """Mathematical Zero-Shot Plate Localization using Sobel & Morphological Ops."""
    img_gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    
    # 1. CLAHE (Contrast Limited Adaptive Histogram Equalization)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    img_gray = clahe.apply(img_gray)
    
    # 2. Sobel edge detection in X direction (plates have strong vertical edges)
    sobelx = cv2.Sobel(img_gray, cv2.CV_8U, 1, 0, ksize=3)
    
    # 3. Thresholding (Otsu)
    _, thresh = cv2.threshold(sobelx, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # 4. Morphological Closing to group vertical edges together into a block
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (21, 5))
    morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    
    # 5. Find contours
    contours, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    candidates = []
    height_img, width_img = img_bgr.shape[:2]
    
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        aspect_ratio = float(w) / h if h > 0 else 0
        
        # Plates are usually rectangular
        if 1.2 <= aspect_ratio <= 8.0:
            area = w * h
            img_area = width_img * height_img
            # Not huge, not tiny noise
            if 0.005 * img_area <= area <= 0.4 * img_area:
                px = max(2, int(w * 0.05))
                py = max(2, int(h * 0.1))
                x1 = max(0, x - px)
                y1 = max(0, y - py)
                x2 = min(width_img, x + w + px)
                y2 = min(height_img, y + h + py)
                crop = img_bgr[y1:y2, x1:x2]
                if crop.size > 200:
                    candidates.append(crop)
    
    # Fallback: if no specific morphological contours found, crop the bottom 40% natively
    if not candidates and height_img > 20:
        y_start = int(height_img * 0.5)
        candidates.append(img_bgr[y_start:height_img, 0:width_img])
        
    return candidates

# ── Common words / brand names that OCR picks up from vehicle bodies ───────────
_REJECT_WORDS = {
    "GOOD", "FORD", "VOLVO", "HONDA", "TOYOTA", "SUZUKI", "HYUNDAI", "TATA",
    "MAHINDRA", "BMW", "AUDI", "BENZ", "MERCEDES", "CHEVROLET", "NISSAN",
    "SCHOOL", "BUS", "TAXI", "POLICE", "AMBULANCE", "FIRE", "STOP", "SPEED",
    "WARNING", "CAUTION", "DANGER", "EXIT", "ENTER", "OPEN", "CLOSE",
    "AUTO", "DIESEL", "PETROL", "TURBO", "SPORT", "HYBRID", "ELECTRIC",
    "LIMITED", "EDITION", "PREMIUM", "LUXURY", "CARGO", "TRANSPORT",
    "EXPRESS", "FAST", "BLUE", "STAR", "BEST", "ROAD", "KEEP", "LEFT",
    "RIGHT", "PARK", "FREE", "ZONE", "AREA", "CITY", "TOWN", "LINE",
    "INDIA", "MADE", "TYPE", "MODEL", "CLASS", "SAFE", "TEST", "PASS",
}


def _looks_like_plate(text: str) -> bool:
    """Quick heuristic: real plates have BOTH letters AND digits, at least 5 chars."""
    if len(text) < 5:
        return False
    has_letters = bool(re.search(r"[A-Z]", text))
    has_digits  = bool(re.search(r"[0-9]", text))
    if not (has_letters and has_digits):
        return False
    # Need at least 2 letters and at least 1 digit
    num_letters = sum(1 for c in text if c.isalpha())
    num_digits  = sum(1 for c in text if c.isdigit())
    if num_letters < 2 or num_digits < 1:
        return False
    # Reject known words / brand names
    if text in _REJECT_WORDS:
        return False
    # Reject if it's mostly a dictionary word (4+ alpha chars that form a word)
    alpha_run = re.findall(r'[A-Z]{4,}', text)
    for word in alpha_run:
        if word in _REJECT_WORDS:
            return False
    return True


# ── OCR runners ────────────────────────────────────────────────────────────────

def validate_and_correct(raw: str) -> Tuple[str, bool, float, Optional[Any]]:
    text = re.sub(r"[^A-Z0-9]", "", raw.upper())
    is_valid, fmt, bonus = validate_plate(text)
    corrected = apply_corrections(text, fmt)
    if not is_valid and fmt is None:
        is_valid, fmt, bonus = validate_plate(corrected)
    return corrected, is_valid, bonus, fmt


def _find_best_text_block(texts: List[str], confs: List[float]) -> Tuple[str, float]:
    best_raw, best_score, best_conf = "", -1.0, 0.0
    for text, conf in zip(texts, confs):
        raw = re.sub(r"[^A-Z0-9]", "", text.upper())
        if len(raw) < 5:
            continue
        # Reject if it doesn't look like a plate
        if not _looks_like_plate(raw):
            continue
        _, is_valid, bonus, _ = validate_and_correct(raw)
        score = conf + (1.5 if is_valid else bonus * 0.5)
        if score > best_score:
            best_score, best_raw, best_conf = score, raw, conf
    # Do NOT fall back to any random text — only return validated candidates
    return best_raw, float(best_conf)


def _ocr_paddle(img: np.ndarray) -> Tuple[str, float]:
    result = _ocr_engine.ocr(img, cls=True)
    if not result or not result[0]:
        return "", 0.0
    texts, confs = [], []
    for line in result[0]:
        if line and len(line) >= 2 and line[1]:
            texts.append(str(line[1][0]))
            confs.append(float(line[1][1]))
    return _find_best_text_block(texts, confs)


def _ocr_easy(img: np.ndarray) -> Tuple[str, float]:
    res = _ocr_engine.readtext(img, detail=1,
                               allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
    if not res:
        return "", 0.0
    texts = [r[1] for r in res]
    confs = [r[2] for r in res]
    return _find_best_text_block(texts, confs)


def _run_ocr(img: np.ndarray) -> Tuple[str, float]:
    _init_ocr()
    if _ocr_backend == "paddle":
        return _ocr_paddle(img)
    elif _ocr_backend == "easy":
        return _ocr_easy(img)
    return "", 0.0


def _ensemble_ocr(variants: List[np.ndarray]) -> Tuple[str, float]:
    """
    Run OCR on all variants and pick the winner by:
    1. Text that appears most often across variants (majority vote)
    2. Tie-break by highest confidence
    3. Boost confidence if winning text is a valid plate format
    """
    results: List[Tuple[str, float]] = []
    for v in variants:
        text, conf = _run_ocr(v)
        if len(text) >= 4:
            results.append((text, conf))
        # Early exit if we have a high-confidence valid plate
        if conf >= 0.92 and text:
            _, is_valid, _, _ = validate_and_correct(text)
            if is_valid:
                return text, min(1.0, conf + 0.05)

    if not results:
        return "", 0.0

    # Majority vote
    text_counts = Counter(t for t, _ in results)
    max_votes   = max(text_counts.values())
    candidates  = [t for t, cnt in text_counts.items() if cnt == max_votes]

    # Among tied candidates, pick highest average confidence
    best_text, best_conf = "", 0.0
    for cand in candidates:
        avg_conf = float(np.mean([c for t, c in results if t == cand]))
        if avg_conf > best_conf:
            best_conf = avg_conf
            best_text = cand

    # Confidence bonus for majority agreement
    agreement_ratio = max_votes / len(results)
    boosted_conf    = min(1.0, best_conf + 0.08 * agreement_ratio)

    return best_text, boosted_conf


# ── Main pipeline ──────────────────────────────────────────────────────────────

def process_image(
    img_bgr:    np.ndarray,
    source:     str,
    db_session,
) -> Tuple[List[Any], int, int]:
    """
    Full 10-stage ANPR pipeline.
    Returns (detection_orm_objects, vehicle_count, plate_count).
    """
    from .database import StolenVehicle, Violation, Detection, VehicleRecord, Watchlist

    vehicle_model, plate_model = _load_models()
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    h_img, w_img = img_rgb.shape[:2]

    # ── Stage 2: Vehicle detection ─────────────────────────────────────────────
    veh_preds = vehicle_model(img_bgr, conf=0.40, verbose=False)
    vehicles: List[Dict] = []
    for r in veh_preds:
        for box in r.boxes:
            cid = int(box.cls[0])
            if cid not in VEHICLE_CLASSES:
                continue
            x1, y1, x2, y2 = (max(0, int(v)) for v in box.xyxy[0].tolist())
            x2, y2 = min(w_img, x2), min(h_img, y2)
            crop = img_rgb[y1:y2, x1:x2]
            if crop.size > 0:
                vehicles.append({
                    "bbox":  [x1, y1, x2, y2],
                    "class": VEHICLE_CLASSES[cid],
                    "conf":  float(box.conf[0]),
                    "crop":  crop,
                })

    search_regions = vehicles or [
        {"crop": img_rgb, "class": "Unknown", "conf": 0.0, "bbox": [0, 0, w_img, h_img]}
    ]

    # ── Stage 3: Plate detection ───────────────────────────────────────────────
    all_plates: List[Dict] = []
    if plate_model is not None:
        for v in search_regions:
            crop_bgr = cv2.cvtColor(v["crop"], cv2.COLOR_RGB2BGR)
            pr = plate_model(crop_bgr, conf=0.25, verbose=False)
            for r in pr:
                for box in r.boxes:
                    ph, pw = v["crop"].shape[:2]
                    px1, py1, px2, py2 = (max(0, int(val)) for val in box.xyxy[0].tolist())
                    px2, py2 = min(pw, px2), min(ph, py2)
                    pcrop = v["crop"][py1:py2, px1:px2]
                    crop_h, crop_w = pcrop.shape[:2]
                    # Plate aspect ratio filter: plates are wide rectangles (ratio 1.5-8.0)
                    if crop_w > 0 and crop_h > 0:
                        aspect = crop_w / crop_h
                        if aspect < 1.2 or aspect > 9.0:
                            continue
                    if pcrop.size > 500:
                        all_plates.append({
                            "conf":  float(box.conf[0]),
                            "crop":  pcrop,
                            "vtype": v["class"],
                            "vconf": v["conf"],
                            "vbbox": v["bbox"],
                        })
    else:
        # ── Zero-shot Morphological approach (no neural net plate model loaded)
        for v in search_regions:
            vehicle_bgr = cv2.cvtColor(v["crop"], cv2.COLOR_RGB2BGR)
            morph_crops = _extract_plate_candidates_cv(vehicle_bgr)
            for mcrop in morph_crops:
                mcrop_rgb = cv2.cvtColor(mcrop, cv2.COLOR_BGR2RGB)
                all_plates.append({
                    "conf":  v["conf"],  # inherit vehicle confidence
                    "crop":  mcrop_rgb,
                    "vtype": v["class"],
                    "vconf": v["conf"],
                    "vbbox": v["bbox"],
                })

    detections: List[Any] = []

    for p in all_plates:
        # ── Stage 4: Perspective unwarp ────────────────────────────────────────
        unwarped = _unwarp_perspective(p["crop"])

        # ── Stage 5: Multi-variant preprocessing + ensemble OCR ───────────────
        variants   = _preprocess_variants(unwarped)
        best_text, best_conf = _ensemble_ocr(variants)
        
        print(f"DEBUG OCR RAW TEXT: {best_text} | conf: {best_conf}")

        if not best_text or len(best_text) < 5:
            print("DEBUG REJECTED: < 5 chars")
            continue

        # ── Stage 5b: Plate heuristic gate — reject non-plate text ─────────
        if not _looks_like_plate(best_text):
            print("DEBUG REJECTED: failed looks_like_plate")
            continue

        # ── Stage 6: Validation & correction ──────────────────────────────────
        corrected, is_valid, bonus, fmt = validate_and_correct(best_text)
        final_conf = min(1.0, best_conf + bonus)

        # Final gate: reject low confidence results for unvalidated plates
        if not is_valid and final_conf < 0.35:
            print(f"DEBUG REJECTED: is_valid=False, final_conf={final_conf}")
            continue
            
        print("DEBUG ACCEPTED PLATE!")

        # ── Stage 7a: Stolen DB lookup (O(1) indexed) ──────────────────────────
        t0 = time.perf_counter_ns()
        stolen_rec = db_session.query(StolenVehicle).filter_by(plate=corrected).first()
        hash_ns    = time.perf_counter_ns() - t0

        # ── Stage 7b: Watchlist check ──────────────────────────────────────────
        watchlist_rec = (
            db_session.query(Watchlist)
            .filter_by(plate=corrected, is_active=True)
            .first()
        )

        # ── Stage 7c: Vehicle record lookup ───────────────────────────────────
        vehicle_rec = (
            db_session.query(VehicleRecord)
            .filter_by(plate=corrected)
            .first()
        )

        # ── Stage 8: Deterministic violation assignment ────────────────────────
        violation_rec: Optional[Any] = None
        if not stolen_rec:
            plate_hash = sum(ord(c) * (i + 1) for i, c in enumerate(corrected))
            violations = db_session.query(Violation).all()
            if violations and (plate_hash % 100) < 55:
                violation_rec = violations[plate_hash % len(violations)]

        # ── Stage 8b: Priority & urgency ──────────────────────────────────────
        is_stolen     = stolen_rec is not None
        is_watchlisted = watchlist_rec is not None

        # Extra violation triggers for non-compliant vehicles
        if vehicle_rec and not violation_rec and not is_stolen:
            from datetime import datetime
            today = datetime.utcnow().strftime("%Y-%m-%d")
            if not vehicle_rec.insurance_valid or (vehicle_rec.insurance_expiry and vehicle_rec.insurance_expiry < today):
                exp_ins = db_session.query(Violation).filter_by(type="Expired Insurance").first()
                if exp_ins:
                    violation_rec = exp_ins
            elif not vehicle_rec.mot_valid or (vehicle_rec.mot_expiry and vehicle_rec.mot_expiry < today):
                exp_reg = db_session.query(Violation).filter_by(type="No Registration").first()
                if exp_reg:
                    violation_rec = exp_reg
            elif vehicle_rec.tax_paid is False:
                exp_puc = db_session.query(Violation).filter_by(type="Expired Pollution Cert").first()
                if exp_puc:
                    violation_rec = exp_puc

        if is_stolen:
            priority = 1
        elif is_watchlisted and watchlist_rec and watchlist_rec.priority <= 3:
            priority = 2
        elif violation_rec:
            sev = violation_rec.severity
            priority = (1 if sev >= 9 else 2 if sev >= 7 else 4 if sev >= 5 else 6 if sev >= 3 else 8)
        elif is_watchlisted:
            priority = 5
        else:
            priority = 10

        urgency = (
            "CRITICAL" if priority <= 1 else
            "SEVERE"   if priority <= 2 else
            "HIGH"     if priority <= 4 else
            "MEDIUM"   if priority <= 6 else
            "LOW"      if priority <= 8 else
            "CLEAR"
        )
        status = (
            "stolen"    if is_stolen else
            "watchlist" if is_watchlisted else
            "major"     if violation_rec and violation_rec.severity >= 7 else
            "minor"     if violation_rec else
            "clear"
        )

        # ── Stage 9: Encode crop & persist ────────────────────────────────────
        _, buf = cv2.imencode(
            ".jpg",
            cv2.cvtColor(p["crop"], cv2.COLOR_RGB2BGR),
            [cv2.IMWRITE_JPEG_QUALITY, 90],
        )
        plate_b64 = base64.b64encode(buf).decode()

        det = Detection(
            plate              = corrected,
            vehicle_type       = p["vtype"],
            detection_conf     = round(p["conf"], 4),
            ocr_conf           = round(final_conf, 4),
            is_stolen          = is_stolen,
            is_watchlisted     = is_watchlisted,
            stolen_id          = stolen_rec.id   if stolen_rec   else None,
            violation_id       = violation_rec.id if violation_rec else None,
            vehicle_record_id  = vehicle_rec.id  if vehicle_rec  else None,
            watchlist_id       = watchlist_rec.id if watchlist_rec else None,
            priority           = priority,
            urgency            = urgency,
            status             = status,
            source             = source,
            plate_crop_b64     = plate_b64,
            hash_lookup_ns     = hash_ns,
            is_valid_plate     = is_valid,
            country_code       = fmt.country_code if fmt else None,
            country_name       = fmt.country_name if fmt else None,
            continent          = fmt.continent    if fmt else None,
            script             = fmt.script       if fmt else "unknown",
        )
        db_session.add(det)
        db_session.commit()
        db_session.refresh(det)
        detections.append(det)

    return detections, len(vehicles), len(all_plates)
