"""Draw all photos with their boxes on one sheet: python tools/draw_overview.py"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from validate_dataset import IMAGE_TYPES, SPLITS, corners, list_files, read_labels

COLUMNS = 5
CELL_W, CELL_H = 480, 360
CAPTION = 30


def draw_cell(path, split):
    boxes = read_labels(ROOT / "labels" / split / f"{path.stem}.txt", path.name, {}, [])
    photo = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    photo.thumbnail((CELL_W - 10, CELL_H - CAPTION - 10))
    draw = ImageDraw.Draw(photo)
    for box in boxes:
        x1, y1, x2, y2 = corners(box)
        draw.rectangle((x1 * photo.width, y1 * photo.height,
                        x2 * photo.width - 1, y2 * photo.height - 1), outline="#FFE600", width=2)

    cell = Image.new("RGB", (CELL_W, CELL_H), "white")
    cell.paste(photo, ((CELL_W - photo.width) // 2, CAPTION))
    ImageDraw.Draw(cell).text((8, 6), f"{path.stem}  |  {split}  |  {len(boxes)}",
                              fill="black", font=ImageFont.load_default(16))
    return cell


photos = [(p, s) for s in SPLITS for p in list_files(ROOT / "images" / s, IMAGE_TYPES)]
photos.sort(key=lambda item: item[0].name)

sheet = Image.new("RGB", (COLUMNS * CELL_W, math.ceil(len(photos) / COLUMNS) * CELL_H), "white")
for i, (path, split) in enumerate(photos):
    sheet.paste(draw_cell(path, split), (i % COLUMNS * CELL_W, i // COLUMNS * CELL_H))
sheet.save(ROOT / "overview.jpg", quality=88)
print(len(photos), "photos drawn on overview.jpg")
