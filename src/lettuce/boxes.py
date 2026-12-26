"""Cuts a pod out of the photo of its tray."""

from dataclasses import dataclass

from PIL import Image


@dataclass(frozen=True)
class Box:
    """Its centre and its size, as fractions of the photo."""

    x: float
    y: float
    width: float
    height: float


def cut(photo: Image.Image, box: Box) -> Image.Image:
    left = max(0, round((box.x - box.width / 2) * photo.width))
    top = max(0, round((box.y - box.height / 2) * photo.height))
    right = min(photo.width, round((box.x + box.width / 2) * photo.width))
    bottom = min(photo.height, round((box.y + box.height / 2) * photo.height))
    return photo.crop((left, top, max(right, left + 1), max(bottom, top + 1)))
