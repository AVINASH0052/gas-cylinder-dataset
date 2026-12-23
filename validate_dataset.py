"""Check a YOLO dataset and print a summary.

    python validate_dataset.py [folder]

Exit code is 1 if there are errors. Warnings are for a person to look at.
"""
import argparse
import hashlib
import sys
from collections import Counter, namedtuple
from itertools import combinations
from pathlib import Path

import yaml
from PIL import Image, ImageOps

SPLITS = ["train", "val"]
IMAGE_TYPES = [".jpg", ".jpeg", ".png", ".bmp", ".webp"]

MIN_BOX_PX = 10
DUPLICATE_IOU = 0.95
MAX_HASH_DIFF = 6       # out of 64
EDGE_TOLERANCE = 0.001  # label values are rounded

Box = namedtuple("Box", "line cls x y w h")


def corners(box):
    return (box.x - box.w / 2, box.y - box.h / 2,
            box.x + box.w / 2, box.y + box.h / 2)


def iou(a, b):
    ax1, ay1, ax2, ay2 = corners(a)
    bx1, by1, bx2, by2 = corners(b)
    w = min(ax2, bx2) - max(ax1, bx1)
    h = min(ay2, by2) - max(ay1, by1)
    if w <= 0 or h <= 0:
        return 0
    return w * h / (a.w * a.h + b.w * b.h - w * h)


def list_files(folder, types):
    return sorted(p for p in folder.glob("*")
                  if p.suffix.lower() in types and not p.name.startswith("."))


def read_names(root, errors):
    try:
        names = yaml.safe_load((root / "dataset.yaml").read_text())["names"]
        return dict(enumerate(names)) if isinstance(names, list) else dict(names)
    except (OSError, yaml.YAMLError, KeyError, TypeError, ValueError) as e:
        errors.append(f"dataset.yaml: cannot be used ({type(e).__name__}: {e})")
        return {}


def image_hash(image):
    """Difference hash. Stays almost the same if a photo is resized or saved again."""
    px = image.convert("L").resize((9, 8)).tobytes()
    return [px[i] > px[i + 1] for i in range(72) if i % 9 != 8]


def read_image(path, name, errors):
    try:
        with Image.open(path) as image:
            image.load()  # open() alone does not notice a cut-off file
            image = ImageOps.exif_transpose(image)
            return image.size, image_hash(image)
    except Exception as e:
        errors.append(f"{name}: image cannot be read ({type(e).__name__}: {e})")
        return None, None


def read_labels(path, name, names, errors):
    boxes = []
    for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        parts = line.split()
        if not parts:
            continue
        where = f"{name} line {number}"
        if len(parts) != 5:
            errors.append(f"{where}: expected 5 values, found {len(parts)}")
            continue
        try:
            box = Box(number, int(parts[0]), *map(float, parts[1:]))
        except ValueError:
            errors.append(f"{where}: not a number in '{line.strip()}'")
            continue

        problems = []
        if names and box.cls not in names:
            problems.append(f"class {box.cls} is not in dataset.yaml")
        for key, value in zip(["x_center", "y_center", "width", "height"], box[2:]):
            if not 0 <= value <= 1:
                problems.append(f"{key} = {value} is outside 0 to 1")
            elif value == 0 and key in ("width", "height"):
                problems.append(f"{key} must be above 0")
        errors += [f"{where}: {p}" for p in problems]
        if not problems:
            boxes.append(box)
    return boxes


def check_boxes(boxes, size, name, warnings):
    for box in boxes:
        where = f"{name} line {box.line}"
        x1, y1, x2, y2 = corners(box)
        past = max(-x1, -y1, x2 - 1, y2 - 1)
        if past > EDGE_TOLERANCE:
            warnings.append(f"{where}: box runs {past:.1%} past the image edge")
        if size:
            w, h = box.w * size[0], box.h * size[1]
            if min(w, h) < MIN_BOX_PX:
                warnings.append(f"{where}: tiny box, {w:.0f} x {h:.0f} px (limit {MIN_BOX_PX} px)")

    for a, b in combinations(boxes, 2):
        if a.cls == b.cls and iou(a, b) >= DUPLICATE_IOU:
            warnings.append(f"{name} line {b.line}: duplicate of line {a.line} ({iou(a, b):.0%} overlap)")


def check_copies(photos, errors, warnings):
    """The same photo in train and val makes a model look better than it is."""
    for (split_a, a, sha_a, hash_a), (split_b, b, sha_b, hash_b) in combinations(photos, 2):
        if sha_a == sha_b:
            found = errors if split_a != split_b else warnings
            found.append(f"{b}: identical to {a}")
        elif sum(x != y for x, y in zip(hash_a, hash_b)) <= MAX_HASH_DIFF:
            other = " in the other split" if split_a != split_b else ""
            warnings.append(f"{b}: looks almost identical to {a}{other}")


def validate(root):
    errors, warnings, photos = [], [], []
    counts = {split: Counter() for split in SPLITS}
    names = read_names(root, errors)

    for split in SPLITS:
        images = list_files(root / "images" / split, IMAGE_TYPES)
        labels = {p.stem: p for p in list_files(root / "labels" / split, [".txt"])}
        if not images:
            errors.append(f"images/{split}: no images found")
        for stem in sorted(labels.keys() - {p.stem for p in images}):
            errors.append(f"labels/{split}/{stem}.txt: label file without an image")

        for path in images:
            name = f"images/{split}/{path.name}"
            counts[split]["images"] += 1
            size, hash_ = read_image(path, name, errors)
            if size:
                photos.append((split, name, hashlib.sha256(path.read_bytes()).digest(), hash_))

            label = labels.get(path.stem)
            if label is None:
                errors.append(f"{name}: no label file (a photo without objects needs an empty one)")
                continue
            label_name = f"labels/{split}/{label.name}"
            boxes = read_labels(label, label_name, names, errors)
            check_boxes(boxes, size, label_name, warnings)
            counts[split]["boxes"] += len(boxes)
            if boxes:
                counts[split]["positive"] += 1
            elif not label.read_text(errors="replace").strip():
                counts[split]["negative"] += 1

    check_copies(photos, errors, warnings)
    return counts, errors, warnings


def print_report(counts, errors, warnings):
    train, val = counts["train"], counts["val"]
    total = train["images"] + val["images"]
    print("DATASET SUMMARY")
    print(f"{'':<22}{'train':>8}{'val':>8}{'total':>8}")
    for title, key in [("Images", "images"), ("  with objects", "positive"),
                       ("  without objects", "negative"), ("Bounding boxes", "boxes")]:
        print(f"{title:<22}{train[key]:>8}{val[key]:>8}{train[key] + val[key]:>8}")
    if total:
        print(f"{'Share of images':<22}{train['images'] / total:>8.0%}{val['images'] / total:>8.0%}")

    for title, items in [("ERRORS", errors), ("WARNINGS", warnings)]:
        print(f"\n{title}: {len(items)}")
        for item in items:
            print("  -", item)
    print("\nRESULT:", "FAILED" if errors else "PASSED")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check a YOLO dataset.")
    parser.add_argument("folder", nargs="?", type=Path, default=Path(__file__).parent)
    folder = parser.parse_args().folder
    if not folder.is_dir():
        sys.exit(f"Folder not found: {folder}")
    counts, errors, warnings = validate(folder)
    print_report(counts, errors, warnings)
    sys.exit(1 if errors else 0)
