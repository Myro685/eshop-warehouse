"""Zásoby proti databázi: příjem, přesun, inventura a dohledatelnost."""

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.db.models import MovementType
from app.db.session import engine
from app.services.errors import InsufficientStockError, RuleViolationError
from app.services.stock import StockLine


def quantities(services, product_id):
    return [row.quantity for row in services.catalog.get_product(product_id).stock]


def test_receipt_increases_stock_and_leaves_a_trace(services, warehouses, make_product):
    product = make_product()
    services.stock.receive(warehouses[0], [StockLine(product, 12)], "faktura 2026/15")

    assert quantities(services, product) == [12, 0]
    [movement], total = services.stock.list_movements(product_id=product)
    assert total == 1
    assert movement.type == MovementType.RECEIPT
    assert (movement.change, movement.balance_after) == (12, 12)
    assert movement.note == "faktura 2026/15"


def test_transfer_moves_goods_and_records_both_sides(services, warehouses, make_product):
    hradec, garage = warehouses
    product = make_product(garage=10)
    services.stock.transfer(garage, hradec, [StockLine(product, 4)])

    assert quantities(services, product) == [4, 6]
    movements, _ = services.stock.list_movements(product_id=product)
    transfer = {m.type: m for m in movements if m.type != MovementType.RECEIPT}
    assert transfer[MovementType.TRANSFER_OUT].change == -4
    assert transfer[MovementType.TRANSFER_OUT].other_warehouse_id == hradec
    assert transfer[MovementType.TRANSFER_IN].change == 4
    assert transfer[MovementType.TRANSFER_IN].other_warehouse_id == garage


def test_transfer_is_all_or_nothing(services, warehouses, make_product):
    hradec, garage = warehouses
    enough, short = make_product(garage=10), make_product(garage=1)
    with pytest.raises(InsufficientStockError) as error:
        services.stock.transfer(garage, hradec, [StockLine(enough, 5), StockLine(short, 2)])

    assert [s.product_id for s in error.value.shortages] == [short]
    assert quantities(services, enough) == [0, 10]
    assert services.stock.list_movements(product_id=enough)[1] == 1


def test_transfer_to_the_same_warehouse_is_refused(services, warehouses, make_product):
    product = make_product(hradec=5)
    with pytest.raises(RuleViolationError):
        services.stock.transfer(warehouses[0], warehouses[0], [StockLine(product, 1)])


def test_stocktake_corrects_stock_and_records_difference(services, warehouses, make_product):
    _, garage = warehouses
    missing, matching = make_product(garage=20), make_product(garage=5)
    differences = services.stock.stocktake(
        garage, [StockLine(missing, 17), StockLine(matching, 5)], "tři kusy rozbité"
    )

    assert differences == 1
    assert quantities(services, missing) == [0, 17]
    movement = services.stock.list_movements(product_id=missing)[0][0]
    assert (movement.type, movement.change) == (MovementType.STOCKTAKE, -3)
    assert movement.note == "tři kusy rozbité"
    # I shoda se zapíše, aby bylo vidět, že se produkt počítal.
    assert services.stock.list_movements(product_id=matching)[0][0].change == 0


def test_stock_always_equals_sum_of_movements(services, warehouses, make_product, make_order):
    hradec, garage = warehouses
    product = make_product(hradec=10, garage=10)
    services.stock.transfer(garage, hradec, [StockLine(product, 3)])
    services.stock.stocktake(garage, [StockLine(product, 5)])
    services.orders.ship(make_order({product: 15}, paid=True))

    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT s.quantity, sum(m.change) FROM stock s JOIN stock_movement m "
                "USING (product_id, warehouse_id) GROUP BY s.product_id, s.warehouse_id, s.quantity"
            )
        ).all()
    assert len(rows) == 2
    assert all(quantity == movements for quantity, movements in rows)


def test_movements_can_be_filtered(services, warehouses, make_product):
    product = make_product(hradec=5, garage=5)
    make_product(hradec=1)
    today = date.today()
    assert services.stock.list_movements(product_id=product)[1] == 2
    assert services.stock.list_movements(product_id=product, warehouse_id=warehouses[1])[1] == 1
    assert services.stock.list_movements(type=MovementType.ISSUE)[1] == 0
    assert services.stock.list_movements(date_from=today, date_to=today)[1] == 3
    assert services.stock.list_movements(date_to=date(2020, 1, 1))[1] == 0
    page, total = services.stock.list_movements(limit=2)
    assert (len(page), total) == (2, 3)


@pytest.mark.parametrize(
    "statement", ["UPDATE stock_movement SET change = 99", "DELETE FROM stock_movement"]
)
def test_database_refuses_to_rewrite_history(make_product, statement):
    make_product(hradec=5)
    with pytest.raises(DBAPIError, match="nejde změnit ani smazat"), engine.begin() as connection:
        connection.execute(text(statement))


def test_database_refuses_negative_stock(make_product):
    make_product(hradec=5)
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(text("UPDATE stock SET quantity = -1"))
