import csv
import hashlib
import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from io import StringIO

import pytest
from conftest import as_file
from fastapi.testclient import TestClient
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from lettuce.api import readings
from lettuce.api.app import create_site
from lettuce.api.limits import LARGEST
from lettuce.api.storage import Tray

LEFT = {"x": 0.25, "y": 0.5, "width": 0.2, "height": 0.4}
RIGHT = {"x": 0.75, "y": 0.5, "width": 0.2, "height": 0.4}


@pytest.fixture
def site(pods, tmp_path):
    page = tmp_path / "dist"
    (page / "assets").mkdir(parents=True)
    (page / "samples").mkdir()
    (page / "index.html").write_text("<title>Lettuce</title>")
    return create_site("sqlite:///:memory:", pods, page)


@pytest.fixture
def client(site):
    with TestClient(site, base_url="http://localhost") as client:
        yield client


def send(client, photo, boxes=(LEFT, RIGHT), name="tray.jpg", **form):
    data = {"boxes": json.dumps(boxes), **form}
    return client.post("/api/trays", files={"file": (name, as_file(photo))}, data=data)


def test_each_box_is_read_in_its_order(client, tray_photo):
    answer = send(client, tray_photo).json()
    assert [r["label"] for r in answer["readings"]] == ["Ready", "pod"]
    reversed_order = send(client, tray_photo, (RIGHT, LEFT)).json()
    assert [r["label"] for r in reversed_order["readings"]] == ["pod", "Ready"]


def test_many_photos_at_once_wait_for_their_turn(client, tray_photo, pods, monkeypatch):
    is_open, most = [], []
    open_photo, read = readings.open_photo, pods.read

    def slow_open(content):
        is_open.append(content)
        most.append(len(is_open))
        time.sleep(0.02)
        return open_photo(content)

    def last_read(crops):
        answers = read(crops)
        is_open.pop()
        return answers

    monkeypatch.setattr(readings, "open_photo", slow_open)
    monkeypatch.setattr(pods, "read", last_read)
    with ThreadPoolExecutor(8) as people:
        answers = list(people.map(lambda _: send(client, tray_photo, keep="false"), range(8)))
    assert [answer.status_code for answer in answers] == [200] * 8
    assert max(most) == readings.OPEN_AT_ONCE


def test_a_photo_of_one_pod_needs_no_box(client, tray_photo):
    answer = client.post("/api/predict", files={"file": as_file(tray_photo.crop((20, 20, 79, 79)))})
    assert answer.status_code == 200
    body = answer.json()
    assert (body["label"], body["confidence"], body["sure"]) == ("Ready", 0.9, True)
    assert sum(body["probabilities"].values()) == pytest.approx(1)


def test_the_history_tells_what_was_read_and_where(client, tray_photo):
    send(client, tray_photo)
    newest, oldest = client.get("/api/history").json()
    assert oldest["image_sha256"] == hashlib.sha256(as_file(tray_photo)).hexdigest()
    assert (newest["label"], oldest["label"]) == ("pod", "Ready")
    assert newest["tray_id"] == oldest["tray_id"]
    assert oldest["box"] == LEFT
    assert oldest["image_filename"] == "tray.jpg"
    assert (oldest["image_width"], oldest["image_height"]) == (200, 100)
    assert oldest["created_at"].endswith("Z")


def test_the_history_can_be_filtered_and_read_by_pages(client, tray_photo):
    for _ in range(3):
        send(client, tray_photo)
    ready = client.get("/api/history", params={"label": "Ready"}).json()
    assert [row["label"] for row in ready] == ["Ready"] * 3
    first = client.get("/api/history", params={"limit": 2}).json()
    rest = client.get("/api/history", params={"before": first[-1]["id"]}).json()
    assert [row["id"] for row in first + rest] == [6, 5, 4, 3, 2, 1]


def test_a_sample_can_be_read_without_leaving_a_trace(client, tray_photo):
    answer = send(client, tray_photo, keep="false").json()
    assert answer["id"] is None
    assert answer["readings"][0]["label"] == "Ready"
    assert client.get("/api/history").json() == []


def test_a_correction_is_kept_and_can_be_taken_back(client, tray_photo):
    reading = send(client, tray_photo).json()["readings"][0]["id"]
    answer = client.patch(f"/api/readings/{reading}", json={"stage": "young"}).json()
    assert (answer["label"], answer["corrected"]) == ("Ready", "young")
    corrected = client.get("/api/history", params={"corrected": True}).json()
    assert [row["id"] for row in corrected] == [reading]
    client.patch(f"/api/readings/{reading}", json={"stage": None})
    assert client.get("/api/history", params={"corrected": True}).json() == []


def test_a_correction_must_be_a_stage_of_a_reading_that_exists(client, tray_photo):
    assert client.patch("/api/readings/9", json={"stage": "young"}).status_code == 404
    reading = send(client, tray_photo).json()["readings"][0]["id"]
    assert client.patch(f"/api/readings/{reading}", json={"stage": "tree"}).status_code == 422


