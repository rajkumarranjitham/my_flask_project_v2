
import re
from pathlib import Path

# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

SOURCE_DIR = BASE_DIR / "templates" / "ckdApp"

OUTPUT_DIR = BASE_DIR / "templates_flask" / "ckdApp"

# Map Django URL names to Flask endpoint names.
# Update these mappings to match your Flask routes.
URL_MAP = {
    "ckdApp:ckd": "ckd",
    "ckdApp:accessibility": "accessibility",
    "ckdApp:manual": "manual",
    "ckdApp:design_flow": "design_flow",
    "ckdApp:about_me": "about_me",
}

# ==================================================
# REPORT
# ==================================================

report = []
warnings = []

# ==================================================
# DJANGO STATIC TAG CONVERSION
# ==================================================

def convert_static(content, filename):

    # {% static 'image.png' %}
    # {% static "image.png" %}

    pattern = r"""\{%\s*static\s+(['"])(.*?)\1\s*%\}"""

    def replace(match):
        asset = match.group(2)

        return (
            "{{ url_for('static', filename="
            + repr(asset)
            + ") }}"
        )

    content = re.sub(pattern, replace, content)

    # Remove {% load static %} and other load declarations
    content = re.sub(
        r"\{%\s*load\s+.*?%\}",
        "",
        content,
        flags=re.DOTALL
    )

    return content


# ==================================================
# DJANGO URL TAG CONVERSION
# ==================================================

def convert_urls(content, filename):

    pattern = r"""\{%\s*url\s+(['"])(.*?)\1(.*?)%\}"""

    def replace(match):

        django_url = match.group(2).strip()
        extra = match.group(3).strip()

        endpoint = URL_MAP.get(
            django_url,
            django_url.split(":")[-1]
        )

        # Handle {% url 'name' as variable %}
        as_match = re.fullmatch(
            r"as\s+([a-zA-Z_]\w*)",
            extra
        )

        if as_match:
            variable = as_match.group(1)
            warnings.append(
                f"{filename}: Review URL variable {django_url}"
            )

            return (
                "{% set " + variable +
                " = url_for('" + endpoint + "') %}"
            )

        if extra:
            warnings.append(
                f"{filename}: URL arguments need manual conversion: "
                f"{django_url} {extra}"
            )

        if django_url not in URL_MAP:
            warnings.append(
                f"{filename}: URL mapping not configured: {django_url}"
            )

        return "{{ url_for('" + endpoint + "') }}"

    return re.sub(pattern, replace, content)


# ==================================================
# DJANGO LOOP VARIABLE CONVERSION
# ==================================================

def convert_loop_variables(content):

    replacements = {
        "forloop.counter": "loop.index",
        "forloop.counter0": "loop.index0",
        "forloop.first": "loop.first",
        "forloop.last": "loop.last",
        "forloop.revcounter": "loop.revindex",
        "forloop.revcounter0": "loop.revindex0",
    }

    for old, new in replacements.items():

        content = re.sub(
            r"\b" + re.escape(old) + r"\b",
            new,
            content
        )

    return content


# ==================================================
# DJANGO TEMPLATE TAG SCANNING
# ==================================================

def scan_unsupported(content, filename):

    supported = {
        "load",
        "static",
        "url",
        "extends",
        "block",
        "endblock",
        "include",
        "if",
        "elif",
        "else",
        "endif",
        "for",
        "endfor",
        "with",
        "endwith",
        "autoescape",
        "endautoescape",
        "comment",
        "endcomment",
        "csrf_token",
        "now",
        "cycle",
        "widthratio",
        "verbatim",
        "endverbatim",
    }

    tags = re.findall(
        r"\{%\s*(\w+)",
        content
    )

    for tag in tags:

        if tag not in supported:

            warnings.append(
                f"{filename}: Unsupported or unreviewed tag: {tag}"
            )

    if re.search(r"\{%\s*csrf_token\s*%\}", content):

        warnings.append(
            f"{filename}: CSRF token removed; configure Flask-WTF CSRF."
        )


# ==================================================
# TEMPLATE PATH CONVERSION
# ==================================================

def convert_template_references(content, source_file):

    # Convert simple local references such as:
    # {% extends "base.html" %}
    # into {% extends "ckdApp/base.html" %}

    for tag in ("extends", "include"):

        pattern = (
            r'(\{%\s*' + tag +
            r'\s+)([\'"])([^\'"]+)([\'"]\s*%\})'
        )

        def replace(match):

            template_name = match.group(3)

            if "/" in template_name:
                return match.group(0)

            sibling = source_file.parent / template_name

            if sibling.exists():
                relative = source_file.parent.relative_to(
                    SOURCE_DIR
                )

                if str(relative) == ".":
                    return match.group(0)

                template_name = (
                    relative.as_posix() + "/" + template_name
                )

            return (
                match.group(1)
                + match.group(2)
                + template_name
                + match.group(4)
            )

        content = re.sub(pattern, replace, content)

    return content


# ==================================================
# MAIN CONVERSION
# ==================================================

def convert_project():

    if not SOURCE_DIR.exists():

        print("ERROR: Django template source folder not found.")
        print("Expected:", SOURCE_DIR)
        return

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    html_files = list(SOURCE_DIR.rglob("*.html"))

    if not html_files:

        print("No HTML templates found.")
        return

    print("\n========== TEMPLATE CONVERSION ==========\n")

    converted = 0

    for source_file in html_files:

        relative = source_file.relative_to(SOURCE_DIR)

        destination_file = OUTPUT_DIR / relative

        destination_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        content = source_file.read_text(
            encoding="utf-8",
            errors="replace"
        )

        scan_unsupported(content, relative)

        content = convert_static(content, relative)

        content = convert_urls(content, relative)

        content = convert_loop_variables(content)

        content = convert_template_references(
            content,
            source_file
        )

        # Remove Django CSRF tag.
        # Configure Flask-WTF CSRF protection separately.
        content = re.sub(
            r"\{%\s*csrf_token\s*%\}",
            "",
            content
        )

        destination_file.write_text(
            content,
            encoding="utf-8"
        )

        print("[CONVERTED]", relative)

        converted += 1

    # Generate report
    report_path = BASE_DIR / "TEMPLATE_MIGRATION_REPORT.txt"

    with report_path.open("w", encoding="utf-8") as file:

        file.write("DJANGO TO FLASK TEMPLATE MIGRATION\n")
        file.write("=" * 45 + "\n\n")

        file.write(f"Total templates: {len(html_files)}\n")
        file.write(f"Converted: {converted}\n\n")

        file.write("WARNINGS AND MANUAL REVIEW\n")
        file.write("-" * 45 + "\n")

        if warnings:
            for warning in warnings:
                file.write(warning + "\n")
        else:
            file.write("No warnings detected.\n")

    print("\n========================================")
    print("Templates discovered:", len(html_files))
    print("Templates converted:", converted)
    print("Output directory:", OUTPUT_DIR)
    print("Migration report:", report_path)
    print("========================================")


if __name__ == "__main__":
    convert_project()
