"""The documents repeat figures of the evaluation: they have to be the published ones."""

import json
from pathlib import Path

from lettuce.model import HERE

ROOT = Path(__file__).parents[1]
OUTSIDE = ("Animals", "Other plants", "People", "Things")


def test_the_documents_tell_the_published_figures():
    found = json.loads((HERE / "metrics.json").read_text("utf-8"))
    names = ("README.md", "docs/model-card.md", "docs/architecture.md")
    readme, card, architecture = ((ROOT / name).read_text("utf-8") for name in names)

    def share(value, decimals=1):
        return f"{value * 100:.{decimals}f} %"

    usual, plain, small, large = found["rows"]
    right, sure = found["accuracy"], found["sure"]
    for row in (usual, plain, large):
        assert f"| {share(row['test_accuracy'])} | {row['macro_f1']:.3f} |" in readme
    interval = f"[{right['low'] * 100:.1f} \u2013 {right['high'] * 100:.1f}]"
    assert f"| **{share(right['value'])}** {interval} | **{small['macro_f1']:.3f}** |" in readme
    assert f"this network gets {share(found['same_devices']['accuracy'])}" in readme
    assert f"({found['model']['megabytes']} MB)" in readme
    assert (
        f"in {share(sure['share'], 0)} of the pods, it is right on {share(sure['right'])}" in readme
    )
    assert f"in the rest, on {share(sure['rest_right'], 0)}" in readme
    assert f"{found['larger']['value'] * 100:.1f} points better" in architecture
    assert f"is off by {found['calibration_error'] * 100:.1f} points on average" in card

    outside = [kind for kind in found["strangers"] if kind["kind"] in OUTSIDE]
    photos = sum(kind["photos"] for kind in outside)
    refused, named = (
        share(sum(kind["photos"] * kind[what] for kind in outside) / photos, 0)
        for what in ("refused", "sure_of_a_stage")
    )
    assert f"With {photos} photos of animals, people, things and other plants" in readme
    assert f"{refused} are not a pod and is sure of a stage in {named}" in readme
    assert f"“not a pod”: {refused} of {photos} photos" in card
