"""Turns the bytes of a photo into what the network reads, the same way for training and serving."""

from io import BytesIO
from typing import Final

import numpy as np
import numpy.typing as npt
from PIL import Image, ImageOps, UnidentifiedImageError

SIDE: Final = 192
SMALLEST_SIDE: Final = 16
MOST_PIXELS: Final = 50_000_000
MEAN: Final = np.array([0.485, 0.456, 0.406], dtype=np.float32)
SPREAD: Final = np.array([0.229, 0.224, 0.225], dtype=np.float32)


class UnreadablePhotoError(ValueError):
    """The file cannot be used, for a reason a person can understand."""


def open_photo(content: bytes) -> Image.Image:
    try:
        photo = Image.open(BytesIO(content))
        if photo.width * photo.height > MOST_PIXELS:
            raise UnreadablePhotoError("the photo has more than 50 million pixels")
        if min(photo.size) < SMALLEST_SIDE:
            raise UnreadablePhotoError(f"the photo is smaller than {SMALLEST_SIDE} pixels")
        return ImageOps.exif_transpose(photo).convert("RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError) as error:
        raise UnreadablePhotoError("the file is not a photo that can be opened") from error
    except (OSError, SyntaxError) as error:
        raise UnreadablePhotoError("the photo is damaged or incomplete") from error


def to_pixels(photo: Image.Image) -> npt.NDArray[np.uint8]:
    return np.asarray(photo.resize((SIDE, SIDE), Image.Resampling.BILINEAR), dtype=np.uint8)


def to_input(pixels: npt.NDArray[np.uint8]) -> npt.NDArray[np.float32]:
    """From a stack of photos (n, side, side, 3) to what the network takes (n, 3, side, side)."""
    scaled = (pixels.astype(np.float32) / 255 - MEAN) / SPREAD
    return scaled.transpose(0, 3, 1, 2).astype(np.float32, copy=False)
