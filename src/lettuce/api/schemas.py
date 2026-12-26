"""The shapes that go in and out."""

from datetime import UTC, datetime
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, Field

from lettuce.api.storage import PodReading

StageKey = Literal["empty_pod", "pod", "germination", "young", "Ready"]
Answer = Literal["empty_pod", "pod", "germination", "young", "Ready", "something_else"]
Share = Annotated[float, Field(ge=0, le=1)]


def _in_utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


class BoxIn(BaseModel):
    """The centre and the size of a pod, as fractions of the photo."""

    x: Share
    y: Share
    width: Annotated[float, Field(gt=0, le=1)]
    height: Annotated[float, Field(gt=0, le=1)]


class ReadingOut(BaseModel):
    """`id` is null when the reading was not kept."""

    id: int | None
    label: Answer
    confidence: Share
    sure: bool
    probabilities: dict[str, float]
    model: str
    corrected: StageKey | None

    @classmethod
    def of(cls, row: PodReading) -> Self:
        return cls.model_validate(row, from_attributes=True)


class TrayOut(BaseModel):
    id: int | None
    readings: list[ReadingOut]


class HistoryRow(ReadingOut):
    id: int
    tray_id: int
    created_at: Annotated[datetime, AfterValidator(_in_utc)]
    image_filename: str | None
    image_sha256: str
    image_width: int
    image_height: int
    box: BoxIn

    @classmethod
    def of(cls, row: PodReading) -> Self:
        return cls(
            **ReadingOut.of(row).model_dump(),
            tray_id=row.tray_id,
            created_at=row.tray.created_at,
            image_filename=row.tray.filename,
            image_sha256=row.tray.sha256,
            image_width=row.tray.width,
            image_height=row.tray.height,
            box=BoxIn(x=row.x, y=row.y, width=row.box_width, height=row.box_height),
        )


class Correction(BaseModel):
    stage: StageKey | None
