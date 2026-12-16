class OCRUnavailableError(RuntimeError):
    pass


def extract_text(image_path):
    try:
        import pytesseract
    except ModuleNotFoundError as error:
        raise OCRUnavailableError(
            "Install pytesseract to enable OCR."
        ) from error

    from PIL import Image

    try:
        with Image.open(image_path) as image:
            return pytesseract.image_to_string(image)
    except pytesseract.pytesseract.TesseractNotFoundError as error:
        raise OCRUnavailableError(
            "Install the Tesseract OCR executable to enable OCR."
        ) from error
