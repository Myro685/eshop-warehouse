"""Přehledy."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import ServicesDep
from app.api.schemas import TurnoverOut

router = APIRouter(prefix="/reports", tags=["Přehledy"])


@router.get("/turnover", response_model=TurnoverOut, summary="Obrat po kategoriích za měsíc")
def turnover(
    services: ServicesDep,
    year: Annotated[int, Query(ge=2000, le=2100)],
    month: Annotated[int, Query(ge=1, le=12)],
):
    return services.reports.turnover(year, month)
