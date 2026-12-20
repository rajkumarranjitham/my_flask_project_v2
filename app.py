import math
import pickle
from functools import lru_cache
from flask import Flask, abort, redirect, render_template, request, send_file, url_for
import pandas as pd
from pathlib import Path
from services.accessibility_pipeline import (
    AccessibilityScanError,
    scan_accessibility_website,
)

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "defectForecating.sav"
MODEL_FEATURES = (
    "lines_of_code",
    "cyclomatic_complexity",
    "num_developers",
    "developer_experience_years",
    "past_defects",
    "static_analysis_warnings",
)
INTEGER_FEATURES = {
    "lines_of_code",
    "cyclomatic_complexity",
    "num_developers",
    "past_defects",
    "static_analysis_warnings",
}

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates_flask"),
    static_folder=str(BASE_DIR / "static")
)

STATIC_IMAGE_ALIASES = {
    "Accessibility-Testing.png": "ckdApp/Accessibility-Testing.png",
    "bug_detection.png": "ckdApp/bug_detection.png",
}


@app.before_request
def redirect_static_image_aliases():
    if request.endpoint == "static" and request.view_args:
        filename = request.view_args.get("filename")
        canonical_filename = STATIC_IMAGE_ALIASES.get(filename)
        if canonical_filename:
            return redirect(
                url_for("static", filename=canonical_filename),
                code=302,
            )


@app.before_request
def prevent_python_source_downloads():
    if request.endpoint == "static" and request.view_args:
        extension = Path(request.view_args.get("filename", "")).suffix.lower()
        if extension in {".py", ".pyc", ".pyo"}:
            abort(404)


@lru_cache(maxsize=1)
def load_prediction_model():
    with MODEL_PATH.open("rb") as model_file:
        model = pickle.load(model_file)

    model_features = tuple(str(name) for name in model.feature_names_in_)
    if model_features != MODEL_FEATURES:
        raise ValueError(
            "The defect prediction model features do not match the form fields."
        )

    return model


@app.route("/")
def home():
    return render_template("ckdApp/create.html")


@app.route("/ckd", methods=["GET", "POST"])
def ckd():
    if request.method == "POST":
        try:
            values = {
                name: float(request.form[name])
                for name in MODEL_FEATURES
            }
        except (KeyError, ValueError):
            return render_template(
                "ckdApp/create.html",
                prediction_error="Enter a valid number for every metric.",
                values=request.form,
            ), 400

        if any(
            not math.isfinite(value)
            or value < 0
            or (
                name in INTEGER_FEATURES
                and not value.is_integer()
            )
            for name, value in values.items()
        ):
            return render_template(
                "ckdApp/create.html",
                prediction_error=(
                    "Metrics must be non-negative; counts must be whole numbers."
                ),
                values=request.form,
            ), 400

        prediction = int(
            load_prediction_model().predict(
                pd.DataFrame([values], columns=MODEL_FEATURES)
            )[0]
        )

        return render_template(
            "ckdApp/succ_msg.html",
            out=prediction,
            data_lines_of_code=values["lines_of_code"],
            data_cyclomatic_complexity=values["cyclomatic_complexity"],
            data_num_developers=values["num_developers"],
            data_developer_experience_years=values["developer_experience_years"],
            data_past_defects=values["past_defects"],
            data_static_analysis_warnings=values["static_analysis_warnings"],
        )

    return render_template("ckdApp/create.html")


@app.route("/accessibility", methods=["GET", "POST"])
def accessibility():
    if request.method == "POST":
        website_url = request.form.get("enter_url", "").strip()
        try:
            report_path = scan_accessibility_website(
                website_url,
                Path(app.instance_path) / "accessibility_reports",
            )
        except AccessibilityScanError as error:
            return render_template(
                "ckdApp/accessibility_create.html",
                accessibility_error=str(error),
                website_url=website_url,
            ), error.status_code

        return send_file(report_path, mimetype="text/html")

    return render_template("ckdApp/accessibility_create.html")


@app.route("/manual")
def manual():
    return render_template("ckdApp/EDPAi_manual.html")


@app.route("/design-flow")
def design_flow():
    return render_template("ckdApp/edpai_design-flow.html")


@app.route("/about")
def about_me():
    return render_template("ckdApp/aboutme.html")


if __name__ == "__main__":
    app.run(debug=True)