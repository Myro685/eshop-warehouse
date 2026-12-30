"""Sestavení služeb. Jediné místo, kde se služby spojují s databází.

API si odtud bere hotové služby, takže o databázi nic neví.
"""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.db.session import SessionFactory
from app.services.catalog import CatalogService
from app.services.customers import CustomerService
from app.services.orders import OrderService
from app.services.reports import ReportService
from app.services.stock import StockService


def system_clock() -> datetime:
    return datetime.now(UTC)


class Services:
    """Všechny služby nad jedním připojením k databázi."""

    def __init__(self, session: Session, clock: Callable[[], datetime] = system_clock):
        self.catalog = CatalogService(session, clock)
        self.stock = StockService(session, clock)
        self.customers = CustomerService(session, clock)
        self.orders = OrderService(session, clock, self.stock)
        self.reports = ReportService(session, clock)


@contextmanager
def open_services(clock: Callable[[], datetime] = system_clock) -> Iterator[Services]:
    """Otevře připojení na dobu jednoho požadavku. Co nikdo nepotvrdil, se zahodí."""
    with SessionFactory() as session:
        yield Services(session, clock)
