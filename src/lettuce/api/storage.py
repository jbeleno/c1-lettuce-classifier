"""What was read, where on which photo, and what a person said it really was.

The photos themselves are never stored.
"""

import os
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import JSON, DateTime, Engine, ForeignKey, String, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.pool import StaticPool

DEFAULT: Final = "sqlite:///history.sqlite"
LARGEST_ID: Final = 2**31 - 1
"""What fits in an id of PostgreSQL."""


class Base(DeclarativeBase):
    pass


class Tray(Base):
    """One uploaded photo."""

    __tablename__ = "trays"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    sha256: Mapped[str] = mapped_column(String(64))
    filename: Mapped[str | None] = mapped_column(String(255))
    width: Mapped[int]
    height: Mapped[int]
    readings: Mapped[list["PodReading"]] = relationship(
        back_populates="tray", cascade="all, delete-orphan", order_by="PodReading.id"
    )


class PodReading(Base):
    """What the network said about one pod of that photo."""

    __tablename__ = "readings"

    id: Mapped[int] = mapped_column(primary_key=True)
    tray_id: Mapped[int] = mapped_column(ForeignKey("trays.id", ondelete="CASCADE"), index=True)
    x: Mapped[float]
    y: Mapped[float]
    box_width: Mapped[float]
    box_height: Mapped[float]
    model: Mapped[str] = mapped_column(String(64))
    label: Mapped[str] = mapped_column(String(32), index=True)
    confidence: Mapped[float]
    sure: Mapped[bool]
    probabilities: Mapped[dict[str, float]] = mapped_column(JSON)
    corrected: Mapped[str | None] = mapped_column(String(32))
    tray: Mapped[Tray] = relationship(back_populates="readings")


def open_database(url: str | None = None) -> Engine:
    url = url or os.environ.get("DATABASE_URL", DEFAULT)
    if not url.startswith("sqlite"):
        engine = create_engine(url)
    else:
        shared = {"poolclass": StaticPool} if ":memory:" in url else {}
        engine = create_engine(url, connect_args={"check_same_thread": False}, **shared)
        event.listen(engine, "connect", lambda link, _: link.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    return engine
