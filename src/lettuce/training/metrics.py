"""The measures of the report, with intervals that count devices and not crops."""

from collections.abc import Callable
from typing import Final

import numpy as np
import numpy.typing as npt
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.special import softmax
from sklearn.metrics import f1_score

Floats = npt.NDArray[np.floating]
Ints = npt.NDArray[np.int64]
RESAMPLES: Final = 1000
SEED: Final = 42


def accuracy(truth: Ints, answer: Ints) -> float:
    return float((truth == answer).mean())


def macro_f1(truth: Ints, answer: Ints) -> float:
    kinds = np.unique(truth)
    return float(f1_score(truth, answer, average="macro", labels=kinds, zero_division=0))


def interval(
    measure: Callable[[Ints], float], groups: npt.NDArray[np.str_], resamples: int = RESAMPLES
) -> tuple[float, float]:
    """95 % interval of a measure over rows, drawing whole groups with replacement."""
    chance = np.random.default_rng(SEED)
    order = np.argsort(groups, kind="stable")
    _, starts = np.unique(groups[order], return_index=True)
    members = np.split(order, starts[1:])
    values = [
        measure(
            np.concatenate([members[i] for i in chance.integers(len(members), size=len(members))])
        )
        for _ in range(resamples)
    ]
    low, high = np.quantile(values, [0.025, 0.975])
    return float(low), float(high)


def temperature(scores: Floats, truth: Ints) -> float:
    """The number that divides the scores so that a 90 % is right nine times out of ten."""

    def loss(value: float) -> float:
        chances = softmax(scores / value, axis=1)[np.arange(len(truth)), truth]
        return float(-np.log(np.clip(chances, 1e-12, None)).mean())

    return float(minimize_scalar(loss, bounds=(0.2, 5), method="bounded").x)


def calibration(chances: Floats, right: npt.NDArray[np.bool_], bins: int = 10) -> pd.DataFrame:
    said = chances.max(axis=1)
    edges = np.quantile(said, np.linspace(0, 1, bins + 1))
    group = np.clip(np.searchsorted(edges, said, side="right") - 1, 0, bins - 1)
    table = pd.DataFrame({"group": group, "said": said, "right": right})
    return table.groupby("group").agg(
        said=("said", "mean"), right=("right", "mean"), n=("said", "size")
    )


def calibration_error(table: pd.DataFrame) -> float:
    return float(np.average((table["said"] - table["right"]).abs(), weights=table["n"]))


def confusion(truth: Ints, answer: Ints, kinds: int) -> Ints:
    table = np.zeros((kinds, kinds), dtype=np.int64)
    np.add.at(table, (truth, answer), 1)
    return table
