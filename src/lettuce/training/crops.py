"""Cuts every pod out of its tray, and pieces of tray where nobody marked a lettuce."""

from pathlib import Path
from typing import Final

import numpy as np
import numpy.typing as npt
import pandas as pd
from PIL import Image

from lettuce.boxes import Box, cut
from lettuce.image import SIDE, to_pixels
from lettuce.stages import SOMETHING_ELSE

PIECES_PER_PHOTO: Final = 2
SEED: Final = 42
Pixels = npt.NDArray[np.uint8]


def free_pieces(boxes: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Pieces of the photos, the size of a pod, that touch no box, and one photo in five whole."""
    chance = np.random.default_rng(seed)
    sizes = boxes[["width", "height"]].to_numpy()
    pieces = []
    for number, (_, inside) in enumerate(boxes.groupby("file", sort=True)):
        first = inside.iloc[0]
        found = [(0.5, 0.5, 1.0, 1.0)] if number % 5 == 0 else []
        taken = inside[["x", "y", "width", "height"]].to_numpy()
        for _ in range(200):
            if len(found) >= PIECES_PER_PHOTO:
                break
            width, height = sizes[chance.integers(len(sizes))]
            x = chance.uniform(width / 2, 1 - width / 2) if width < 1 else 0.5
            y = chance.uniform(height / 2, 1 - height / 2) if height < 1 else 0.5
            apart = (np.abs(taken[:, 0] - x) > (taken[:, 2] + width) / 2) | (
                np.abs(taken[:, 1] - y) > (taken[:, 3] + height) / 2
            )
            if apart.all():
                found.append((x, y, width, height))
        for x, y, width, height in found:
            place = {"x": x, "y": y, "width": width, "height": height}
            pieces.append(dict(first) | {"stage": SOMETHING_ELSE} | place)
    return pd.DataFrame(pieces, columns=boxes.columns)


def cut_all(folder: Path, boxes: pd.DataFrame, into: Path) -> Pixels:
    """Cuts every box once and keeps the result on disk, because it does not fit well in memory."""
    if into.exists():
        ready: Pixels = np.load(into, mmap_mode="r")
        if len(ready) == len(boxes):
            return ready
    half = into.with_suffix(".part.npy")
    pixels = np.lib.format.open_memmap(half, "w+", np.uint8, (len(boxes), SIDE, SIDE, 3))
    for file, rows in boxes.reset_index(drop=True).groupby("file", sort=False):
        with Image.open(folder / str(file)) as photo:
            whole = photo.convert("RGB")
        for row, box in zip(
            rows.index, rows[["x", "y", "width", "height"]].to_numpy(), strict=True
        ):
            pixels[row] = to_pixels(cut(whole, Box(*box)))
    pixels.flush()
    half.replace(into)
    done: Pixels = np.load(into, mmap_mode="r")
    return done
