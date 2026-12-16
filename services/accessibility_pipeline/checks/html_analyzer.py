from bs4 import BeautifulSoup


def analyze_html(driver):

    html = driver.page_source

    soup = BeautifulSoup(html, "html.parser")

    issues = []

    # Images without alt
    for img in soup.find_all("img"):

        if img.get("alt") is None:

            issues.append({
                "element": "image",
                "severity": "High",
                "issue": "Missing alt attribute",
                "suggestion": "Add descriptive alt text."
            })

    # Empty links
    for a in soup.find_all("a"):

        has_accessible_name = bool(
            a.get_text(strip=True)
            or a.get("aria-label", "").strip()
            or a.get("aria-labelledby", "").strip()
            or any(
                image.get("alt", "").strip()
                for image in a.find_all("img")
            )
        )

        if not has_accessible_name:

            issues.append({
                "element": "link",
                "severity": "Medium",
                "issue": "Empty link text",
                "suggestion": "Provide visible text."
            })

    return issues
