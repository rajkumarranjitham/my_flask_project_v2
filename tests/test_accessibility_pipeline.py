import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import app
from services.accessibility_pipeline import AccessibilityScanError
from services.accessibility_pipeline.scanner import scan_accessibility_website


class _FakeDriver:
    def set_page_load_timeout(self, _timeout):
        pass

    def quit(self):
        pass


class AccessibilityPipelineTests(unittest.TestCase):
    def test_missing_dependency_error_identifies_active_interpreter(self):
        with patch(
            "services.accessibility_pipeline.scanner._validate_start_url"
        ):
            with patch.dict("sys.modules", {"selenium": None}):
                with self.assertRaises(AccessibilityScanError) as raised:
                    scan_accessibility_website("https://example.test/", "reports")

        self.assertIn("selenium", str(raised.exception))
        self.assertIn(sys.executable, str(raised.exception))

    def test_root_static_image_urls_redirect_to_existing_assets(self):
        client = app.test_client()
        aliases = {
            "/static/Accessibility-Testing.png": (
                "/static/ckdApp/Accessibility-Testing.png"
            ),
            "/static/bug_detection.png": "/static/ckdApp/bug_detection.png",
        }

        for alias, canonical_url in aliases.items():
            with self.subTest(alias=alias):
                response = client.get(alias)
                try:
                    self.assertEqual(response.status_code, 302)
                    self.assertEqual(response.headers["Location"], canonical_url)
                finally:
                    response.close()

                image = client.get(alias, follow_redirects=True)
                try:
                    self.assertEqual(image.status_code, 200)
                    self.assertEqual(image.mimetype, "image/png")
                    self.assertGreater(len(image.data), 0)
                finally:
                    image.close()

    def test_accessibility_post_returns_generated_report(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir, "report.html")
            report_path.write_text("<html>scan report</html>", encoding="utf-8")

            with patch(
                "app.scan_accessibility_website",
                return_value=str(report_path),
            ) as scan:
                response = app.test_client().post(
                    "/accessibility",
                    data={"enter_url": "https://example.test/"},
                )
                try:
                    self.assertEqual(response.status_code, 200)
                    self.assertIn(b"scan report", response.data)
                    scan.assert_called_once()
                finally:
                    response.close()

    def test_report_contains_annotated_screenshot_and_findings(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            screenshot = Path(temp_dir, "page_1.png")
            screenshot.write_bytes(b"source-image")
            annotated = Path(temp_dir, "annotated_page_1.png")
            annotated.write_bytes(b"annotated-image")
            driver = _FakeDriver()

            with (
                patch(
                    "services.accessibility_pipeline.scanner._validate_start_url"
                ),
                patch("selenium.webdriver.Chrome", return_value=driver),
                patch(
                    "services.accessibility_pipeline.crawler.autonomous_crawler.crawl_website",
                    return_value=["https://example.test/"],
                ),
                patch(
                    "services.accessibility_pipeline.selenium_runner.capture.capture",
                    return_value=[str(screenshot)],
                ),
                patch(
                    "services.accessibility_pipeline.detector.ui_detector.detect",
                    return_value={
                        "detections": [],
                        "annotated_image": str(annotated),
                    },
                ),
                patch(
                    "services.accessibility_pipeline.checks.engine.validate",
                    return_value={"score": 90, "issues": []},
                ),
                patch(
                    "services.accessibility_pipeline.checks.html_analyzer.analyze_html",
                    return_value=[{"issue": "Missing alt attribute"}],
                ),
                patch(
                    "services.accessibility_pipeline.checks.axe_checker.run_axe",
                    return_value=[],
                ),
                patch(
                    "services.accessibility_pipeline.checks.contrast_checker.check_contrast",
                    return_value=[],
                ),
                patch(
                    "services.accessibility_pipeline.checks.ocr_checker.extract_text",
                    return_value="sample page text",
                ),
            ):
                report_path = scan_accessibility_website(
                    "https://example.test/",
                    Path(temp_dir, "reports"),
                )

            report_html = Path(report_path).read_text(encoding="utf-8")
            self.assertIn('<nav aria-label="Main menu">', report_html)
            self.assertIn('<a href="/ckd">Home</a>', report_html)
            self.assertIn('<a href="/accessibility">Accessibility</a>', report_html)
            self.assertIn('<a href="/chat">Chatbot</a>', report_html)
            self.assertIn("Accessibility Score: 90/100", report_html)
            self.assertIn("Missing alt attribute", report_html)
            self.assertIn("Annotated Screenshot", report_html)
            self.assertIn("data:image/png;base64,", report_html)
            self.assertIn("sample page text", report_html)
            self.assertLess(
                report_html.index("Accessibility Issues"),
                report_html.index("Annotated Screenshot"),
            )
            self.assertIn("max-height: 65vh", report_html)
