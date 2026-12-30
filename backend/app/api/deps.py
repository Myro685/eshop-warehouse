"""Předání služeb do endpointů."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Path, Query

from app.services.provider import Services, open_services


def get_services() -> Iterator[Services]:
    with open_services() as services:
        yield services


ServicesDep = Annotated[Services, Depends(get_services)]
PathId = Annotated[int, Path(ge=1, le=2_147_483_647)]
QueryId = Annotated[int | None, Query(ge=1, le=2_147_483_647)]
