"""Trains, measures and writes the model, its figures, the demo trays and the report."""

import argparse
import json
from collections.abc import Callable, Sequence
from dataclasses import asdict, replace
from pathlib import Path
from typing import Final

import numpy as np
import pandas as pd
from PIL import Image

from lettuce.image import open_photo
from lettuce.model import HERE, Reader, Settings
from lettuce.stages import ANSWERS
from lettuce.training import measures, report, samples, simple, strangers
from lettuce.training.crops import cut_all, free_pieces
from lettuce.training.dataset import REPOSITORY, REVISION, download, fingerprint, read_boxes
from lettuce.training.evaluation import Crops, out_of_fold
from lettuce.training.folds import SEED, Together, with_known_device
from lettuce.training.network import RECIPES, export, train
from lettuce.training.verdict import tune, tune_across_devices

SERVED: Final = "mobilenet_v3_small"
LARGER: Final = "swin_t"
ROOT: Final = Path(__file__).parents[3]
Say = Callable[[str], None]


def gather(boxes: pd.DataFrame, folder: Path, name: str) -> Crops:
    rows = pd.concat([boxes, free_pieces(boxes)], ignore_index=True)
    return Crops(rows, cut_all(folder / "photos", rows, folder / f"{name}.npy"))


Measures = dict[str, object]


def measure_pods(
    crops: Crops, folder: Path, epochs: int | None, say: Say
) -> tuple[Settings, Measures, Measures]:
    """How the served network does on its pods, and on the pieces of tray without one."""
    folds = folder / "folds"
    runs: tuple[tuple[str, Together], ...] = (
        (SERVED, "device"),
        (SERVED, "photo"),
        (LARGER, "device"),
    )
    scores = {
        (network, together): out_of_fold(
            crops, network, together, keep_in=folds, epochs=epochs, say=say
        )
        for network, together in runs
    }
    truth = crops.labels
    every = {key: tune_across_devices(table, truth, crops.rows) for key, table in scores.items()}
    tuned = every[SERVED, "device"]

    pods = np.flatnonzero(crops.pods)
    devices = crops.rows["device"].to_numpy(dtype=np.str_)[pods]
    best = {key: one.chances[pods].argmax(axis=1).astype(np.int64) for key, one in every.items()}
    without_floor = scores[SERVED, "device"].argmax(axis=1).astype(np.int64)
    usual = np.full(len(pods), np.bincount(truth[pods]).argmax(), dtype=np.int64)
    plain = simple.answers(crops.pixels[: len(pods)], truth[pods], crops.rows.iloc[pods])
    answers = {
        "Always the most common stage": usual,
        "Amount of green and size of the pod": plain,
        "This network (MobileNetV3-Small)": best[SERVED, "device"],
        "A network 30 times larger (Swin-T)": best[LARGER, "device"],
    }
    pieces = ~crops.pods
    names = np.array(ANSWERS)
    elsewhere = measures.of_strangers(
        "Other parts of the same machines",
        names[tuned.chances[pieces].argmax(axis=1)],
        tuned.sure[pieces],
        names[without_floor[pieces]],
    )
    found: Measures = {
        **measures.of_pods(crops, tuned),
        "rows": measures.compare(answers, truth[pods]),
        "same_devices": {
            "accuracy": round(float((best[SERVED, "photo"] == truth[pods]).mean()), 4),
            "difference": measures.difference(
                best[SERVED, "photo"], best[SERVED, "device"], truth[pods], devices
            ),
        },
        "floor": measures.difference(
            best[SERVED, "device"], without_floor[pods], truth[pods], devices
        ),
        "larger": measures.difference(
            best[LARGER, "device"], best[SERVED, "device"], truth[pods], devices
        ),
    }
    return tune(scores[SERVED, "device"], truth, name=SERVED), found, elsewhere


def publish(
    boxes: pd.DataFrame, folder: Path, settings: Settings, epochs: int | None, say: Say
) -> None:
    """The network that is served learns from everything but the machines of the demo."""
    crops = gather(samples.without_demo_devices(boxes), folder, "published")
    everything = np.arange(len(crops.rows))
    say(f"published network: {len(everything)} crops to learn from")
    network = train(
        SERVED,
        crops.pixels,
        crops.labels,
        everything,
        answers=len(ANSWERS),
        seed=SEED,
        epochs=epochs,
        say=say,
    )
    export(network, HERE / "model.onnx")
    values = json.dumps(asdict(settings), indent=1)
    (HERE / "model.json").write_text(values + "\n", encoding="utf-8")


def measure_strangers(settings: Settings, folder: Path, say: Say) -> list[Measures]:
    found = strangers.download(folder / "strangers", strangers.listed(), say=say)
    photos: list[Image.Image] = [open_photo(path.read_bytes()) for _, path in found]
    kinds = np.array([stranger.kind for stranger, _ in found])
    answers = Reader(HERE / "model.onnx", settings).read(photos)
    plain = Reader(HERE / "model.onnx", replace(settings, floor=-np.inf)).read(photos)
    labels, sure = np.array([a.label for a in answers]), np.array([a.sure for a in answers])
    without_floor = np.array([a.label for a in plain])
    return [
        measures.of_strangers(kind, labels[these], sure[these], without_floor[these])
        for kind in sorted(set(kinds))
        for these in [kinds == kind]
    ]


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m lettuce.training.reproduce", description=__doc__
    )
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument(
        "--epochs", type=int, help="fewer, to try that everything runs; it writes the same files"
    )
    options = parser.parse_args(arguments)
    folder: Path = options.data

    download(folder / "photos")
    boxes = read_boxes(folder / "photos")
    known = with_known_device(boxes)
    crops = gather(known, folder, "known")
    settings, found, elsewhere = measure_pods(crops, folder, options.epochs, print)
    publish(boxes, folder, settings, options.epochs, print)
    found["strangers"] = [elsewhere, *measure_strangers(settings, folder, print)]
    found["model"] = {
        "name": SERVED,
        "megabytes": round((HERE / "model.onnx").stat().st_size / 1e6, 1),
        "sure_from": settings.sure_from,
        "epochs": options.epochs or RECIPES[SERVED].epochs,
        "larger_epochs": options.epochs or RECIPES[LARGER].epochs,
    }
    found["data"] = {
        "source": f"https://huggingface.co/datasets/{REPOSITORY}",
        "revision": REVISION,
        "fingerprint": fingerprint(boxes),
        "all_pods": len(boxes),
        "all_photos": int(boxes["photo"].nunique()),
        "pods": len(known),
        "photos": int(known["photo"].nunique()),
        "devices": int(known["device"].nunique()),
    }
    samples.write(folder / "photos", boxes, ROOT / "frontend" / "public" / "samples")
    text = json.dumps(found, indent=1, ensure_ascii=False)
    (HERE / "metrics.json").write_text(text + "\n", encoding="utf-8")
    (ROOT / "docs" / "evaluation.md").write_text(report.write(found), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
