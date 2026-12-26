"""lettuce serve · lettuce read photo.jpg"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from lettuce.image import UnreadablePhotoError, open_photo
from lettuce.model import reader
from lettuce.stages import STAGES

NAMES = {stage.key: stage.name for stage in STAGES}


def _read(paths: Sequence[Path]) -> int:
    failed = 0
    for path in paths:
        try:
            (answer,) = reader().read([open_photo(path.read_bytes())])
        except (OSError, UnreadablePhotoError) as error:
            print(f"{path}: {error}", file=sys.stderr)
            failed = 1
            continue
        doubt = "" if answer.sure else ", not sure"
        name = NAMES.get(answer.label, "Not a lettuce pod")
        print(f"{path}: {name} ({answer.confidence:.0%}{doubt})")
    return failed


def _serve(port: int) -> int:
    import uvicorn

    from lettuce.api.app import PAGE, create_site

    if not (PAGE / "index.html").exists():
        print("The page is not built yet: run `make demo` instead.", file=sys.stderr)
        return 1
    print(f"Open http://localhost:{port} — Ctrl+C to stop")
    uvicorn.run(create_site(), host="127.0.0.1", port=port, log_level="warning")
    return 0


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lettuce", description="Reads the stage of lettuce pods.")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="open the page on this computer")
    serve.add_argument("--port", type=int, default=8000)
    read = commands.add_parser("read", help="read photos that show one pod each")
    read.add_argument("photos", type=Path, nargs="+")
    options = parser.parse_args(arguments)
    return _serve(options.port) if options.command == "serve" else _read(options.photos)
