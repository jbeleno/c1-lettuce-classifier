"""Chooses when to say “not a pod” and when to say “sure”, and checks it on other devices."""

from dataclasses import dataclass
from typing import Final

import numpy as np
import numpy.typing as npt
import pandas as pd

from lettuce.model import Settings, with_floor
from lettuce.stages import KEYS
from lettuce.training.folds import split
from lettuce.training.metrics import Floats, Ints, temperature

RIGHT_WHEN_SURE: Final = 0.95
WEAKEST_PODS: Final = 0.01


def weakest(scores: Floats, truth: Ints) -> float:
    """What the best stage of a pod scores at least, in all but the weakest one in a hundred."""
    pods = truth < len(KEYS)
    return float(np.quantile(scores[pods, : len(KEYS)].max(axis=1), WEAKEST_PODS))


def threshold(chances: Floats, truth: Ints) -> float:
    """The lowest confidence above which the answers are right 95 % of the time."""
    said = chances.max(axis=1)
    order = np.argsort(-said, kind="stable")
    right = np.cumsum(chances.argmax(axis=1)[order] == truth[order]) / np.arange(1, len(truth) + 1)
    enough = np.flatnonzero(right >= RIGHT_WHEN_SURE)
    return float(said[order][enough[-1]]) if len(enough) else 1.0


def tune(scores: Floats, truth: Ints, name: str = "") -> Settings:
    floor = round(weakest(scores, truth), 4)
    cooled = round(temperature(with_floor(scores, floor), truth), 4)
    chances = Settings(name, floor, cooled, 1).chances(scores)
    return Settings(name, floor, cooled, round(threshold(chances, truth), 4))


@dataclass(frozen=True)
class Tuned:
    """Chances and verdicts of each crop, adjusted only with crops from other devices."""

    chances: Floats
    sure: npt.NDArray[np.bool_]


def tune_across_devices(scores: Floats, truth: Ints, rows: pd.DataFrame) -> Tuned:
    chances = np.zeros(scores.shape)
    sure = np.zeros(len(scores), dtype=np.bool_)
    for others, these in split(rows):
        settings = tune(scores[others], truth[others])
        chances[these] = settings.chances(scores[these])
        sure[these] = chances[these].max(axis=1) >= settings.sure_from
    return Tuned(chances, sure)
