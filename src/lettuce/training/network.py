"""Fine-tunes an ImageNet network on the crops and writes it as ONNX."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import numpy as np
import numpy.typing as npt
import torch
from torch import Tensor, nn
from torchvision import models

from lettuce.image import MEAN, SIDE, SPREAD
from lettuce.training.augment import vary

Pixels = npt.NDArray[np.uint8]
Labels = npt.NDArray[np.int64]
Rows = npt.NDArray[np.intp]
Scores = npt.NDArray[np.float32]
BATCH: Final = 64


@dataclass(frozen=True)
class Recipe:
    build: Callable[[], nn.Module]
    last: str
    rate: float
    epochs: int


def _mobilenet() -> nn.Module:
    weights = models.MobileNet_V3_Small_Weights.IMAGENET1K_V1
    network: nn.Module = models.mobilenet_v3_small(weights=weights)
    return network


def _swin() -> nn.Module:
    network: nn.Module = models.swin_t(weights=models.Swin_T_Weights.IMAGENET1K_V1)
    return network


RECIPES: Final = {
    "mobilenet_v3_small": Recipe(_mobilenet, last="classifier", rate=1e-3, epochs=8),
    "swin_t": Recipe(_swin, last="head", rate=2e-4, epochs=5),
}


def build(name: str, answers: int) -> nn.Module:
    """The network with its ImageNet weights and a new last layer."""
    network = RECIPES[name].build()
    last = RECIPES[name].last
    layers = [m for m in getattr(network, last).modules() if isinstance(m, nn.Linear)]
    setattr(
        network, last, nn.Sequential(nn.Dropout(0.2), nn.Linear(layers[0].in_features, answers))
    )
    return network


def device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def _load(pixels: Pixels, rows: Rows, where: torch.device) -> Tensor:
    batch = torch.from_numpy(np.stack([pixels[row] for row in rows])).to(where)
    return batch.permute(0, 3, 1, 2).float() / 255


def _normalise(batch: Tensor) -> Tensor:
    mean = torch.from_numpy(MEAN).to(batch.device)[:, None, None]
    spread = torch.from_numpy(SPREAD).to(batch.device)[:, None, None]
    return (batch - mean) / spread


def _batches(rows: Rows, chance: np.random.Generator) -> Iterator[Rows]:
    mixed = chance.permutation(rows)
    for start in range(0, len(mixed) - BATCH + 1, BATCH):
        yield np.sort(mixed[start : start + BATCH])


def train(
    name: str,
    pixels: Pixels,
    labels: Labels,
    rows: Rows,
    *,
    answers: int,
    seed: int,
    epochs: int | None = None,
    say: Callable[[str], None] = print,
) -> nn.Module:
    torch.manual_seed(seed)
    chance = np.random.default_rng(seed)
    where, recipe = device(), RECIPES[name]
    epochs = epochs or recipe.epochs
    network = build(name, answers).to(where)
    optimizer = torch.optim.AdamW(network.parameters(), lr=recipe.rate, weight_decay=0.02)
    steps = epochs * (len(rows) // BATCH)
    pace = torch.optim.lr_scheduler.OneCycleLR(optimizer, recipe.rate, steps, pct_start=0.15)
    for epoch in range(epochs):
        network.train()
        total = torch.zeros((), device=where)
        for batch in _batches(rows, chance):
            scores = network(_normalise(vary(_load(pixels, batch, where))))
            target = torch.from_numpy(labels[batch]).to(where)
            loss = nn.functional.cross_entropy(scores, target, label_smoothing=0.05)
            optimizer.zero_grad()
            loss.backward()  # type: ignore[no-untyped-call]
            optimizer.step()
            pace.step()
            total += loss.detach()
        say(f"  epoch {epoch + 1}/{epochs}  loss {total.item() / (len(rows) // BATCH):.3f}")
    return network.eval()


def score(network: nn.Module, pixels: Pixels, rows: Rows) -> Scores:
    where = next(network.parameters()).device
    parts = []
    with torch.inference_mode():
        for start in range(0, len(rows), 128):
            batch = _normalise(_load(pixels, rows[start : start + 128], where))
            parts.append(network(batch).float().cpu().numpy())
    return np.concatenate(parts)


def export(network: nn.Module, into: Path) -> None:
    example = torch.zeros(2, 3, SIDE, SIDE)
    torch.onnx.export(
        network.cpu().eval(),
        (example,),
        str(into),
        input_names=["photos"],
        output_names=["scores"],
        dynamic_shapes=({0: torch.export.Dim.DYNAMIC},),
        dynamo=True,
        external_data=False,
        verbose=False,
    )
