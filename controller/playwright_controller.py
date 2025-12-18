# controller/playwright_controller.py

import time
import csv
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright
from solver.captcha_solver import ensemble_solve

# ---------------- CONFIG ----------------
URL = "https://gem.gov.in/view_contracts/bid_detail?bid_no=GEM/2025/B/6534460"

# CLICK THIS TO OPEN CAPTCHA
OPEN_CAPTCHA_SELECTOR = "p.bid_no.pull-left"

# CAPTCHA ELEMENTS (CONFIRMED)
CAPTCHA_IMAGE_SELECTOR = "img#captchaimg"
INPUT_SELECTOR = "#captcha_code"
SUBMIT_SELECTOR = "button#captcha"

MAX_ATTEMPTS = 8
SUBMIT_THRESHOLD = 0.55
HEADLESS = False
# ----------------------------------------

# ensure CSV exists
with open("logs/attempts.csv", "a", newline="") as f:
    pass


def save_image_and_log(image_bytes, predicted, confidence, attempt, success):
    ts = int(time.time())
    fname = f"logs/{ts}_attempt{attempt}_{'OK' if success else 'FAIL'}.png"
    with open(fname, "wb") as imf:
        imf.write(image_bytes)

    with open("logs/attempts.csv", "a", newline="") as f:
        csv.writer(f).writerow(
            [ts, attempt, predicted, confidence, success, fname]
        )


def element_screenshot_bytes(el):
    return el.screenshot(type="png")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS)
        context = browser.new_context()
        page = context.new_page()

        print("Opening page...")
        page.goto(URL)
        page.wait_for_load_state("networkidle")

        # 🔥 CLICK CONTRACT NUMBER (REQUIRED)
        print("Clicking Contract NO to open captcha...")
        page.wait_for_selector(OPEN_CAPTCHA_SELECTOR, timeout=15000)
        page.click(OPEN_CAPTCHA_SELECTOR)

        # ✅ WAIT FOR CAPTCHA INPUT (MOST RELIABLE)
        try:
            page.wait_for_selector(INPUT_SELECTOR, timeout=15000)
        except:
            print("ERROR: Captcha input field did not appear.")
            browser.close()
            return

        print("Captcha input detected. Starting solve loop...")

        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(f"[Attempt {attempt}] Capturing captcha image...")

            try:
                img_el = page.wait_for_selector(
                    CAPTCHA_IMAGE_SELECTOR, timeout=10000
                )
            except:
                print("ERROR: Captcha image not found.")
                break

            # Capture captcha image
            png_bytes = element_screenshot_bytes(img_el)
            img_pil = Image.open(BytesIO(png_bytes))

            # Solve
            text, conf = ensemble_solve(img_pil)
            print(f"[Attempt {attempt}] Predicted='{text}' | Confidence={conf}")

            save_image_and_log(png_bytes, text, conf, attempt, False)

            if text and conf >= SUBMIT_THRESHOLD:
                try:
                    page.fill(INPUT_SELECTOR, "")
                    for ch in text:
                        page.type(INPUT_SELECTOR, ch, delay=120)

                    page.click(SUBMIT_SELECTOR)
                    time.sleep(1.2)

                    # If captcha input disappears → accepted
                    if not page.query_selector(INPUT_SELECTOR):
                        print("✅ Captcha accepted.")
                        save_image_and_log(png_bytes, text, conf, attempt, True)
                        break
                    else:
                        print("✖ Captcha rejected. Retrying...")
                except Exception as e:
                    print("Submit error:", e)
            else:
                print("⚠ Low confidence. Retrying...")

            time.sleep(0.8)

        else:
            print("Reached max attempts.")

        browser.close()


if __name__ == "__main__":
    main()
