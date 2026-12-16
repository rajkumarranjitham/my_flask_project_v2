import cv2
from functools import lru_cache
from pathlib import Path
from ultralytics import YOLO

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = PROJECT_ROOT / "models" / "best.pt"


@lru_cache(maxsize=1)
def load_detector():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Accessibility model not found: {MODEL_PATH}")
    return YOLO(str(MODEL_PATH))


def detect(image_path, report_dir):
    image_path = Path(image_path)
    if not image_path.is_file():
        raise FileNotFoundError(f"Screenshot not found: {image_path}")

    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    model = load_detector()
    results = model(str(image_path), conf=0.10)

    detections = []
    annotated_image_path = None

    for result in results:
        annotated_image = result.plot()
        annotated_image_path = report_dir / f"annotated_{image_path.name}"
        if not cv2.imwrite(str(annotated_image_path), annotated_image):
            raise OSError(
                f"Could not save annotated screenshot: {annotated_image_path}"
            )

        boxes = result.boxes
        for box in boxes:
            cls = int(box.cls[0])
            name = model.names[cls]
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            detections.append({
                "class": name,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "width": x2 - x1,
                "height": y2 - y1
            })

    return {
        "detections": detections,
        "annotated_image": (
            str(annotated_image_path)
            if annotated_image_path is not None
            else None
        ),
    }
