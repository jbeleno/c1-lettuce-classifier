import numpy as np
import pytest
from PIL import Image

from lettuce.boxes import Box, cut
from lettuce.image import to_pixels
from lettuce.stages import KEYS, SOMETHING_ELSE
from lettuce.training import crops, samples
from lettuce.training.dataset import fingerprint, read_boxes
from lettuce.training.folds import split, with_known_device


@pytest.fixture
def boxes(toy_dataset):
    return read_boxes(toy_dataset)


def test_every_box_comes_with_its_stage_machine_and_time(boxes, toy_dataset):
    assert set(boxes["stage"]) == set(KEYS)
    one = boxes[boxes["photo"] == "7_1_1650007001"].iloc[0]
    assert (one["device"], one["camera"], one["taken"]) == ("7", "7_1", 1650007001)
    assert (toy_dataset / one["file"]).exists()


def test_a_photo_that_does_not_say_its_machine_is_left_out_of_the_measure(boxes):
    assert (boxes["device"] == "").any()
    known = with_known_device(boxes)
    assert (known["device"] != "").all()
    assert len(known) < len(boxes)


def test_an_unexpected_name_stops_the_reading(toy_dataset):
    (toy_dataset / "train" / "images" / "holiday.jpg").write_bytes(b"")
    with pytest.raises(ValueError, match="holiday"):
        read_boxes(toy_dataset)


def test_the_fingerprint_changes_with_the_data(boxes):
    changed = boxes.copy()
    changed.loc[0, "stage"] = "Ready" if boxes.loc[0, "stage"] != "Ready" else "pod"
    assert fingerprint(boxes) == fingerprint(boxes.copy()) != fingerprint(changed)


@pytest.mark.parametrize("together", ["photo", "camera", "device"])
def test_nothing_that_goes_together_is_on_both_sides(boxes, together):
    known = with_known_device(boxes)
    tested = []
    for train, test in split(known, together):
        assert not set(known[together].iloc[train]) & set(known[together].iloc[test])
        assert set(known["stage"].iloc[test]) == set(KEYS)
        tested += list(test)
    assert sorted(tested) == list(range(len(known)))


def test_separating_by_photo_leaves_the_same_machine_on_both_sides(boxes):
    known = with_known_device(boxes)
    train, test = next(split(known, "photo"))
    assert set(known["device"].iloc[train]) & set(known["device"].iloc[test])


def test_free_pieces_touch_no_box(boxes):
    pieces = crops.free_pieces(boxes)
    assert set(pieces["stage"]) == {SOMETHING_ELSE}
    small = pieces[pieces["width"] < 1]
    assert len(small) > 10
    for piece in small.itertuples():
        inside = boxes[boxes["file"] == piece.file]
        apart = (abs(inside["x"] - piece.x) >= (inside["width"] + piece.width) / 2) | (
            abs(inside["y"] - piece.y) >= (inside["height"] + piece.height) / 2
        )
        assert apart.all()
    assert crops.free_pieces(boxes).equals(pieces)


def test_crops_are_cut_as_the_reader_cuts_them_and_only_once(boxes, toy_dataset, tmp_path):
    kept = tmp_path / "crops.npy"
    pixels = crops.cut_all(toy_dataset, boxes, kept)
    row = boxes.iloc[5]
    photo = Image.open(toy_dataset / row["file"]).convert("RGB")
    expected = to_pixels(cut(photo, Box(row["x"], row["y"], row["width"], row["height"])))
    assert np.array_equal(pixels[5], expected)
    before = kept.stat().st_mtime_ns
    crops.cut_all(toy_dataset, boxes, kept)
    assert kept.stat().st_mtime_ns == before


def test_the_machines_of_the_demo_teach_nothing(boxes, monkeypatch):
    monkeypatch.setattr(samples, "TRAYS", {"7_1_1650007001": "One"})
    left = samples.without_demo_devices(boxes)
    assert "7" in set(boxes["device"])
    assert "7" not in set(left["device"])
