# solver/captcha_solver.py
"""
Offline CAPTCHA solver using Tesseract OCR
OPTION 2: Multiple OCR passes + best-result selection
"""

import io
import traceback
import cv2
import numpy as np
from PIL import Image, ImageOps
import pytesseract

# 🔧 IMPORTANT: SET TESSERACT PATH (Windows)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


# ---------------- IMAGE PREPROCESSING (GEM-OPTIMIZED) ----------------
def clean_image_pil(img_pil: Image.Image) -> Image.Image:
    try:
        # Convert to grayscale
        img = img_pil.convert("L")

        # Strong upscale
        img = img.resize(
            (img.width * 4, img.height * 4),
            Image.Resampling.LANCZOS
        )

        # Boost contrast
        img = ImageOps.autocontrast(img, cutoff=5)

        # Convert to numpy
        arr = np.array(img)

        # Adaptive threshold (better for distorted text)
        arr = cv2.adaptiveThreshold(
            arr,
            255,
            cv2.ADAPTIVE_THRESH_MEAN_C,
            cv2.THRESH_BINARY_INV,
            31,
            10
        )

        # Remove small noise
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        arr = cv2.morphologyEx(arr, cv2.MORPH_OPEN, kernel)

        # Thicken characters slightly
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        arr = cv2.dilate(arr, kernel, iterations=1)

        # Invert back
        arr = cv2.bitwise_not(arr)

        img = Image.fromarray(arr)

        # Add white border
        img = ImageOps.expand(img, border=30, fill=255)

        return img

    except Exception as e:
        print("Image preprocessing failed:", e)
        traceback.print_exc()
        return img_pil.convert("L")


# ---------------- MULTI-PASS TESSERACT OCR ----------------
def tesseract_solve(img_pil: Image.Image):
    configs = [
        "--psm 8 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        "--psm 7 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        "--psm 6 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    ]

    results = []

    for cfg in configs:
        try:
            text = pytesseract.image_to_string(img_pil, config=cfg)
            text = "".join(ch for ch in text if ch.isalnum())

            # Typical captcha length check
            if 4 <= len(text) <= 6:
                results.append(text)

        except Exception:
            continue

    if results:
        # Pick most frequent result
        best = max(set(results), key=results.count)
        confidence = min(0.85, 0.5 + 0.1 * len(best))
        return best, confidence

    return "", 0.0


# ---------------- REQUIRED ENTRY FUNCTION ----------------
def ensemble_solve(img_pil: Image.Image):
    """
    Must return (text, confidence)
    Used directly by Playwright controller
    """
    if not isinstance(img_pil, Image.Image):
        try:
            img_pil = Image.open(io.BytesIO(img_pil))
        except:
            return "", 0.0

    cleaned = clean_image_pil(img_pil)
    return tesseract_solve(cleaned)


# ---------------- MANUAL TEST ----------------
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        img = Image.open(sys.argv[1])
        print("Result:", ensemble_solve(img))
    else:
        print("Usage: python solver/captcha_solver.py logs/<captcha_image>.png")
