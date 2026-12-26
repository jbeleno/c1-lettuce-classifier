"""Puts together everything that the report and the page tell about the network."""

from typing import Final

import numpy as np
import numpy.typing as npt
import pandas as pd

from lettuce.stages import ANSWERS, KEYS, SOMETHING_ELSE
from lettuce.training.evaluation import Crops
from lettuce.training.metrics import (
    Ints,
    accuracy,
    calibration,
    calibration_error,
    confusion,
    interval,
    macro_f1,
)
from lettuce.training.verdict import Tuned


def _share(which: npt.NDArray[np.bool_]) -> float:
    return round(float(which.mean()), 4) if len(which) else 0.0


def _with_interval(
    name: str, truth: Ints, answer: Ints, devices: npt.NDArray[np.str_]
) -> dict[str, float]:
    measure = {"accuracy": accuracy, "macro_f1": macro_f1}[name]
    low, high = interval(lambda rows: measure(truth[rows], answer[rows]), devices)
    return {"value": round(measure(truth, answer), 4), "low": round(low, 4), "high": round(high, 4)}


def compare(answers: dict[str, Ints], truth: Ints) -> list[dict[str, object]]:
    return [
        {
            "model": name,
            "test_accuracy": round(accuracy(truth, answer), 4),
            "macro_f1": round(macro_f1(truth, answer), 4),
        }
        for name, answer in answers.items()
    ]


def difference(
    better: Ints, other: Ints, truth: Ints, devices: npt.NDArray[np.str_]
) -> dict[str, float]:
    """How many more pods one gets right than the other, on the same pods."""
    gain = (better == truth).astype(np.float64) - (other == truth)
    low, high = interval(lambda rows: float(gain[rows].mean()), devices)
    return {"value": round(float(gain.mean()), 4), "low": round(low, 4), "high": round(high, 4)}


def of_pods(crops: Crops, tuned: Tuned) -> dict[str, object]:
    pods = crops.pods
    truth, devices = crops.labels[pods], crops.rows["device"].to_numpy(dtype=np.str_)[pods]
    chances, sure = tuned.chances[pods], tuned.sure[pods]
    answer = chances.argmax(axis=1).astype(np.int64)
    right = answer == truth
    table = confusion(truth, answer, len(ANSWERS))[: len(KEYS)]
    bins = calibration(chances, right)
    return {
        "accuracy": _with_interval("accuracy", truth, answer, devices),
        "macro_f1": _with_interval("macro_f1", truth, answer, devices),
        "stages": [
            {
                "stage": key,
                "pods": int(table[i].sum()),
                "found": round(float(table[i, i] / table[i].sum()), 4),
                "right": round(float(table[i, i] / max(1, table[:, i].sum())), 4),
            }
            for i, key in enumerate(KEYS)
        ],
        "confusion": [
            {"stage": key, "answers": dict(zip(ANSWERS, map(int, table[i]), strict=True))}
            for i, key in enumerate(KEYS)
        ],
        "calibration": bins[["said", "right"]].round(4).to_dict("records"),
        "calibration_error": round(calibration_error(bins), 4),
        "sure": {
            "share": _share(sure),
            "right": _share(right[sure]),
            "rest_right": _share(right[~sure]),
        },
        "by_device": _spread(right, devices),
    }


ENOUGH_PODS: Final = 50


def _spread(right: npt.NDArray[np.bool_], devices: npt.NDArray[np.str_]) -> dict[str, float]:
    """How different it is from one device to another, among those with 50 pods or more."""
    table = pd.DataFrame({"device": devices, "right": right}).groupby("device")["right"]
    big = table.mean()[table.size() >= ENOUGH_PODS]
    quantiles = big.quantile([0.1, 0.5, 0.9]).round(4)
    return {"worst_tenth": quantiles[0.1], "middle": quantiles[0.5], "best_tenth": quantiles[0.9]}


def of_strangers(
    kind: str,
    answers: npt.NDArray[np.str_],
    sure: npt.NDArray[np.bool_],
    without_floor: npt.NDArray[np.str_],
) -> dict[str, object]:
    refused = answers == SOMETHING_ELSE
    return {
        "kind": kind,
        "photos": len(answers),
        "refused": _share(refused),
        "refused_without_floor": _share(without_floor == SOMETHING_ELSE),
        "sure_of_a_stage": _share(~refused & sure),
    }
