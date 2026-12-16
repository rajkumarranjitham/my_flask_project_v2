from PIL import Image


def check_contrast(image_path):
    with Image.open(image_path) as image:
        width, height = image.size

    if width < 100 or height < 100:
        return [{
            "element": "page",
            "severity": "Info",
            "issue": "Contrast analysis skipped for a small screenshot.",
            "suggestion": "Review the page at normal viewport size.",
        }]

    return [{
        "element": "page",
        "severity": "Info",
        "issue": "Screenshot pixel analysis cannot determine text contrast.",
        "suggestion": "Use the browser-based axe-core results to assess contrast.",
    }]
