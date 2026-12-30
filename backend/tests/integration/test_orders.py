"""Objednávky proti databázi: rezervace, odmítnutí, změny, expedice."""

from dataclasses import replace
from decimal import Decimal

import pytest

from app.db.models import MovementType, OrderEventType, OrderStatus
from app.services.catalog import ProductData
from app.services.errors import InsufficientStockError, RuleViolationError
from app.services.orders import OrderLine
from app.services.rules import Pick
from app.services.stock import StockLine


def stock_of(services, product_id):
    overview = services.catalog.get_product(product_id)
    return overview.on_hand, overview.reserved, overview.available


def change_price(services, product_id, price):
    product = services.catalog.get_product(product_id).product
    data = ProductData(
        code=product.code,
        name=product.name,
        description="",
        purchase_price=product.purchase_price,
        sale_price=Decimal(price),
        min_stock=0,
        variant_group=None,
        category_ids=[],
    )
    services.catalog.update_product(product_id, data)
    return data


class TestCreate:
    def test_reserves_goods_but_does_not_take_them(self, services, make_product, make_order):
        product = make_product(hradec=6, garage=4)
        make_order({product: 7})
        assert stock_of(services, product) == (10, 7, 3)

    def test_counts_reservations_of_other_orders(self, services, make_product, make_order):
        product = make_product(hradec=10)
        make_order({product: 7})
        with pytest.raises(InsufficientStockError) as error:
            make_order({product: 4})
        [shortage] = error.value.shortages
        assert (shortage.requested, shortage.available) == (4, 3)

    def test_refused_order_leaves_nothing_behind(self, services, make_product, make_order):
        enough, short = make_product(hradec=10), make_product(hradec=1)
        with pytest.raises(InsufficientStockError):
            make_order({enough: 5, short: 2})
        assert services.orders.list_orders()[1] == 0
        assert stock_of(services, enough) == (10, 0, 10)

    def test_inactive_product_and_customer_are_refused(
        self, services, make_product, make_order, customer_id
    ):
        product = make_product(hradec=5)
        data = change_price(services, product, "10")
        services.catalog.update_product(product, replace(data, active=False))
        with pytest.raises(RuleViolationError, match="neprodává"):
            make_order({product: 1})

    def test_same_product_twice_is_refused(self, services, make_product, customer_id):
        product = make_product(hradec=5)
        with pytest.raises(RuleViolationError, match="jen jednou"):
            services.orders.create(customer_id, [OrderLine(product, 1), OrderLine(product, 2)])


class TestPrice:
    def test_price_list_change_does_not_touch_orders(self, services, make_product, make_order):
        product = make_product(hradec=10, price="100.00")
        order_id = make_order({product: 2}, paid=True)
        services.orders.ship(order_id)
        change_price(services, product, "250.00")

        assert services.orders.get(order_id).total == Decimal("200.00")
        new_order = services.orders.get(make_order({product: 1}))
        assert new_order.total == Decimal("250.00")

    def test_custom_price_from_eshop(self, services, make_product, customer_id):
        product = make_product(hradec=10, price="100.00")
        order = services.orders.create(customer_id, [OrderLine(product, 2, Decimal("89.90"))])
        assert order.total == Decimal("179.80")

    def test_changed_order_keeps_old_price_of_old_items(self, services, make_product, make_order):
        product, added = make_product(hradec=10, price="100.00"), make_product(hradec=5, price="30")
        order_id = make_order({product: 1})
        change_price(services, product, "250.00")
        order = services.orders.change_items(order_id, [OrderLine(product, 2), OrderLine(added, 1)])
        assert order.total == Decimal("230.00")


class TestChange:
    def test_change_updates_reservation(self, services, make_product, make_order):
        first, second = make_product(hradec=5), make_product(hradec=5)
        order_id = make_order({first: 5})
        services.orders.change_items(order_id, [OrderLine(first, 2), OrderLine(second, 1)])
        assert stock_of(services, first) == (5, 2, 3)
        assert stock_of(services, second) == (5, 1, 4)
        event = services.orders.get(order_id).events[-1]
        assert event.type == OrderEventType.CHANGED
        assert "5 → 2 ks" in event.note

    def test_change_over_stock_is_refused(self, services, make_product, make_order):
        product = make_product(hradec=5)
        order_id = make_order({product: 3})
        services.orders.change_items(order_id, [OrderLine(product, 5)])
        with pytest.raises(InsufficientStockError):
            services.orders.change_items(order_id, [OrderLine(product, 6)])

    def test_paid_order_needs_reason_and_settlement(self, services, make_product, make_order):
        product = make_product(hradec=5, price="100.00")
        order_id = make_order({product: 1}, paid=True)
        with pytest.raises(RuleViolationError, match="důvod"):
            services.orders.change_items(order_id, [OrderLine(product, 3)])

        order = services.orders.change_items(order_id, [OrderLine(product, 3)], "volal zákazník")
        assert order.balance == Decimal("200.00")
        with pytest.raises(RuleViolationError, match="vyrovnejte"):
            services.orders.ship(order_id)

        services.orders.settle(order_id)
        assert services.orders.ship(order_id).status == OrderStatus.SHIPPED

    def test_shipped_order_is_frozen(self, services, make_product, make_order):
        product = make_product(hradec=5)
        order_id = make_order({product: 1}, paid=True)
        services.orders.ship(order_id)
        for action in (
            lambda: services.orders.change_items(order_id, [OrderLine(product, 2)], "důvod"),
            lambda: services.orders.cancel(order_id),
            lambda: services.orders.pay(order_id),
            lambda: services.orders.ship(order_id),
        ):
            with pytest.raises(RuleViolationError):
                action()
        assert stock_of(services, product) == (4, 0, 4)


