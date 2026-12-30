"""Jednotkové testy obchodních pravidel. Neběží u nich databáze."""

from datetime import date
from decimal import Decimal

import pytest

from app.db.models import Order, OrderItem, OrderStatus
from app.services.rules import (
    Pick,
    StockStatus,
    day_bounds,
    format_czk,
    missing_quantities,
    month_bounds,
    picks_match_order,
    plan_picking,
    stock_status,
)

HRADEC, GARAZ = 1, 2
KACA, VLACEK = 10, 20


class TestStockStatus:
    @pytest.mark.parametrize(
        ("available", "min_stock", "expected"),
        [
            (10, 5, StockStatus.OK),
            (5, 5, StockStatus.OK),  # přesně na minimu ještě není pod minimem
            (4, 5, StockStatus.LOW),
            (0, 5, StockStatus.OUT),
            (0, 0, StockStatus.OUT),
            (-2, 5, StockStatus.OUT),  # inventura snížila stav pod rezervace
        ],
    )
    def test_status(self, available, min_stock, expected):
        assert stock_status(available, min_stock) == expected


class TestMissingQuantities:
    def test_exact_amount_is_enough(self):
        assert missing_quantities({KACA: 5}, {KACA: 5}) == []

    def test_one_piece_over_is_refused(self):
        assert missing_quantities({KACA: 6}, {KACA: 5}) == [KACA]

    def test_reports_every_missing_product(self):
        assert missing_quantities({KACA: 2, VLACEK: 3}, {KACA: 0, VLACEK: 1}) == [KACA, VLACEK]

    def test_unknown_product_counts_as_zero(self):
        assert missing_quantities({KACA: 1}, {}) == [KACA]

    def test_changed_order_can_use_its_own_reservation(self):
        # Objednávka drží 3 ks, volné jsou další 2, takže dosáhne na 5.
        assert missing_quantities({KACA: 5}, {KACA: 2}, {KACA: 3}) == []
        assert missing_quantities({KACA: 6}, {KACA: 2}, {KACA: 3}) == [KACA]

    def test_reducing_is_allowed_even_when_stock_is_short(self):
        assert missing_quantities({KACA: 2}, {KACA: -3}, {KACA: 3}) == []


class TestPlanPicking:
    def test_prefers_first_warehouse(self):
        stock = {(KACA, HRADEC): 5, (KACA, GARAZ): 50}
        assert plan_picking({KACA: 5}, stock, [HRADEC, GARAZ]) == [Pick(KACA, HRADEC, 5)]

    def test_one_parcel_beats_priority(self):
        # Hradec má přednost, ale celou objednávku pokryje jen garáž.
        stock = {(KACA, HRADEC): 3, (KACA, GARAZ): 3, (VLACEK, GARAZ): 1}
        plan = plan_picking({KACA: 2, VLACEK: 1}, stock, [HRADEC, GARAZ])
        assert plan == [Pick(KACA, GARAZ, 2), Pick(VLACEK, GARAZ, 1)]

    def test_splits_when_no_warehouse_has_everything(self):
        stock = {(KACA, HRADEC): 3, (KACA, GARAZ): 4}
        plan = plan_picking({KACA: 5}, stock, [HRADEC, GARAZ])
        assert plan == [Pick(KACA, HRADEC, 3), Pick(KACA, GARAZ, 2)]

    def test_returns_none_when_there_is_not_enough(self):
        assert plan_picking({KACA: 5}, {(KACA, HRADEC): 4}, [HRADEC, GARAZ]) is None


class TestPicksMatchOrder:
    def test_split_picks_add_up(self):
        assert picks_match_order({KACA: 5}, [Pick(KACA, HRADEC, 3), Pick(KACA, GARAZ, 2)])

    @pytest.mark.parametrize(
        "picks",
        [
            [],
            [Pick(KACA, HRADEC, 4)],
            [Pick(KACA, HRADEC, 6)],
            [Pick(KACA, HRADEC, 5), Pick(VLACEK, HRADEC, 1)],
            [Pick(KACA, HRADEC, 6), Pick(KACA, GARAZ, -1)],
        ],
    )
    def test_anything_else_is_refused(self, picks):
        assert not picks_match_order({KACA: 5}, picks)


class TestOrderAmounts:
    def order(self, status: OrderStatus, paid: int) -> Order:
        return Order(
            status=status,
            paid_amount=Decimal(paid),
            items=[
                OrderItem(quantity=2, unit_price=Decimal("149.50")),
                OrderItem(quantity=1, unit_price=Decimal("201.00")),
            ],
        )

    def test_total(self):
        assert self.order(OrderStatus.NEW, 0).total == Decimal("500.00")

    @pytest.mark.parametrize(
        ("status", "paid", "balance"),
        [
            (OrderStatus.NEW, 0, 0),
            (OrderStatus.PAID, 500, 0),
            (OrderStatus.PAID, 400, 100),  # zákazník doplatí
            (OrderStatus.PAID, 650, -150),  # vracíme přeplatek
            (OrderStatus.CANCELLED, 500, -500),  # vracíme všechno
            (OrderStatus.CANCELLED, 0, 0),
        ],
    )
    def test_balance(self, status, paid, balance):
        assert self.order(status, paid).balance == balance


@pytest.mark.parametrize(
    ("amount", "text"),
    [("5940.00", "5 940 Kč"), ("89.90", "89,90 Kč"), ("1234567.50", "1 234 567,50 Kč")],
)
def test_format_czk(amount, text):
    assert format_czk(Decimal(amount)).replace("\N{NO-BREAK SPACE}", " ") == text


class TestDates:
    def test_month_uses_czech_time(self):
        start, end = month_bounds(2026, 7)
        assert start.isoformat() == "2026-07-01T00:00:00+02:00"
        assert end.isoformat() == "2026-08-01T00:00:00+02:00"

    def test_december_ends_in_next_year(self):
        _, end = month_bounds(2026, 12)
        assert end.isoformat() == "2027-01-01T00:00:00+01:00"

    def test_last_day_is_included(self):
        start, end = day_bounds(date(2026, 12, 1), date(2026, 12, 1))
        assert (end - start).days == 1
