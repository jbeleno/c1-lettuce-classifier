import pytest
from conftest import as_file

from lettuce import cli
from lettuce.api import app


@pytest.fixture(autouse=True)
def colours(monkeypatch, pods):
    monkeypatch.setattr(cli, "reader", lambda: pods)


def test_it_reads_photos_from_the_terminal(tray_photo, tmp_path, capsys):
    pod, lid = tmp_path / "pod.jpg", tmp_path / "lid.jpg"
    pod.write_bytes(as_file(tray_photo.crop((20, 20, 79, 79))))
    lid.write_bytes(as_file(tray_photo.crop((80, 0, 119, 99))))
    assert cli.main(["read", str(pod), str(lid)]) == 0
    first, second = capsys.readouterr().out.splitlines()
    assert first.endswith("Ready (90%)")
    assert second.endswith("Not a lettuce pod (90%)")


def test_a_photo_that_fails_does_not_stop_the_rest(tray_photo, tmp_path, capsys):
    pod = tmp_path / "pod.jpg"
    pod.write_bytes(as_file(tray_photo.crop((20, 20, 79, 79))))
    (tmp_path / "notes.txt").write_text("hello")
    names = [str(tmp_path / name) for name in ("missing.jpg", "notes.txt", "pod.jpg")]
    assert cli.main(["read", *names]) == 1
    answer = capsys.readouterr()
    assert "Ready" in answer.out
    assert len(answer.err.splitlines()) == 2


def test_serving_without_the_page_says_how_to_build_it(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(app, "PAGE", tmp_path)
    assert cli.main(["serve"]) == 1
    assert "make demo" in capsys.readouterr().err


def test_it_only_listens_to_this_computer(monkeypatch, tmp_path):
    (tmp_path / "index.html").touch()
    monkeypatch.setattr(app, "PAGE", tmp_path)
    monkeypatch.setattr(app, "create_site", lambda: "site")
    asked = {}
    monkeypatch.setattr("uvicorn.run", lambda site, **options: asked.update(options, site=site))
    assert cli.main(["serve", "--port", "8123"]) == 0
    assert (asked["site"], asked["host"], asked["port"]) == ("site", "127.0.0.1", 8123)
