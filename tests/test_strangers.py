import hashlib
from urllib.error import URLError

from lettuce.training.strangers import Stranger, download, listed


def stranger(content: bytes, page: str) -> Stranger:
    return Stranger("cats", "Cats", "Ann", "CC0", page, page, hashlib.sha256(content).hexdigest())


def test_only_the_photos_that_were_measured_are_used(tmp_path):
    good, changed, gone = (stranger(name.encode(), name) for name in ("good", "changed", "gone"))
    notes: list[str] = []
    asked: list[str] = []

    def fetch(url):
        asked.append(url)
        if url == "gone":
            raise URLError("no")
        return b"good" if url == "good" else b"another photo"

    options = {"fetch": fetch, "say": notes.append, "pause": 0}
    found = download(tmp_path, [good, changed, gone], **options)
    assert [one.page for one, _ in found] == ["good"]
    assert ["changed" in notes[0], "gone" in notes[1]] == [True, True]

    download(tmp_path, [good], **options)
    assert asked.count("good") == 1


def test_every_photo_of_the_list_says_its_author_and_a_free_licence():
    photos = listed()
    assert len(photos) > 150
    assert len({photo.sha256 for photo in photos}) == len(photos)
    for photo in photos:
        assert photo.author
        assert photo.licence.startswith(("CC BY", "CC0", "Public domain"))
        assert photo.page.startswith("https://commons.wikimedia.org/")
