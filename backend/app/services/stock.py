"""Zásoby: příjem, přesun, inventura, výdej a historie pohybů.

Stav skladu se mění jen v metodě _move. Ta vždy zapíše i pohyb, takže ke každé
změně jde dohledat, kdy a proč vznikla.
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date

from app.db.models import MovementType, Stock, StockMovement, Warehouse
from app.db.repositories.catalog import CatalogRepository
from app.db.repositories.stock import StockRepository
from app.services.base import Service
from app.services.errors import (
    InsufficientStockError,
    NotFoundError,
    RuleViolationError,
    Shortage,
)
from app.services.rules import Pick, day_bounds


@dataclass(frozen=True)
class StockLine:
    """Jeden řádek příjmu, přesunu nebo inventury."""

    product_id: int
    quantity: int


class StockService(Service):
    def __init__(self, session, clock):
        super().__init__(session, clock)
        self.stock = StockRepository(session)
        self.catalog = CatalogRepository(session)

    def list_warehouses(self) -> list[Warehouse]:
        return self.stock.list_warehouses()

    def receive(self, warehouse_id: int, lines: Sequence[StockLine], note: str = "") -> None:
        """Příjem zboží na sklad."""
        self._check_lines(lines, minimum=1)
        self._check_warehouses(warehouse_id)
        rows = self.stock.lock((line.product_id, warehouse_id) for line in lines)
        for line in lines:
            row = rows[line.product_id, warehouse_id]
            self._move(MovementType.RECEIPT, row, line.quantity, note=note)
        self.commit()

    def transfer(
        self, from_id: int, to_id: int, lines: Sequence[StockLine], note: str = ""
    ) -> None:
        """Přesun mezi sklady. Vzniknou dva pohyby: odchod a příchod."""
        if from_id == to_id:
            raise RuleViolationError("Vyberte dva různé sklady.")
        self._check_lines(lines, minimum=1)
        self._check_warehouses(from_id, to_id)
        rows = self.stock.lock(
            (line.product_id, warehouse) for line in lines for warehouse in (from_id, to_id)
        )
        self._check_enough(
            [(rows[line.product_id, from_id], line.quantity) for line in lines],
            "Ve výchozím skladu není dost zboží.",
        )
        for line in lines:
            source = rows[line.product_id, from_id]
            target = rows[line.product_id, to_id]
            self._move(MovementType.TRANSFER_OUT, source, -line.quantity, note=note, other_id=to_id)
            self._move(MovementType.TRANSFER_IN, target, line.quantity, note=note, other_id=from_id)
        self.commit()

    def stocktake(self, warehouse_id: int, counts: Sequence[StockLine], note: str = "") -> int:
        """Inventura: nastaví spočítaný stav a rozdíl uloží jako pohyb.

        Zapíše se i nulový rozdíl, aby bylo vidět, že se produkt kontroloval.
        Vrátí počet produktů, u kterých stav nesouhlasil.
        """
        self._check_lines(counts, minimum=0)
        self._check_warehouses(warehouse_id)
        rows = self.stock.lock((line.product_id, warehouse_id) for line in counts)
        differences = 0
        for line in counts:
            row = rows[line.product_id, warehouse_id]
            change = line.quantity - row.quantity
            differences += change != 0
            self._move(MovementType.STOCKTAKE, row, change, note=note)
        self.commit()
        return differences

    def issue_for_order(self, order_id: int, picks: Iterable[Pick]) -> None:
        """Výdej na objednávku. Transakci potvrzuje až expedice v OrderService."""
        quantities: dict[tuple[int, int], int] = defaultdict(int)
        for pick in picks:
            quantities[pick.product_id, pick.warehouse_id] += pick.quantity
        rows = self.stock.lock(quantities)
        self._check_enough(
            [(rows[key], quantity) for key, quantity in quantities.items()],
            "Ve vybraném skladu není dost zboží.",
        )
        for key, quantity in quantities.items():
            self._move(MovementType.ISSUE, rows[key], -quantity, order_id=order_id)

    def list_movements(
        self,
        product_id: int | None = None,
        warehouse_id: int | None = None,
        order_id: int | None = None,
        type: MovementType | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[StockMovement], int]:
        created_from, created_before = day_bounds(date_from, date_to)
        return self.stock.list_movements(
            product_id=product_id,
            warehouse_id=warehouse_id,
            order_id=order_id,
            type=type,
            created_from=created_from,
            created_before=created_before,
            limit=limit,
            offset=offset,
        )

    # --- pomocné ---

    def _move(
        self,
        type: MovementType,
        row: Stock,
        change: int,
        note: str = "",
        order_id: int | None = None,
        other_id: int | None = None,
    ) -> None:
        """Jediné místo v aplikaci, které mění stav skladu."""
        row.quantity += change
        self.stock.add_movement(
            StockMovement(
                created_at=self.now(),
                type=type,
                product_id=row.product_id,
                warehouse_id=row.warehouse_id,
                change=change,
                balance_after=row.quantity,
                other_warehouse_id=other_id,
                order_id=order_id,
                note=note,
            )
        )

    def _check_enough(self, wanted: list[tuple[Stock, int]], message: str) -> None:
        shortages = [
            Shortage(
                product_id=row.product_id,
                product_name=self.catalog.get_product(row.product_id).name,
                requested=quantity,
                available=row.quantity,
            )
            for row, quantity in wanted
            if quantity > row.quantity
        ]
        if shortages:
            raise InsufficientStockError(message, shortages)

    def _check_lines(self, lines: Sequence[StockLine], minimum: int) -> None:
        if not lines:
            raise RuleViolationError("Přidejte aspoň jeden produkt.")
        if any(line.quantity < minimum for line in lines):
            raise RuleViolationError(f"Počet kusů musí být aspoň {minimum}.")
        ids = [line.product_id for line in lines]
        if len(ids) != len(set(ids)):
            raise RuleViolationError("Každý produkt zadejte jen jednou.")
        if any(self.catalog.get_product(product_id) is None for product_id in ids):
            raise NotFoundError("Některý z vybraných produktů neexistuje.")

    def _check_warehouses(self, *ids: int) -> None:
        known = {warehouse.id for warehouse in self.stock.list_warehouses()}
        if not known.issuperset(ids):
            raise NotFoundError("Sklad neexistuje.")
