"""Obrat po kategoriích."""

from dataclasses import dataclass
from decimal import Decimal

from app.db.repositories.reports import ReportRepository
from app.services.base import Service
from app.services.rules import month_bounds


@dataclass(frozen=True)
class CategoryTurnover:
    category_id: int | None  # prázdné = produkty bez kategorie
    category_name: str | None
    amount: Decimal
    pieces: int


@dataclass(frozen=True)
class Turnover:
    year: int
    month: int
    total: Decimal
    pieces: int
    orders: int
    categories: list[CategoryTurnover]


class ReportService(Service):
    def __init__(self, session, clock):
        super().__init__(session, clock)
        self.reports = ReportRepository(session)

    def turnover(self, year: int, month: int) -> Turnover:
        """Obrat z objednávek odeslaných v daném měsíci.

        Produkt může být ve více kategoriích a počítá se do každé z nich. Součet řádků
        proto může být vyšší než celkový obrat, který se počítá zvlášť z položek.
        """
        start, end = month_bounds(year, month)
        total, pieces, orders = self.reports.turnover_total(start, end)
        rows = self.reports.turnover_by_category(start, end)
        return Turnover(
            year, month, total, pieces, orders, [CategoryTurnover(*row) for row in rows]
        )
