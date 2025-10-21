from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from typing import Optional, Tuple, List, Dict
import os

# Core imaging and OCR
import cv2  # type: ignore
import numpy as np  # type: ignore
try:
    import pytesseract  # type: ignore
except Exception:  # pragma: no cover - optional at runtime
    pytesseract = None  # type: ignore


@dataclass
class EventScanResult:
    matched: bool
    template_name: Optional[str]
    match_confidence: float
    extracted_text: Dict[str, str]
    region_boxes: Dict[str, Tuple[int, int, int, int]]
    debug_image_path: Optional[str]


def _ensure_gray(image: np.ndarray) -> np.ndarray:
    if len(image.shape) == 3 and image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return image


def _threshold_for_ocr(gray: np.ndarray) -> np.ndarray:
    # Adaptive thresholding helps across varied lighting conditions
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, 31, 15)


def _read_image(path: str) -> np.ndarray:
    image = cv2.imread(path)
    if image is None:
        raise FileNotFoundError(f"Could not read image at {path}")
    return image


def _template_match(haystack_gray: np.ndarray, template_gray: np.ndarray) -> Tuple[Tuple[int, int], float]:
    res = cv2.matchTemplate(haystack_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(res)
    return max_loc, max_val


def _extract_roi(image: np.ndarray, box: Tuple[int, int, int, int]) -> np.ndarray:
    x, y, w, h = box
    return image[y:y+h, x:x+w]


def _ocr_text(image: np.ndarray, lang: str = "eng+jpn") -> str:
    if pytesseract is None:
        return ""
    gray = _ensure_gray(image)
    thresh = _threshold_for_ocr(gray)
    config = "--psm 6"  # Assume a uniform block of text
    try:
        return pytesseract.image_to_string(thresh, lang=lang, config=config).strip()
    except Exception:
        return ""


class EventScanner:
    """
    Detects a specific event card template and extracts variable text fields.

    The scanner uses OpenCV template matching to find the reference card layout, then
    crops predefined regions (e.g., title, choices, effects) and runs OCR.
    """

    def __init__(self, template_path: str, regions: Dict[str, Tuple[int, int, int, int]], match_threshold: float = 0.8) -> None:
        self.template_path = template_path
        self.regions = regions
        self.match_threshold = match_threshold
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template not found at {template_path}")
        tmpl = _read_image(template_path)
        self.template = _ensure_gray(tmpl)
        self.template_wh = (self.template.shape[1], self.template.shape[0])

    def scan(self, image_path: str, debug_dir: Optional[str] = None) -> EventScanResult:
        image = _read_image(image_path)
        image_gray = _ensure_gray(image)

        top_left, confidence = _template_match(image_gray, self.template)
        matched = confidence >= self.match_threshold

        extracted: Dict[str, str] = {}
        region_boxes: Dict[str, Tuple[int, int, int, int]] = {}
        debug_image_path = None

        if matched:
            tx, ty = top_left
            tw, th = self.template_wh

            # Offset predefined regions by matched top-left
            for key, (rx, ry, rw, rh) in self.regions.items():
                abs_box = (tx + rx, ty + ry, rw, rh)
                region_boxes[key] = abs_box
                roi = _extract_roi(image, abs_box)
                extracted[key] = _ocr_text(roi)

            if debug_dir:
                os.makedirs(debug_dir, exist_ok=True)
                dbg = image.copy()
                # Draw template rectangle
                cv2.rectangle(dbg, (tx, ty), (tx + tw, ty + th), (0, 255, 0), 2)
                # Draw regions
                for (x, y, w, h) in region_boxes.values():
                    cv2.rectangle(dbg, (x, y), (x + w, y + h), (255, 0, 0), 1)
                debug_image_path = os.path.join(debug_dir, os.path.basename(image_path) + ".debug.png")
                cv2.imwrite(debug_image_path, dbg)

        return EventScanResult(
            matched=matched,
            template_name=os.path.basename(self.template_path),
            match_confidence=float(confidence),
            extracted_text=extracted,
            region_boxes=region_boxes,
            debug_image_path=debug_image_path,
        )


# Example default regions (placeholders - to be tuned for the actual template)
DEFAULT_REGIONS: Dict[str, Tuple[int, int, int, int]] = {
    # x, y, w, h relative to top-left of the template
    "title": (20, 20, 400, 60),
    "choice_1": (30, 120, 480, 50),
    "choice_2": (30, 180, 480, 50),
    "effect": (30, 260, 520, 120),
}


def create_default_scanner(template_path: str) -> EventScanner:
    return EventScanner(template_path=template_path, regions=DEFAULT_REGIONS)
