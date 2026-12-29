import hashlib
import os
import re
import sys
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from services.accessibility_scanner import (
    AccessibilityScanError,
    _resolve_public_address,
)


MAX_PAGES = 10
MAX_DEPTH = 3


def _validate_start_url(url):
    if not url or len(url) > 2048:
        raise AccessibilityScanError("Enter a website URL under 2,048 characters.")

    try:
        parsed = urlsplit(url)
    except ValueError as error:
        raise AccessibilityScanError("Enter a valid website URL.") from error

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise AccessibilityScanError("Enter a valid HTTP or HTTPS website URL.")
    if parsed.username is not None or parsed.password is not None:
        raise AccessibilityScanError("Website URLs must not contain credentials.")

    try:
        port = parsed.port
    except ValueError as error:
        raise AccessibilityScanError("Enter a valid website URL.") from error
    if port == 0:
        raise AccessibilityScanError("Enter a valid website port.")

    _resolve_public_address(
        parsed.hostname,
        port if port is not None else (443 if parsed.scheme == "https" else 80),
    )


def _safe_page_name(url):
    parsed = urlsplit(url)
    page_name = re.sub(
        r'[\\/:*?"<>|&=]',
        "_",
        parsed.netloc + parsed.path,
    ).strip("._")
    page_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()[:10]
    return f"{page_name or 'page'}_{page_hash}"


def scan_accessibility_website(url, output_root):
    _validate_start_url(url)

    try:
        from selenium import webdriver
        from selenium.common.exceptions import WebDriverException

        from .checks.axe_checker import run_axe
        from .checks.contrast_checker import check_contrast
        from .checks.engine import validate
        from .checks.html_analyzer import analyze_html
        from .checks.ocr_checker import OCRUnavailableError, extract_text
        from .crawler.autonomous_crawler import crawl_website
        from .detector.ui_detector import detect
        from .reporting.report_generator import generate_html, save_report
        from .selenium_runner.capture import capture
    except ModuleNotFoundError as error:
        raise AccessibilityScanError(
            f"Accessibility scanner dependency is missing: {error.name} "
            f"for {sys.executable}. Install requirements in this interpreter.",
            status_code=503,
        ) from error

    output_dir = Path(output_root) / uuid.uuid4().hex
    screenshot_dir = output_dir / "screenshots"
    annotated_dir = output_dir / "annotated"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    annotated_dir.mkdir(parents=True, exist_ok=True)

    options = webdriver.ChromeOptions()
    options.page_load_strategy = "eager"
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1440,1000")
    if os.name != "nt":
        options.add_argument("--no-sandbox")

    try:
        driver = webdriver.Chrome(options=options)
    except WebDriverException as error:
        raise AccessibilityScanError(
            f"Could not start Chrome for the accessibility scan: {error}",
            status_code=503,
        ) from error

    reports = []
    try:
        driver.set_page_load_timeout(30)
        pages = crawl_website(
            driver,
            url,
            max_pages=MAX_PAGES,
            max_depth=MAX_DEPTH,
        )
        if not pages:
            raise AccessibilityScanError(
                "The scanner could not load any pages from that website.",
                status_code=502,
            )

        for page in pages:
            screenshot_files = capture(
                driver,
                page,
                str(screenshot_dir / f"{_safe_page_name(page)}.png"),
            )
            if not screenshot_files:
                raise AccessibilityScanError(
                    f"No screenshots were captured for {page}.",
                    status_code=502,
                )

            detections = []
            annotated_images = []
            for screenshot_file in screenshot_files:
                result = detect(screenshot_file, annotated_dir)
                detections.extend(result["detections"])
                if result["annotated_image"]:
                    annotated_images.append(result["annotated_image"])

            report = validate(detections)
            report["issues"].extend(analyze_html(driver))
            try:
                report["issues"].extend(run_axe(driver))
            except WebDriverException as error:
                report["issues"].append({
                    "element": "page",
                    "severity": "Info",
                    "issue": f"axe-core could not complete: {error}",
                    "suggestion": "Review the page manually or retry the scan.",
                })

            report["issues"].extend(check_contrast(screenshot_files[0]))
            ocr_text = []
            for screenshot_file in screenshot_files:
                try:
                    ocr_text.append(extract_text(screenshot_file))
                except OCRUnavailableError as error:
                    report["issues"].append({
                        "element": "page",
                        "severity": "Info",
                        "issue": f"OCR was not run: {error}",
                        "suggestion": "Install and configure Tesseract to enable OCR.",
                    })
                    break

            report["page"] = page
            report["annotated_images"] = annotated_images
            report["ocr_text"] = "\n".join(text for text in ocr_text if text)
            for issue in report["issues"]:
                issue["url"] = page
            reports.append(report)
    except WebDriverException as error:
        raise AccessibilityScanError(
            f"The browser scan failed: {error}",
            status_code=502,
        ) from error
    finally:
        driver.quit()

    final_report = {"pages": reports}
    save_report(final_report, output_dir)
    return generate_html(final_report, output_dir)
