import argparse
from pathlib import Path

from .scanner import scan_accessibility_website


PROJECT_ROOT = Path(__file__).resolve().parents[2]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run a bounded accessibility scan of a website."
    )
    parser.add_argument("url", help="Public HTTP or HTTPS website URL")
    arguments = parser.parse_args()
    report_path = scan_accessibility_website(
        arguments.url,
        PROJECT_ROOT / "instance" / "accessibility_reports",
    )
    print(f"Accessibility report generated: {report_path}")
