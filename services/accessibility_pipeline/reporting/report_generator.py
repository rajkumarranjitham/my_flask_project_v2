import base64
import html
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_REPORT_DIR = PROJECT_ROOT / "instance" / "accessibility_reports"


def save_report(report, report_dir=None):
    report_dir = Path(report_dir or DEFAULT_REPORT_DIR)
    report_dir.mkdir(parents=True, exist_ok=True)
    report_file = report_dir / "accessibility_report.json"
    report_file.write_text(
        json.dumps(report, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )
    return str(report_file)


def _escape(value):
    if value is None:
        return "-"
    return html.escape(str(value), quote=True)


def generate_html(report, report_dir=None):
    report_dir = Path(report_dir or DEFAULT_REPORT_DIR)
    report_dir.mkdir(parents=True, exist_ok=True)
    pages = report.get("pages")
    if pages is None:
        pages = [report]

    document = [
        """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Accessibility Report</title>
<style>
body { font-family: Arial, sans-serif; margin: 2rem; }
nav { display: flex; flex-wrap: wrap; gap: 0.25rem; margin: -2rem -2rem 2rem; padding: 0.75rem 1rem; background: #6DB7E2; }
nav a { color: #fff; font-weight: 600; padding: 0.5rem 0.75rem; text-decoration: none; }
nav a:hover, nav a:focus { background: #0C77B5; }
table { width: 100%; border-collapse: collapse; margin-bottom: 2rem; }
th, td { border: 1px solid #888; padding: 0.6rem; text-align: left; }
th { background: #f2f2f2; }
img { max-width: 100%; max-height: 65vh; object-fit: contain; border: 1px solid #ccc; margin-bottom: 1rem; }
</style>
</head>
<body>
<nav aria-label="Main menu">
<a href="/ckd">EDP AI</a>
<a href="/ckd">Home</a>
<a href="/accessibility">Accessibility</a>
<a href="/chat">Chatbot</a>
<a href="/manual">Manual</a>
<a href="/design-flow">Design &amp; Flow</a>
<a href="/about">About Owner</a>
</nav>
<h1>Accessibility Report</h1>
"""
    ]

    for page_report in pages:
        page_url = _escape(page_report.get("page", ""))
        score = _escape(page_report.get("score", 0))
        issues = page_report.get("issues", [])
        annotated_images = page_report.get("annotated_images") or []
        if isinstance(annotated_images, (str, Path)):
            annotated_images = [annotated_images]
        if not annotated_images and page_report.get("annotated_image"):
            annotated_images = [page_report["annotated_image"]]

        document.append(
            f"<hr><h2>Page URL</h2><p>{page_url}</p>"
            f"<h2>Accessibility Score: {score}/100</h2>"
        )
        ocr_text = page_report.get("ocr_text")
        if ocr_text:
            document.append(
                "<h2>OCR-extracted text</h2>"
                f"<pre>{_escape(ocr_text)}</pre>"
            )

        document.append(
            f"""<h2>Accessibility Issues ({len(issues)})</h2>
<table>
<tr><th>Element</th><th>Severity</th><th>Issue</th>
<th>Current Size</th><th>Recommended Size</th>
<th>Suggestion</th><th>Page URL</th></tr>"""
        )

        if issues:
            for issue in issues:
                document.append(
                    "<tr>"
                    f"<td>{_escape(issue.get('element'))}</td>"
                    f"<td>{_escape(issue.get('severity'))}</td>"
                    f"<td>{_escape(issue.get('issue'))}</td>"
                    f"<td>{_escape(issue.get('current_size'))}</td>"
                    f"<td>{_escape(issue.get('recommended_size'))}</td>"
                    f"<td>{_escape(issue.get('suggestion'))}</td>"
                    f"<td>{_escape(issue.get('url', page_report.get('page')))}</td>"
                    "</tr>"
                )
        else:
            document.append(
                '<tr><td colspan="7">No accessibility issues detected</td></tr>'
            )
        document.append("</table>")

        for image in annotated_images:
            image_path = Path(image)
            if not image_path.is_absolute():
                image_path = Path.cwd() / image_path
            if image_path.is_file():
                encoded_image = base64.b64encode(
                    image_path.read_bytes()
                ).decode("ascii")
                document.append(
                    '<h2>Annotated Screenshot</h2>'
                    f'<img src="data:image/png;base64,{encoded_image}" '
                    'alt="Annotated page screenshot">'
                )

    document.append("</body></html>")
    report_path = report_dir / "report_content.html"
    report_path.write_text("\n".join(document), encoding="utf-8")
    return str(report_path)
