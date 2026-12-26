"""The whole of `reproduce`, with a tiny network and a toy dataset."""

import json

import numpy as np
import pandas as pd
import pytest
import torch
from conftest import as_file
from PIL import Image
from torch import nn

from lettuce.image import SIDE, open_photo, to_input, to_pixels
from lettuce.model import Reader, Settings
from lettuce.training import evaluation, network, reproduce, samples, strangers
from lettuce.training.augment import vary


class Tiny(nn.Module):
    def __init__(self):
        super().__init__()
        self.look = nn.Sequential(nn.AdaptiveAvgPool2d(4), nn.Flatten())
        self.head = nn.Linear(48, 10)

    def forward(self, photos):
        return self.head(self.look(photos))


@pytest.fixture
def tiny(monkeypatch):
    recipe = network.Recipe(Tiny, last="head", rate=0.05, epochs=12)
    monkeypatch.setattr(network, "RECIPES", {"mobilenet_v3_small": recipe, "swin_t": recipe})
    monkeypatch.setattr(reproduce, "RECIPES", network.RECIPES)
    monkeypatch.setattr(network, "device", lambda: torch.device("cpu"))


@pytest.fixture
def run(tiny, toy_dataset, tmp_path, monkeypatch):
    package, root, data = tmp_path / "package", tmp_path / "root", tmp_path / "data"
    package.mkdir()
    (root / "docs").mkdir(parents=True)
    data.mkdir()
    toy_dataset.rename(data / "photos")
    cat = as_file(Image.new("RGB", (90, 90), (200, 40, 160)))
    monkeypatch.setattr(reproduce, "HERE", package)
    monkeypatch.setattr(reproduce, "ROOT", root)
    monkeypatch.setattr(reproduce, "download", lambda folder: folder)
    monkeypatch.setattr(samples, "TRAYS", {"7_1_1650007001": "One tray"})
    path = tmp_path / "cat.jpg"
    path.write_bytes(cat)
    photo = strangers.Stranger("animals", "Cats", "Ann", "CC0", "page", "url", "0")
    monkeypatch.setattr(strangers, "listed", lambda: [photo])
    monkeypatch.setattr(strangers, "download", lambda _, listed, say: [(listed[0], path)])
    assert reproduce.main(["--data", str(data)]) == 0
    return package, root, data


def test_one_command_leaves_the_model_its_figures_the_demo_and_the_report(run, capsys):
    package, root, data = run
    found = json.loads((package / "metrics.json").read_text())
    assert found["data"]["devices"] == 12
    assert found["data"]["pods"] == 12 * 4 * 5
    assert found["data"]["all_pods"] == found["data"]["pods"] + 25
    assert found["accuracy"]["value"] > 0.8 > found["rows"][0]["test_accuracy"]
    assert [row["kind"] for row in found["strangers"]][1:] == ["animals"]

    report = (root / "docs" / "evaluation.md").read_text()
    assert f"{found['accuracy']['value'] * 100:.1f} %" in report

    demo = json.loads((root / "frontend/public/samples/samples.json").read_text())
    assert [len(tray["boxes"]) for tray in demo["trays"]] == [5]
    assert (root / "frontend/public/samples/tray-1.jpg").exists()

    reproduce.main(["--data", str(data)])
    assert "by device, fold" not in capsys.readouterr().out.split("published network")[-1]


def test_the_published_file_answers_like_the_network_that_was_trained(tiny, tmp_path):
    torch.manual_seed(0)
    model = network.build("mobilenet_v3_small", 6).eval()
    photos = [Image.effect_noise((40 + i, 60), 90).convert("RGB") for i in range(3)]
    pixels = np.stack([to_pixels(photo) for photo in photos])
    with torch.inference_mode():
        expected = torch.softmax(model(torch.from_numpy(to_input(pixels))) / 1.5, 1).numpy()
    network.export(model, tmp_path / "model.onnx")
    reader = Reader(
        tmp_path / "model.onnx", Settings("tiny", floor=-np.inf, temperature=1.5, sure_from=0.5)
    )
    answers = np.array([list(a.probabilities.values()) for a in reader.read(photos)])
    assert np.allclose(answers, expected, atol=1e-5)


def test_training_and_serving_prepare_a_photo_in_the_same_way():
    pixels = to_pixels(open_photo(as_file(Image.effect_noise((70, 50), 90))))[None]
    rows = np.array([0])
    loaded = network._normalise(network._load(pixels, rows, torch.device("cpu"))).numpy()
    assert np.allclose(loaded, to_input(pixels), atol=1e-6)


def test_the_changes_keep_the_photo_a_photo():
    torch.manual_seed(0)
    photos = torch.rand(8, 3, SIDE, SIDE)
    changed = vary(photos)
    assert changed.shape == photos.shape
    assert 0 <= changed.min() < changed.max() <= 1
    assert not torch.allclose(changed, photos)


def test_the_same_seed_gives_the_same_network(tiny):
    pixels = np.random.default_rng(0).integers(0, 255, (128, SIDE, SIDE, 3), dtype=np.uint8)
    labels, rows = np.arange(128) % 6, np.arange(128)

    def train():
        options = {"answers": 6, "seed": 3, "epochs": 1, "say": lambda _: None}
        trained = network.train("mobilenet_v3_small", pixels, labels, rows, **options)
        return network.score(trained, pixels, rows)

    assert np.array_equal(train(), train())


def test_a_short_trial_does_not_pass_for_the_real_run(tmp_path, monkeypatch):
    monkeypatch.setattr(evaluation, "train", lambda *_, epochs, **__: epochs or 9)
    monkeypatch.setattr(
        evaluation, "score", lambda epochs, _, outside: np.full((len(outside), 6), epochs)
    )
    devices = [str(number % 10) for number in range(60)]
    rows = pd.DataFrame({"stage": ["pod", "young"] * 30, "device": devices})
    crops = evaluation.Crops(rows, np.zeros((60, 1, 1, 3), dtype=np.uint8))
    trial, real = (
        evaluation.out_of_fold(crops, "net", "device", keep_in=tmp_path, epochs=epochs)
        for epochs in (1, None)
    )
    assert (trial == 1).all()
    assert (real == 9).all()
