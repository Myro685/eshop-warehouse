"""Objednávky a jejich průběh."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import PathId, QueryId, ServicesDep
from app.api.schemas import (
    CancelIn,
    ErrorOut,
    OrderIn,
    OrderItemsIn,
    OrderLineIn,
    OrderOut,
    OrderSummary,
    Page,
    PickingPlanOut,
    ShipIn,
)
from app.services.orders import OrderLine
from app.services.rules import Pick
from app.services.types import OrderStatus

router = APIRouter(prefix="/orders", tags=["Objednávky"])

CONFLICT = {409: {"model": ErrorOut, "description": "Porušené pravidlo nebo málo zboží"}}


@router.get("", response_model=Page[OrderSummary])
def list_orders(
    services: ServicesDep,
    status: Annotated[list[OrderStatus] | None, Query()] = None,
    customer_id: QueryId = None,
    product_id: QueryId = None,
    search: str | None = None,
    limit: Annotated[int, Query(ge=1, le=1000)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    orders, total = services.orders.list_orders(
        statuses=status,
        customer_id=customer_id,
        product_id=product_id,
        search=search,
        limit=limit,
        offset=offset,
    )
    return {"items": orders, "total": total}


@router.post("", response_model=OrderOut, status_code=201, responses=CONFLICT)
def create_order(data: OrderIn, services: ServicesDep):
    return services.orders.create(data.customer_id, _lines(data.items), data.note)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: PathId, services: ServicesDep):
    return services.orders.get(order_id)


@router.put("/{order_id}/items", response_model=OrderOut, responses=CONFLICT)
def change_items(order_id: PathId, data: OrderItemsIn, services: ServicesDep):
    return services.orders.change_items(order_id, _lines(data.items), data.reason)


@router.post("/{order_id}/pay", response_model=OrderOut, responses=CONFLICT)
def pay(order_id: PathId, services: ServicesDep):
    return services.orders.pay(order_id)


@router.post("/{order_id}/settle", response_model=OrderOut, responses=CONFLICT)
def settle(order_id: PathId, services: ServicesDep):
    """Doplatek dorazil nebo přeplatek je vrácený."""
    return services.orders.settle(order_id)


@router.post("/{order_id}/cancel", response_model=OrderOut, responses=CONFLICT)
def cancel(order_id: PathId, data: CancelIn, services: ServicesDep):
    return services.orders.cancel(order_id, data.reason)


@router.get("/{order_id}/picking-plan", response_model=PickingPlanOut, responses=CONFLICT)
def picking_plan(order_id: PathId, services: ServicesDep):
    """Návrh, ze kterého skladu co vzít."""
    return PickingPlanOut.build(services.orders.picking_plan(order_id))


@router.post("/{order_id}/ship", response_model=OrderOut, responses=CONFLICT)
def ship(order_id: PathId, data: ShipIn, services: ServicesDep):
    picks = None
    if data.picks is not None:
        picks = [Pick(p.product_id, p.warehouse_id, p.quantity) for p in data.picks]
    return services.orders.ship(order_id, picks)


def _lines(items: list[OrderLineIn]) -> list[OrderLine]:
    return [OrderLine(item.product_id, item.quantity, item.unit_price) for item in items]
