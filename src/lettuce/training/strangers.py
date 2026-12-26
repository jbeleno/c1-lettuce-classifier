"""Free photos of other things, to see what the reader does with a photo that is not a pod.

Only the list is in the repository: the author, the licence and the fingerprint of each photo.
"""

import csv
import hashlib
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Final
from urllib.error import URLError
from urllib.request import Request, urlopen

LIST: Final = Path(__file__).with_name("strangers.csv")
WHO: Final = {"User-Agent": "photo-evaluation-dataset/1.0 (research)"}
PAUSE: Final = 1.5


@dataclass(frozen=True)
class Stranger:
    kind: str
    category: str
    author: str
    licence: str
    page: str
    url: str
    sha256: str

    @property
    def filename(self) -> str:
        return f"{self.sha256[:16]}.jpg"


def listed() -> list[Stranger]:
    with LIST.open(encoding="utf-8", newline="") as file:
        return [Stranger(**row) for row in csv.DictReader(file)]


def _fetch(url: str) -> bytes:
    with urlopen(Request(url, headers=WHO), timeout=60) as answer:
        content: bytes = answer.read()
    return content


def download(
    into: Path,
    strangers: list[Stranger],
    fetch: Callable[[str], bytes] = _fetch,
    say: Callable[[str], None] = print,
    pause: float = PAUSE,
) -> list[tuple[Stranger, Path]]:
    """Keeps only the photos that are still the ones that were measured."""
    into.mkdir(parents=True, exist_ok=True)
    found = []
    for stranger in strangers:
        path = into / stranger.filename
        if not path.exists():
            try:
                content = fetch(stranger.url)
            except (URLError, TimeoutError) as error:
                say(f"  left out, {error}: {stranger.page}")
                continue
            finally:
                time.sleep(pause)
            if hashlib.sha256(content).hexdigest() != stranger.sha256:
                say(f"  left out, the photo has changed: {stranger.page}")
                continue
            path.write_bytes(content)
        found.append((stranger, path))
    return found
