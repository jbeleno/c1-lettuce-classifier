from io import BytesIO

import numpy as np
import pytest
from PIL import Image, ImageDraw

from lettuce.model import Reading, Settings
from lettuce.stages import ANSWERS, SOMETHING_ELSE
from lettuce.training.dataset import ORDER

GREEN = (40, 160, 60)
SOIL = (110, 70, 45)
LID = (90, 80, 140)


def as_file(photo: Image.Image, kind: str = "JPEG") -> bytes:
    content = BytesIO()
    photo.save(content, kind)
    return content.getvalue()


class ColourReader:
    """Stands for the network: green is Ready, brown is sown and the rest is something else."""

    settings = Settings("colours", floor=0, temperature=1, sure_from=0.8)

    def __init__(self) -> None:
        self.seen: list[Image.Image] = []

    def read(self, pods):
        self.seen += pods
        return [self._one(np.asarray(pod).reshape(-1, 3).mean(axis=0)) for pod in pods]

    def _one(self, colour):
        near = {"Ready": GREEN, "pod": SOIL}
        label = next(
            (kind for kind, one in near.items() if np.abs(colour - one).max() < 40), SOMETHING_ELSE
        )
        chances = {kind: 0.9 if kind == label else 0.02 for kind in ANSWERS}
        return Reading(label, 0.9, sure=True, probabilities=chances)


STAGE_COLOURS = {
    "empty_pod": LID,
    "pod": SOIL,
    "germination": (150, 150, 60),
    "young": (90, 190, 90),
    "Ready": (20, 110, 40),
}


@pytest.fixture
def toy_dataset(tmp_path):
    """Twelve machines and some photos without one, with a box of each stage in every photo."""
    chance = np.random.default_rng(1)
    names = [f"{m}_{n % 2}_{1650000000 + m * 1000 + n}" for m in range(1, 13) for n in range(4)]
    names += [f"{1640000000 + n}" for n in range(5)]
    for number, name in enumerate(names):
        folder = tmp_path / "toy" / ("train", "valid", "test")[number % 3]
        for kind in ("images", "labels"):
            (folder / kind).mkdir(parents=True, exist_ok=True)
        photo = Image.new("RGB", (120, 120), (235, 230, 240))
        lines = []
        for column, (stage, colour) in enumerate(STAGE_COLOURS.items()):
            x, y = 12 + column * 24, int(chance.integers(20, 100))
            ImageDraw.Draw(photo).rectangle((x - 8, y - 8, x + 7, y + 7), fill=colour)
            lines.append(f"{ORDER.index(stage)} {x / 120} {y / 120} {16 / 120} {16 / 120}")
        photo.save(folder / "images" / f"{name}_jpg.rf.{number}.jpg", quality=95)
        (folder / "labels" / f"{name}_jpg.rf.{number}.txt").write_text("\n".join(lines) + "\n")
    return tmp_path / "toy"


@pytest.fixture
def tray_photo() -> Image.Image:
    """A lid-coloured tray with a green square on the left and a brown one on the right."""
    photo = Image.new("RGB", (200, 100), LID)
    draw = ImageDraw.Draw(photo)
    draw.rectangle((20, 20, 79, 79), fill=GREEN)
    draw.rectangle((120, 20, 179, 79), fill=SOIL)
    return photo


@pytest.fixture
def pods() -> ColourReader:
    return ColourReader()
