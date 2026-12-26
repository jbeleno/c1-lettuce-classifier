"""What can be reached without a network: how much green there is and how big the pod looks."""

from typing import Final

import numpy as np
import numpy.typing as npt
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from lettuce.training.folds import split

GREENER_THAN: Final = 0.1


def _describe(pixels: npt.NDArray[np.uint8]) -> npt.NDArray[np.float64]:
    colour = pixels.astype(np.float64) / 255
    red, green, blue = colour[..., 0], colour[..., 1], colour[..., 2]
    excess = 2 * green - red - blue
    share = (excess > GREENER_THAN).mean(axis=(1, 2))
    return np.column_stack(
        [share, excess.mean(axis=(1, 2)), colour.mean((1, 2)), colour.std((1, 2))]
    )


def answers(
    pixels: npt.NDArray[np.uint8], labels: npt.NDArray[np.int64], boxes: pd.DataFrame
) -> npt.NDArray[np.int64]:
    colour = np.concatenate([_describe(pixels[i : i + 500]) for i in range(0, len(pixels), 500)])
    table = np.column_stack([colour, np.log(boxes[["width", "height"]].to_numpy())])
    answer = np.zeros(len(labels), dtype=np.int64)
    for train, test in split(boxes):
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
        answer[test] = model.fit(table[train], labels[train]).predict(table[test])
    return answer
