"""Read the pods of a photo, and say what a pod really was."""

import hashlib
import json
from collections.abc import Sequence
from threading import BoundedSemaphore
from typing import Annotated, Final

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path, UploadFile
from pydantic import TypeAdapter, ValidationError

from lettuce.api.dependencies import Database, Pods
from lettuce.api.schemas import BoxIn, Correction, ReadingOut, TrayOut
from lettuce.api.storage import LARGEST_ID, PodReading, Tray
from lettuce.boxes import Box, cut
from lettuce.image import UnreadablePhotoError, open_photo

router = APIRouter()
MOST_BYTES: Final = 15 * 1024 * 1024
MOST_PODS: Final = 100
# A photo of 50 million pixels takes some 400 MB while it is open. The rest wait for their turn.
OPEN_AT_ONCE: Final = 2
TURNS: Final = BoundedSemaphore(OPEN_AT_ONCE)
WHOLE: Final = BoxIn(x=0.5, y=0.5, width=1, height=1)
BOXES: Final = TypeAdapter(list[BoxIn])
ReadingId = Annotated[int, Path(le=LARGEST_ID)]


def _boxes(boxes: Annotated[str, Form(description="JSON list of boxes")]) -> list[BoxIn]:
    try:
        wanted = BOXES.validate_python(json.loads(boxes))
    except (json.JSONDecodeError, ValidationError) as error:
        raise HTTPException(422, "boxes must be a list of {x, y, width, height}") from error
    if not 1 <= len(wanted) <= MOST_PODS:
        raise HTTPException(422, f"send between 1 and {MOST_PODS} boxes")
    return wanted


def _read(photo: UploadFile, boxes: Sequence[BoxIn], pods: Pods) -> Tray:
    with TURNS:
        return _read_now(photo, boxes, pods)


def _read_now(photo: UploadFile, boxes: Sequence[BoxIn], pods: Pods) -> Tray:
    content = photo.file.read(MOST_BYTES + 1)
    if len(content) > MOST_BYTES:
        raise HTTPException(413, "the photo is larger than 15 MB")
    try:
        image = open_photo(content)
    except UnreadablePhotoError as error:
        raise HTTPException(400, str(error)) from error
    answers = pods.read([cut(image, Box(b.x, b.y, b.width, b.height)) for b in boxes])
    return Tray(
        sha256=hashlib.sha256(content).hexdigest(),
        filename=(photo.filename or "").replace("\0", "")[:255] or None,
        width=image.width,
        height=image.height,
        readings=[
            PodReading(
                x=box.x,
                y=box.y,
                box_width=box.width,
                box_height=box.height,
                model=pods.settings.name,
                label=answer.label,
                confidence=answer.confidence,
                sure=answer.sure,
                probabilities=dict(answer.probabilities),
            )
            for box, answer in zip(boxes, answers, strict=True)
        ],
    )


def _keep(tray: Tray, database: Database) -> None:
    database.add(tray)
    database.commit()


@router.post("/predict")
def predict(file: Annotated[UploadFile, File()], database: Database, pods: Pods) -> ReadingOut:
    """Reads a photo that shows a single pod."""
    tray = _read(file, [WHOLE], pods)
    _keep(tray, database)
    return ReadingOut.of(tray.readings[0])


@router.post("/trays")
def read_tray(
    file: Annotated[UploadFile, File()],
    boxes: Annotated[list[BoxIn], Depends(_boxes)],
    database: Database,
    pods: Pods,
    keep: Annotated[bool, Form(description="Whether to add it to the history")] = True,
) -> TrayOut:
    """Reads the pods that are marked on the photo of a tray, in the same order."""
    tray = _read(file, boxes, pods)
    if keep:
        _keep(tray, database)
    return TrayOut(id=tray.id, readings=[ReadingOut.of(row) for row in tray.readings])


def _kept(reading: ReadingId, database: Database) -> PodReading:
    row = database.get(PodReading, reading)
    if row is None:
        raise HTTPException(404, "there is no such reading")
    return row


Kept = Annotated[PodReading, Depends(_kept)]


@router.patch("/readings/{reading}")
def correct(row: Kept, correction: Correction, database: Database) -> ReadingOut:
    """Keeps what the pod really was. Send null to take it back."""
    row.corrected = correction.stage
    database.commit()
    return ReadingOut.of(row)


@router.delete("/readings/{reading}", status_code=204)
def take_out(row: Kept, database: Database) -> None:
    """Takes out of the history a reading of a place where there was no pod."""
    tray = row.tray
    tray.readings.remove(row)
    if not tray.readings:
        database.delete(tray)
    database.commit()
