import cv2
from backend.pipeline import _extract_plate_candidates_cv, _preprocess_variants, _ensemble_ocr, _looks_like_plate

img = cv2.imread('test_complex.jpg')
candidates = _extract_plate_candidates_cv(img)
print(f"Morphological engine found {len(candidates)} candidate crops.")

for i, crop in enumerate(candidates):
    print(f"\n--- Candidate {i} ---")
    print(f"Crop size: {crop.shape}")
    cv2.imwrite(f'debug_crop_{i}.jpg', crop)
    variants = _preprocess_variants(crop)
    best_text, best_conf = _ensemble_ocr(variants)
    print(f"OCR says: '{best_text}' (conf: {best_conf:.2f})")
    print(f"Looks like plate: {_looks_like_plate(best_text)}")
