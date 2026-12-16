def validate(detections):

    issues = []
    score = 100

    image_warning_added = False

    button_count = 0
    input_count = 0
    link_count = 0
    checkbox_count = 0
    radio_count = 0

    tiny_links = 0

    for d in detections:

        cls = d["class"]

        width = d["width"]
        height = d["height"]

        # ---------------- BUTTON ----------------
        if cls == "button":

            button_count += 1

            if width < 24 or height < 24:

                issues.append({
                    "element": "button",
                    "severity": "High",
                    "issue": "Button target size below WCAG minimum",
                    "current_size": f"{width:.0f} x {height:.0f}",
                    "recommended_size": "24 x 24 px minimum",
                    "suggestion": "Increase button touch area."
                })

                score -= 10

            # extremely narrow buttons
            if width > 0 and height > 0:

                ratio = width / height

                if ratio > 15:

                    issues.append({
                        "element": "button",
                        "severity": "Low",
                        "issue": "Unusual button aspect ratio",
                        "current_size": f"{width:.0f} x {height:.0f}",
                        "recommended_size": "Balanced proportions",
                        "suggestion": "Verify button usability."
                    })

                    score -= 2

        # ---------------- INPUT ----------------
        elif cls == "input":

            input_count += 1

            if height < 24:

                issues.append({
                    "element": "input",
                    "severity": "Medium",
                    "issue": "Input height below recommendation",
                    "current_size": f"{width:.0f} x {height:.0f}",
                    "recommended_size": "Height ≥ 24 px",
                    "suggestion": "Increase input field height."
                })

                score -= 5

            if width < 80:

                issues.append({
                    "element": "input",
                    "severity": "Low",
                    "issue": "Input field too narrow",
                    "current_size": f"{width:.0f} x {height:.0f}",
                    "recommended_size": "Width ≥ 80 px",
                    "suggestion": "Increase field width."
                })

                score -= 2

        # ---------------- LINK ----------------
        elif cls == "link":

            link_count += 1

            if width < 24 or height < 24:

                tiny_links += 1

                issues.append({
                    "element": "link",
                    "severity": "Medium",
                    "issue": "Link target size below WCAG minimum",
                    "current_size": f"{width:.0f} x {height:.0f}",
                    "recommended_size": "24 x 24 px minimum",
                    "suggestion": "Increase clickable padding."
                })

                score -= 5

        # ---------------- CHECKBOX ----------------
        elif cls == "checkbox":

            checkbox_count += 1

            if width < 24 or height < 24:

                issues.append({
                    "element": "checkbox",
                    "severity": "Medium",
                    "issue": "Checkbox size below WCAG minimum",
                    "current_size": f"{width:.0f} x {height:.0f}",
                    "recommended_size": "24 x 24 px minimum",
                    "suggestion": "Increase checkbox size."
                })

                score -= 5

        # ---------------- RADIO ----------------
        elif cls == "radio":

            radio_count += 1

            if width < 24 or height < 24:

                issues.append({
                    "element": "radio",
                    "severity": "Medium",
                    "issue": "Radio button size below WCAG minimum",
                    "current_size": f"{width:.0f} x {height:.0f}",
                    "recommended_size": "24 x 24 px minimum",
                    "suggestion": "Increase radio size."
                })

                score -= 5

        # ---------------- IMAGE ----------------
        elif cls == "image":

            if width < 40 or height < 40:

                issues.append({
                    "element": "image",
                    "severity": "Low",
                    "issue": "Very small image/icon detected",
                    "current_size": f"{width:.0f} x {height:.0f}",
                    "recommended_size": "Review visibility",
                    "suggestion": "Ensure image is understandable."
                })

                score -= 2

            if not image_warning_added:

                issues.append({
                    "element": "image",
                    "severity": "Info",
                    "issue": "Alt text cannot be verified visually",
                    "current_size": "-",
                    "recommended_size": "-",
                    "suggestion": "Ensure meaningful images have alt text."
                })

                image_warning_added = True

    # ---------------- PAGE LEVEL RULES ----------------

    if input_count == 0:

        issues.append({
            "element": "page",
            "severity": "Info",
            "issue": "No input fields detected",
            "current_size": "-",
            "recommended_size": "-",
            "suggestion": "Expected for static pages."
        })

    if button_count == 0 and link_count == 0:

        issues.append({
            "element": "page",
            "severity": "Low",
            "issue": "No interactive elements detected",
            "current_size": "-",
            "recommended_size": "-",
            "suggestion": "Verify page functionality."
        })

        score -= 3

    if tiny_links >= 10:

        issues.append({
            "element": "page",
            "severity": "High",
            "issue": "Many links are too small",
            "current_size": str(tiny_links),
            "recommended_size": "24x24 minimum",
            "suggestion": "Improve navigation accessibility."
        })

        score -= 10

    score = max(score, 0)

    return {
        "score": score,
        "issues": issues
    }
