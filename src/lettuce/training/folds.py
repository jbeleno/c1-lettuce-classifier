"""Who can be compared with whom: a device that is tested has shown no photo during training."""

from collections.abc import Iterator
from typing import Final, Literal

import numpy as np
import numpy.typing as npt
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

FOLDS: Final = 5
SEED: Final = 42
Together = Literal["photo", "camera", "device"]
Rows = npt.NDArray[np.intp]


def with_known_device(boxes: pd.DataFrame) -> pd.DataFrame:
    """Photos without a device name may come from any device, so they cannot be separated."""
    return boxes[boxes["device"] != ""].reset_index(drop=True)


def split(boxes: pd.DataFrame, together: Together = "device") -> Iterator[tuple[Rows, Rows]]:
    groups = boxes[together].to_numpy()
    folds = StratifiedGroupKFold(FOLDS, shuffle=True, random_state=SEED)
    for train, test in folds.split(groups, boxes["stage"], groups):
        if set(groups[train]) & set(groups[test]):
            raise AssertionError(f"the same {together} is on both sides")
        yield train, test
