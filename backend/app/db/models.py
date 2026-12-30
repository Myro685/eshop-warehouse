"""Datový model. Jedna třída = jedna tabulka."""

import enum
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def utc_now() -> datetime:
    return datetime.now(UTC)


def text_enum(enum_class: type[enum.Enum], name: str) -> Enum:
    """Výčet uložený jako text s kontrolou povolených hodnot (CHECK)."""
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda e: [item.value for item in e],
    )


class MovementType(enum.StrEnum):
    RECEIPT = "receipt"  # příjem od dodavatele
    ISSUE = "issue"  # výdej na objednávku
    TRANSFER_OUT = "transfer_out"  # přesun: odchod ze skladu
    TRANSFER_IN = "transfer_in"  # přesun: příchod do skladu
    STOCKTAKE = "stocktake"  # inventurní rozdíl


class OrderStatus(enum.StrEnum):
    NEW = "new"  # přijatá, zboží je rezervované
    PAID = "paid"  # zaplacená, čeká na expedici
    SHIPPED = "shipped"  # odeslaná, zboží odečtené ze skladu
    CANCELLED = "cancelled"  # zrušená, rezervace uvolněná


# Objednávky, které drží rezervaci zboží.
OPEN_STATUSES = (OrderStatus.NEW, OrderStatus.PAID)


class OrderEventType(enum.StrEnum):
    CREATED = "created"
    CHANGED = "changed"
    PAID = "paid"
    SETTLED = "settled"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


# Vazba M:N: produkt patří do více kategorií, kategorie obsahuje více produktů.
product_category = Table(
    "product_category",
    Base.metadata,
    Column("product_id", ForeignKey("product.id", ondelete="CASCADE"), primary_key=True),
    Column("category_id", ForeignKey("category.id", ondelete="RESTRICT"), primary_key=True),
    Index("ix_product_category_category_id", "category_id"),
)


class Category(Base):
    __tablename__ = "category"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)

    products: Mapped[list["Product"]] = relationship(
        secondary=product_category, back_populates="categories", passive_deletes="all"
    )


