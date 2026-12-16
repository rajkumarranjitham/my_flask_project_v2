import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
REPORT_DIR = os.path.join(BASE_DIR, "reports")

os.makedirs(REPORT_DIR, exist_ok=True)


def save_report(report):

    try:

        report_file = os.path.join(
            REPORT_DIR,
            "accessibility_report.json"
        )

        with open(
            report_file,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                report,
                f,
                indent=4,
                ensure_ascii=False
            )

        print("JSON report saved successfully")

    except Exception as e:

        print("JSON SAVE ERROR:", e)
def generate_html(report):

    try:

        import os
        import base64

        score = report.get("score", 0)
        issues = report.get("issues", [])
        annotated_image = report.get("annotated_image", "")

        html = f"""
<html>
<head>

<title>Accessibility Report</title>

<style>

body {{
    font-family: Arial;
    margin:40px;
}}

table {{
    width:100%;
    border-collapse: collapse;
}}

th, td {{
    border:1px solid gray;
    padding:10px;
}}

th {{
    background:#f2f2f2;
}}

img {{
    max-width:100%;
    border:1px solid #ccc;
}}

</style>

</head>

<body>

<h1>Accessibility Report</h1>

<h2>Accessibility Score : {score}/100</h2>

<hr>
"""

        # ---------- Screenshot ----------
        if annotated_image and os.path.exists(annotated_image):

            with open(annotated_image, "rb") as img:

                encoded = base64.b64encode(
                    img.read()
                ).decode("utf-8")

            html += f"""
<h2>Annotated Screenshot</h2>

<img src="data:image/png;base64,{encoded}">

<br><br>
"""

        # ---------- Issues Table ----------
        html += """
<h2>Accessibility Issues</h2>

<table>

<tr>
<th>Element</th>
<th>Severity</th>
<th>Issue</th>
<th>Current Size</th>
<th>Recommended Size</th>
<th>Suggestion</th>
<th>Page URL</th>
</tr>
"""

        if len(issues) == 0:

            html += """
<tr>
<td colspan="7">
No accessibility issues detected
</td>
</tr>
"""

        else:

            for issue in issues:

                html += f"""
<tr>
<td>{issue.get('element','-')}</td>
<td>{issue.get('severity','-')}</td>
<td>{issue.get('issue','-')}</td>
<td>{issue.get('current_size','-')}</td>
<td>{issue.get('recommended_size','-')}</td>
<td>{issue.get('suggestion','-')}</td>
<td>{issue.get('url','-')}</td>
</tr>
"""

        html += """
</table>

</body>
</html>
"""

        report_path = os.path.join(
            REPORT_DIR,
            "accessibility_report.html"
        )

        with open(report_path, "w", encoding="utf-8") as f:

            f.write(html)

        print("HTML report generated successfully")

        return report_path

    except Exception as e:

        print("HTML GENERATION ERROR:", e)

        return None
