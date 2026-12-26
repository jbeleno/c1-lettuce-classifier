"""The four trays of the demo. Their devices stay out of training, so the demo is a fair one."""

import json
import shutil
from pathlib import Path
from typing import Final

import pandas as pd

from lettuce.training.dataset import REPOSITORY

TRAYS: Final = {
    "45_2_1652931079": "Full heads",
    "59_2_1654486266": "A crowded tray",
    "81_1_1654313477": "Purple light",
    "98_2_1655569837": "Young plants",
}
CREDIT: Final = {
    "text": "“lettuce pallets” by Rinat Landman, CC BY 4.0",
    "link": f"https://huggingface.co/datasets/{REPOSITORY}",
}


def without_demo_devices(boxes: pd.DataFrame) -> pd.DataFrame:
    shown = boxes.loc[boxes["photo"].isin(TRAYS), "device"].unique()
    return boxes[~boxes["device"].isin(shown)].reset_index(drop=True)


def write(folder: Path, boxes: pd.DataFrame, into: Path) -> None:
    into.mkdir(parents=True, exist_ok=True)
    trays = []
    for number, (photo, name) in enumerate(TRAYS.items(), start=1):
        rows = boxes[boxes["photo"] == photo]
        shutil.copyfile(folder / rows["file"].iloc[0], into / f"tray-{number}.jpg")
        places = rows[["x", "y", "width", "height"]].round(4).to_dict("records")
        marked = [{**place, "marked": s} for place, s in zip(places, rows["stage"], strict=True)]
        size = {"width": 640, "height": 640}
        trays.append({"file": f"tray-{number}.jpg", "name": name, **size, "boxes": marked})
    text = json.dumps({"credit": CREDIT, "trays": trays}, indent=1, ensure_ascii=False)
    (into / "samples.json").write_text(text + "\n", encoding="utf-8")
