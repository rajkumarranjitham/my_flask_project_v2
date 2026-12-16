from django.shortcuts import render, redirect
from django.views.generic import View
from django.urls import reverse_lazy

from .forms import accForm


class dataUploadView(View):

    form_class = accForm
    success_url = reverse_lazy('success')
    template_name = "accessibility_create.html"
    failure_url = reverse_lazy('fail')

    def get(self, request, *args, **kwargs):

        form = self.form_class()

        return render(
            request,
            self.template_name,
            {'form': form}
        )

    def post(self, request, *args, **kwargs):

        form = self.form_class(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            form.save()

            # URL entered by user
            website_url = request.POST.get("enter_url")
            from selenium import webdriver
            # ===== Relative imports =====
            from .crawler.autonomous_crawler import crawl_website
            from .selenium_runner.capture import capture
            from .detector.ui_detector import detect
            from .accessibility.engine import validate
            from .reporting.report_generator import (
                save_report,
                generate_html
            )
            import hashlib
            import re
            import os
            from urllib.parse import urlparse
            options = webdriver.ChromeOptions()
            options.page_load_strategy = "eager"
            driver = webdriver.Chrome(options=options)
            pages_scanned = 0
            # Ensure folders exist
            os.makedirs("screenshots", exist_ok=True)
            os.makedirs("reports", exist_ok=True)
            all_reports = []
            try:
                pages = crawl_website(
                    driver,
                    website_url,
                    max_pages=10,
                    max_depth=3
                )
                for page in pages:

                    parsed = urlparse(page)

                    base_name = parsed.netloc + parsed.path

                    unique_id = hashlib.md5(
                        page.encode()
                    ).hexdigest()[:8]

                    safe_name = base_name.replace("/", "_")

                    safe_name = re.sub(
                        r'[\\/:*?"<>|&=]',
                        "_",
                        safe_name
                    )

                    safe_name = f"{safe_name}_{unique_id}"

                    screenshot_path = (
                        f"screenshots/{safe_name}.png"
                    )

                    screenshot_files = capture(
                        driver,
                        page,
                        screenshot_path
                    )

                    if not screenshot_files:
                        continue

                    all_detections = []

                    annotated_images = []

                    for img_file in screenshot_files:

                        detection_result = detect(img_file)

                        all_detections.extend(
                            detection_result["detections"]
                        )

                        annotated_images.append(
                            detection_result["annotated_image"]
                        )

                    report = validate(all_detections)


                    try:
                        from .accessibility.html_analyzer import analyze_html
                    except:
                        def extract_text(x):
                            return ""

                    try:
                        from .accessibility.axe_checker import run_axe
                    except:
                        def extract_text(x):
                            return ""
                    try:
                        from .accessibility.contrast_checker import check_contrast
                    except:
                        def extract_text(x):
                            return ""
                    try:
                        from .accessibility.ocr_checker import extract_text
                    except:
                        def extract_text(x):
                            return ""

                    html_issues = analyze_html(driver)

                    axe_issues = run_axe(driver)

                    contrast_issues = []

                    for img_file in screenshot_files:

                        contrast_issues.extend(
                            check_contrast(img_file)
                        )

                    ocr_text = ""

                    for img_file in screenshot_files:

                        ocr_text += (
                            extract_text(img_file)
                            + "\n"
                        )

                    report["issues"].extend(
                        html_issues
                    )

                    report["issues"].extend(
                        axe_issues
                    )

                    report["issues"].extend(
                        contrast_issues
                    )

                    report["page"] = page

                    report["annotated_images"] = (
                        annotated_images
                    )

                    report["ocr_text"] = ocr_text

                    if "issues" in report:

                        for issue in report["issues"]:

                            issue["url"] = page

                    all_reports.append(report)

                    print(
                        "Report generated for:",
                        page
                    )

                    pages_scanned += 1
            finally:
                driver.quit()
            from django.http import HttpResponse

            final_report = {
                "pages": all_reports
            }

            save_report(final_report)

            report_path = generate_html(final_report)

            with open(report_path, "r", encoding="utf-8") as f:
                html_content = f.read()

            return HttpResponse(html_content)

        else:
            return redirect(
                self.failure_url
            )
from django.shortcuts import render


def manual_view(request):
    return render(request, "manual.html")


def df_view(request):
    return render(request, "design_flow.html")


def aboutme_view(request):
    return render(request, "about_author.html")
