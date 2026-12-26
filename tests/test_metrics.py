import numpy as np
import pandas as pd
import pytest
from scipy.special import softmax

from lettuce.model import Settings
from lettuce.stages import ANSWERS, SOMETHING_ELSE
from lettuce.training import measures, metrics, verdict
from lettuce.training.folds import FOLDS
from lettuce.training.verdict import RIGHT_WHEN_SURE, threshold

CHANCE = np.random.default_rng(0)


def test_the_interval_is_wider_when_pods_of_a_machine_go_together():
    machines = np.repeat(np.arange(20), 50).astype(str)
    right = np.repeat(CHANCE.random(20) < 0.7, 50)
    alone = np.arange(1000).astype(str)

    def share(rows):
        return float(right[rows].mean())

    low, high = metrics.interval(share, machines)
    narrow_low, narrow_high = metrics.interval(share, alone)
    assert low < right.mean() < high
    assert high - low > 3 * (narrow_high - narrow_low)


def test_the_temperature_takes_back_an_exaggeration():
    honest = CHANCE.normal(size=(4000, 3))
    truth = np.array([CHANCE.choice(3, p=row) for row in softmax(honest, axis=1)])
    assert metrics.temperature(honest * 3, truth) == pytest.approx(3, rel=0.15)


def test_the_calibration_error_is_the_distance_to_what_happens():
    chances = np.tile([0.9, 0.1], (1000, 1))
    right = np.arange(1000) % 10 < 6
    table = metrics.calibration(chances, right)
    assert metrics.calibration_error(table) == pytest.approx(0.3)


def test_the_confusion_table_counts_each_mistake():
    table = metrics.confusion(np.array([0, 0, 1]), np.array([0, 1, 1]), 2)
    assert table.tolist() == [[1, 1], [0, 1]]


def test_macro_f1_does_not_count_answers_that_no_pod_could_have():
    truth, answer = np.array([0, 0, 1, 1]), np.array([0, 0, 1, 5])
    assert metrics.macro_f1(truth, answer) == pytest.approx((1 + 2 / 3) / 2)


def test_the_limit_is_the_lowest_that_keeps_the_promise():
    said = np.linspace(0.5, 1, 200)
    truth = (CHANCE.random(200) > said).astype(np.int64)
    truth[:100] = 1
    chances = np.column_stack([said, 1 - said])
    limit = threshold(chances, truth)
    right = truth == 0
    assert right[said >= limit].mean() >= RIGHT_WHEN_SURE
    assert all(right[said >= lower].mean() < RIGHT_WHEN_SURE for lower in said[said < limit])


def test_without_a_limit_that_keeps_the_promise_it_is_never_sure():
    chances = np.tile([0.9, 0.1], (50, 1))
    assert threshold(chances, np.ones(50, dtype=np.int64)) == 1


def test_a_stranger_that_is_refused_is_never_a_failure():
    answers = np.array(["something_else", "Ready", "Ready", "pod"])
    sure = np.array([True, True, False, True])
    found = measures.of_strangers("cats", answers, sure, without_floor=np.full(4, "Ready"))
    assert (found["photos"], found["refused"], found["sure_of_a_stage"]) == (4, 0.25, 0.5)
    assert found["refused_without_floor"] == 0


def test_a_photo_with_weak_signs_of_every_stage_is_not_a_pod():
    chance = np.random.default_rng(1)
    truth = np.arange(1200) % 6
    scores = chance.normal(0, 0.3, (1200, 6))
    scores[np.arange(1200), truth] += chance.uniform(3, 5, 1200)
    settings = verdict.tune(scores, truth)
    weak, strong = [0.4, 0.2, 0.3, 0.9, 0.1, 0.5], [0.4, 0.2, 0.3, 4.5, 0.1, 0.5]
    said = settings.chances(np.array([weak, strong])).argmax(axis=1)
    assert [ANSWERS[one] for one in said] == [SOMETHING_ELSE, "young"]
    refused = settings.chances(scores[truth < 5]).argmax(axis=1) == 5
    assert refused.mean() == pytest.approx(verdict.WEAKEST_PODS, abs=0.002)


def test_no_machine_takes_part_in_the_verdict_on_its_own_pods(monkeypatch):
    machines = np.repeat([f"machine {i}" for i in range(20)], 10)
    truth = np.tile(np.arange(5), 40)
    # The first score says which pod it is, so that what each verdict was tuned with can be followed.
    scores = np.column_stack([np.arange(200.0), np.zeros((200, 5))])
    used = []

    def tune(known, _):
        used.append(set(known[:, 0].astype(int)))
        return Settings("", floor=0, temperature=1, sure_from=0)

    monkeypatch.setattr(verdict, "tune", tune)
    rows = pd.DataFrame({"device": machines, "stage": truth})
    assert verdict.tune_across_devices(scores, truth, rows).sure.all()
    assert len(used) == FOLDS
    judged = [set(range(200)) - known for known in used]
    assert sorted(pod for pods in judged for pod in pods) == list(range(200))
    for known, new in zip(used, judged, strict=True):
        assert not set(machines[list(known)]) & set(machines[list(new)])
