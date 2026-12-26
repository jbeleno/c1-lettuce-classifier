"""The public photos of trays with one box per pod: where they come from and how to read them."""

import hashlib
import re
from pathlib import Path
from typing import Final

import pandas as pd

REPOSITORY: Final = "LibreYOLO/lettuce-pallets"
REVISION: Final = "93d5508ad44f3081a880bfdd68631b83c9af6080"
ORDER: Final = ("Ready", "empty_pod", "germination", "pod", "young")
PARTS: Final = ("train", "valid", "test")
NAME: Final = re.compile(r"^(?:(?P<device>[0-9a-z]+)_(?P<lens>\d+)_)?(?P<taken>\d{10})_jpg\.rf")


def download(folder: Path) -> Path:
    from huggingface_hub import snapshot_download

    wanted = [f"{part}/{kind}/*" for part in PARTS for kind in ("images", "labels")]
    snapshot_download(
        REPOSITORY,
        repo_type="dataset",
        revision=REVISION,
        local_dir=folder,
        allow_patterns=wanted,
        max_workers=4,
    )
    return folder


def read_boxes(folder: Path) -> pd.DataFrame:
    """One row per pod: its photo, the device that took it, when, its stage and its box from 0 to 1.

    Photos whose name does not say the device have an empty `device`.
    """
    rows = []
    for photo in sorted(folder.glob("*/images/*.jpg")):
        name = NAME.match(photo.name)
        if name is None:
            raise ValueError(f"unexpected photo name: {photo.name}")
        labels = photo.parents[1] / "labels" / f"{photo.stem}.txt"
        for line in labels.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            kind, *box = line.split()
            rows.append(
                (
                    photo.relative_to(folder).as_posix(),
                    photo.name.split("_jpg.rf")[0],
                    name["device"] or "",
                    f"{name['device']}_{name['lens']}" if name["device"] else "",
                    int(name["taken"]),
                    ORDER[int(kind)],
                    *(float(value) for value in box),
                )
            )
    columns = ["file", "photo", "device", "camera", "taken", "stage", "x", "y", "width", "height"]
    return pd.DataFrame(rows, columns=columns)


def fingerprint(boxes: pd.DataFrame) -> str:
    return hashlib.sha256(boxes.to_csv(index=False).encode()).hexdigest()
