"""Dotazy na sklady, zásoby a pohyby."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.db.models import (
    OPEN_STATUSES,
    MovementType,
    Order,
    OrderItem,
    Product,
    Stock,
    StockMovement,
    Warehouse,
)


@dataclass(frozen=True)
class StockTotals:
    """Součty za jeden produkt přes všechny sklady."""

    on_hand: int  # fyzicky ve skladech
    reserved: int  # v přijatých a ještě neodeslaných objednávkách

    @property
    def available(self) -> int:
        return self.on_hand - self.reserved


class StockRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_warehouses(self) -> list[Warehouse]:
        """Sklady v pořadí, v jakém se z nich expeduje."""
        return list(
            self.session.scalars(select(Warehouse).order_by(Warehouse.pick_priority, Warehouse.id))
        )

    def quantities(self, product_ids: Iterable[int]) -> dict[tuple[int, int], int]:
        """Stav zásob s klíčem (produkt, sklad)."""
        query = select(Stock).where(Stock.product_id.in_(set(product_ids)))
        return {
            (row.product_id, row.warehouse_id): row.quantity for row in self.session.scalars(query)
        }

    def totals(self, product_ids: Iterable[int]) -> dict[int, StockTotals]:
        """Fyzický a rezervovaný stav.

        Obojí v jednom dotazu, aby čísla patřila ke stejnému okamžiku i ve chvíli,
        kdy někdo zrovna expeduje.
        """
        on_hand = (
            select(func.coalesce(func.sum(Stock.quantity), 0))
            .where(Stock.product_id == Product.id)
            .scalar_subquery()
        )
        reserved = (
            select(func.coalesce(func.sum(OrderItem.quantity), 0))
            .join(Order, Order.id == OrderItem.order_id)
            .where(OrderItem.product_id == Product.id, Order.status.in_(OPEN_STATUSES))
            .scalar_subquery()
        )
        query = select(Product.id, on_hand, reserved).where(Product.id.in_(set(product_ids)))
        return {
            product_id: StockTotals(int(hand), int(held))
            for product_id, hand, held in self.session.execute(query)
        }

    def lock(self, keys: Iterable[tuple[int, int]]) -> dict[tuple[int, int], Stock]:
        """Zamkne řádky zásob (produkt, sklad), chybějící nejdřív založí s nulou.

        Zamyká se seřazeně, aby se dva souběžné pohyby nezablokovaly navzájem.
        """
        locked = {}
        for product_id, warehouse_id in sorted(set(keys)):
            self.session.execute(
                insert(Stock)
                .values(product_id=product_id, warehouse_id=warehouse_id, quantity=0)
                .on_conflict_do_nothing()
            )
            locked[product_id, warehouse_id] = self.session.scalars(
                select(Stock)
                .where(Stock.product_id == product_id, Stock.warehouse_id == warehouse_id)
                .with_for_update()
                .execution_options(populate_existing=True)
            ).one()
        return locked

    def add_movement(self, movement: StockMovement) -> None:
        self.session.add(movement)

    def list_movements(
        self,
        product_id: int | None = None,
        warehouse_id: int | None = None,
        order_id: int | None = None,
        type: MovementType | None = None,
        created_from: datetime | None = None,
        created_before: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[StockMovement], int]:
        """Pohyby od nejnovějšího a jejich celkový počet."""
        conditions = []
        if product_id is not None:
            conditions.append(StockMovement.product_id == product_id)
        if warehouse_id is not None:
            conditions.append(StockMovement.warehouse_id == warehouse_id)
        if order_id is not None:
            conditions.append(StockMovement.order_id == order_id)
        if type is not None:
            conditions.append(StockMovement.type == type)
        if created_from is not None:
            conditions.append(StockMovement.created_at >= created_from)
        if created_before is not None:
            conditions.append(StockMovement.created_at < created_before)

        total = self.session.scalar(select(func.count(StockMovement.id)).where(*conditions)) or 0
        query = (
            select(StockMovement)
            .where(*conditions)
            .options(
                joinedload(StockMovement.product),
                joinedload(StockMovement.warehouse),
                joinedload(StockMovement.other_warehouse),
            )
            .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.scalars(query)), total
