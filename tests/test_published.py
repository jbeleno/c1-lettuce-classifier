"""The files that `make reproduce` leaves in the repository, together."""

import json
from pathlib import Path

from lettuce.boxes import Box, cut
from lettuce.image import open_photo
from lettuce.model import HERE, reader
from lettuce.stages import ANSWERS

ROOT = Path(__file__).parents[1]
SAMPLES = ROOT / "frontend" / "public" / "samples"
TRAYS = json.loads((SAMPLES / "samples.json").read_text("utf-8"))["trays"]


def test_the_network_reads_the_trays_of_the_demo():
    steps = []
    for tray in TRAYS:
        photo = open_photo((SAMPLES / tray["file"]).read_bytes())
        places = [Box(b["x"], b["y"], b["width"], b["height"]) for b in tray["boxes"]]
        answers = reader().read([cut(photo, place) for place in places])
        steps += [
            abs(ANSWERS.index(answer.label) - ANSWERS.index(box["marked"]))
            for answer, box in zip(answers, tray["boxes"], strict=True)
        ]
    assert steps.count(0) / len(steps) >= 0.85
    assert max(steps) == 1, "it only mixes up a stage with the next one"


def test_the_page_the_report_and_the_model_say_the_same():
    figures = json.loads((HERE / "metrics.json").read_text("utf-8"))
    settings = json.loads((HERE / "model.json").read_text("utf-8"))
    report = (ROOT / "docs" / "evaluation.md").read_text("utf-8")
    assert figures["model"]["sure_from"] == settings["sure_from"]
    assert figures["model"]["megabytes"] == round((HERE / "model.onnx").stat().st_size / 1e6, 1)
    assert f"{figures['accuracy']['value'] * 100:.1f} %" in report
