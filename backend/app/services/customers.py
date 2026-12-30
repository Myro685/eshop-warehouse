"""Zákazníci. Nemažou se, protože se ke svým objednávkám vracejí s reklamacemi."""

from dataclasses import dataclass

from app.db.models import Customer
from app.db.repositories.customers import CustomerRepository
from app.services.base import Service
from app.services.errors import NotFoundError, RuleViolationError


@dataclass(frozen=True)
class CustomerData:
    name: str
    email: str
    phone: str
    address: str
    active: bool = True


class CustomerService(Service):
    def __init__(self, session, clock):
        super().__init__(session, clock)
        self.customers = CustomerRepository(session)

    def list_customers(
        self, search: str | None = None, include_inactive: bool = False
    ) -> list[Customer]:
        return self.customers.list_customers(search, include_inactive)

    def get(self, customer_id: int) -> Customer:
        customer = self.customers.get(customer_id)
        if customer is None:
            raise NotFoundError("Zákazník neexistuje.")
        return customer

    def create(self, data: CustomerData) -> Customer:
        self._ensure_email_is_free(data.email)
        customer = Customer(**vars(data))
        self.customers.add(customer)
        self.commit()
        return customer

    def update(self, customer_id: int, data: CustomerData) -> Customer:
        customer = self.get(customer_id)
        self._ensure_email_is_free(data.email, except_id=customer_id)
        for field, value in vars(data).items():
            setattr(customer, field, value)
        self.commit()
        return customer

    def _ensure_email_is_free(self, email: str, except_id: int | None = None) -> None:
        existing = self.customers.by_email(email)
        if existing and existing.id != except_id:
            raise RuleViolationError(f"E-mail {email} už má zákazník {existing.name}.")
