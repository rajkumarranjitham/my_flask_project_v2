import time
from pathlib import Path


def capture(driver, url, output_file):
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    driver.set_page_load_timeout(30)
    driver.get(url)
    time.sleep(1)

    total_height = int(
        driver.execute_script("return document.body.scrollHeight") or 0
    )
    viewport_height = int(
        driver.execute_script("return window.innerHeight") or 0
    )
    if viewport_height <= 0:
        raise RuntimeError("The browser returned an invalid viewport height.")

    total_height = max(total_height, viewport_height)
    screenshots = []
    current_position = 0
    image_index = 1

    while current_position < total_height:
        driver.execute_script(
            "window.scrollTo(0, arguments[0]);",
            current_position,
        )
        time.sleep(0.25)
        screenshot_path = output_file.with_name(
            f"{output_file.stem}_{image_index}{output_file.suffix}"
        )
        if not driver.save_screenshot(str(screenshot_path)):
            raise OSError(f"Could not save screenshot: {screenshot_path}")

        screenshots.append(str(screenshot_path))
        current_position += viewport_height
        image_index += 1

    driver.execute_script("window.scrollTo(0, 0);")
    return screenshots
