"""Databáze pro integrační testy: schéma vytvoří migrace, každý test začíná s prázdnými daty."""

from decimal import Decimal

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.session import engine
from app.main import app
from app.services.catalog import ProductData
from app.services.customers import CustomerData
from app.services.orders import OrderLine
from app.services.provider import open_services
from app.services.stock import StockLine


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    config = Config("alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")


@pytest.fixture(autouse=True)
def empty_tables(migrated_database):
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE stock_movement, stock, order_event, order_item, customer_order, "
                "customer, product_category, product, category RESTART IDENTITY"
            )
        )


@pytest.fixture
def services():
    with open_services() as opened:
        yield opened


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def warehouses(services):
    """Id skladů: (Hradec, garáž)."""
    hradec, garage = services.stock.list_warehouses()
    return hradec.id, garage.id


@pytest.fixture
def make_product(services, warehouses):
    """Založí produkt a naskladní ho."""
    counter = 0

    def make(hradec=0, garage=0, price="100.00", min_stock=0, categories=(), **extra) -> int:
        nonlocal counter
        counter += 1
        data = {
            "code": f"P-{counter}",
            "name": f"Produkt {counter}",
            "description": "",
            "purchase_price": Decimal("50.00"),
            "sale_price": Decimal(price),
            "min_stock": min_stock,
            "variant_group": None,
            "category_ids": list(categories),
        }
        product_id = services.catalog.create_product(ProductData(**(data | extra))).product.id
        for warehouse_id, quantity in zip(warehouses, (hradec, garage), strict=True):
            if quantity:
                services.stock.receive(warehouse_id, [StockLine(product_id, quantity)])
        return product_id

    return make


@pytest.fixture
def customer_id(services):
    return services.customers.create(
        CustomerData(name="Jana Testová", email="jana@example.com", phone="", address="")
    ).id


@pytest.fixture
def make_order(services, customer_id):
    """Založí objednávku ze slovníku {produkt: počet kusů}."""

    def make(items: dict[int, int], paid=False) -> int:
        lines = [OrderLine(product_id, quantity) for product_id, quantity in items.items()]
        order = services.orders.create(customer_id, lines)
        if paid:
            services.orders.pay(order.id)
        return order.id

    return make
