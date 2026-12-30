"""Souběh: tři počítače pracují najednou a zboží se přesto neprodá dvakrát."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from app.services.errors import InsufficientStockError, RuleViolationError
from app.services.orders import OrderLine
from app.services.provider import open_services
from app.services.stock import StockLine


def run_together(count, action):
    """Spustí akci ve více vláknech ve stejný okamžik, každou s vlastním připojením."""
    barrier = Barrier(count)

    def worker(index):
        with open_services() as services:
            barrier.wait()
            try:
                action(services, index)
                return "ok"
            except InsufficientStockError:
                return "málo zboží"
            except RuleViolationError:
                return "odmítnuto"

    with ThreadPoolExecutor(count) as pool:
        return sorted(pool.map(worker, range(count)))


def test_last_piece_is_sold_only_once(services, make_product, customer_id):
    product = make_product(hradec=1)
    results = run_together(8, lambda s, _: s.orders.create(customer_id, [OrderLine(product, 1)]))
    assert results == ["málo zboží"] * 7 + ["ok"]
    assert services.catalog.get_product(product).available == 0


def test_orders_with_products_in_opposite_order_do_not_deadlock(
    services, make_product, customer_id
):
    first, second = make_product(hradec=100), make_product(hradec=100)

    def order(s, index):
        lines = [OrderLine(first, 1), OrderLine(second, 1)]
        s.orders.create(customer_id, lines if index % 2 else lines[::-1])

    assert run_together(10, order) == ["ok"] * 10
    assert services.catalog.get_product(first).reserved == 10


def test_order_is_shipped_only_once(services, make_product, make_order):
    product = make_product(hradec=10)
    order_id = make_order({product: 2}, paid=True)
    results = run_together(5, lambda s, _: s.orders.ship(order_id))
    assert results.count("ok") == 1
    assert services.catalog.get_product(product).on_hand == 8


def test_parallel_transfers_never_go_below_zero(services, warehouses, make_product):
    hradec, garage = warehouses
    product = make_product(hradec=5, garage=5)

    def transfer(s, index):
        source, target = (hradec, garage) if index % 2 else (garage, hradec)
        s.stock.transfer(source, target, [StockLine(product, 5)])

    run_together(8, transfer)
    stock = [row.quantity for row in services.catalog.get_product(product).stock]
    assert sum(stock) == 10
    assert min(stock) >= 0
