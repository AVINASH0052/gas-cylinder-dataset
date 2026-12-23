"""Let a ready-made model look for gas cylinders: python tools/run_model.py

Needs `pip install ultralytics`. The first run downloads about 380 MB.
"""
from pathlib import Path

from ultralytics import YOLOWorld

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "model_test" / "boxes"

model = YOLOWorld("yolov8s-worldv2.pt")
model.set_classes(["gas cylinder"])

OUT.mkdir(parents=True, exist_ok=True)
for photo in sorted((ROOT / "images").glob("*/*.jpg")):
    result = model.predict(photo, conf=0.25, imgsz=640, verbose=False)[0]
    boxes = result.boxes.xywhn.tolist()
    text = "".join(f"0 {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n" for x, y, w, h in boxes)
    (OUT / f"{photo.stem}.txt").write_text(text)
    print(photo.stem, len(boxes))
