import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_dataset import validate

GOOD = "0 0.5 0.5 0.4 0.4\n"


def make_image(path, seed):
    rng = random.Random(seed)
    small = Image.new("RGB", (12, 12))
    small.putdata([tuple(rng.randrange(256) for _ in range(3)) for _ in range(144)])
    small.resize((240, 240), Image.Resampling.BICUBIC).save(path, quality=95)


@pytest.fixture
def data(tmp_path):
    for split in ("train", "val"):
        (tmp_path / "images" / split).mkdir(parents=True)
        (tmp_path / "labels" / split).mkdir(parents=True)
    (tmp_path / "dataset.yaml").write_text("names:\n  0: gas_cylinder\n")
    for seed, (split, name, label) in enumerate(
            [("train", "a", GOOD), ("train", "empty", ""), ("val", "b", GOOD)]):
        make_image(tmp_path / "images" / split / f"{name}.jpg", seed)
        (tmp_path / "labels" / split / f"{name}.txt").write_text(label)
    return tmp_path


def set_label(data, text):
    (data / "labels/train/a.txt").write_text(text)


def test_good_dataset_passes_and_counts(data):
    counts, errors, warnings = validate(data)
    assert errors == [] and warnings == []
    assert counts["train"] == {"images": 2, "boxes": 1, "positive": 1, "negative": 1}
    assert counts["val"] == {"images": 1, "boxes": 1, "positive": 1}


def test_image_without_label(data):
    (data / "labels/train/a.txt").unlink()
    assert any("no label file" in e for e in validate(data)[1])


def test_label_without_image(data):
    (data / "images/train/a.jpg").unlink()
    assert any("without an image" in e for e in validate(data)[1])


@pytest.mark.parametrize("line, expected", [
    ("0 1.2 0.5 0.4 0.4", "x_center = 1.2"),
    ("0 0.5 -0.1 0.4 0.4", "y_center = -0.1"),
    ("0 0.5 0.5 0 0.4", "width must be above 0"),
    ("0 0.5 0.5 0.4 -0.2", "height = -0.2"),
    ("0 nan 0.5 0.4 0.4", "x_center = nan"),
    ("0 0.5 abc 0.4 0.4", "not a number"),
    ("0 0.5 0.5 0.4", "expected 5 values"),
    ("7 0.5 0.5 0.4 0.4", "class 7"),
])
def test_bad_line_is_an_error_with_its_line_number(data, line, expected):
    set_label(data, GOOD + line + "\n")
    errors = validate(data)[1]
    assert len(errors) == 1
    assert expected in errors[0] and "a.txt line 2" in errors[0]


def test_unreadable_label_is_not_counted_as_negative(data):
    set_label(data, "broken\n")
    counts, _, _ = validate(data)
    assert counts["train"]["negative"] == 1


@pytest.mark.parametrize("damage", ["cut", "text"])
def test_corrupt_image_does_not_stop_the_run(data, damage):
    path = data / "images/train/a.jpg"
    path.write_bytes(path.read_bytes()[:2000] if damage == "cut" else b"not an image")
    counts, errors, _ = validate(data)
    assert any("cannot be read" in e for e in errors)
    assert counts["train"]["images"] == 2 and counts["val"]["images"] == 1


def test_tiny_box(data):
    set_label(data, "0 0.5 0.5 0.01 0.4\n")
    assert any("tiny box" in w for w in validate(data)[2])


def test_duplicate_box(data):
    set_label(data, GOOD + "0 0.501 0.5 0.4 0.4\n")
    assert any("duplicate of line 1" in w for w in validate(data)[2])


def test_box_past_the_edge(data):
    set_label(data, "0 0.95 0.5 0.2 0.4\n")
    assert any("past the image edge" in w for w in validate(data)[2])


def test_same_photo_in_both_splits_is_an_error(data):
    shutil.copy(data / "images/train/a.jpg", data / "images/val/b.jpg")
    assert any("identical to" in e for e in validate(data)[1])


def test_resized_copy_in_the_other_split_is_a_warning(data):
    with Image.open(data / "images/train/a.jpg") as image:
        image.resize((150, 150)).save(data / "images/val/b.jpg", quality=60)
    _, errors, warnings = validate(data)
    assert errors == []
    assert any("almost identical" in w and "other split" in w for w in warnings)


def test_empty_dataset(tmp_path):
    errors = validate(tmp_path)[1]
    assert any("no images found" in e for e in errors)
    assert any("dataset.yaml" in e for e in errors)


def test_command_line_exit_codes(data):
    script = Path(__file__).resolve().parents[1] / "validate_dataset.py"

    def run():
        return subprocess.run([sys.executable, script, data], capture_output=True, text=True)

    good = run()
    assert good.returncode == 0 and "RESULT: PASSED" in good.stdout
    set_label(data, "0 1.2 0.5 0.4 0.4\n")
    bad = run()
    assert bad.returncode == 1 and "RESULT: FAILED" in bad.stdout
