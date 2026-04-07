import cv2
import urllib.request
import numpy as np
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.database import SessionLocal
from backend.pipeline import process_image

import ssl
ssl._create_default_https_context = ssl._create_unverified_context

try:
    img = np.zeros((640, 640, 3), dtype=np.uint8)
    cv2.putText(img, "MH02CD5678", (50, 300), cv2.FONT_HERSHEY_SIMPLEX, 3, (255, 255, 255), 5)
    
    db = SessionLocal()
    results, vcount, pcount = process_image(img, "test", db)
    print(f"vcount: {vcount}, pcount: {pcount}, det_len: {len(results)}")
    for r in results:
        print("Detected:", r.plate)
except Exception as e:
    import traceback
    traceback.print_exc()
