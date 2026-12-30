"""Tvar dat, která API přijímá a vrací. Tady se kontroluje jen formát, pravidla řeší služby."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.services.orders import PickingPlan
from app.services.types import MovementType, OrderEventType, OrderStatus, StockStatus

Id = Annotated[int, Field(ge=1, le=2_147_483_647)]
Money = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
Pieces = Annotated[int, Field(ge=1, le=100_000)]
PiecesOrZero = Annotated[int, Field(ge=0, le=100_000)]
Note = Annotated[str, Field(max_length=500)]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page[T](BaseModel):
    """Stránka výsledků a celkový počet."""

    items: list[T]
    total: int


# --- kategorie ---


class CategoryIn(Input):
    name: str = Field(min_length=1, max_length=80)


class CategoryOut(Output):
    id: int
    name: str


class CategoryWithCount(CategoryOut):
    product_count: int


# --- sklady a produkty ---


class WarehouseOut(Output):
    id: int
    code: str
    name: str


class ProductIn(Input):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)
    purchase_price: Money
    sale_price: Money
    min_stock: PiecesOrZero = 0
    variant_group: str | None = Field(default=None, max_length=80)
    category_ids: list[Id] = []
    active: bool = True


class ProductBase(Output):
    id: int
    code: str
    name: str
    description: str
    purchase_price: Decimal
    sale_price: Decimal
    min_stock: int
    variant_group: str | None
    active: bool
    categories: list[CategoryOut]


class WarehouseQuantityOut(Output):
    warehouse: WarehouseOut
    quantity: int


class ProductOut(Output):
    product: ProductBase
    stock: list[WarehouseQuantityOut]
    on_hand: int
    reserved: int
    available: int
    status: StockStatus


# --- pohyby ---


class StockLineIn(Input):
    product_id: Id
    quantity: Pieces


class CountLineIn(Input):
    product_id: Id
    quantity: PiecesOrZero


class ReceiptIn(Input):
    warehouse_id: Id
    lines: list[StockLineIn] = Field(min_length=1)
    note: Note = ""


class TransferIn(Input):
    from_warehouse_id: Id
    to_warehouse_id: Id
    lines: list[StockLineIn] = Field(min_length=1)
    note: Note = ""


class StocktakeIn(Input):
    warehouse_id: Id
    lines: list[CountLineIn] = Field(min_length=1)
    note: Note = ""


class StocktakeOut(BaseModel):
    checked: int
    differences: int


class ProductRef(Output):
    id: int
    code: str
    name: str


class MovementOut(Output):
    id: int
    created_at: datetime
    type: MovementType
    product: ProductRef
    warehouse: WarehouseOut
    other_warehouse: WarehouseOut | None
    order_id: int | None
    change: int
    balance_after: int
    note: str


# --- zákazníci ---


class CustomerIn(Input):
    name: str = Field(min_length=1, max_length=160)
    email: EmailStr
    phone: str = Field(default="", max_length=30)
    address: str = Field(default="", max_length=500)
    active: bool = True


class CustomerOut(Output):
    id: int
    name: str
    email: str
    phone: str
    address: str
    active: bool


# --- objednávky ---


class OrderLineIn(Input):
    product_id: Id
    quantity: Pieces
    unit_price: Money | None = None


class OrderIn(Input):
    customer_id: Id
    items: list[OrderLineIn] = Field(min_length=1)
    note: Note = ""


class OrderItemsIn(Input):
    items: list[OrderLineIn] = Field(min_length=1)
    reason: Note = ""


class CancelIn(Input):
    reason: Note = ""


class PickIn(Input):
    product_id: Id
    warehouse_id: Id
    quantity: Pieces


class ShipIn(Input):
    """Bez picks se použije navržený výdej."""

    picks: list[PickIn] | None = None


class OrderItemOut(Output):
    product: ProductRef
    quantity: int
    unit_price: Decimal


class OrderEventOut(Output):
    type: OrderEventType
    note: str
    created_at: datetime


class OrderSummary(Output):
    id: int
    number: str
    status: OrderStatus
    customer: CustomerOut
    total: Decimal
    balance: Decimal
    created_at: datetime
    shipped_at: datetime | None


class OrderOut(OrderSummary):
    note: str
    paid_amount: Decimal
    items: list[OrderItemOut]
    events: list[OrderEventOut]


class PickingRow(BaseModel):
    """Jeden produkt v jednom skladu: kolik tam leží a kolik se navrhuje vzít."""

    product_id: int
    warehouse_id: int
    in_stock: int
    suggested: int


class PickingPlanOut(BaseModel):
    warehouses: list[WarehouseOut]
    rows: list[PickingRow]
    is_split: bool

    @classmethod
    def build(cls, plan: PickingPlan) -> "PickingPlanOut":
        suggested = {(pick.product_id, pick.warehouse_id): pick.quantity for pick in plan.picks}
        product_ids = dict.fromkeys(pick.product_id for pick in plan.picks)
        return cls(
            warehouses=[WarehouseOut.model_validate(w) for w in plan.warehouses],
            rows=[
                PickingRow(
                    product_id=product_id,
                    warehouse_id=warehouse.id,
                    in_stock=plan.stock.get((product_id, warehouse.id), 0),
                    suggested=suggested.get((product_id, warehouse.id), 0),
                )
                for product_id in product_ids
                for warehouse in plan.warehouses
            ],
            is_split=plan.is_split,
        )


# --- přehledy ---


class CategoryTurnoverOut(Output):
    category_id: int | None
    category_name: str | None
    amount: Decimal
    pieces: int


class TurnoverOut(Output):
    year: int
    month: int
    total: Decimal
    pieces: int
    orders: int
    categories: list[CategoryTurnoverOut]


# --- chyby ---


class ShortageOut(Output):
    product_id: int
    product_name: str
    requested: int
    available: int


class ErrorOut(BaseModel):
    message: str
    shortages: list[ShortageOut] = []
