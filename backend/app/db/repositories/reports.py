"""Souhrnné dotazy pro přehledy."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Category, Order, OrderItem, OrderStatus, product_category

AMOUNT = func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0)
PIECES = func.coalesce(func.sum(OrderItem.quantity), 0)


class ReportRepository:
    def __init__(self, session: Session):
        self.session = session

    def turnover_total(self, start: datetime, end: datetime) -> tuple[Decimal, int, int]:
        """Obrat, počet kusů a počet objednávek odeslaných v období."""
        query = (
            select(AMOUNT, PIECES, func.count(func.distinct(Order.id)))
            .select_from(OrderItem)
            .join(Order, Order.id == OrderItem.order_id)
            .where(*self._shipped_between(start, end))
        )
        amount, pieces, orders = self.session.execute(query).one()
        return Decimal(amount), int(pieces), int(orders)

    def turnover_by_category(
        self, start: datetime, end: datetime
    ) -> list[tuple[int | None, str | None, Decimal, int]]:
        """Obrat po kategoriích. Produkt ve dvou kategoriích se započte do obou.

        Produkty bez kategorie jsou v řádku s prázdným id.
        """
        query = (
            select(Category.id, Category.name, AMOUNT.label("amount"), PIECES)
            .select_from(OrderItem)
            .join(Order, Order.id == OrderItem.order_id)
            .outerjoin(product_category, product_category.c.product_id == OrderItem.product_id)
            .outerjoin(Category, Category.id == product_category.c.category_id)
            .where(*self._shipped_between(start, end))
            .group_by(Category.id, Category.name)
            .order_by(AMOUNT.desc(), Category.name)
        )
        return [
            (category_id, name, Decimal(amount), int(pieces))
            for category_id, name, amount, pieces in self.session.execute(query)
        ]

    @staticmethod
    def _shipped_between(start: datetime, end: datetime):
        return (
            Order.status == OrderStatus.SHIPPED,
            Order.shipped_at >= start,
            Order.shipped_at < end,
        )