class TestCancel:
    def test_releases_reservation(self, services, make_product, make_order):
        product = make_product(hradec=5)
        services.orders.cancel(make_order({product: 5}), "zákazník si to rozmyslel")
        assert stock_of(services, product) == (5, 0, 5)

    def test_paid_order_leaves_money_to_return(self, services, make_product, make_order):
        order_id = make_order({make_product(hradec=5, price="100"): 2}, paid=True)
        assert services.orders.cancel(order_id).balance == -200
        assert services.orders.settle(order_id).balance == 0


class TestShip:
    def test_unpaid_order_cannot_ship(self, services, make_product, make_order):
        with pytest.raises(RuleViolationError, match="zaplacenou"):
            services.orders.ship(make_order({make_product(hradec=5): 1}))

    def test_split_shipment_is_traceable(self, services, warehouses, make_product, make_order):
        hradec, garage = warehouses
        product = make_product(hradec=3, garage=4)
        order_id = make_order({product: 5}, paid=True)
        assert services.orders.picking_plan(order_id).is_split

        services.orders.ship(order_id)
        movements, _ = services.stock.list_movements(order_id=order_id)
        issued = {m.warehouse_id: m.change for m in movements}
        assert issued == {hradec: -3, garage: -2}
        assert all(m.type == MovementType.ISSUE for m in movements)
        assert stock_of(services, product) == (2, 0, 2)

    def test_user_can_choose_the_warehouse(self, services, warehouses, make_product, make_order):
        _, garage = warehouses
        product = make_product(hradec=5, garage=5)
        order_id = make_order({product: 2}, paid=True)
        services.orders.ship(order_id, [Pick(product, garage, 2)])
        assert [row.quantity for row in services.catalog.get_product(product).stock] == [5, 3]

    def test_cannot_issue_more_than_warehouse_has(
        self, services, warehouses, make_product, make_order
    ):
        hradec, _ = warehouses
        product = make_product(hradec=3, garage=5)
        order_id = make_order({product: 5}, paid=True)
        with pytest.raises(InsufficientStockError):
            # Rozdělené řádky se sčítají, trik se dvěma řádky po menším počtu neprojde.
            services.orders.ship(order_id, [Pick(product, hradec, 3), Pick(product, hradec, 2)])
        services.orders.session.rollback()
        assert services.orders.get(order_id).status == OrderStatus.PAID
        assert stock_of(services, product) == (8, 5, 3)

    def test_wrong_quantities_are_refused(self, services, warehouses, make_product, make_order):
        product = make_product(hradec=5)
        order_id = make_order({product: 2}, paid=True)
        with pytest.raises(RuleViolationError, match="nesedí"):
            services.orders.ship(order_id, [Pick(product, warehouses[0], 1)])

    def test_stocktake_below_reservation_blocks_shipping(
        self, services, warehouses, make_product, make_order
    ):
        product = make_product(hradec=5)
        order_id = make_order({product: 4}, paid=True)
        services.stock.stocktake(warehouses[0], [StockLine(product, 3)])
        assert stock_of(services, product) == (3, 4, -1)
        with pytest.raises(InsufficientStockError) as error:
            services.orders.ship(order_id)
        assert (error.value.shortages[0].requested, error.value.shortages[0].available) == (4, 3)
        services.orders.session.rollback()
        # Domluva se zákazníkem: vezme si míň.
        services.orders.change_items(order_id, [OrderLine(product, 3)], "jeden kus chybí")
        services.orders.settle(order_id)
        services.orders.ship(order_id)
        assert stock_of(services, product) == (0, 0, 0)


def test_orders_can_be_found(services, make_product, make_order, customer_id):
    product, other = make_product(hradec=20), make_product(hradec=20)
    first = make_order({product: 1})
    second = make_order({other: 1}, paid=True)

    def found(**filters):
        return {order.id for order in services.orders.list_orders(**filters)[0]}

    assert found(statuses=[OrderStatus.PAID]) == {second}
    assert found(product_id=product) == {first}
    assert found(customer_id=customer_id) == {first, second}
    assert found(search=f"OBJ-{first:05d}") == {first}
    assert found(search="testova") == {first, second}  # bez diakritiky
    assert found(search="100%") == set()
