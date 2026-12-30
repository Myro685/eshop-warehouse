"""Obchodní pravidla jako čisté funkce.

Nepoužívají databázi ani čas, proto jdou testovat samostatně (tests/unit/test_rules.py).
"""

import enum
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from datetime import time as day_time
from decimal import Decimal
from zoneinfo import ZoneInfo

PRAGUE = ZoneInfo("Europe/Prague")


class StockStatus(enum.StrEnum):
    OK = "ok"
    LOW = "low"  # pod minimem
    OUT = "out"  # není co prodat


@dataclass(frozen=True)
class Pick:
    """Kolik kusů produktu vzít z kterého skladu."""

    product_id: int
    warehouse_id: int
    quantity: int


def stock_status(available: int, min_stock: int) -> StockStatus:
    if available <= 0:
        return StockStatus.OUT
    if available < min_stock:
        return StockStatus.LOW
    return StockStatus.OK


def missing_quantities(
    requested: Mapping[int, int],
    available: Mapping[int, int],
    already_reserved: Mapping[int, int] | None = None,
) -> list[int]:
    """Vrátí id produktů, na které není dost zásob.

    already_reserved je množství, které už objednávka drží (při změně objednávky).
    Snížit nebo ponechat množství jde vždy, i když mezitím inventura stav snížila.
    """
    own = already_reserved or {}
    missing = []
    for product_id, quantity in requested.items():
        held = own.get(product_id, 0)
        if quantity > held and quantity > available.get(product_id, 0) + held:
            missing.append(product_id)
    return missing


def plan_picking(
    requested: Mapping[int, int],
    stock: Mapping[tuple[int, int], int],
    warehouse_ids: Sequence[int],
) -> list[Pick] | None:
    """Navrhne, ze kterého skladu vzít zboží na objednávku.

    1. Když některý sklad pokryje celou objednávku, bere se jen z něj (jeden balík).
    2. Jinak se objednávka rozdělí a přednost má sklad, který je v pořadí dřív.

    stock má klíč (produkt, sklad), warehouse_ids jsou seřazené podle priority.
    Když zboží nestačí ani dohromady, vrátí None.
    """
    for warehouse_id in warehouse_ids:
        if all(stock.get((p, warehouse_id), 0) >= qty for p, qty in requested.items()):
            return [Pick(p, warehouse_id, qty) for p, qty in requested.items()]

    picks = []
    for product_id, quantity in requested.items():
        remaining = quantity
        for warehouse_id in warehouse_ids:
            taken = min(remaining, stock.get((product_id, warehouse_id), 0))
            if taken > 0:
                picks.append(Pick(product_id, warehouse_id, taken))
                remaining -= taken
        if remaining > 0:
            return None
    return picks


def picks_match_order(requested: Mapping[int, int], picks: Iterable[Pick]) -> bool:
    """Vydává se přesně to, co je v objednávce? Ani víc, ani míň, ani nic navíc."""
    picked: dict[int, int] = {}
    for pick in picks:
        if pick.quantity <= 0:
            return False
        picked[pick.product_id] = picked.get(pick.product_id, 0) + pick.quantity
    return picked == dict(requested)


def format_czk(amount: Decimal) -> str:
    """5940.00 -> 5 940 Kč, 89.90 -> 89,90 Kč"""
    text = f"{amount:,.2f}".removesuffix(".00")
    return text.replace(",", "\N{NO-BREAK SPACE}").replace(".", ",") + "\N{NO-BREAK SPACE}Kč"


def month_bounds(year: int, month: int) -> tuple[datetime, datetime]:
    """Začátek měsíce a začátek následujícího měsíce v českém čase."""
    start = date(year, month, 1)
    end = date(year + month // 12, month % 12 + 1, 1)
    return start_of_day(start), start_of_day(end)


def day_bounds(date_from: date | None, date_to: date | None) -> tuple[datetime | None, ...]:
    """Rozsah dnů včetně obou krajních převede na časy pro dotaz."""
    return (
        start_of_day(date_from) if date_from else None,
        start_of_day(date_to + timedelta(days=1)) if date_to else None,
    )


def start_of_day(day: date) -> datetime:
    return datetime.combine(day, day_time.min, tzinfo=PRAGUE)