class Product(Base):
    __tablename__ = "product"
    __table_args__ = (
        CheckConstraint("purchase_price >= 0", name="ck_product_purchase_price"),
        CheckConstraint("sale_price >= 0", name="ck_product_sale_price"),
        CheckConstraint("min_stock >= 0", name="ck_product_min_stock"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    sale_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    min_stock: Mapped[int] = mapped_column(Integer, default=0)
    # Varianty (barvy) jsou samostatné produkty, spojuje je stejný název řady.
    variant_group: Mapped[str | None] = mapped_column(String(80), index=True)
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    categories: Mapped[list[Category]] = relationship(
        secondary=product_category, back_populates="products", order_by=Category.name
    )


class Warehouse(Base):
    __tablename__ = "warehouse"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    # Pořadí při expedici: z menšího čísla se bere dřív.
    pick_priority: Mapped[int] = mapped_column(Integer, default=100)


class Stock(Base):
    """Kolik kusů produktu fyzicky leží v jednom skladu."""

    __tablename__ = "stock"
    __table_args__ = (CheckConstraint("quantity >= 0", name="ck_stock_not_negative"),)

    product_id: Mapped[int] = mapped_column(
        ForeignKey("product.id", ondelete="RESTRICT"), primary_key=True
    )
    warehouse_id: Mapped[int] = mapped_column(
        ForeignKey("warehouse.id", ondelete="RESTRICT"), primary_key=True
    )
    quantity: Mapped[int] = mapped_column(Integer, default=0)


class StockMovement(Base):
    """Jedna změna zásoby. Řádky se jen přidávají, změnu a smazání odmítne trigger v databázi."""

    __tablename__ = "stock_movement"
    __table_args__ = (
        CheckConstraint("change <> 0 OR type = 'stocktake'", name="ck_movement_change"),
        CheckConstraint("balance_after >= 0", name="ck_movement_balance"),
        CheckConstraint("(type = 'issue') = (order_id IS NOT NULL)", name="ck_movement_order"),
        Index("ix_stock_movement_product_created", "product_id", "created_at"),
        Index("ix_stock_movement_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    type: Mapped[MovementType] = mapped_column(text_enum(MovementType, "ck_movement_type"))
    product_id: Mapped[int] = mapped_column(ForeignKey("product.id", ondelete="RESTRICT"))
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouse.id", ondelete="RESTRICT"))
    change: Mapped[int] = mapped_column(Integer)  # +5 přibylo, -5 ubylo
    balance_after: Mapped[int] = mapped_column(Integer)  # stav skladu po pohybu
    # U přesunu druhý sklad, u výdeje objednávka.
    other_warehouse_id: Mapped[int | None] = mapped_column(
        ForeignKey("warehouse.id", ondelete="RESTRICT")
    )
    order_id: Mapped[int | None] = mapped_column(
        ForeignKey("customer_order.id", ondelete="RESTRICT"), index=True
    )
    note: Mapped[str] = mapped_column(Text, default="")

    product: Mapped[Product] = relationship()
    warehouse: Mapped[Warehouse] = relationship(foreign_keys=[warehouse_id])
    other_warehouse: Mapped[Warehouse | None] = relationship(foreign_keys=[other_warehouse_id])


class Customer(Base):
    """Zákazník se nemaže, jen se označí jako neaktivní."""

    __tablename__ = "customer"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    phone: Mapped[str] = mapped_column(String(30), default="")
    address: Mapped[str] = mapped_column(Text, default="")
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Order(Base):
    __tablename__ = "customer_order"  # "order" je v SQL vyhrazené slovo
    __table_args__ = (
        CheckConstraint("paid_amount >= 0", name="ck_order_paid_amount"),
        CheckConstraint("(status = 'shipped') = (shipped_at IS NOT NULL)", name="ck_order_shipped"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customer.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[OrderStatus] = mapped_column(
        text_enum(OrderStatus, "ck_order_status"), default=OrderStatus.NEW, index=True
    )
    note: Mapped[str] = mapped_column(Text, default="")
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal(0))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    customer: Mapped[Customer] = relationship()
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderItem.id"
    )
    events: Mapped[list["OrderEvent"]] = relationship(
        cascade="all, delete-orphan", order_by="OrderEvent.id"
    )

    @property
    def number(self) -> str:
        return f"OBJ-{self.id:05d}"

    @property
    def total(self) -> Decimal:
        return sum((item.unit_price * item.quantity for item in self.items), Decimal(0))

    @property
    def balance(self) -> Decimal:
        """Kolik zbývá vyrovnat: kladné = zákazník doplatí, záporné = vracíme.

        U nezaplacené objednávky nula, tam se teprve čeká na platbu.
        """
        if self.status == OrderStatus.NEW:
            return Decimal(0)
        if self.status == OrderStatus.CANCELLED:
            return -self.paid_amount
        return self.total - self.paid_amount


class OrderItem(Base):
    """Vazba M:N mezi objednávkou a produktem, navíc s množstvím a cenou při prodeji."""

    __tablename__ = "order_item"
    __table_args__ = (
        UniqueConstraint("order_id", "product_id", name="uq_order_item_product"),
        CheckConstraint("quantity > 0", name="ck_order_item_quantity"),
        CheckConstraint("unit_price >= 0", name="ck_order_item_price"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("customer_order.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(
        ForeignKey("product.id", ondelete="RESTRICT"), index=True
    )
    quantity: Mapped[int] = mapped_column(Integer)
    # Kopie ceny v okamžiku prodeje. Změna ceníku ji neovlivní.
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    order: Mapped[Order] = relationship(back_populates="items")
    product: Mapped[Product] = relationship()


class OrderEvent(Base):
    """Historie objednávky: co se s ní dělo a proč."""

    __tablename__ = "order_event"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("customer_order.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[OrderEventType] = mapped_column(text_enum(OrderEventType, "ck_order_event_type"))
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
