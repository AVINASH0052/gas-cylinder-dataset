# Gas cylinder dataset and quality check

A small, clean dataset for finding gas cylinders in waste: 30 public photos with 118 labelled cylinders in YOLO format, a one-page labelling guideline, and a Python script that checks the dataset.

![All 30 photos with their boxes](overview.jpg)

## Run the check

Tested with Python 3.13.

```bash
pip install -r requirements.txt
python validate_dataset.py
```

```
DATASET SUMMARY
                         train     val   total
Images                      24       6      30
  with objects              19       5      24
  without objects            5       1       6
Bounding boxes             101      17     118
Share of images            80%     20%

ERRORS: 0

WARNINGS: 0

RESULT: PASSED
```

The exit code is 0 if there are no errors and 1 if there are, so it can stop an automatic pipeline. To check another dataset, add its folder: `python validate_dataset.py path/to/dataset`.

## What is in here

| File | What it is |
|---|---|
| `images/`, `labels/`, `dataset.yaml` | The dataset: 24 photos for training, 6 for validation |
| `GUIDELINE.md`, `GUIDELINE.pdf` | What gets a box and how to draw it (one page) |
| `validate_dataset.py`, `tests/` | The checker and the tests (`python -m pytest`) |
| `slides/` | The presentation |
| `overview.jpg` | All photos with their boxes, made by `tools/draw_overview.py` |
| `sources.csv` | Author, licence, link and changes for every photo |
| `model_test/` | Boxes from a ready-made model (YOLO-World), and how they compare with the labels in this dataset. The boxes come from `tools/run_model.py`, which needs `pip install ultralytics` |
| `agreement/` | Second labelling round of five photos, and the results before and after the boxes were corrected |

## The dataset

There is one class, `0 gas_cylinder`. Each line in a label file is one box: `class x_center y_center width height`, with values from 0 to 1.

| Photos | Number |
|---|---|
| With cylinders | 24 |
| Without any, for example drums and pipes | 6 |
| Cylinders lying down | 9 |
| Cylinders partly hidden | 14 |
| Cluttered scenes | 20 |

One photo can count more than once. Photos without a cylinder have an empty label file. Photos from the same place are in the same split, so validation does not repeat training.

## What the script checks

| Part | Error | Warning |
|---|---|---|
| Files | Photo without a label file, label file without a photo | |
| Photos | Photo that cannot be read completely | |
| Boxes | Not 5 values, not a number, outside 0 to 1, width or height of 0 | Shorter side under 10 pixels, two boxes that overlap by 95% or more, box past the photo edge |
| Whole set | The same photo in train and val | Photos that look almost the same |

An error means the dataset is wrong. A warning may be fine, but a person should look at it. The limits are at the top of `validate_dataset.py`.

## Results

**Labelling twice.** Five photos were labelled again using only the guideline. 34 of 36 cylinders were found both times, with an average overlap of 93%. The lowest overlap was 59%, in deep shadow. Nine boxes in the dataset were corrected after that, and the guideline got a new rule for dark photos.

```bash
python tools/compare_labels.py agreement/round_2
```

**Ready-made model.** YOLO-World, not trained on these photos and asked for "gas cylinder", found 23 of the 118 cylinders and made 8 wrong boxes, 6 on drums and 2 on plastic jugs. Where the box is wider than tall, mostly lying cylinders, it found 2 of 36.

```bash
python tools/compare_labels.py model_test/boxes
```

## Limits

- 30 photos are enough to test the process, not to train a model.
- Most photos were taken in daylight and at eye level. None shows a real waste bunker.
- The script finds broken labels, not missing ones. A person still has to look at every photo.
- The script compares every photo with every other one. That is fine for a small set, but slow for many thousands.

## Photo licences

All photos come from Wikimedia Commons and keep their own licences. Author, licence and link are in `sources.csv`.
