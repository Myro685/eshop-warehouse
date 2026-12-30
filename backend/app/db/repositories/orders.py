"""Dotazy na objednávky."""

import re

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db.models import Customer, Order, OrderItem, OrderStatus
from app.db.repositories.search import matches


class OrderRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, order: Order) -> None:
        self.session.add(order)

    def get(self, order_id: int) -> Order | None:
        return self.session.get(Order, order_id)

    def lock(self, order_id: int) -> Order | None:
        """Zamkne objednávku, aby ji dva lidé nezměnili nebo neodeslali zároveň."""
        return self.session.scalar(
            select(Order)
            .where(Order.id == order_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def list_orders(
        self,
        statuses: list[OrderStatus] | None = None,
        customer_id: int | None = None,
        product_id: int | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Order], int]:
        """Objednávky od nejnovější a jejich celkový počet."""
        conditions = []
        if statuses:
            conditions.append(Order.status.in_(statuses))
        if customer_id is not None:
            conditions.append(Order.customer_id == customer_id)
        if product_id is not None:
            conditions.append(Order.items.any(OrderItem.product_id == product_id))
        if search:
            # "OBJ-00012", "obj 12" i samotné "12" najde objednávku číslo 12
            number = re.fullmatch(r"(?:obj)?[\s-]*0*(\d{1,9})", search.strip(), re.IGNORECASE)
            customer_matches = Order.customer.has(matches(search, Customer.name, Customer.email))
            conditions.append(
                or_(Order.id == int(number[1]), customer_matches) if number else customer_matches
            )

        total = self.session.scalar(select(func.count(Order.id)).where(*conditions)) or 0
        query = (
            select(Order)
            .where(*conditions)
            .options(joinedload(Order.customer), selectinload(Order.items))
            .order_by(Order.created_at.desc(), Order.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.scalars(query)), total
