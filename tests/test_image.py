from io import BytesIO

import numpy as np
import pytest
from conftest import as_file
from PIL import Image

from lettuce import image
from lettuce.boxes import Box, cut
from lettuce.image import SIDE, UnreadablePhotoError, open_photo, to_input, to_pixels


def test_a_phone_photo_is_turned_the_right_way_up():
    photo = Image.new("RGB", (40, 20), "white")
    exif = photo.getexif()
    exif[0x0112] = 6
    content = BytesIO()
    photo.save(content, "JPEG", exif=exif)
    assert open_photo(content.getvalue()).size == (20, 40)


@pytest.mark.parametrize("mode", ["RGBA", "L", "P", "1"])
def test_every_kind_of_photo_becomes_three_colours(mode):
    assert open_photo(as_file(Image.new(mode, (30, 30)), "PNG")).mode == "RGB"


def test_what_a_transparent_area_hides_is_not_read():
    hidden = Image.new("RGBA", (30, 30), (0, 200, 0, 0))
    hidden.paste((200, 0, 0, 255), (0, 0, 15, 30))
    photo = open_photo(as_file(hidden, "PNG"))
    assert photo.getpixel((5, 5)) == (200, 0, 0)
    assert photo.getpixel((25, 5)) == (255, 255, 255)


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (b"", "not a photo"),
        (b"hello", "not a photo"),
        (as_file(Image.new("RGB", (300, 300), "red"))[:400], "damaged"),
        (as_file(Image.new("RGB", (8, 300))), "smaller"),
    ],
)
def test_a_photo_that_cannot_be_used_says_why(content, reason):
    with pytest.raises(UnreadablePhotoError, match=reason):
        open_photo(content)


def test_a_photo_with_too_many_pixels_is_turned_away_before_it_is_opened(monkeypatch):
    monkeypatch.setattr(image, "MOST_PIXELS", 100)
    with pytest.raises(UnreadablePhotoError, match="more than"):
        open_photo(as_file(Image.new("RGB", (20, 20))))


def test_what_the_network_takes():
    pixels = to_pixels(Image.new("RGB", (50, 80), (124, 116, 104)))
    assert pixels.shape == (SIDE, SIDE, 3)
    ready = to_input(np.stack([pixels, pixels]))
    assert ready.shape == (2, 3, SIDE, SIDE)
    assert ready.dtype == np.float32
    assert np.abs(ready).max() < 0.01


def test_a_box_is_cut_by_its_centre_and_never_leaves_the_photo(tray_photo):
    assert cut(tray_photo, Box(0.25, 0.5, 0.3, 0.6)).size == (60, 60)
    assert cut(tray_photo, Box(0, 0, 0.5, 0.5)).size == (50, 25)
    assert cut(tray_photo, Box(1, 1, 0.001, 0.001)).size == (1, 1)
