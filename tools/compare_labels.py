"""Compare a second round of labels with the ones in labels/.

    python tools/compare_labels.py agreement/round_2
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from validate_dataset import iou, read_labels

SAME_CYLINDER = 0.5  # minimum overlap to count as the same cylinder


def match(first, second):
    """Pair up the boxes, best overlap first, and return the overlaps."""
    pairs = [(iou(a, b), i, j) for i, a in enumerate(first) for j, b in enumerate(second)]
    used_i, used_j, overlaps = set(), set(), []
    for overlap, i, j in sorted(pairs, reverse=True):
        if overlap >= SAME_CYLINDER and i not in used_i and j not in used_j:
            used_i.add(i)
            used_j.add(j)
            overlaps.append(overlap)
    return overlaps


def main(folder):
    errors, same = [], []
    only_first = only_second = 0
    print(f"{'Photo':<28}{'round 1':>8}{'round 2':>8}{'same':>6}{'overlap':>9}")
    for path in sorted(folder.glob("*.txt")):
        original = list((ROOT / "labels").glob(f"*/{path.name}"))
        if not original:
            print(f"{path.stem:<28}not in this dataset, skipped")
            continue
        first = read_labels(original[0], path.name, {}, errors)
        second = read_labels(path, path.name, {}, errors)
        overlaps = match(first, second)
        same += overlaps
        only_first += len(first) - len(overlaps)
        only_second += len(second) - len(overlaps)
        average = f"{sum(overlaps) / len(overlaps):.0%}" if overlaps else "-"
        print(f"{path.stem:<28}{len(first):>8}{len(second):>8}{len(overlaps):>6}{average:>9}")

    for error in errors:
        print("ERROR", error)
    print(f"\nSame cylinder found in both rounds: {len(same)}")
    print(f"Only in round 1: {only_first}\nOnly in round 2: {only_second}")
    if same:
        print(f"Average overlap: {sum(same) / len(same):.0%}\nLowest overlap: {min(same):.0%}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
