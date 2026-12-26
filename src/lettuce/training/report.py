"""Writes docs/evaluation.md from the measures, so that no figure is copied by hand."""

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from lettuce.stages import STAGES

NAMES = {stage.key: stage.name for stage in STAGES} | {"something_else": "Not a pod"}


def _share(value: float) -> str:
    return f"{value * 100:.1f} %"


def _range(measure: Mapping[str, float]) -> str:
    return f"{_share(measure['value'])} [{measure['low'] * 100:.1f} – {measure['high'] * 100:.1f}]"


def _points(measure: Mapping[str, float]) -> str:
    value, low, high = (measure[key] * 100 for key in ("value", "low", "high"))
    return f"{value:+.1f} points [{low:+.1f} to {high:+.1f}]"


def _table(head: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    lines = [head, ["---"] * len(head), *rows]
    return "\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines)


def write(m: Mapping[str, Any]) -> str:
    data, sure, spread, network = m["data"], m["sure"], m["by_device"], m["model"]
    methods = _table(
        ["Way to answer", "Right", "Macro-F1"],
        [(r["model"], _share(r["test_accuracy"]), f"{r['macro_f1']:.3f}") for r in m["rows"]],
    )
    stages = _table(
        ["Stage", "Pods", "Found", "Right when it says it"],
        [
            (NAMES[s["stage"]], s["pods"], _share(s["found"]), _share(s["right"]))
            for s in m["stages"]
        ],
    )
    kinds = list(m["confusion"][0]["answers"])
    mixed = _table(
        ["Really ↓ / Answer →", *(NAMES[kind] for kind in kinds)],
        [(NAMES[r["stage"]], *(r["answers"][kind] for kind in kinds)) for r in m["confusion"]],
    )
    said = _table(
        ["It said", "It was right"],
        [(_share(b["said"]), _share(b["right"])) for b in m["calibration"]],
    )
    strangers = _table(
        ["Photos of", "Photos", "Says it is not a pod", "Without the rule", "Sure of a stage"],
        [
            (
                s["kind"],
                s["photos"],
                _share(s["refused"]),
                _share(s["refused_without_floor"]),
                _share(s["sure_of_a_stage"]),
            )
            for s in m["strangers"]
        ],
    )
    return f"""# Evaluation

Written by `python -m lettuce.training.reproduce`. Do not edit it by hand.

## What was measured

{data["pods"]:,} pods in {data["photos"]:,} photos from {data["devices"]} machines, in five folds.
**No machine is on both sides**: a camera takes the same plants every few hours, so separating only by
photo leaves near copies of the test pods in training. The {data["all_pods"] - data["pods"]:,} pods whose
photo does not say the machine are left out of the measure. A pod that is refused as “not a pod” counts
as a mistake. The intervals (95 %) draw whole machines, not pods.

Data: [{data["source"].split("/datasets/")[1]}]({data["source"]}), revision `{data["revision"][:12]}`,
CC BY 4.0. Fingerprint of the boxes: `{data["fingerprint"][:16]}`.

## Result

**Right on {_range(m["accuracy"])}, macro-F1 {m["macro_f1"]["value"]:.3f}
[{m["macro_f1"]["low"]:.3f} – {m["macro_f1"]["high"]:.3f}].**

{methods}

- The larger network against this one: {_points(m["larger"])}. Both learned from the same crops, with settings
  written down before seeing any result and never tuned: {network["epochs"]} passes over the data for this one
  and {network["larger_epochs"]} for the larger one, which might gain something with more.
- If the folds only keep photos together, as the course version did, the same network gets
  {_share(m["same_devices"]["accuracy"])}: {_points(m["same_devices"]["difference"])}.
- From machine to machine, among those with 50 pods or more: the worst tenth is below
  {_share(spread["worst_tenth"])}, the middle one is at {_share(spread["middle"])}.

## By stage

{stages}

{mixed}

## When it says it is sure

It says so from {_share(network["sure_from"])} of confidence, the lowest value that was right 95 % of the
time. That is {_share(sure["share"])} of the pods: right on {_share(sure["right"])} of them, and on
{_share(sure["rest_right"])} of the rest. The confidence and the limit used for each machine were set
with the others.

{said}

Average distance between what it says and what happens: {m["calibration_error"] * 100:.1f} points.

## Photos that are not one of these pods

{strangers}

The network can answer “not a pod” by itself, and a rule helps it: a photo whose best stage scores less than
that of 99 % of the real pods is not a pod either. It refuses some real ones too, and that changes the
result on the pods by {_points(m["floor"])}.
Its limit comes only from pods, but the rule was added after seeing the column without it.

The first row comes from the same folds. The others are free photos from Wikimedia Commons, which neither
the network nor the limit learned from; [the list](../src/lettuce/training/strangers.csv) has the author
and the licence of each one.
"""
