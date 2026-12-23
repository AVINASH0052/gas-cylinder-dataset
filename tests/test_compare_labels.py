import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from compare_labels import match
from validate_dataset import Box


def test_each_box_is_matched_once():
    first = [Box(1, 0, 0.3, 0.5, 0.2, 0.2), Box(2, 0, 0.7, 0.5, 0.2, 0.2)]
    shifted = Box(1, 0, 0.31, 0.5, 0.2, 0.2)
    assert match(first, [shifted, shifted]) == [pytest.approx(0.19 / 0.21)]
    assert match(first, []) == []
