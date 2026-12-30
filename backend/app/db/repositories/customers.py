"""Dotazy na zákazníky. Mazání tu záměrně není."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Customer
from app.db.repositories.search import czech_order, matches


class CustomerRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, customer: Customer) -> None:
        self.session.add(customer)

    def get(self, customer_id: int) -> Customer | None:
        return self.session.get(Customer, customer_id)

    def by_email(self, email: str) -> Customer | None:
        return self.session.scalar(
            select(Customer).where(func.lower(Customer.email) == email.lower())
        )

    def list_customers(
        self, search: str | None = None, include_inactive: bool = False
    ) -> list[Customer]:
        query = select(Customer).order_by(czech_order(Customer.name))
        if search:
            query = query.where(matches(search, Customer.name, Customer.email, Customer.phone))
        if not include_inactive:
            query = query.where(Customer.active)
        return list(self.session.scalars(query))
