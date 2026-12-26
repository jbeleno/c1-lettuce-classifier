"""Scores every pod with a network that never saw a photo from its device."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt
import pandas as pd

from lettuce.stages import ANSWERS, SOMETHING_ELSE
from lettuce.training.folds import SEED, Together, split
from lettuce.training.network import Pixels, Scores, score, train


@dataclass(frozen=True)
class Crops:
    """The marked pods followed by the pieces of tray where nobody marked one."""

    rows: pd.DataFrame
    pixels: Pixels

    @property
    def labels(self) -> npt.NDArray[np.int64]:
        return self.rows["stage"].map(ANSWERS.index).to_numpy(dtype=np.int64)

    @property
    def pods(self) -> npt.NDArray[np.bool_]:
        return (self.rows["stage"] != SOMETHING_ELSE).to_numpy()


def out_of_fold(
    crops: Crops,
    network: str,
    together: Together,
    *,
    keep_in: Path,
    epochs: int | None = None,
    say: Callable[[str], None] = print,
) -> Scores:
    """Trains one network per fold. Each finished fold is kept, so a stopped run can go on."""
    trial = f"-{epochs}-epochs" if epochs else ""
    keep_in.mkdir(parents=True, exist_ok=True)
    scores = np.zeros((len(crops.rows), len(ANSWERS)), dtype=np.float32)
    for number, (inside, outside) in enumerate(split(crops.rows, together)):
        kept = keep_in / f"{network}-by-{together}-{number}{trial}.npy"
        if not kept.exists():
            say(f"{network}, by {together}, fold {number + 1}: {len(inside)} crops to learn from")
            model = train(
                network,
                crops.pixels,
                crops.labels,
                inside,
                answers=len(ANSWERS),
                seed=SEED + number,
                epochs=epochs,
                say=say,
            )
            np.save(kept, score(model, crops.pixels, outside))
        scores[outside] = np.load(kept)
    return scores
