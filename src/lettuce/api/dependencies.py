"""What the endpoints need, taken from the application they belong to."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from lettuce.model import Reader


def _session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        yield session


def _reader(request: Request) -> Reader:
    reader: Reader = request.app.state.reader
    return reader


Database = Annotated[Session, Depends(_session)]
Pods = Annotated[Reader, Depends(_reader)]
