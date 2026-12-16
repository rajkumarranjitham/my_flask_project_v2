from axe_selenium_python import Axe


def run_axe(driver):

    axe = Axe(driver)

    axe.inject()

    results = axe.run()

    issues = []

    for violation in results["violations"]:

        issues.append({

            "element": violation["id"],

            "severity": violation["impact"],

            "issue": violation["description"],

            "suggestion": violation["help"]

        })

    return issues