def test_a_reading_can_be_taken_out_and_its_photo_goes_with_the_last_one(
    pods, tmp_path, tray_photo
):
    kept = tmp_path / "history.sqlite"
    site = create_site(f"sqlite:///{kept}", pods, tmp_path)
    with TestClient(site, base_url="http://localhost") as client:
        first, second = (r["id"] for r in send(client, tray_photo).json()["readings"])
        assert client.delete(f"/api/readings/{first}").status_code == 204
        assert [row["id"] for row in client.get("/api/history").json()] == [second]
        assert client.delete(f"/api/readings/{second}").status_code == 204
        assert client.delete(f"/api/readings/{second}").status_code == 404
    with closing(sqlite3.connect(kept)) as database:
        assert database.execute("select count(*) from trays").fetchone() == (0,)


def test_an_id_that_no_database_can_hold_is_turned_away(client):
    beyond = 2**31
    assert client.patch(f"/api/readings/{beyond}", json={"stage": "young"}).status_code == 422
    assert client.get("/api/history", params={"before": beyond}).status_code == 422


def test_a_file_name_loses_what_postgresql_cannot_keep(client, tray_photo):
    head = b'--x\r\ncontent-disposition: form-data; name="file"; filename="a\0b.jpg"\r\n\r\n'
    client.post(
        "/api/predict",
        content=head + as_file(tray_photo) + b"\r\n--x--\r\n",
        headers={"content-type": "multipart/form-data; boundary=x"},
    )
    assert client.get("/api/history").json()[0]["image_filename"] == "ab.jpg"


def test_the_history_as_a_file(client, tray_photo):
    send(client, tray_photo)
    answer = client.get("/api/history.csv", params={"label": "Ready"})
    assert "attachment" in answer.headers["content-disposition"]
    (row,) = csv.DictReader(StringIO(answer.text))
    assert (row["label"], row["x"], row["corrected"]) == ("Ready", "0.25", "")
    assert row["image_filename"] == "tray.jpg"


@pytest.mark.parametrize("start", "=+-@")
def test_a_file_name_does_not_run_as_a_formula_in_a_spreadsheet(client, tray_photo, start):
    send(client, tray_photo, name=f"{start}cmd|calc.jpg")
    rows = csv.DictReader(StringIO(client.get("/api/history.csv").text))
    assert {row["image_filename"] for row in rows} == {f"'{start}cmd|calc.jpg"}


@pytest.mark.parametrize(
    "boxes", ["", "no", "{}", "[]", '[{"x": 2, "y": 0, "width": 1, "height": 1}]', "[1]"]
)
def test_boxes_that_make_no_sense_are_turned_away(client, tray_photo, boxes):
    answer = client.post("/api/trays", files={"file": as_file(tray_photo)}, data={"boxes": boxes})
    assert answer.status_code == 422


def test_too_many_boxes_are_turned_away(client, tray_photo):
    assert send(client, tray_photo, [LEFT] * 101).status_code == 422


def test_a_file_that_is_not_a_photo_says_so(client):
    answer = client.post("/api/predict", files={"file": b"hello"})
    assert answer.status_code == 400
    assert "not a photo" in answer.json()["detail"]
    assert client.get("/api/history").json() == []


def test_a_photo_that_is_too_large_is_turned_away(client, monkeypatch):
    monkeypatch.setattr(readings, "MOST_BYTES", 10)
    assert client.post("/api/predict", files={"file": b"x" * 11}).status_code == 413


def test_a_huge_body_is_turned_away_before_it_is_read(client):
    huge = {"content-length": str(LARGEST + 1)}
    assert client.post("/api/predict", headers=huge, content=b"").status_code == 413
    assert client.post("/api/predict", content=iter([b"a"])).status_code == 411


def test_other_pages_cannot_use_the_reader(client, site, tray_photo):
    elsewhere = TestClient(site, base_url="http://example.org")
    assert elsewhere.get("/api/history").status_code == 400
    from_other_page = client.post(
        "/api/predict",
        files={"file": as_file(tray_photo)},
        headers={"sec-fetch-site": "cross-site"},
    )
    assert from_other_page.status_code == 403
    kept = send(client, tray_photo).json()["readings"][0]["id"]
    address = f"/api/readings/{kept}"
    assert client.delete(address, headers={"sec-fetch-site": "cross-site"}).status_code == 403


def test_every_address_of_the_page_opens_it(client):
    for path in ("/", "/history", "/trust"):
        assert "<title>Lettuce" in client.get(path).text
    assert client.get("/api/nothing").status_code == 404


def test_the_history_survives_a_restart(pods, tmp_path, tray_photo):
    database = f"sqlite:///{tmp_path / 'history.sqlite'}"
    for _ in range(2):
        with TestClient(
            create_site(database, pods, tmp_path), base_url="http://localhost"
        ) as client:
            send(client, tray_photo)
            kept = client.get("/api/history").json()
    assert len(kept) == 4


def test_it_says_that_it_is_alive(client):
    assert client.get("/api/healthz").json() == {"status": "ok"}


def test_dates_keep_their_time_zone_in_databases_that_have_one():
    ddl = str(CreateTable(Tray.__table__).compile(dialect=postgresql.dialect()))
    assert "created_at TIMESTAMP WITH TIME ZONE" in ddl
