"""Produkty, kategorie, zákazníci a obrat proti databázi."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.db.session import SessionFactory
from app.services.customers import CustomerData
from app.services.errors import RuleViolationError
from app.services.orders import OrderLine
from app.services.provider import Services
from app.services.rules import StockStatus


@pytest.fixture
def categories(services):
    names = ("Pro batolata", "Dárky do 500 Kč")
    return [services.catalog.create_category(name).id for name in names]


def test_product_belongs_to_more_categories(services, make_product, categories):
    product = make_product(categories=categories)
    for category_id in categories:
        [found] = services.catalog.list_products(category_id=category_id)
        assert found.product.id == product
        assert len(found.product.categories) == 2


def test_search_ignores_accents_and_case(services, make_product):
    make_product(name="Káča barevná", code="KAC-01")
    make_product(name="Vláček")
    assert [p.product.name for p in services.catalog.list_products("KACA")] == ["Káča barevná"]
    assert [p.product.name for p in services.catalog.list_products("kac-0")] == ["Káča barevná"]
    assert services.catalog.list_products("%") == []


def test_code_must_be_unique(make_product):
    make_product(code="KAC-01")
    with pytest.raises(RuleViolationError, match="kac-01"):
        make_product(code="kac-01")


def test_variants_are_linked(services, make_product):
    red = make_product(name="Káča červená", variant_group="Káča")
    blue = make_product(name="Káča modrá", variant_group="Káča")
    make_product(name="Vláček")
    assert [v.product.id for v in services.catalog.list_variants(red)] == [blue]


def test_category_with_products_cannot_be_deleted(services, make_product, categories):
    used, empty = categories
    make_product(categories=[used])
    with pytest.raises(RuleViolationError):
        services.catalog.delete_category(used)
    services.catalog.delete_category(empty)
    assert [(c.id, count) for c, count in services.catalog.list_categories()] == [(used, 1)]


def test_reorder_list_counts_reservations(services, make_product, make_order):
    fine = make_product(hradec=10, min_stock=5)
    low = make_product(hradec=10, min_stock=5)
    empty = make_product(min_stock=8)
    make_order({low: 7})
    overviews = services.catalog.list_to_reorder()
    assert [o.product.id for o in overviews] == [empty, low]
    assert [o.status for o in overviews] == [StockStatus.OUT, StockStatus.LOW]
    assert fine not in {o.product.id for o in overviews}


def test_customer_can_only_be_deactivated(services, customer_id, make_product):
    assert not hasattr(services.customers, "delete")
    data = CustomerData("Jana Testová", "jana@example.com", "", "", active=False)
    services.customers.update(customer_id, data)
    assert services.customers.list_customers() == []
    assert len(services.customers.list_customers(include_inactive=True)) == 1
    with pytest.raises(RuleViolationError, match="neaktivní"):
        services.orders.create(customer_id, [OrderLine(make_product(hradec=1), 1)])


def test_customer_email_must_be_unique(services, customer_id):
    with pytest.raises(RuleViolationError, match="Jana Testová"):
        services.customers.create(CustomerData("Jiná", "JANA@example.com", "", ""))


def ship_at(when: datetime, customer_id: int, items: dict[int, int]) -> None:
    """Odešle objednávku v zadaný čas."""
    with SessionFactory() as session:
        services = Services(session, clock=lambda: when)
        order = services.orders.create(customer_id, [OrderLine(p, q) for p, q in items.items()])
        services.orders.pay(order.id)
        services.orders.ship(order.id)


def test_turnover_by_category(services, make_product, make_order, customer_id, categories):
    toddlers, gifts = categories
    both = make_product(hradec=50, price="100", categories=[toddlers, gifts])
    gift = make_product(hradec=50, price="30", categories=[gifts])
    unsorted = make_product(hradec=50, price="7")
    ship_at(datetime(2026, 11, 10, tzinfo=UTC), customer_id, {both: 2, gift: 1, unsorted: 1})
    make_order({both: 5}, paid=True)  # neodeslaná se do obratu nepočítá

    report = services.reports.turnover(2026, 11)
    assert (report.total, report.pieces, report.orders) == (Decimal("237.00"), 4, 1)
    assert [(c.category_id, c.amount) for c in report.categories] == [
        (gifts, Decimal("230.00")),
        (toddlers, Decimal("200.00")),
        (None, Decimal("7.00")),
    ]


def test_turnover_month_follows_czech_time(services, make_product, customer_id):
    product = make_product(hradec=5, price="100")
    # 31. 10. ve 23:30 UTC je v Česku už 1. listopadu
    ship_at(datetime(2026, 10, 31, 23, 30, tzinfo=UTC), customer_id, {product: 1})
    assert services.reports.turnover(2026, 10).total == 0
    assert services.reports.turnover(2026, 11).total == 100


def test_products_are_sorted_by_czech_alphabet(services, make_product):
    for name in ("Kroket", "Chrastítko", "Káča", "Hasiči", "Činka", "Cihla"):
        make_product(name=name)
    names = [p.product.name for p in services.catalog.list_products()]
    assert names == ["Cihla", "Činka", "Hasiči", "Chrastítko", "Káča", "Kroket"]
