"""
Plate Reader — extracts vehicle license plate text using EasyOCR with graceful degradation.
"""

import re
import cv2
import config as cfg

_ocr_reader = None
_ocr_initialized = False


def _get_reader():
    global _ocr_reader, _ocr_initialized
    if not _ocr_initialized:
        _ocr_initialized = True
        try:
            import easyocr
            langs = getattr(cfg, "OCR_LANGUAGES", ["en"])
            _ocr_reader = easyocr.Reader(langs, gpu=False)
        except Exception:
            _ocr_reader = None
    return _ocr_reader


def read_plate(frame, bbox) -> str:
    """
    Attempts to read license plate within vehicle bbox.
    Degrades gracefully to 'UNKNOWN' if EasyOCR is absent or plate is unreadable.
    """
    reader = _get_reader()
    if reader is None:
        return "UNKNOWN"

    try:
        x1, y1, x2, y2 = [int(v) for v in bbox]
        h, w = frame.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)

        if x2 <= x1 or y2 <= y1:
            return "UNKNOWN"

        # Typically the license plate is in the lower 40% of the vehicle box
        box_h = y2 - y1
        plate_y1 = y1 + int(box_h * 0.6)
        cropped = frame[plate_y1:y2, x1:x2]

        if cropped.size == 0 or cropped.shape[0] < 10 or cropped.shape[1] < 20:
            cropped = frame[y1:y2, x1:x2]

        # Preprocessing: convert to grayscale and contrast enhancement
        gray = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)
        conf_thresh = getattr(cfg, "PLATE_CONF_THRESHOLD", 0.4)

        results = reader.readtext(gray)
        candidates = []
        for _, text, conf in results:
            if conf >= conf_thresh:
                # Clean alphanumeric
                clean = re.sub(r"[^A-Za-z0-9]", "", text).upper()
                if 4 <= len(clean) <= 12:
                    candidates.append(clean)

        if candidates:
            return candidates[0]

    except Exception:
        pass

    return "UNKNOWN"
