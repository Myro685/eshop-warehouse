"""Sklady a pohyby zásob. Pohyby jdou jen číst, vznikají příjmem, přesunem, inventurou a výdejem."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import QueryId, ServicesDep
from app.api.schemas import (
    MovementOut,
    Page,
    ReceiptIn,
    StocktakeIn,
    StocktakeOut,
    TransferIn,
    WarehouseOut,
)
from app.services.stock import StockLine
from app.services.types import MovementType

router = APIRouter(tags=["Sklad"])


@router.get("/warehouses", response_model=list[WarehouseOut])
def list_warehouses(services: ServicesDep):
    return services.stock.list_warehouses()


@router.post("/stock/receipts", status_code=204, summary="Příjem zboží")
def receive(data: ReceiptIn, services: ServicesDep) -> None:
    services.stock.receive(data.warehouse_id, _lines(data), data.note)


@router.post("/stock/transfers", status_code=204, summary="Přesun mezi sklady")
def transfer(data: TransferIn, services: ServicesDep) -> None:
    services.stock.transfer(data.from_warehouse_id, data.to_warehouse_id, _lines(data), data.note)


@router.post("/stock/stocktakes", response_model=StocktakeOut, summary="Inventura")
def stocktake(data: StocktakeIn, services: ServicesDep):
    differences = services.stock.stocktake(data.warehouse_id, _lines(data), data.note)
    return StocktakeOut(checked=len(data.lines), differences=differences)


@router.get("/stock/movements", response_model=Page[MovementOut], summary="Historie pohybů")
def list_movements(
    services: ServicesDep,
    product_id: QueryId = None,
    warehouse_id: QueryId = None,
    order_id: QueryId = None,
    type: MovementType | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    movements, total = services.stock.list_movements(
        product_id=product_id,
        warehouse_id=warehouse_id,
        order_id=order_id,
        type=type,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return {"items": movements, "total": total}


def _lines(data: ReceiptIn | TransferIn | StocktakeIn) -> list[StockLine]:
    return [StockLine(line.product_id, line.quantity) for line in data.lines]
