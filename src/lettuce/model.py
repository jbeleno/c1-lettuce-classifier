"""Reads one or many pods with the network that comes with the package."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Final, Self

import numpy as np
import numpy.typing as npt
import onnxruntime as ort
from PIL import Image

from lettuce.image import to_input, to_pixels
from lettuce.stages import ANSWERS

HERE: Final = Path(__file__).parent
AT_ONCE: Final = 32


@dataclass(frozen=True)
class Reading:
    label: str
    confidence: float
    sure: bool
    probabilities: Mapping[str, float]


@dataclass(frozen=True)
class Settings:
    """How to read the scores, set with devices that the network had not seen.

    “Not a pod” scores at least `floor`: weak signs of every stage are not a pod.
    """

    name: str
    floor: float
    temperature: float
    sure_from: float

    @classmethod
    def load(cls, path: Path) -> Self:
        return cls(**json.loads(path.read_text(encoding="utf-8")))

    def chances(self, scores: npt.NDArray[np.floating]) -> npt.NDArray[np.float64]:
        scaled = with_floor(scores, self.floor) / self.temperature
        powers = np.exp(scaled - scaled.max(axis=1, keepdims=True))
        result: npt.NDArray[np.float64] = powers / powers.sum(axis=1, keepdims=True)
        return result


def with_floor(scores: npt.NDArray[np.floating], floor: float) -> npt.NDArray[np.float64]:
    raised = scores.astype(np.float64)
    raised[:, -1] = np.maximum(raised[:, -1], floor)
    return raised


class Reader:
    def __init__(self, network: Path, settings: Settings) -> None:
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self._session = ort.InferenceSession(network, options, providers=["CPUExecutionProvider"])
        self.settings = settings

    def read(self, pods: Sequence[Image.Image]) -> list[Reading]:
        readings: list[Reading] = []
        for start in range(0, len(pods), AT_ONCE):
            pixels = np.stack([to_pixels(pod) for pod in pods[start : start + AT_ONCE]])
            (scores,) = self._session.run(["scores"], {"photos": to_input(pixels)})
            readings += map(self._explain, self.settings.chances(scores))
        return readings

    def _explain(self, row: npt.NDArray[np.float64]) -> Reading:
        best = int(row.argmax())
        return Reading(
            label=ANSWERS[best],
            confidence=float(row[best]),
            sure=bool(row[best] >= self.settings.sure_from),
            probabilities={kind: float(value) for kind, value in zip(ANSWERS, row, strict=True)},
        )


@cache
def reader() -> Reader:
    return Reader(HERE / "model.onnx", Settings.load(HERE / "model.json"))
