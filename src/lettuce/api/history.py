"""What has been read so far, newest first, on screen or as a file."""

import csv
from collections.abc import Sequence
from io import StringIO
from typing import Annotated, Final

from fastapi import APIRouter, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from lettuce.api.dependencies import Database
from lettuce.api.schemas import Answer, HistoryRow
from lettuce.api.storage import LARGEST_ID, PodReading

router = APIRouter(prefix="/history")
COLUMNS: Final = (
    "id",
    "tray_id",
    "created_at",
    "image_filename",
    "image_sha256",
    "x",
    "y",
    "width",
    "height",
    "label",
    "confidence",
    "sure",
    "corrected",
    "model",
)


def _find(
    database: Session,
    label: Answer | None,
    corrected: bool | None,
    *,
    before: int | None = None,
    limit: int | None = None,
) -> list[HistoryRow]:
    query = select(PodReading).options(joinedload(PodReading.tray)).order_by(PodReading.id.desc())
    if label:
        query = query.where(PodReading.label == label)
    if corrected is not None:
        has_one = PodReading.corrected.is_not(None)
        query = query.where(has_one if corrected else ~has_one)
    if before is not None:
        query = query.where(PodReading.id < before)
    return [HistoryRow.of(row) for row in database.scalars(query.limit(limit))]


@router.get("")
def list_readings(
    database: Database,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    before: Annotated[
        int | None, Query(le=LARGEST_ID, description="Only readings older than this id")
    ] = None,
    label: Answer | None = None,
    corrected: bool | None = None,
) -> list[HistoryRow]:
    return _find(database, label, corrected, before=before, limit=limit)


def _safe(value: object) -> object:
    """A file name that starts like a formula must not run when a spreadsheet opens the file."""
    return f"'{value}" if isinstance(value, str) and value[:1] in "=+-@\t\r" else value


def _as_csv(rows: Sequence[HistoryRow]) -> str:
    text = StringIO()
    table = csv.writer(text)
    table.writerow(COLUMNS)
    for row in rows:
        values = row.model_dump(mode="json") | row.box.model_dump()
        table.writerow([_safe(values[column]) for column in COLUMNS])
    return text.getvalue()


@router.get(".csv", response_class=Response)
def download(
    database: Database, label: Answer | None = None, corrected: bool | None = None
) -> Response:
    headers = {"Content-Disposition": 'attachment; filename="readings.csv"'}
    return Response(
        _as_csv(_find(database, label, corrected)), media_type="text/csv", headers=headers
    )
